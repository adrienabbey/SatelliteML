# Project: SatelliteML
#
# Author: Adrien Abbey
#
# Institution: Wright State University
#
# AI Assistance
#
# Developed through researcher-led implementation with AI assistance in software
# design, implementation, testing, technical review, and documentation. The
# researchers retain responsibility for validation, methodological decisions,
# and scientific conclusions.
#
# See docs/ai-usage.md for the project's AI usage and accountability policy.

"""Build the comprehensive historical Space-Track TLE canonical dataset.

Reconcile historical ingestion plans, dataset manifests, and exported Parquet
datasets before performing canonical representative selection. Preserve source
provenance and ensure reproducibility throughout the process.
"""

# cspell:ignore USMALLINT UTINYINT UINTEGER ddot bstar raan executemany nonblank

import argparse
import hashlib
import json
import platform
import sys
import tempfile
from argparse import ArgumentParser
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TypedDict, cast

import duckdb

# -----------------------------------------------------------------------------
# Dataset Schema
# -----------------------------------------------------------------------------

# Expected DuckDB representation of the historical exporter's PyArrow schema.
EXPECTED_SOURCE_SCHEMA: tuple[tuple[str, str], ...] = (
    ("source_pair_no", "UBIGINT"),
    ("archive_year", "USMALLINT"),
    ("source_line1_no", "UBIGINT"),
    ("source_line2_no", "UBIGINT"),
    ("normalization_flags", "UTINYINT"),
    ("norad_id", "UINTEGER"),
    ("epoch_utc", "TIMESTAMP WITH TIME ZONE"),
    ("available_at_utc", "TIMESTAMP WITH TIME ZONE"),
    ("classification", "VARCHAR"),
    ("international_designator", "VARCHAR"),
    ("mean_motion_dot_half_rev_day2", "DOUBLE"),
    ("mean_motion_ddot_sixth_rev_day3", "DOUBLE"),
    ("bstar", "DOUBLE"),
    ("ephemeris_type", "UTINYINT"),
    ("element_set_number", "USMALLINT"),
    ("inclination_deg", "DOUBLE"),
    ("raan_deg", "DOUBLE"),
    ("eccentricity", "DOUBLE"),
    ("arg_perigee_deg", "DOUBLE"),
    ("mean_anomaly_deg", "DOUBLE"),
    ("mean_motion_rev_day", "DOUBLE"),
    ("rev_number_at_epoch", "UINTEGER"),
    ("orbital_parse_ok", "BOOLEAN"),
    ("orbital_physical_ok", "BOOLEAN"),
    ("orbital_parse_error", "VARCHAR"),
    ("checksum_flags", "UTINYINT"),
    ("line1", "VARCHAR"),
    ("line2", "VARCHAR"),
)

# Canonical observations retain the original source fields, explicit dataset
# provenance, and descriptive satellite-epoch quality indicators.
EXPECTED_CANONICAL_SCHEMA: tuple[tuple[str, str], ...] = (
    *EXPECTED_SOURCE_SCHEMA,
    ("source_dataset_version", "VARCHAR"),
    ("source_records_at_epoch", "BIGINT"),
    ("source_datasets_at_epoch", "BIGINT"),
    ("source_archive_years_at_epoch", "BIGINT"),
    ("parsed_orbital_variants_at_epoch", "BIGINT"),
    ("mean_motion_spread_rev_day", "DOUBLE"),
    ("nonblank_designators_at_epoch", "BIGINT"),
    ("parse_failures_at_epoch", "BIGINT"),
    ("physical_warnings_at_epoch", "BIGINT"),
    ("valid_checksum_records_at_epoch", "BIGINT"),
    ("missing_only_checksum_records_at_epoch", "BIGINT"),
    ("mismatched_checksum_records_at_epoch", "BIGINT"),
)


# -----------------------------------------------------------------------------
# Data Contracts
# -----------------------------------------------------------------------------


@dataclass(frozen=True)
class SourceSpec:
    """
    Describe an expected source archive from the ingestion plan.

    The archive year identifies the source collection rather than the epoch year
    of its observations. The expected pair count includes any designated
    quarantine.

    The current exporter supports at most one explicitly quarantined pair per
    source archive.
    """

    version: str
    year: int
    part: int | None
    archive_path: Path
    source_member: str
    expected_zip_sha256: str
    expected_member_sha256: str
    expected_pairs: int
    quarantine_pair_no: int | None


@dataclass(frozen=True)
class IngestionPlan:
    """
    Describe the expected inputs to a historical TLE ingestion run.

    Records the repository revision, exporter identity, and collection of source
    specifications against which the exported datasets will be validated.
    """

    git_revision: str
    exporter_script_sha256: str
    archives: tuple[SourceSpec, ...]


@dataclass(frozen=True)
class DatasetManifest:
    """
    Describe the recorded export metadata for a source dataset.

    The source pair count includes explicitly quarantined pairs, whereas the row
    count represents exported observations.

    Recorded hashes describe the artifacts at export time and must be
    independently verified before use.
    """

    dataset: str
    version: str
    archive_year: int
    source_archive: str
    source_archive_sha256: str
    source_member: str
    source_member_sha256: str
    source_pair_count: int
    quarantined_pair_count: int
    row_count: int
    parquet_sha256: str
    exporter_script_sha256: str


@dataclass(frozen=True)
class VerifiedSource:
    """
    Represent a source dataset that has passed metadata and integrity checks.

    Retain the source specification, export manifest, artifact locations, and
    manifest digest for reproducible downstream processing.

    Verification does not establish scientific suitability or validate
    individual Parquet observations.
    """

    source: SourceSpec
    manifest: DatasetManifest
    manifest_path: Path
    manifest_sha256: str
    parquet_path: Path


@dataclass(frozen=True)
class PartitionMetadata:
    """
    Describe a validated canonical Parquet partition.

    Record the UTC epoch interval, source observation accounting, canonical
    observation count, and exported artifact integrity information.

    The recorded counts describe the canonicalization process rather than
    scientific eligibility for subsequent experiments.
    """

    path: Path
    start_utc: datetime
    end_utc: datetime
    input_row_count: int
    row_count: int
    parquet_sha256: str
    parquet_bytes: int


@dataclass(frozen=True)
class CanonicalDatasetSummary:
    """
    Summarize accounting and storage for a validated canonical collection.

    Distinguish original source pairs, explicitly quarantined pairs, exported
    source observations, and canonical representatives.
    """

    source_count: int
    source_pair_count: int
    quarantined_pair_count: int
    input_row_count: int
    row_count: int
    partition_count: int
    parquet_bytes: int


# -----------------------------------------------------------------------------
# JSON Type Validation
# -----------------------------------------------------------------------------


def require_string(value: object, field: str) -> str:
    """Require a string value, raising TypeError otherwise."""

    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")

    return value


def require_int(value: object, field: str) -> int:
    """
    Require an integer value, raising TypeError otherwise.

    Boolean values are explicitly rejected despite bool being a subclass of int
    in Python.
    """

    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{field} must be an int")

    return value


def require_optional_int(value: object, field: str) -> int | None:
    """Require an integer or None, raising TypeError otherwise."""

    if value is None:
        return None

    return require_int(value, field)


def require_json_object(value: object, field: str) -> dict[str, object]:
    """
    Require a JSON object without validating its individual values.

    Raises TypeError if the supplied value is not a dictionary.
    """

    if not isinstance(value, dict):
        raise TypeError(f"{field} must be a JSON object")

    return cast(dict[str, object], value)


def require_json_array(value: object, field: str) -> list[object]:
    """
    Require a JSON array without validating its individual elements.

    Raises TypeError if the supplied value is not a list.
    """

    if not isinstance(value, list):
        raise TypeError(f"{field} must be a JSON array")

    return cast(list[object], value)


# -----------------------------------------------------------------------------
# Metadata Loading
# -----------------------------------------------------------------------------


def load_ingestion_plan(path: Path) -> IngestionPlan:
    """
    Load and validate an ingestion plan from a JSON file.

    Convert the source specifications into immutable objects, requiring all
    necessary metadata fields, unique dataset versions, and at least one source
    archive.

    Raises TypeError for incompatible field types and ValueError for missing
    fields or violated structural constraints.

    Does not verify the referenced source archives or their contents.
    """

    with path.open("r", encoding="utf-8") as file:
        raw_contents: object = cast(object, json.load(fp=file))

    contents: dict[str, object] = require_json_object(
        value=raw_contents, field="ingestion plan"
    )

    try:
        git_revision: str = require_string(
            value=contents["git_revision"], field="git_revision"
        )
        exporter_script_sha256: str = require_string(
            value=contents["exporter_script_sha256"], field="exporter_script_sha256"
        )
        archives: list[object] = require_json_array(
            value=contents["archives"], field="archives"
        )
    except KeyError as error:
        raise ValueError(f"Missing required field: {error}") from error

    seen_versions: set[str] = set[str]()
    parsed_archives: list[SourceSpec] = []

    try:
        for archive_entry in archives:
            archive: dict[str, object] = require_json_object(
                value=archive_entry, field="archive entry"
            )
            parsed_archive = SourceSpec(
                version=require_string(value=archive["version"], field="version"),
                year=require_int(value=archive["year"], field="year"),
                part=require_optional_int(value=archive["part"], field="part"),
                archive_path=Path(
                    require_string(value=archive["archive_path"], field="archive_path")
                ),
                source_member=require_string(
                    value=archive["source_member"], field="source_member"
                ),
                expected_zip_sha256=require_string(
                    value=archive["expected_zip_sha256"], field="expected_zip_sha256"
                ),
                expected_member_sha256=require_string(
                    value=archive["expected_member_sha256"],
                    field="expected_member_sha256",
                ),
                expected_pairs=require_int(
                    value=archive["expected_pairs"], field="expected_pairs"
                ),
                quarantine_pair_no=require_optional_int(
                    value=archive["quarantine_pair_no"], field="quarantine_pair_no"
                ),
            )

            if parsed_archive.version in seen_versions:
                raise ValueError(
                    f"Duplicate version detected: {parsed_archive.version}"
                )

            seen_versions.add(parsed_archive.version)
            parsed_archives.append(parsed_archive)
    except KeyError as error:
        raise ValueError(f"Missing required field: {error}") from error

    if not parsed_archives:
        raise ValueError("Ingestion plan contains no archives.")

    ingestion_plan: IngestionPlan = IngestionPlan(
        git_revision=git_revision,
        exporter_script_sha256=exporter_script_sha256,
        archives=tuple[SourceSpec, ...](parsed_archives),
    )

    return ingestion_plan


def load_dataset_manifest(path: Path) -> DatasetManifest:
    """
    Load and validate an exported dataset manifest from a JSON file.

    Extract the metadata required for canonicalization from the manifest
    produced by export_tle.py. Additional manifest fields are ignored.

    Raises TypeError for incompatible field types and ValueError for missing
    required fields.

    Does not verify agreement with the ingestion plan or the integrity of the
    exported dataset.
    """

    with path.open("r", encoding="utf-8") as file:
        raw_contents: object = cast(object, json.load(fp=file))

    contents: dict[str, object] = require_json_object(
        value=raw_contents, field="dataset manifest"
    )

    try:
        dataset_manifest: DatasetManifest = DatasetManifest(
            dataset=require_string(value=contents["dataset"], field="dataset"),
            version=require_string(value=contents["version"], field="version"),
            archive_year=require_int(
                value=contents["archive_year"], field="archive_year"
            ),
            source_archive=require_string(
                value=contents["source_archive"], field="source_archive"
            ),
            source_archive_sha256=require_string(
                value=contents["source_archive_sha256"], field="source_archive_sha256"
            ),
            source_member=require_string(
                value=contents["source_member"], field="source_member"
            ),
            source_member_sha256=require_string(
                value=contents["source_member_sha256"], field="source_member_sha256"
            ),
            source_pair_count=require_int(
                value=contents["source_pair_count"], field="source_pair_count"
            ),
            quarantined_pair_count=require_int(
                value=contents["quarantined_pair_count"], field="quarantined_pair_count"
            ),
            row_count=require_int(value=contents["row_count"], field="row_count"),
            parquet_sha256=require_string(
                value=contents["parquet_sha256"], field="parquet_sha256"
            ),
            exporter_script_sha256=require_string(
                value=contents["exporter_script_sha256"], field="exporter_script_sha256"
            ),
        )
    except KeyError as error:
        raise ValueError(f"Missing required field: {error}") from error

    return dataset_manifest


# -----------------------------------------------------------------------------
# Metadata Reconciliation
# -----------------------------------------------------------------------------


def validate_dataset_manifest(
    source: SourceSpec,
    manifest: DatasetManifest,
    expected_exporter_script_sha256: str,
) -> None:
    """
    Reconcile an exported dataset manifest against the ingestion plan.

    Validate dataset identity, source provenance, exporter identity, and
    observation accounting against independently established expectations.

    Every source pair must correspond to either an exported observation or an
    explicitly quarantined pair.

    Raises ValueError when reported metadata disagrees with expectations.

    Does not independently verify file hashes, Parquet contents, or individual
    quarantined records.
    """

    if manifest.dataset != "space_track_tle":
        raise ValueError(
            f"dataset mismatch: expected space_track_tle, got {manifest.dataset}"
        )

    if source.version != manifest.version:
        raise ValueError(
            f"version mismatch: expected {source.version}, got {manifest.version}"
        )

    if source.year != manifest.archive_year:
        raise ValueError(
            f"archive_year mismatch: expected {source.year}, got {manifest.archive_year}"
        )

    if source.archive_path.name != manifest.source_archive:
        raise ValueError(
            f"source_archive path mismatch: expected {source.archive_path.name}, got {manifest.source_archive}"
        )

    if source.expected_zip_sha256 != manifest.source_archive_sha256:
        raise ValueError(
            f"source_archive_sha256 mismatch: expected {source.expected_zip_sha256}, got {manifest.source_archive_sha256}"
        )

    if source.source_member != manifest.source_member:
        raise ValueError(
            f"source_member mismatch: expected {source.source_member}, got {manifest.source_member}"
        )

    if source.expected_member_sha256 != manifest.source_member_sha256:
        raise ValueError(
            f"source_member_sha256 mismatch: expected {source.expected_member_sha256}, got {manifest.source_member_sha256}"
        )

    if source.expected_pairs != manifest.source_pair_count:
        raise ValueError(
            f"source_pair_count mismatch: expected {source.expected_pairs}, got {manifest.source_pair_count}"
        )

    # The historical exporter supports at most one designated quarantine per
    # source archive. This is an implementation constraint rather than a general
    # assumption about source data quality.
    expected_quarantines: int = 1 if source.quarantine_pair_no is not None else 0

    if manifest.quarantined_pair_count != expected_quarantines:
        raise ValueError(
            f"quarantined_pair_count mismatch: expected {expected_quarantines}, got {manifest.quarantined_pair_count}"
        )

    # Each source pair produces exactly one exported observation unless
    # explicitly quarantined.
    expected_rows: int = source.expected_pairs - expected_quarantines

    if manifest.row_count != expected_rows:
        raise ValueError(
            f"row_count mismatch: expected {expected_rows}, got {manifest.row_count}"
        )

    if manifest.exporter_script_sha256 != expected_exporter_script_sha256:
        raise ValueError(
            f"exporter_script_sha256 mismatch: expected {expected_exporter_script_sha256}, got {manifest.exporter_script_sha256}"
        )


# -----------------------------------------------------------------------------
# Source Integrity Verification
# -----------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    """Calculate a file's SHA-256 digest as a hexadecimal string."""

    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_source(
    source: SourceSpec,
    datasets_root: Path,
    expected_exporter_script_sha256: str,
) -> VerifiedSource:
    """
    Verify an exported source dataset against its ingestion specification.

    Reconcile the dataset manifest with the ingestion plan and verify the
    Parquet file against its recorded SHA-256 digest. Retain the manifest digest
    and source provenance for subsequent canonicalization.

    Raises ValueError for missing required metadata or verification failures and
    TypeError for incompatible metadata types. Filesystem errors propagate to
    the caller.

    Does not reverify original source archives or validate Parquet schemas and
    individual observations.
    """

    dataset_directory: Path = datasets_root / source.version

    manifest_path: Path = dataset_directory / "manifest.json"
    parquet_path: Path = dataset_directory / "observations.parquet"

    manifest: DatasetManifest = load_dataset_manifest(path=manifest_path)
    manifest_sha256: str = sha256_file(path=manifest_path)

    validate_dataset_manifest(source, manifest, expected_exporter_script_sha256)

    observations_sha256: str = sha256_file(path=parquet_path)
    if observations_sha256 != manifest.parquet_sha256:
        raise ValueError(
            f"parquet_sha256 mismatch: expected {manifest.parquet_sha256}, got {observations_sha256}"
        )

    return VerifiedSource(
        source, manifest, manifest_path, manifest_sha256, parquet_path
    )


# -----------------------------------------------------------------------------
# Concurrent Source Verification
# -----------------------------------------------------------------------------


def verify_sources(
    plan: IngestionPlan, datasets_root: Path, workers: int = 4
) -> tuple[VerifiedSource, ...]:
    """
    Verify all source datasets in an ingestion plan concurrently.

    Return verified sources in ingestion plan order, regardless of the order in
    which individual verification tasks complete.

    Require at least one worker and propagate verification failures without
    returning a partially verified collection.
    """

    if workers < 1:
        raise ValueError("workers must be at least 1")

    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures: list[Future[VerifiedSource]] = []

        for source in plan.archives:
            future: Future[VerifiedSource] = executor.submit(
                verify_source,
                source,
                datasets_root,
                plan.exporter_script_sha256,
            )

            futures.append(future)

        results: list[VerifiedSource] = []
        for future in futures:
            result: VerifiedSource = future.result()
            results.append(result)

    return tuple[VerifiedSource, ...](results)


# -----------------------------------------------------------------------------
# Parquet Schema Validation
# -----------------------------------------------------------------------------


def validate_source_schema(
    connection: duckdb.DuckDBPyConnection,
    path: Path,
) -> None:
    """
    Validate a source Parquet schema against the historical export contract.

    Require the expected column names, types, and ordering before combining
    independently exported datasets.

    Raise ValueError when the schema differs from expectations. DuckDB file
    access errors propagate to the caller.

    Does not validate individual observation values.
    """

    relation: duckdb.DuckDBPyRelation = connection.read_parquet(str(path))

    actual_schema: tuple[tuple[str, str], ...] = tuple(
        zip(
            relation.columns,
            (str(dtype) for dtype in relation.types),
            strict=True,
        )
    )

    if actual_schema != EXPECTED_SOURCE_SCHEMA:
        raise ValueError(
            f"canonical partition schema mismatch: {path}; expected ... {EXPECTED_SOURCE_SCHEMA}, got {actual_schema}"
        )


# -----------------------------------------------------------------------------
# Source Registration
# -----------------------------------------------------------------------------


def register_historical_sources(
    connection: duckdb.DuckDBPyConnection,
    sources: tuple[VerifiedSource, ...],
) -> None:
    """
    Register verified historical exports as a unified DuckDB view.

    Validate each source schema and retain its dataset version as explicit
    observation provenance.

    Expose all original observations without filtering, deduplication, or
    representative selection.

    Require a nonempty source collection and propagate registration failures to
    the caller.
    """

    if not sources:
        raise ValueError("sources must be at least 1")

    catalog_rows: list[tuple[str, str]] = []
    parquet_paths: list[str] = []

    for source in sources:
        validate_source_schema(connection, path=source.parquet_path.resolve())
        catalog_rows.append((str(source.parquet_path.resolve()), source.source.version))
        parquet_paths.append(str(source.parquet_path.resolve()))

    _ = connection.execute(
        query="""--sql
        CREATE TEMP TABLE historical_source_catalog (
            parquet_path VARCHAR PRIMARY KEY,
            source_dataset_version VARCHAR NOT NULL UNIQUE
        )
    """
    )

    _ = connection.executemany(
        query="""--sql
        INSERT INTO historical_source_catalog
        VALUES (?, ?)
        """,
        parameters=catalog_rows,
    )

    relation: duckdb.DuckDBPyRelation = connection.read_parquet(
        parquet_paths,
        filename=True,
        hive_partitioning=False,
    )

    _ = relation.create_view(view_name="historical_source_files", replace=False)

    _ = connection.execute(
        query="""--sql
        CREATE TEMP VIEW historical_observations AS
        SELECT
            observations.* EXCLUDE (filename),
            catalog.source_dataset_version
        FROM
            historical_source_files AS observations
            LEFT JOIN historical_source_catalog AS catalog ON observations.filename = catalog.parquet_path
    """
    )


def validate_registered_source_counts(
    connection: duckdb.DuckDBPyConnection, sources: tuple[VerifiedSource, ...]
) -> None:
    """
    Reconcile registered observation counts with verified source manifests.

    Require the combined view to contain the expected observation count for
    every source dataset, with no unrecognized or missing source identities.

    Raise ValueError when registered source counts disagree with expectations.
    """

    rows: list[tuple[str | None, int]] = cast(
        list[tuple[str | None, int]],
        connection.execute(
            query="""--sql
            SELECT
                source_dataset_version,
                COUNT(*)
            FROM
                historical_observations
            GROUP BY
                source_dataset_version
        """
        ).fetchall(),
    )

    actual_counts: dict[str | None, int] = dict[str | None, int](rows)

    expected_counts: dict[str, int] = {
        source.source.version: source.manifest.row_count for source in sources
    }

    if actual_counts != expected_counts:
        raise ValueError(
            f"registered source counts mismatch: expected {expected_counts}, got {actual_counts}"
        )


# -----------------------------------------------------------------------------
# Canonical Representative Selection
# -----------------------------------------------------------------------------


def register_canonical_representatives(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """
    Register one provisional representative per exact satellite-epoch key.

    Apply deterministic parsing, physical-range, checksum, and source-identity
    priorities while preserving every field of the selected source observation.

    Do not collapse distinct epochs, exclude experiment-specific populations, or
    infer publication chronology or orbital accuracy.
    """

    _ = connection.execute(
        query="""--sql
        CREATE TEMP VIEW canonical_representatives AS
        SELECT
            *
        FROM
            canonical_input
        QUALIFY
            ROW_NUMBER() OVER (
                PARTITION BY
                    norad_id,
                    epoch_utc
                ORDER BY
                    CASE
                        WHEN orbital_parse_ok THEN 0
                        ELSE 1
                    END,
                    CASE
                        WHEN orbital_physical_ok THEN 0
                        ELSE 1
                    END,
                    CASE
                        WHEN checksum_flags = 0 THEN 0
                        WHEN checksum_flags IN (1, 2, 3) THEN 1
                        ELSE 2
                    END,
                    source_dataset_version,
                    source_pair_no
            ) = 1
    """
    )


# -----------------------------------------------------------------------------
# Canonical Quality Indicators
# -----------------------------------------------------------------------------


def register_canonical_quality(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """
    Register descriptive quality indicators for each exact satellite-epoch key.

    Aggregate all source observations, including those not selected as canonical
    representatives.

    Preserve uncertainty and disagreement without imposing scientific
    eligibility thresholds or excluding observations.
    """

    _ = connection.execute(
        query="""--sql
        CREATE TEMP VIEW canonical_epoch_quality AS
        SELECT
            norad_id,
            epoch_utc,
            COUNT(*) AS source_records_at_epoch,
            COUNT(DISTINCT source_dataset_version) AS source_datasets_at_epoch,
            COUNT(DISTINCT archive_year) AS source_archive_years_at_epoch,
            COUNT(
                DISTINCT (
                    inclination_deg,
                    raan_deg,
                    eccentricity,
                    arg_perigee_deg,
                    mean_anomaly_deg,
                    mean_motion_rev_day,
                    bstar,
                    mean_motion_dot_half_rev_day2,
                    mean_motion_ddot_sixth_rev_day3,
                    ephemeris_type
                )
            ) FILTER(
                WHERE
                    orbital_parse_ok
            ) AS parsed_orbital_variants_at_epoch,
            MAX(mean_motion_rev_day) FILTER(
                WHERE
                    orbital_parse_ok
            ) - MIN(mean_motion_rev_day) FILTER(
                WHERE
                    orbital_parse_ok
            ) AS mean_motion_spread_rev_day,
            COUNT(
                DISTINCT NULLIF(TRIM(international_designator), '')
            ) AS nonblank_designators_at_epoch,
            COUNT(*) FILTER(
                WHERE
                    NOT orbital_parse_ok
            ) AS parse_failures_at_epoch,
            COUNT(*) FILTER(
                WHERE
                    orbital_parse_ok
                    AND NOT orbital_physical_ok
            ) AS physical_warnings_at_epoch,
            COUNT(*) FILTER(
                WHERE
                    checksum_flags = 0
            ) AS valid_checksum_records_at_epoch,
            COUNT(*) FILTER(
                WHERE
                    checksum_flags IN (1, 2, 3)
            ) AS missing_only_checksum_records_at_epoch,
            COUNT(*) FILTER(
                WHERE
                    (checksum_flags & 12) <> 0
            ) AS mismatched_checksum_records_at_epoch
        FROM
            canonical_input
        GROUP BY
            norad_id,
            epoch_utc
    """
    )


# -----------------------------------------------------------------------------
# Canonicalization Scope
# -----------------------------------------------------------------------------


def materialize_epoch_scope(
    connection: duckdb.DuckDBPyConnection, start_utc: datetime, end_utc: datetime
) -> None:
    """
    Materialize source observations within a half-open UTC epoch interval.

    Include competing observations from every registered source archive. Require
    UTC-aware bounds and an interval of positive duration.

    Materialize only the bounded input population, without canonicalizing or
    applying scientific eligibility criteria.
    """

    if start_utc.utcoffset() != timedelta(days=0):
        raise ValueError("epoch scope error: start_utc must be in UTC time")
    if end_utc.utcoffset() != timedelta(days=0):
        raise ValueError("epoch scope error: end_utc must be in UTC time")
    if start_utc >= end_utc:
        raise ValueError("epoch scope error: start_utc must precede end_utc")

    _ = connection.execute(
        query="""--sql
        CREATE TEMP TABLE canonical_input AS
        SELECT
            *
        FROM
            historical_observations
        WHERE
            epoch_utc >= ?
            AND epoch_utc < ?
        """,
        parameters=[start_utc, end_utc],
    )


# -----------------------------------------------------------------------------
# Canonical Dataset Assembly
# -----------------------------------------------------------------------------


def register_canonical_dataset(
    connection: duckdb.DuckDBPyConnection,
) -> None:
    """
    Combine provisional representatives with group-level quality indicators.

    Preserve all representative fields and attach the corresponding descriptive
    indicators for each exact satellite-epoch key.
    """

    _ = connection.execute(
        query="""--sql
        CREATE TEMP VIEW canonical_observations AS
        SELECT
            representatives.*,
            quality.* EXCLUDE (norad_id, epoch_utc)
        FROM
            canonical_representatives AS representatives
            LEFT JOIN canonical_epoch_quality AS quality USING (norad_id, epoch_utc)
        """
    )


# -----------------------------------------------------------------------------
# Canonical Partition Export
# -----------------------------------------------------------------------------


def write_canonical_partition(
    connection: duckdb.DuckDBPyConnection,
    path: Path,
) -> None:
    """
    Export the assembled canonical observations to a compressed Parquet file.

    Preserve all canonical observation fields and quality indicators without
    additional filtering or transformation.

    Require a new destination file and raise FileExistsError if the destination
    already exists. The caller is responsible for establishing the epoch scope
    and creating the destination directory.
    """

    if path.exists():
        raise FileExistsError("destination file already exists")

    relation: duckdb.DuckDBPyRelation = connection.table(
        table_name="canonical_observations"
    )

    relation.write_parquet(file_name=str(path), compression="zstd")


# -----------------------------------------------------------------------------
# Canonical Partition Validation
# -----------------------------------------------------------------------------


def validate_canonical_partition(
    connection: duckdb.DuckDBPyConnection,
    path: Path,
    start_utc: datetime,
    end_utc: datetime,
) -> PartitionMetadata:
    """
    Validate an exported canonical partition against its materialized inputs.

    Require the expected canonical schema, unique satellite-epoch keys, complete
    observation accounting, valid provenance fields, and observations within the
    supplied half-open UTC epoch interval.

    Return partition metadata, including the exported artifact's SHA-256 digest
    and byte size.

    Raise ValueError when validation fails. Require the caller to retain the
    corresponding canonical input scope until validation completes.
    """

    relation: duckdb.DuckDBPyRelation = connection.read_parquet(str(path))

    actual_schema: tuple[tuple[str, str], ...] = tuple(
        zip(
            relation.columns,
            (str(dtype) for dtype in relation.types),
            strict=True,
        )
    )

    if actual_schema != EXPECTED_CANONICAL_SCHEMA:
        raise ValueError(
            f"canonical partition schema mismatch: {path}; expected {EXPECTED_CANONICAL_SCHEMA}, got {actual_schema}"
        )

    input_observations: tuple[int, int] | None = connection.execute(
        query="""--sql
        SELECT
            COUNT(*),
            COUNT(DISTINCT (norad_id, epoch_utc))
        FROM
            canonical_input
        """
    ).fetchone()

    if input_observations is None:
        raise ValueError("Failed to retrieve input observation counts.")

    input_row_count, input_distinct_keys = input_observations

    exported_observations: tuple[int, int, int, int] | None = connection.execute(
        query="""--sql
        WITH
            artifact AS (
                SELECT
                    *
                FROM
                    read_parquet(?)
            )
        SELECT
            COUNT(*),
            COUNT(DISTINCT (norad_id, epoch_utc)),
            COALESCE(SUM(source_records_at_epoch), 0),
            COUNT(*) FILTER(
                WHERE
                    source_dataset_version IS NULL
                    OR source_pair_no IS NULL
                    OR source_records_at_epoch IS NULL
                    OR source_records_at_epoch < 1
                    OR norad_id IS NULL
                    OR epoch_utc IS NULL
                    OR epoch_utc < ?
                    OR epoch_utc >= ?
            )
        FROM
            artifact
        """,
        parameters=[str(path), start_utc, end_utc],
    ).fetchone()

    if exported_observations is None:
        raise ValueError("Failed to retrieve exported observation counts.")

    row_count, distinct_keys, accounted_sources, invalid_records = exported_observations

    if row_count != input_distinct_keys:
        raise ValueError(
            f"canonical partition representative count mismatch: expected {input_distinct_keys}, got {row_count}"
        )

    if row_count != distinct_keys:
        raise ValueError(
            f"canonical partition contains duplicate keys: {row_count} rows, {distinct_keys} distinct keys"
        )

    if accounted_sources != input_row_count:
        raise ValueError(
            f"canonical partition observation accounting mismatch: expected {input_row_count}, got {accounted_sources}"
        )

    if invalid_records != 0:
        raise ValueError(
            f"canonical partition contains {invalid_records} invalid records"
        )

    mismatch_result: tuple[int, ...] | None = connection.execute(
        query="""--sql
        WITH
            expected AS (
                SELECT
                    norad_id,
                    epoch_utc,
                    COUNT(*) AS expected_source_records
                FROM
                    canonical_input
                GROUP BY
                    norad_id,
                    epoch_utc
            )
        SELECT
            COUNT(*)
        FROM
            expected
            FULL OUTER JOIN read_parquet(?) AS actual USING (norad_id, epoch_utc)
        WHERE
            expected.expected_source_records IS DISTINCT FROM actual.source_records_at_epoch
        """,
        parameters=[str(path)],
    ).fetchone()

    if mismatch_result is None:
        raise RuntimeError("Key reconciliation returned no result.")

    mismatch_count: int = int(mismatch_result[0])

    if mismatch_count != 0:
        raise ValueError(
            f"canonical partition key reconciliation failed: {mismatch_count:,} mismatched keys"
        )

    return PartitionMetadata(
        path,
        start_utc,
        end_utc,
        input_row_count,
        row_count,
        parquet_sha256=sha256_file(path),
        parquet_bytes=path.stat().st_size,
    )


# -----------------------------------------------------------------------------
# Canonical Partition Orchestration
# -----------------------------------------------------------------------------


def build_canonical_partitions(
    connection: duckdb.DuckDBPyConnection,
    output_directory: Path,
    first_year: int,
    last_year: int,
) -> tuple[PartitionMetadata, ...]:
    """
    Build and validate consecutive annual canonical Parquet partitions.

    Process each UTC epoch year independently while retaining access to all
    registered historical sources.

    Require a valid inclusive year range and a new output directory whose parent
    already exists. Return validated partition metadata in chronological order.

    Release partition-specific DuckDB objects after each iteration, including
    when processing fails. Propagate failures without returning a partially
    validated collection.
    """

    if first_year < 1:
        raise ValueError("first_year must be at least 1")

    if last_year < first_year:
        raise ValueError("last_year must not be less than first_year")

    if last_year > 9998:
        raise ValueError("last_year must not be greater than 9998")

    output_directory.mkdir(exist_ok=False)

    partition_metadata: list[PartitionMetadata] = []

    for year in range(first_year, last_year + 1):
        try:
            start_utc: datetime = datetime(year, month=1, day=1, tzinfo=UTC)
            end_utc: datetime = datetime(year=year + 1, month=1, day=1, tzinfo=UTC)
            path = output_directory / f"{year:04d}.parquet"

            print(f"Building epoch year {year}...", file=sys.stderr, flush=True)

            materialize_epoch_scope(connection, start_utc, end_utc)
            register_canonical_representatives(connection)
            register_canonical_quality(connection)
            register_canonical_dataset(connection)
            write_canonical_partition(connection, path)
            metadata: PartitionMetadata = validate_canonical_partition(
                connection, path, start_utc, end_utc
            )
            partition_metadata.append(metadata)

            print(
                f"Validated {year}: {metadata.input_row_count:,} source observations, {metadata.row_count:,} canonical observations",
                file=sys.stderr,
                flush=True,
            )
        finally:
            _ = connection.execute(query="DROP VIEW IF EXISTS canonical_observations")
            _ = connection.execute(query="DROP VIEW IF EXISTS canonical_epoch_quality")
            _ = connection.execute(
                query="DROP VIEW IF EXISTS canonical_representatives"
            )
            _ = connection.execute(query="DROP TABLE IF EXISTS canonical_input")

    return tuple[PartitionMetadata, ...](partition_metadata)


# -----------------------------------------------------------------------------
# Canonical Dataset Reconciliation
# -----------------------------------------------------------------------------


def reconcile_canonical_dataset(
    sources: tuple[VerifiedSource, ...],
    partitions: tuple[PartitionMetadata, ...],
    expected_row_count: int | None = None,
) -> CanonicalDatasetSummary:
    """
    Reconcile validated canonical partitions against verified source datasets.

    Require nonempty collections, consecutive annual UTC epoch intervals,
    unique partition paths, and complete source observation accounting.

    When supplied, reconcile the canonical row count against an independently
    established distinct satellite-epoch key count.

    Raise ValueError when collection-level invariants are violated.

    Does not reopen or rehash previously validated artifacts.
    """

    if len(sources) < 1:
        raise ValueError("canonical dataset requires at least one source")

    if len(partitions) < 1:
        raise ValueError("canonical dataset requires at least one partition")

    seen_partition_paths: list[Path] = []
    previous_year: int | None = None
    input_row_count = 0
    row_count = 0
    parquet_bytes = 0

    for partition in partitions:
        if partition.path not in seen_partition_paths:
            seen_partition_paths.append(partition.path)
        else:
            raise ValueError(
                f"canonical dataset non-unique partition path error: {partition.path}"
            )

        if partition.row_count < 0:
            raise ValueError(
                "canonical dataset partition row count error: partition row count must not be negative"
            )

        if partition.row_count > partition.input_row_count:
            raise ValueError(
                "canonical dataset partition row count must not be greater than partition input row count"
            )

        year: int = partition.start_utc.year
        expected_start: datetime = datetime(year, month=1, day=1, tzinfo=UTC)
        expected_end: datetime = datetime(year=year + 1, month=1, day=1, tzinfo=UTC)

        if partition.start_utc != expected_start or partition.end_utc != expected_end:
            raise ValueError("canonical dataset invalid annual partition boundaries")

        if previous_year is not None and year != previous_year + 1:
            raise ValueError(
                f"canonical dataset partitions must be chronologically ordered and contiguous: expected {previous_year + 1}, got {year}"
            )

        previous_year = year

        input_row_count += partition.input_row_count
        row_count += partition.row_count
        parquet_bytes += partition.parquet_bytes

    source_pair_count: int = sum(
        source.manifest.source_pair_count for source in sources
    )
    quarantined_pair_count: int = sum(
        source.manifest.quarantined_pair_count for source in sources
    )
    source_row_count: int = sum(source.manifest.row_count for source in sources)

    if source_pair_count - quarantined_pair_count != source_row_count:
        raise ValueError("canonical dataset source pair accounting mismatch")

    if input_row_count != source_row_count:
        raise ValueError(
            f"canonical dataset input observation count mismatch: expected {source_row_count}, got {input_row_count}"
        )

    if expected_row_count is not None and expected_row_count != row_count:
        raise ValueError(
            f"canonical dataset representative count mismatch: expected {expected_row_count}, got {row_count}"
        )

    return CanonicalDatasetSummary(
        len(sources),
        source_pair_count,
        quarantined_pair_count,
        input_row_count,
        row_count,
        len(partitions),
        parquet_bytes,
    )


# -----------------------------------------------------------------------------
# Canonical Dataset Manifest
# -----------------------------------------------------------------------------


def write_canonical_manifest(
    dataset_directory: Path,
    version: str,
    plan_path: Path,
    plan_sha256: str,
    plan: IngestionPlan,
    sources: tuple[VerifiedSource, ...],
    partitions: tuple[PartitionMetadata, ...],
    expected_row_count: int | None = None,
) -> Path:
    """
    Write a reproducibility manifest for a validated canonical dataset.

    Reconcile source and canonical observation accounting, preserve input
    provenance, and record the output schema and partition integrity metadata.

    Record partition paths relative to the dataset directory. Require the
    ingestion plan to match its previously recorded digest.

    Refuse to overwrite an existing manifest. Return the manifest path only
    after successful serialization.
    """

    summary: CanonicalDatasetSummary = reconcile_canonical_dataset(
        sources, partitions, expected_row_count
    )

    if sha256_file(plan_path) != plan_sha256:
        raise ValueError("canonical manifest ingestion plan digest mismatch")

    if tuple[SourceSpec, ...](source.source for source in sources) != plan.archives:
        raise ValueError("canonical manifest source inventory mismatch")

    source_entries: list[dict[str, object]] = []

    for source in sources:
        source_metadata: dict[str, object] = {
            "version": source.source.version,
            "archive_year": source.source.year,
            "part": source.source.part,
            "source_archive_sha256": source.manifest.source_archive_sha256,
            "source_member_sha256": source.manifest.source_member_sha256,
            "manifest_sha256": source.manifest_sha256,
            "parquet_sha256": source.manifest.parquet_sha256,
            "source_pair_count": source.manifest.source_pair_count,
            "quarantined_pair_count": source.manifest.quarantined_pair_count,
            "row_count": source.manifest.row_count,
        }

        source_entries.append(source_metadata)

    partition_entries: list[dict[str, object]] = []

    for partition in partitions:
        partition_metadata: dict[str, object] = {
            "path": partition.path.resolve()
            .relative_to(other=dataset_directory.resolve())
            .as_posix(),
            "start_utc": partition.start_utc.isoformat(),
            "end_utc": partition.end_utc.isoformat(),
            "input_row_count": partition.input_row_count,
            "row_count": partition.row_count,
            "parquet_sha256": partition.parquet_sha256,
            "parquet_bytes": partition.parquet_bytes,
        }
        partition_entries.append(partition_metadata)

    manifest: dict[str, object] = {
        "manifest_schema_version": 1,
        "dataset": "space_track_tle_historical_canonical",
        "version": version,
        "exported_at_utc": datetime.now(tz=UTC).isoformat(),
        "ingestion_plan_filename": plan_path.name,
        "ingestion_plan_sha256": plan_sha256,
        "ingestion_plan_git_revision": plan.git_revision,
        "exporter_script_sha256": plan.exporter_script_sha256,
        "generator_script_sha256": sha256_file(Path(__file__)),
        "python_version": platform.python_version(),
        "duckdb_version": duckdb.__version__,
        "partitioning": "UTC epoch year",
        "start_utc": partitions[0].start_utc.isoformat(),
        "end_utc": partitions[-1].end_utc.isoformat(),
        "source_count": summary.source_count,
        "source_pair_count": summary.source_pair_count,
        "quarantined_pair_count": summary.quarantined_pair_count,
        "input_row_count": summary.input_row_count,
        "row_count": summary.row_count,
        "partition_count": summary.partition_count,
        "parquet_bytes": summary.parquet_bytes,
        "expected_row_count": expected_row_count,
        "schema": [
            {"name": name, "duckdb_type": dtype}
            for name, dtype in EXPECTED_CANONICAL_SCHEMA
        ],
        "representative_policy": [
            "Successful orbital parsing",
            "Passing basic orbital range checks",
            "Valid checksums, then missing-only, then mismatched",
            "Ascending source dataset version and source pair number",
        ],
        "methodology_status": (
            "Provisional representative selection; no experiment-specific "
            "eligibility filtering or established orbital accuracy claim"
        ),
        "availability_policy": (
            "Publication time unknown; TLE epoch is not availability time"
        ),
        "source_datasets": source_entries,
        "partitions": partition_entries,
    }

    manifest_path: Path = dataset_directory / "manifest.json"

    with manifest_path.open("x", encoding="utf-8") as stream:
        _ = stream.write(json.dumps(obj=manifest, indent=2, sort_keys=True) + "\n")

    return manifest_path


# -----------------------------------------------------------------------------
# Canonical Dataset Publication
# -----------------------------------------------------------------------------


def build_historical_canonical_dataset(
    *,
    plan_path: Path,
    datasets_root: Path,
    output_root: Path,
    version: str,
    first_year: int,
    last_year: int,
    expected_plan_sha256: str,
    expected_row_count: int,
    workers: int = 4,
    threads: int = 16,
    memory_limit: str = "64GiB",
) -> Path:
    """
    Generate and publish a versioned historical canonical dataset.

    Verify the pinned ingestion plan and source exports, generate annual
    partitions, reconcile the complete collection, and write its reproducibility
    manifest.

    Publish the validated collection by renaming its staging directory. Refuse
    to overwrite an existing dataset version.

    Retain unsuccessful staging directories for inspection. Return the final
    dataset directory only after successful publication.
    """

    if not version or version in (".", "..") or Path(version).name != version:
        raise ValueError("version must be a single directory name")

    destination: Path = output_root / version

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Refusing to overwrite {destination}")

    if workers < 1:
        raise ValueError("workers must be at least 1")

    if threads < 1:
        raise ValueError("threads must be at least 1")

    if not output_root.exists():
        raise FileNotFoundError("output_root does not exist")

    plan_sha256: str = sha256_file(path=plan_path)

    if plan_sha256 != expected_plan_sha256:
        raise ValueError(
            f"expected_plan_sha256 mismatch: expected {expected_plan_sha256}, got {plan_sha256}"
        )

    plan: IngestionPlan = load_ingestion_plan(path=plan_path)

    sources: tuple[VerifiedSource, ...] = verify_sources(plan, datasets_root, workers)

    staging: Path = Path(
        tempfile.mkdtemp(prefix=f".{version}.building-", dir=output_root)
    )

    print(f"Staging directory: {staging}", file=sys.stderr, flush=True)

    with (
        tempfile.TemporaryDirectory(prefix="duckdb-spill-", dir=staging) as spill,
        duckdb.connect(
            config={
                "threads": threads,
                "memory_limit": memory_limit,
                "temp_directory": spill,
            }
        ) as connection,
    ):
        _ = connection.execute(query="SET TimeZone = 'UTC'")

        register_historical_sources(connection, sources)
        validate_registered_source_counts(connection, sources)
        partitions: tuple[PartitionMetadata, ...] = build_canonical_partitions(
            connection, staging / "observations", first_year, last_year
        )

    _ = write_canonical_manifest(
        staging,
        version,
        plan_path,
        plan_sha256,
        plan,
        sources,
        partitions,
        expected_row_count,
    )

    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Refusing to overwrite {destination}")

    staging.chmod(mode=0o750)

    return staging.rename(target=destination)


# -----------------------------------------------------------------------------
# Command-Line Interface
# -----------------------------------------------------------------------------


class CanonicalBuildArguments(TypedDict):
    """Describe parsed canonical dataset generation arguments."""

    plan_path: Path
    datasets_root: Path
    output_root: Path
    version: str
    first_year: int
    last_year: int
    expected_plan_sha256: str
    expected_row_count: int
    workers: int
    threads: int
    memory_limit: str


def main() -> None:
    """Parse command-line arguments and generate the canonical dataset."""

    parser: ArgumentParser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument("--plan-path", type=Path, required=True)
    _ = parser.add_argument("--datasets-root", type=Path, required=True)
    _ = parser.add_argument("--output-root", type=Path, required=True)
    _ = parser.add_argument("--version", required=True)

    _ = parser.add_argument("--first-year", type=int, required=True)
    _ = parser.add_argument("--last-year", type=int, required=True)

    _ = parser.add_argument("--expected-plan-sha256", required=True)
    _ = parser.add_argument("--expected-row-count", type=int, required=True)

    _ = parser.add_argument("--workers", type=int, default=4)
    _ = parser.add_argument("--threads", type=int, default=16)
    _ = parser.add_argument("--memory-limit", default="64GiB")

    args: CanonicalBuildArguments = cast(
        CanonicalBuildArguments, cast(object, vars(parser.parse_args()))
    )

    destination: Path = build_historical_canonical_dataset(**args)

    print(f"Published canonical dataset: {destination}")
    print((destination / "manifest.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
