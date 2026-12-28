"""Tests for the comprehensive historical TLE canonical generator."""

# cspell:ignore USMALLINT UTINYINT UINTEGER ddot bstar raan executemany TIMESTAMPTZ unphysical

import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import build_historical_canonical_tle as canonical
import export_tle as tle
from build_historical_canonical_tle import (
    CanonicalDatasetSummary,
    DatasetManifest,
    IngestionPlan,
    PartitionMetadata,
    SourceSpec,
    VerifiedSource,
    build_canonical_partitions,
    build_historical_canonical_dataset,
    load_dataset_manifest,
    load_ingestion_plan,
    materialize_epoch_scope,
    reconcile_canonical_dataset,
    register_canonical_dataset,
    register_canonical_quality,
    register_canonical_representatives,
    register_historical_sources,
    validate_canonical_partition,
    validate_dataset_manifest,
    validate_registered_source_counts,
    validate_source_schema,
    verify_source,
    verify_sources,
    write_canonical_manifest,
    write_canonical_partition,
)


class SamplePlan(TypedDict):
    created_at_utc: str
    git_revision: str
    exporter_script_sha256: str
    archives: list[dict[str, object]]


@pytest.fixture
def sample_archive() -> dict[str, object]:
    return {
        "year": 2004,
        "part": 1,
        "version": "space_track_tle_2004_part01_v1",
        "archive_path": "/sources/tle2004_1of8.txt.zip",
        "source_member": "tle2004_1of8.txt",
        "expected_zip_sha256": "a" * 64,
        "expected_member_sha256": "b" * 64,
        "expected_pairs": 100,
        "quarantine_pair_no": None,
    }


@pytest.fixture
def sample_plan(sample_archive: dict[str, object]) -> SamplePlan:
    return {
        "created_at_utc": "2026-12-25T06:00:00+00:00",
        "git_revision": "c" * 40,
        "exporter_script_sha256": "d" * 64,
        "archives": [sample_archive],
    }


def write_plan(tmp_path: Path, data: object) -> Path:
    path = tmp_path / "ingestion-plan.json"
    _ = path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_ingestion_plan(tmp_path: Path, sample_plan: SamplePlan) -> None:
    path = write_plan(tmp_path, sample_plan)

    plan = load_ingestion_plan(path)

    assert isinstance(plan, IngestionPlan)
    assert plan.git_revision == "c" * 40
    assert plan.exporter_script_sha256 == "d" * 64
    assert isinstance(plan.archives, tuple)
    assert len(plan.archives) == 1

    source = plan.archives[0]

    assert isinstance(source, SourceSpec)
    assert source.version == "space_track_tle_2004_part01_v1"
    assert source.year == 2004
    assert source.part == 1
    assert source.archive_path == Path("/sources/tle2004_1of8.txt.zip")
    assert source.source_member == "tle2004_1of8.txt"
    assert source.expected_zip_sha256 == "a" * 64
    assert source.expected_member_sha256 == "b" * 64
    assert source.expected_pairs == 100
    assert source.quarantine_pair_no is None


def test_source_is_immutable(tmp_path: Path, sample_plan: SamplePlan) -> None:
    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))

    with pytest.raises(FrozenInstanceError):
        # Deliberately bypass static checking to test runtime immutability.
        setattr(plan.archives[0], "year", 2025)  # noqa: B010


def test_duplicate_versions(tmp_path: Path, sample_plan: SamplePlan) -> None:
    sample_plan["archives"].append(dict(sample_plan["archives"][0]))

    with pytest.raises(ValueError):
        _ = load_ingestion_plan(write_plan(tmp_path, sample_plan))


def test_empty_archives(tmp_path: Path, sample_plan: SamplePlan) -> None:
    sample_plan["archives"] = []

    with pytest.raises(ValueError):
        _ = load_ingestion_plan(write_plan(tmp_path, sample_plan))


def test_missing_required_field(tmp_path: Path, sample_plan: SamplePlan) -> None:
    del sample_plan["archives"][0]["version"]

    with pytest.raises(ValueError):
        _ = load_ingestion_plan(write_plan(tmp_path, sample_plan))


def test_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        _ = load_ingestion_plan(tmp_path / "nonexistent.json")


def test_invalid_plan_type(tmp_path: Path) -> None:
    with pytest.raises(TypeError):
        _ = load_ingestion_plan(write_plan(tmp_path, "not an object"))


def test_invalid_archives_type(tmp_path: Path, sample_plan: SamplePlan) -> None:
    invalid_plan = {**sample_plan, "archives": "not an array"}

    with pytest.raises(TypeError):
        _ = load_ingestion_plan(write_plan(tmp_path, invalid_plan))


def test_invalid_archive_entry(tmp_path: Path, sample_plan: SamplePlan) -> None:
    invalid_plan = {**sample_plan, "archives": [123]}

    with pytest.raises(TypeError):
        _ = load_ingestion_plan(write_plan(tmp_path, invalid_plan))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", 123),
        ("year", "2004"),
        ("year", True),
        ("part", "1"),
        ("archive_path", 123),
        ("expected_pairs", "100"),
        ("quarantine_pair_no", "1"),
    ],
)
def test_invalid_archive_field_type(
    tmp_path: Path,
    sample_plan: SamplePlan,
    field: str,
    value: object,
) -> None:
    sample_plan["archives"][0][field] = value

    with pytest.raises(TypeError):
        _ = load_ingestion_plan(write_plan(tmp_path, sample_plan))


def test_invalid_revision_type(tmp_path: Path, sample_plan: SamplePlan) -> None:
    invalid_plan = {**sample_plan, "git_revision": 123}

    with pytest.raises(TypeError):
        _ = load_ingestion_plan(write_plan(tmp_path, invalid_plan))


@pytest.fixture
def sample_manifest() -> dict[str, object]:
    return {
        "dataset": "space_track_tle",
        "version": "space_track_tle_2004_part01_v1",
        "archive_year": 2004,
        "source_archive": "tle2004_1of8.txt.zip",
        "source_archive_sha256": "a" * 64,
        "source_member": "tle2004_1of8.txt",
        "source_member_sha256": "b" * 64,
        "source_pair_count": 100,
        "quarantined_pair_count": 0,
        "row_count": 100,
        "parquet_sha256": "e" * 64,
        "exporter_script_sha256": "d" * 64,
    }


def write_manifest(tmp_path: Path, data: object) -> Path:
    path = tmp_path / "manifest.json"
    _ = path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_dataset_manifest(
    tmp_path: Path,
    sample_manifest: dict[str, object],
) -> None:
    manifest = load_dataset_manifest(write_manifest(tmp_path, sample_manifest))

    assert manifest == DatasetManifest(
        dataset="space_track_tle",
        version="space_track_tle_2004_part01_v1",
        archive_year=2004,
        source_archive="tle2004_1of8.txt.zip",
        source_archive_sha256="a" * 64,
        source_member="tle2004_1of8.txt",
        source_member_sha256="b" * 64,
        source_pair_count=100,
        quarantined_pair_count=0,
        row_count=100,
        parquet_sha256="e" * 64,
        exporter_script_sha256="d" * 64,
    )


def test_manifest_missing_field(
    tmp_path: Path,
    sample_manifest: dict[str, object],
) -> None:
    del sample_manifest["row_count"]

    with pytest.raises(ValueError, match="row_count"):
        _ = load_dataset_manifest(write_manifest(tmp_path, sample_manifest))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("version", 123),
        ("archive_year", "2004"),
        ("row_count", True),
        ("parquet_sha256", None),
    ],
)
def test_manifest_invalid_field(
    tmp_path: Path,
    sample_manifest: dict[str, object],
    field: str,
    value: object,
) -> None:
    sample_manifest[field] = value

    with pytest.raises(TypeError, match=field):
        _ = load_dataset_manifest(write_manifest(tmp_path, sample_manifest))


def test_manifest_invalid_root(tmp_path: Path) -> None:
    with pytest.raises(TypeError):
        _ = load_dataset_manifest(write_manifest(tmp_path, []))


def test_manifest_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        _ = load_dataset_manifest(tmp_path / "nonexistent.json")


@pytest.fixture
def sample_export(
    tmp_path: Path,
    sample_manifest: dict[str, object],
) -> Path:
    dataset_dir = tmp_path / "space_track_tle_2004_part01_v1"
    dataset_dir.mkdir()

    payload = b"simulated parquet file contents"

    _ = (dataset_dir / "observations.parquet").write_bytes(payload)

    sample_manifest["parquet_sha256"] = hashlib.sha256(payload).hexdigest()

    _ = write_manifest(dataset_dir, sample_manifest)

    return dataset_dir


def test_verify_source(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_export: Path,
) -> None:
    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))

    verified = verify_source(
        plan.archives[0],
        tmp_path,
        plan.exporter_script_sha256,
    )

    assert isinstance(verified, VerifiedSource)
    assert verified.source == plan.archives[0]
    assert verified.manifest_path == sample_export / "manifest.json"
    assert verified.parquet_path == sample_export / "observations.parquet"
    assert verified.manifest.row_count == 100
    assert (
        verified.manifest_sha256
        == hashlib.sha256(verified.manifest_path.read_bytes()).hexdigest()
    )


def test_verify_source_hash_mismatch(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_export: Path,
) -> None:
    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))

    _ = (sample_export / "observations.parquet").write_bytes(b"modified contents")

    with pytest.raises(ValueError, match="parquet_sha256"):
        _ = verify_source(
            plan.archives[0],
            tmp_path,
            plan.exporter_script_sha256,
        )


def test_verify_source_missing_parquet(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_export: Path,
) -> None:
    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))

    (sample_export / "observations.parquet").unlink()

    with pytest.raises(FileNotFoundError):
        _ = verify_source(
            plan.archives[0],
            tmp_path,
            plan.exporter_script_sha256,
        )


@pytest.fixture
def sample_collection(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_export: Path,
    sample_manifest: dict[str, object],
) -> IngestionPlan:
    version = "space_track_tle_2005_v1"

    second_archive: dict[str, object] = {
        **sample_plan["archives"][0],
        "version": version,
        "year": 2005,
        "part": None,
        "archive_path": "/sources/tle2005.txt.zip",
        "source_member": "tle2005.txt",
    }

    # Intentionally use non-chronological ingestion plan order.
    sample_plan["archives"].insert(0, second_archive)

    second_directory = sample_export.parent / version
    second_directory.mkdir()

    payload = b"second simulated parquet file"
    _ = (second_directory / "observations.parquet").write_bytes(payload)

    second_manifest: dict[str, object] = {
        **sample_manifest,
        "version": version,
        "archive_year": 2005,
        "source_archive": "tle2005.txt.zip",
        "source_member": "tle2005.txt",
        "parquet_sha256": hashlib.sha256(payload).hexdigest(),
    }

    _ = write_manifest(second_directory, second_manifest)

    return load_ingestion_plan(write_plan(tmp_path, sample_plan))


@pytest.mark.parametrize("workers", [1, 2])
def test_verify_sources(
    tmp_path: Path,
    sample_collection: IngestionPlan,
    workers: int,
) -> None:
    verified = verify_sources(
        sample_collection,
        tmp_path,
        workers=workers,
    )

    assert isinstance(verified, tuple)
    assert len(verified) == 2
    assert tuple(source.source for source in verified) == (sample_collection.archives)


def test_verify_sources_propagates_failure(
    tmp_path: Path,
    sample_collection: IngestionPlan,
) -> None:
    path = tmp_path / sample_collection.archives[1].version / "observations.parquet"

    _ = path.write_bytes(b"corrupted contents")

    with pytest.raises(ValueError, match="parquet_sha256"):
        _ = verify_sources(
            sample_collection,
            tmp_path,
            workers=2,
        )


@pytest.mark.parametrize("workers", [0, -1])
def test_verify_sources_invalid_worker_count(
    tmp_path: Path,
    sample_collection: IngestionPlan,
    workers: int,
) -> None:
    with pytest.raises(ValueError, match="workers"):
        _ = verify_sources(
            sample_collection,
            tmp_path,
            workers=workers,
        )


@pytest.mark.parametrize("quarantine_pair_no", [None, 42])
def test_validate_dataset_manifest(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_manifest: dict[str, object],
    quarantine_pair_no: int | None,
) -> None:
    sample_plan["archives"][0]["quarantine_pair_no"] = quarantine_pair_no

    expected_quarantines = int(quarantine_pair_no is not None)
    sample_manifest["quarantined_pair_count"] = expected_quarantines
    sample_manifest["row_count"] = 100 - expected_quarantines

    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))
    manifest = load_dataset_manifest(write_manifest(tmp_path, sample_manifest))

    validate_dataset_manifest(
        plan.archives[0],
        manifest,
        plan.exporter_script_sha256,
    )


@pytest.mark.parametrize(
    ("field", "value", "quarantine_pair_no"),
    [
        ("dataset", "incorrect_dataset", None),
        ("version", "incorrect_version", None),
        ("archive_year", 2025, None),
        ("source_archive", "incorrect.zip", None),
        ("source_archive_sha256", "f" * 64, None),
        ("source_member", "incorrect.txt", None),
        ("source_member_sha256", "f" * 64, None),
        ("source_pair_count", 101, None),
        ("quarantined_pair_count", 1, None),
        ("quarantined_pair_count", -1, None),
        ("quarantined_pair_count", 2, 42),
        ("row_count", 99, None),
        ("exporter_script_sha256", "f" * 64, None),
    ],
)
def test_dataset_manifest_mismatch(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_manifest: dict[str, object],
    field: str,
    value: object,
    quarantine_pair_no: int | None,
) -> None:
    sample_plan["archives"][0]["quarantine_pair_no"] = quarantine_pair_no

    expected_quarantines = int(quarantine_pair_no is not None)
    sample_manifest["quarantined_pair_count"] = expected_quarantines
    sample_manifest["row_count"] = 100 - expected_quarantines

    sample_manifest[field] = value

    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))
    manifest = load_dataset_manifest(write_manifest(tmp_path, sample_manifest))

    with pytest.raises(ValueError, match=field):
        validate_dataset_manifest(
            plan.archives[0],
            manifest,
            plan.exporter_script_sha256,
        )


def test_verify_sources_respects_worker_count(
    tmp_path: Path,
    sample_collection: IngestionPlan,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed_workers: list[int] = []

    def record_executor(*, max_workers: int) -> ThreadPoolExecutor:
        observed_workers.append(max_workers)
        return ThreadPoolExecutor(max_workers=max_workers)

    monkeypatch.setattr(
        canonical,
        "ThreadPoolExecutor",
        record_executor,
    )

    _ = canonical.verify_sources(
        sample_collection,
        tmp_path,
        workers=3,
    )

    assert observed_workers == [3]


def test_validate_source_schema(tmp_path: Path) -> None:
    path = tmp_path / "valid.parquet"

    table = pa.Table.from_pylist([], schema=tle.SCHEMA)
    pq.write_table(table, path)  # pyright: ignore[reportUnknownMemberType]

    with duckdb.connect() as connection:
        validate_source_schema(connection, path)


@pytest.mark.parametrize(
    "schema",
    [
        tle.SCHEMA.remove(tle.SCHEMA.get_field_index("line1")),
        tle.SCHEMA.set(
            tle.SCHEMA.get_field_index("norad_id"),
            pa.field("norad_id", pa.int64()),
        ),
        pa.schema(list(reversed(tle.SCHEMA))),
    ],
)
def test_validate_source_schema_mismatch(
    tmp_path: Path,
    schema: pa.Schema,
) -> None:
    path = tmp_path / "invalid.parquet"

    table = pa.Table.from_pylist([], schema=schema)
    pq.write_table(table, path)  # pyright: ignore[reportUnknownMemberType]

    with (
        duckdb.connect() as connection,
        pytest.raises(ValueError, match="schema mismatch"),
    ):
        validate_source_schema(connection, path)


@pytest.fixture
def verified_parquet_sources(
    tmp_path: Path,
    sample_plan: SamplePlan,
    sample_manifest: dict[str, object],
) -> tuple[VerifiedSource, ...]:
    first_archive = sample_plan["archives"][0]
    first_archive["expected_pairs"] = 1

    sample_plan["archives"].append(
        {
            **first_archive,
            "part": 2,
            "version": "space_track_tle_2004_part02_v1",
            "archive_path": "/sources/tle2004_2of8.txt.zip",
            "source_member": "tle2004_2of8.txt",
        }
    )

    plan = load_ingestion_plan(write_plan(tmp_path, sample_plan))

    for source in plan.archives:
        directory = tmp_path / source.version
        directory.mkdir()
        parquet_path = directory / "observations.parquet"

        table = pa.Table.from_pylist(
            [
                {
                    "source_pair_no": 1,
                    "archive_year": 2004,
                    "norad_id": 12345,
                    "epoch_utc": datetime(2004, 1, 1, tzinfo=UTC),
                    "mean_motion_rev_day": 15.0,
                    "orbital_parse_ok": True,
                    "orbital_physical_ok": True,
                    "checksum_flags": 0,
                }
            ],
            schema=tle.SCHEMA,
        )

        pq.write_table(table, parquet_path)  # pyright: ignore[reportUnknownMemberType]

        manifest: dict[str, object] = {
            **sample_manifest,
            "version": source.version,
            "source_archive": source.archive_path.name,
            "source_member": source.source_member,
            "source_pair_count": 1,
            "row_count": 1,
            "parquet_sha256": hashlib.sha256(parquet_path.read_bytes()).hexdigest(),
        }

        _ = write_manifest(directory, manifest)

    return verify_sources(plan, tmp_path, workers=1)


def test_register_historical_sources(
    verified_parquet_sources: tuple[VerifiedSource, ...],
) -> None:
    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        rows = connection.execute("""
            SELECT
                source_dataset_version,
                source_pair_no,
                archive_year,
                norad_id
            FROM historical_observations
            ORDER BY source_dataset_version
        """).fetchall()

        assert rows == [
            ("space_track_tle_2004_part01_v1", 1, 2004, 12345),
            ("space_track_tle_2004_part02_v1", 1, 2004, 12345),
        ]

        assert len(connection.table("historical_observations").columns) == 29


def test_register_empty_historical_sources() -> None:
    with (
        duckdb.connect() as connection,
        pytest.raises(ValueError, match="sources"),
    ):
        register_historical_sources(connection, ())


def test_validate_registered_source_counts(
    verified_parquet_sources: tuple[VerifiedSource, ...],
) -> None:
    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        validate_registered_source_counts(
            connection,
            verified_parquet_sources,
        )


def test_registered_source_count_mismatch(
    verified_parquet_sources: tuple[VerifiedSource, ...],
) -> None:
    first = verified_parquet_sources[0]

    incorrect_sources = (
        replace(
            first,
            manifest=replace(
                first.manifest,
                row_count=2,
            ),
        ),
        *verified_parquet_sources[1:],
    )

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        with pytest.raises(
            ValueError,
            match="registered source counts mismatch",
        ):
            validate_registered_source_counts(
                connection,
                incorrect_sources,
            )


def test_registered_source_missing_provenance(
    verified_parquet_sources: tuple[VerifiedSource, ...],
) -> None:
    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        # Simulate a missing provenance mapping in the source catalog.
        _ = connection.execute(
            """
            DELETE FROM historical_source_catalog
            WHERE source_dataset_version = ?
            """,
            [verified_parquet_sources[0].source.version],
        )

        with pytest.raises(
            ValueError,
            match="registered source counts mismatch",
        ):
            validate_registered_source_counts(
                connection,
                verified_parquet_sources,
            )


def test_canonical_representative_priorities() -> None:
    with duckdb.connect() as connection:
        _ = connection.execute("""
            CREATE TEMP TABLE canonical_input (
                norad_id UINTEGER,
                epoch_utc TIMESTAMPTZ,
                orbital_parse_ok BOOLEAN,
                orbital_physical_ok BOOLEAN,
                checksum_flags UTINYINT,
                source_dataset_version VARCHAR,
                source_pair_no UBIGINT,
                line1 VARCHAR
            )
        """)

        _ = connection.execute("""
            INSERT INTO canonical_input VALUES
                (101, '2004-01-01 00:00:00+00', FALSE, FALSE, 0, 'a', 1, 'unparsed'),
                (101, '2004-01-01 00:00:00+00', TRUE, FALSE, 4, 'b', 1, 'parsed'),

                (102, '2004-01-01 00:00:00+00', TRUE, FALSE, 0, 'a', 2, 'unphysical'),
                (102, '2004-01-01 00:00:00+00', TRUE, TRUE, 4, 'b', 2, 'physical'),

                (103, '2004-01-01 00:00:00+00', TRUE, TRUE, 3, 'a', 3, 'missing'),
                (103, '2004-01-01 00:00:00+00', TRUE, TRUE, 4, 'a', 4, 'mismatch'),
                (103, '2004-01-01 00:00:00+00', TRUE, TRUE, 0, 'b', 3, 'valid'),

                (104, '2004-01-01 00:00:00+00', TRUE, TRUE, 6, 'a', 5, 'mixed'),
                (104, '2004-01-01 00:00:00+00', TRUE, TRUE, 3, 'b', 4, 'missing'),

                (105, '2004-01-01 00:00:00+00', TRUE, TRUE, 0, 'b', 5, 'source-b'),
                (105, '2004-01-01 00:00:00+00', TRUE, TRUE, 0, 'a', 7, 'pair-7'),
                (105, '2004-01-01 00:00:00+00', TRUE, TRUE, 0, 'a', 6, 'pair-6'),

                (106, '2004-01-01 00:00:00+00', FALSE, FALSE, 4, 'b', 6, 'unresolved-b'),
                (106, '2004-01-01 00:00:00+00', FALSE, FALSE, 4, 'a', 8, 'unresolved-a'),
                (106, '2004-01-01 00:00:00.000864+00', FALSE, FALSE, 4, 'a', 9, 'nearby')
        """)

        register_canonical_representatives(connection)

        rows = connection.execute("""
            SELECT
                norad_id,
                source_dataset_version,
                source_pair_no,
                line1
            FROM canonical_representatives
            ORDER BY norad_id, epoch_utc
        """).fetchall()

        assert rows == [
            (101, "b", 1, "parsed"),
            (102, "b", 2, "physical"),
            (103, "b", 3, "valid"),
            (104, "b", 4, "missing"),
            (105, "a", 6, "pair-6"),
            (106, "a", 8, "unresolved-a"),
            (106, "a", 9, "nearby"),
        ]


def test_canonical_quality_indicators() -> None:
    with duckdb.connect() as connection:
        _ = connection.execute("""
            CREATE TEMP TABLE canonical_input AS
            SELECT
                norad_id,
                TIMESTAMPTZ '2004-01-01 00:00:00+00' AS epoch_utc,
                archive_year,
                source_dataset_version,
                orbital_parse_ok,
                orbital_physical_ok,
                checksum_flags,
                international_designator,
                mean_motion_rev_day::DOUBLE AS mean_motion_rev_day,
                bstar::DOUBLE AS bstar,
                53.0::DOUBLE AS inclination_deg,
                100.0::DOUBLE AS raan_deg,
                0.001::DOUBLE AS eccentricity,
                20.0::DOUBLE AS arg_perigee_deg,
                30.0::DOUBLE AS mean_anomaly_deg,
                0.01::DOUBLE AS mean_motion_dot_half_rev_day2,
                0.0::DOUBLE AS mean_motion_ddot_sixth_rev_day3,
                0 AS ephemeris_type
            FROM (
                VALUES
                    (1, 2004, 'a', TRUE, TRUE, 0, '2004-001A', 15.0, 0.0001),
                    (1, 2004, 'a', TRUE, TRUE, 3, '2004-001A', 15.0, 0.0001),
                    (1, 2005, 'b', TRUE, FALSE, 6, '2004-002B', 15.5, 0.0001),
                    (1, 2005, 'b', FALSE, FALSE, 4, '', NULL, NULL),
                    (1, 2005, 'b', TRUE, TRUE, 0, ' 2004-001A ', 15.0, 0.0002),
                    (2, 2004, 'a', FALSE, FALSE, 1, '', NULL, NULL),
                    (3, 2004, 'a', TRUE, TRUE, 0, '2004-003A', 15.0, 0.0001)
            ) AS input(
                norad_id,
                archive_year,
                source_dataset_version,
                orbital_parse_ok,
                orbital_physical_ok,
                checksum_flags,
                international_designator,
                mean_motion_rev_day,
                bstar
            )
        """)

        register_canonical_quality(connection)

        rows = connection.execute("""
            SELECT * EXCLUDE (epoch_utc)
            FROM canonical_epoch_quality
            ORDER BY norad_id
        """).fetchall()

        assert rows == [
            (1, 5, 2, 2, 3, 0.5, 2, 1, 1, 2, 1, 2),
            (2, 1, 1, 1, 0, None, 0, 1, 0, 0, 1, 0),
            (3, 1, 1, 1, 1, 0.0, 1, 0, 0, 1, 0, 0),
        ]


def test_materialize_epoch_scope() -> None:
    with duckdb.connect() as connection:
        _ = connection.execute("""
            CREATE TEMP TABLE historical_observations AS
            SELECT *
            FROM (
                VALUES
                    ('before', TIMESTAMPTZ '2003-12-31 23:59:59.999999+00'),
                    ('source-a', TIMESTAMPTZ '2004-01-01 00:00:00+00'),
                    ('source-b', TIMESTAMPTZ '2004-01-01 00:00:00+00'),
                    ('inside', TIMESTAMPTZ '2004-01-31 23:59:59.999999+00'),
                    ('after', TIMESTAMPTZ '2004-02-01 00:00:00+00')
            ) AS observations(source_dataset_version, epoch_utc)
        """)

        materialize_epoch_scope(
            connection,
            datetime(2004, 1, 1, tzinfo=UTC),
            datetime(2004, 2, 1, tzinfo=UTC),
        )

        rows = connection.execute("""
            SELECT source_dataset_version
            FROM canonical_input
            ORDER BY source_dataset_version
        """).fetchall()

        assert rows == [
            ("inside",),
            ("source-a",),
            ("source-b",),
        ]


@pytest.mark.parametrize(
    "end_utc",
    [
        datetime(2004, 1, 1, tzinfo=UTC),
        datetime(2004, 2, 1, tzinfo=UTC),
    ],
)
def test_materialize_invalid_epoch_scope(end_utc: datetime) -> None:
    with (
        duckdb.connect() as connection,
        pytest.raises(ValueError, match="epoch scope"),
    ):
        materialize_epoch_scope(
            connection,
            datetime(2004, 2, 1, tzinfo=UTC),
            end_utc,
        )


def test_register_canonical_dataset(
    verified_parquet_sources: tuple[VerifiedSource, ...],
) -> None:
    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        materialize_epoch_scope(
            connection,
            datetime(2004, 1, 1, tzinfo=UTC),
            datetime(2005, 1, 1, tzinfo=UTC),
        )

        register_canonical_representatives(connection)
        register_canonical_quality(connection)
        register_canonical_dataset(connection)

        rows = connection.execute("""
            SELECT
                source_dataset_version,
                source_pair_no,
                source_records_at_epoch,
                source_datasets_at_epoch,
                source_archive_years_at_epoch
            FROM canonical_observations
        """).fetchall()

        assert rows == [("space_track_tle_2004_part01_v1", 1, 2, 2, 1)]

        assert len(connection.table("canonical_observations").columns) == 40


def test_write_canonical_partition(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
) -> None:
    output_path: Path = tmp_path / "2004.parquet"

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        materialize_epoch_scope(
            connection,
            datetime(2004, 1, 1, tzinfo=UTC),
            datetime(2005, 1, 1, tzinfo=UTC),
        )

        register_canonical_representatives(connection)
        register_canonical_quality(connection)
        register_canonical_dataset(connection)

        expected = connection.table("canonical_observations")
        expected_columns = expected.columns
        expected_types = expected.types
        expected_rows = expected.fetchall()

        write_canonical_partition(connection, output_path)

    assert output_path.is_file()
    assert output_path.stat().st_size > 0

    # Reopen the exported artifact independently of the original connection.
    with duckdb.connect() as connection:
        actual = connection.read_parquet(str(output_path))

        assert actual.columns == expected_columns
        assert actual.types == expected_types
        assert actual.fetchall() == expected_rows


def test_write_canonical_partition_refuses_overwrite(
    tmp_path: Path,
) -> None:
    output_path: Path = tmp_path / "existing.parquet"
    original_contents: bytes = b"existing dataset artifact"

    _ = output_path.write_bytes(original_contents)

    with (
        duckdb.connect() as connection,
        pytest.raises(FileExistsError),
    ):
        write_canonical_partition(connection, output_path)

    assert output_path.read_bytes() == original_contents


@pytest.mark.parametrize(
    ("year", "expected_input", "expected_rows"),
    [
        (2004, 2, 1),
        (2005, 0, 0),
    ],
)
def test_validate_canonical_partition(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
    year: int,
    expected_input: int,
    expected_rows: int,
) -> None:
    output_path = tmp_path / f"{year}.parquet"
    start_utc = datetime(year, 1, 1, tzinfo=UTC)
    end_utc = datetime(year + 1, 1, 1, tzinfo=UTC)

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )
        materialize_epoch_scope(connection, start_utc, end_utc)

        register_canonical_representatives(connection)
        register_canonical_quality(connection)
        register_canonical_dataset(connection)

        write_canonical_partition(connection, output_path)

        metadata = validate_canonical_partition(
            connection,
            output_path,
            start_utc,
            end_utc,
        )

    assert isinstance(metadata, PartitionMetadata)
    assert metadata.path == output_path
    assert metadata.start_utc == start_utc
    assert metadata.end_utc == end_utc
    assert metadata.input_row_count == expected_input
    assert metadata.row_count == expected_rows
    assert metadata.parquet_bytes == output_path.stat().st_size
    assert (
        metadata.parquet_sha256 == hashlib.sha256(output_path.read_bytes()).hexdigest()
    )


@pytest.mark.parametrize(
    "query",
    [
        # Missing canonical observation.
        "SELECT * FROM canonical_observations WHERE FALSE",
        # Duplicate canonical observation.
        """
        SELECT * FROM canonical_observations
        UNION ALL
        SELECT * FROM canonical_observations
        """,
        # Incorrect source multiplicity.
        """
        SELECT * REPLACE (
            source_records_at_epoch + 1 AS source_records_at_epoch
        )
        FROM canonical_observations
        """,
        # Missing source provenance.
        """
        SELECT * REPLACE (
            CAST(NULL AS VARCHAR) AS source_dataset_version
        )
        FROM canonical_observations
        """,
        # Different satellite-epoch key, despite identical row counts.
        """
        SELECT * REPLACE (
            CAST(norad_id + 1 AS UINTEGER) AS norad_id
        )
        FROM canonical_observations
        """,
        # Observation outside the requested epoch scope.
        """
        SELECT * REPLACE (
            TIMESTAMPTZ '2005-01-01 00:00:00+00' AS epoch_utc
        )
        FROM canonical_observations
        """,
        # Missing required column.
        """
        SELECT * EXCLUDE (source_pair_no)
        FROM canonical_observations
        """,
    ],
)
def test_validate_invalid_canonical_partition(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
    query: str,
) -> None:
    output_path = tmp_path / "invalid.parquet"
    start_utc = datetime(2004, 1, 1, tzinfo=UTC)
    end_utc = datetime(2005, 1, 1, tzinfo=UTC)

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )
        materialize_epoch_scope(connection, start_utc, end_utc)

        register_canonical_representatives(connection)
        register_canonical_quality(connection)
        register_canonical_dataset(connection)

        connection.sql(query).write_parquet(str(output_path))

        with pytest.raises(ValueError, match="canonical partition"):
            _ = validate_canonical_partition(
                connection,
                output_path,
                start_utc,
                end_utc,
            )


def test_build_canonical_partitions(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
) -> None:
    output_directory = tmp_path / "observations"

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )
        validate_registered_source_counts(
            connection,
            verified_parquet_sources,
        )

        partitions = build_canonical_partitions(
            connection,
            output_directory,
            first_year=2004,
            last_year=2005,
        )

        remaining_objects = connection.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_name IN (
                'canonical_observations',
                'canonical_epoch_quality',
                'canonical_representatives',
                'canonical_input'
            )
        """).fetchall()

        assert remaining_objects == []

        # Historical sources must remain registered.
        assert connection.execute("""
            SELECT COUNT(*)
            FROM historical_observations
        """).fetchone() == (2,)

    assert isinstance(partitions, tuple)
    assert len(partitions) == 2

    assert partitions[0].path == output_directory / "2004.parquet"
    assert partitions[0].input_row_count == 2
    assert partitions[0].row_count == 1

    assert partitions[1].path == output_directory / "2005.parquet"
    assert partitions[1].input_row_count == 0
    assert partitions[1].row_count == 0

    assert all(partition.path.is_file() for partition in partitions)


@pytest.mark.parametrize(
    ("first_year", "last_year"),
    [
        (2005, 2004),
        (0, 2004),
        (9998, 9999),
    ],
)
def test_build_canonical_partitions_invalid_years(
    tmp_path: Path,
    first_year: int,
    last_year: int,
) -> None:
    output_directory = tmp_path / "observations"

    with (
        duckdb.connect() as connection,
        pytest.raises(ValueError),
    ):
        _ = build_canonical_partitions(
            connection,
            output_directory,
            first_year,
            last_year,
        )

    assert not output_directory.exists()


def test_build_canonical_partitions_existing_directory(
    tmp_path: Path,
) -> None:
    output_directory = tmp_path / "observations"
    output_directory.mkdir()

    existing_file = output_directory / "2004.parquet"
    _ = existing_file.write_bytes(b"existing artifact")

    with (
        duckdb.connect() as connection,
        pytest.raises(FileExistsError),
    ):
        _ = build_canonical_partitions(
            connection,
            output_directory,
            first_year=2004,
            last_year=2005,
        )

    assert existing_file.read_bytes() == b"existing artifact"


def test_build_canonical_partitions_failure_cleanup(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail_validation(
        _connection: duckdb.DuckDBPyConnection,
        _path: Path,
        _start_utc: datetime,
        _end_utc: datetime,
    ) -> PartitionMetadata:
        raise ValueError("synthetic validation failure")

    monkeypatch.setattr(
        canonical,
        "validate_canonical_partition",
        fail_validation,
    )

    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        with pytest.raises(
            ValueError,
            match="synthetic validation failure",
        ):
            _ = build_canonical_partitions(
                connection,
                tmp_path / "observations",
                first_year=2004,
                last_year=2005,
            )

        remaining_objects = connection.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_name IN (
                'canonical_observations',
                'canonical_epoch_quality',
                'canonical_representatives',
                'canonical_input'
            )
        """).fetchall()

        assert remaining_objects == []


@pytest.fixture
def validated_partitions(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
) -> tuple[PartitionMetadata, ...]:
    with duckdb.connect() as connection:
        register_historical_sources(
            connection,
            verified_parquet_sources,
        )

        return build_canonical_partitions(
            connection,
            tmp_path / "observations",
            first_year=2004,
            last_year=2005,
        )


@pytest.mark.parametrize("expected_row_count", [None, 1])
def test_reconcile_canonical_dataset(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    validated_partitions: tuple[PartitionMetadata, ...],
    expected_row_count: int | None,
) -> None:
    summary = reconcile_canonical_dataset(
        verified_parquet_sources,
        validated_partitions,
        expected_row_count=expected_row_count,
    )

    assert summary == CanonicalDatasetSummary(
        source_count=2,
        source_pair_count=2,
        quarantined_pair_count=0,
        input_row_count=2,
        row_count=1,
        partition_count=2,
        parquet_bytes=sum(
            partition.parquet_bytes for partition in validated_partitions
        ),
    )


@pytest.mark.parametrize(
    "scenario",
    [
        "missing_observations",
        "gap",
        "reversed",
        "duplicate_path",
        "invalid_counts",
        "unexpected_row_count",
        "empty_partitions",
        "empty_sources",
    ],
)
def test_reconcile_invalid_canonical_dataset(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    validated_partitions: tuple[PartitionMetadata, ...],
    scenario: str,
) -> None:
    first, second = validated_partitions

    sources = verified_parquet_sources
    partitions = validated_partitions
    expected_row_count: int | None = 1

    if scenario == "missing_observations":
        partitions = (
            replace(first, input_row_count=1),
            second,
        )
    elif scenario == "gap":
        partitions = (
            first,
            replace(
                second,
                start_utc=datetime(2006, 1, 1, tzinfo=UTC),
                end_utc=datetime(2007, 1, 1, tzinfo=UTC),
            ),
        )
    elif scenario == "reversed":
        partitions = (second, first)
    elif scenario == "duplicate_path":
        partitions = (
            first,
            replace(second, path=first.path),
        )
    elif scenario == "invalid_counts":
        partitions = (
            replace(first, row_count=-1),
            second,
        )
        expected_row_count = None
    elif scenario == "unexpected_row_count":
        expected_row_count = 2
    elif scenario == "empty_partitions":
        partitions = ()
    elif scenario == "empty_sources":
        sources = ()

    with pytest.raises(ValueError, match="canonical dataset"):
        _ = reconcile_canonical_dataset(
            sources,
            partitions,
            expected_row_count=expected_row_count,
        )


def test_write_canonical_manifest(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    validated_partitions: tuple[PartitionMetadata, ...],
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "ingestion-plan.json"
    plan = load_ingestion_plan(plan_path)
    plan_sha256 = canonical.sha256_file(plan_path)

    manifest_path = write_canonical_manifest(
        dataset_directory=tmp_path,
        version="space_track_tle_historical_canonical_test_v1",
        plan_path=plan_path,
        plan_sha256=plan_sha256,
        plan=plan,
        sources=verified_parquet_sources,
        partitions=validated_partitions,
        expected_row_count=1,
    )

    assert manifest_path == tmp_path / "manifest.json"

    manifest = canonical.require_json_object(
        cast(object, json.loads(manifest_path.read_text(encoding="utf-8"))),
        "manifest",
    )

    assert manifest["manifest_schema_version"] == 1
    assert manifest["dataset"] == "space_track_tle_historical_canonical"
    assert manifest["ingestion_plan_sha256"] == plan_sha256
    assert manifest["source_count"] == 2
    assert manifest["source_pair_count"] == 2
    assert manifest["quarantined_pair_count"] == 0
    assert manifest["input_row_count"] == 2
    assert manifest["row_count"] == 1
    assert manifest["partition_count"] == 2
    assert manifest["expected_row_count"] == 1

    schema = canonical.require_json_array(manifest["schema"], "schema")
    assert len(schema) == 40

    sources = canonical.require_json_array(
        manifest["source_datasets"],
        "source_datasets",
    )

    for entry, source in zip(
        sources,
        verified_parquet_sources,
        strict=True,
    ):
        metadata = canonical.require_json_object(entry, "source")

        assert metadata["version"] == source.source.version
        assert metadata["manifest_sha256"] == source.manifest_sha256
        assert metadata["parquet_sha256"] == source.manifest.parquet_sha256

    partitions = canonical.require_json_array(
        manifest["partitions"],
        "partitions",
    )

    for entry, partition in zip(
        partitions,
        validated_partitions,
        strict=True,
    ):
        metadata = canonical.require_json_object(entry, "partition")

        assert metadata["path"] == (f"observations/{partition.path.name}")
        assert metadata["row_count"] == partition.row_count
        assert metadata["input_row_count"] == partition.input_row_count
        assert metadata["parquet_sha256"] == partition.parquet_sha256
        assert metadata["parquet_bytes"] == partition.parquet_bytes

    assert manifest["exporter_script_sha256"] == plan.exporter_script_sha256

    generator_path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "build_historical_canonical_tle.py"
    )

    assert manifest["generator_script_sha256"] == canonical.sha256_file(generator_path)


def test_write_canonical_manifest_refuses_overwrite(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    validated_partitions: tuple[PartitionMetadata, ...],
    tmp_path: Path,
) -> None:
    existing_manifest = tmp_path / "manifest.json"
    _ = existing_manifest.write_text("existing manifest", encoding="utf-8")

    plan_path = tmp_path / "ingestion-plan.json"

    with pytest.raises(FileExistsError):
        _ = write_canonical_manifest(
            dataset_directory=tmp_path,
            version="test_v1",
            plan_path=plan_path,
            plan_sha256=canonical.sha256_file(plan_path),
            plan=load_ingestion_plan(plan_path),
            sources=verified_parquet_sources,
            partitions=validated_partitions,
            expected_row_count=1,
        )

    assert existing_manifest.read_text(encoding="utf-8") == "existing manifest"


@pytest.mark.parametrize(
    "scenario",
    ["wrong_digest", "wrong_row_count", "outside_path"],
)
def test_write_canonical_manifest_invalid(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    validated_partitions: tuple[PartitionMetadata, ...],
    tmp_path: Path,
    scenario: str,
) -> None:
    plan_path = tmp_path / "ingestion-plan.json"
    plan_sha256 = canonical.sha256_file(plan_path)
    partitions = validated_partitions
    expected_row_count = 1

    if scenario == "wrong_digest":
        plan_sha256 = "0" * 64
    elif scenario == "wrong_row_count":
        expected_row_count = 2
    elif scenario == "outside_path":
        partitions = (
            replace(
                partitions[0],
                path=tmp_path.parent / "outside.parquet",
            ),
            *partitions[1:],
        )

    with pytest.raises(ValueError):
        _ = write_canonical_manifest(
            dataset_directory=tmp_path,
            version="test_v1",
            plan_path=plan_path,
            plan_sha256=plan_sha256,
            plan=load_ingestion_plan(plan_path),
            sources=verified_parquet_sources,
            partitions=partitions,
            expected_row_count=expected_row_count,
        )

    assert not (tmp_path / "manifest.json").exists()


def test_build_historical_canonical_dataset(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
) -> None:
    plan_path = tmp_path / "ingestion-plan.json"
    output_root = tmp_path / "published"
    output_root.mkdir()

    destination = build_historical_canonical_dataset(
        plan_path=plan_path,
        datasets_root=tmp_path,
        output_root=output_root,
        version="test_v1",
        first_year=2004,
        last_year=2005,
        expected_plan_sha256=canonical.sha256_file(plan_path),
        expected_row_count=1,
        workers=1,
        threads=1,
        memory_limit="256MiB",
    )

    assert destination == output_root / "test_v1"
    assert (destination / "manifest.json").is_file()
    assert (destination / "observations" / "2004.parquet").is_file()
    assert (destination / "observations" / "2005.parquet").is_file()

    assert list(output_root.iterdir()) == [destination]

    assert len(verified_parquet_sources) == 2


@pytest.mark.parametrize(
    "scenario",
    ["incorrect_digest", "incorrect_row_count", "existing_version"],
)
def test_build_historical_canonical_dataset_invalid(
    verified_parquet_sources: tuple[VerifiedSource, ...],
    tmp_path: Path,
    scenario: str,
) -> None:
    plan_path = tmp_path / "ingestion-plan.json"
    output_root = tmp_path / "published"
    output_root.mkdir()

    destination = output_root / "test_v1"
    plan_sha256 = canonical.sha256_file(plan_path)
    expected_row_count = 1

    expected_error: type[Exception] = ValueError

    if scenario == "incorrect_digest":
        plan_sha256 = "0" * 64
    elif scenario == "incorrect_row_count":
        expected_row_count = 2
    elif scenario == "existing_version":
        destination.mkdir()
        _ = (destination / "existing.txt").write_text(
            "existing artifact",
            encoding="utf-8",
        )
        expected_error = FileExistsError

    with pytest.raises(expected_error):
        _ = build_historical_canonical_dataset(
            plan_path=plan_path,
            datasets_root=tmp_path,
            output_root=output_root,
            version="test_v1",
            first_year=2004,
            last_year=2005,
            expected_plan_sha256=plan_sha256,
            expected_row_count=expected_row_count,
            workers=1,
            threads=1,
            memory_limit="256MiB",
        )

    if scenario == "existing_version":
        assert (destination / "existing.txt").read_text(
            encoding="utf-8"
        ) == "existing artifact"
    else:
        assert not destination.exists()

    assert len(verified_parquet_sources) == 2
