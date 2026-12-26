import json
from dataclasses import dataclass
from pathlib import Path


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
        contents = json.load(fp=file)

    try:
        git_revision = contents["git_revision"]
        exporter_script_sha256 = contents["exporter_script_sha256"]
        archives = contents["archives"]
    except KeyError as error:
        raise ValueError(f"Missing required field: {error}") from error

    seen_versions: set[str] = set[str]()
    parsed_archives: list[SourceSpec] = []

    try:
        for archive in archives:
            parsed_archive = SourceSpec(
                version=archive["version"],
                year=archive["year"],
                part=archive["part"],
                archive_path=Path(archive["archive_path"]),
                source_member=archive["source_member"],
                expected_zip_sha256=archive["expected_zip_sha256"],
                expected_member_sha256=archive["expected_member_sha256"],
                expected_pairs=archive["expected_pairs"],
                quarantine_pair_no=archive["quarantine_pair_no"],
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
