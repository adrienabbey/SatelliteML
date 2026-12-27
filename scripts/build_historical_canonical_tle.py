import json
from dataclasses import dataclass
from pathlib import Path
from typing import cast


@dataclass(frozen=True)
class SourceSpec:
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
    git_revision: str
    exporter_script_sha256: str
    archives: tuple[SourceSpec, ...]


@dataclass(frozen=True)
class DatasetManifest:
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


def require_string(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise TypeError(f"{field} must be a string")

    return value


def require_int(value: object, field: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{field} must be an int")

    return value


def require_optional_int(value: object, field: str) -> int | None:
    if value is None:
        return None

    return require_int(value, field)


def require_json_object(value: object, field: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"{field} must be a JSON object")

    return cast(dict[str, object], value)


def require_json_array(value: object, field: str) -> list[object]:
    if not isinstance(value, list):
        raise TypeError(f"{field} must be a JSON array")

    return cast(list[object], value)


def load_ingestion_plan(path: Path) -> IngestionPlan:
    """
    1. Read the JSON file.
    2. Extract the relevant top-level fields.
    3. Convert each archive entry into a SourceSpec.
    4. Convert the collection of source specifications into a tuple.
    5. Reject an empty archive collection or duplicate dataset versions.
    6. Return an IngestionPlan instance.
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
    1. Open and deserialize the JSON file.
    2. Validate that the top-level object is a dictionary.
    3. Extract and validate the required fields using your existing helper functions.
    4. Construct and return a DatasetManifest.
    5. Convert missing-field KeyError exceptions into informative ValueError exceptions, as before.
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


def validate_dataset_manifest(
    source: SourceSpec,
    manifest: DatasetManifest,
    expected_exporter_script_sha256: str,
) -> None:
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

    # NOTE: The ingest code only supports a single quarantine per file currently.
    expected_quarantines: int = 1 if source.quarantine_pair_no is not None else 0

    if manifest.quarantined_pair_count != expected_quarantines:
        raise ValueError(
            f"quarantined_pair_count mismatch: expected {expected_quarantines}, got {manifest.quarantined_pair_count}"
        )

    expected_rows: int = source.expected_pairs - expected_quarantines

    if manifest.row_count != expected_rows:
        raise ValueError(
            f"row_count mismatch: expected {expected_rows}, got {manifest.row_count}"
        )

    if manifest.exporter_script_sha256 != expected_exporter_script_sha256:
        raise ValueError(
            f"exporter_script_sha256 mismatch: expected {expected_exporter_script_sha256}, got {manifest.exporter_script_sha256}"
        )
