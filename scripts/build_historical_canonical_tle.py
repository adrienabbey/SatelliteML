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
