"""Tests for the comprehensive historical TLE canonical generator."""

import hashlib
import json
import sys
from dataclasses import FrozenInstanceError
from pathlib import Path
from typing import TypedDict

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from build_historical_canonical_tle import (
    DatasetManifest,
    IngestionPlan,
    SourceSpec,
    VerifiedSource,
    load_dataset_manifest,
    load_ingestion_plan,
    verify_source,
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
