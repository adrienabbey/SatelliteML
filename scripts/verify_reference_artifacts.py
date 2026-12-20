"""Verify the archived 2025 reference artifacts without modifying them."""

# cspell:ignore satelliteml kmeans

import argparse
import hashlib
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol, cast

import pyarrow.parquet as pq  # pyright: ignore[reportMissingTypeStubs]

TLE_ZIP = "538650df61be2eb963ea255fb4074248ea79fe022846b0efb408fab6378d2983"
TLE_PARQUET = "2ce050e80726f5c8c5252a036b97ad12a4f64d2621d4c7793143cce4d18d950c"
WEATHER_PARQUET = "897453ac75f2cc7aa8f96bbb46418a951477019d6d8bdc47fcfa0f9e841b22ae"
FORECAST_MANIFEST = "ecfde049fb3d7bb7c8b1dd8eda80d008aa11e82ba140b10b07110c3e239a5986"

PAIR_COUNT = 6_843_349

CLUSTER_RUNS = (
    "c2-km3-fcm2-20261127T010945776911Z",
    "c2-km4-fcm3-20261127T225324289026Z",
)

type JsonObject = dict[str, object]


# Minimal interfaces for the PyArrow objects used by this verifier.
class ParquetMetadata(Protocol):
    @property
    def num_rows(self) -> int: ...


class ArrowField(Protocol):
    @property
    def name(self) -> str: ...

    @property
    def type(self) -> object: ...


class ArrowSchema(Protocol):
    def __len__(self) -> int: ...

    def __iter__(self) -> Iterator[ArrowField]: ...

    def equals(self, other: "ArrowSchema", *, check_metadata: bool = False) -> bool: ...


class Arguments(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()
        self.root: Path = Path("/srv/satelliteml")
        self.tle_zip: Path | None = None


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_hash(path: Path, expected: str) -> None:
    actual = sha256(path)

    require(
        actual == expected,
        f"SHA-256 mismatch: {path}; expected {expected}, found {actual}",
    )

    print(f"SHA-256 OK: {path.name} {actual}")


def as_object(value: object, label: str) -> JsonObject:
    if not isinstance(value, dict):
        raise ValueError(f"{label}: expected a JSON object")

    # JSON objects have string keys; verify this at the boundary.
    result: JsonObject = {}

    for key, item in cast(dict[object, object], value).items():
        if not isinstance(key, str):
            raise ValueError(f"{label}: expected a string key")

        result[key] = item

    return result


def get_text(manifest: JsonObject, key: str) -> str:
    value = manifest.get(key)

    if not isinstance(value, str):
        raise ValueError(f"{key}: expected a string")

    return value


def get_int(manifest: JsonObject, key: str) -> int:
    value = manifest.get(key)

    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{key}: expected an integer")

    return value


def get_object(manifest: JsonObject, key: str) -> JsonObject:
    return as_object(manifest.get(key), key)


def get_records(manifest: JsonObject, key: str) -> list[JsonObject]:
    value = manifest.get(key)

    if not isinstance(value, list):
        raise ValueError(f"{key}: expected a JSON array")

    return [as_object(item, key) for item in cast(list[object], value)]


def read_manifest(directory: Path) -> JsonObject:
    path = directory / "manifest.json"
    value = cast(object, json.loads(path.read_text(encoding="utf-8")))

    return as_object(value, str(path))


def check_parquet(
    path: Path,
    expected_rows: int,
    expected_hash: str | None = None,
) -> ArrowSchema:
    metadata = cast(
        ParquetMetadata,
        pq.read_metadata(path),  # pyright: ignore[reportUnknownMemberType]
    )
    schema = cast(
        ArrowSchema,
        pq.read_schema(path),  # pyright: ignore[reportUnknownMemberType]
    )
    rows = metadata.num_rows

    require(
        rows == expected_rows,
        f"{path}: {rows} != {expected_rows} rows",
    )

    if expected_hash is not None:
        check_hash(path, expected_hash)
    else:
        print(f"Unpinned SHA-256: {path.name} {sha256(path)}")

    print(f"Rows OK: {path.name}: {rows:,} ({len(schema)} columns)")

    return schema


def check_dataset(
    directory: Path,
    expected_rows: int,
    row_key: str = "row_count",
) -> JsonObject:
    print(f"\n=== {directory.name} ===")

    manifest = read_manifest(directory)

    require(
        get_int(manifest, row_key) == expected_rows,
        f"{directory}: manifest row mismatch",
    )

    schema = check_parquet(
        directory / "observations.parquet",
        expected_rows,
        get_text(manifest, "parquet_sha256"),
    )

    print(
        "Schema:",
        ", ".join(f"{field.name}:{field.type}" for field in schema),
    )

    return manifest


def check_monthly(
    directory: Path,
    manifest: JsonObject,
    row_key: str,
    expected_columns: int,
    fingerprints: JsonObject | None = None,
) -> None:
    print(f"\n=== {directory.name} ===")

    expected = {f"part_{m:02d}.parquet" for m in range(1, 13)}
    records = get_records(manifest, "files")

    require(
        len(records) == 12,
        f"{directory}: expected twelve manifest records",
    )
    require(
        {get_text(record, "file") for record in records} == expected,
        f"{directory}: manifest part mismatch",
    )
    require(
        {path.name for path in directory.glob("*.parquet")} == expected,
        f"{directory}: on-disk part mismatch",
    )

    if fingerprints is not None:
        require(
            set(fingerprints) == expected,
            f"{directory}: provenance part mismatch",
        )

    total = 0
    reference_schema: ArrowSchema | None = None

    for record in sorted(records, key=lambda r: get_text(r, "file")):
        name = get_text(record, "file")
        rows = get_int(record, row_key)

        fingerprint = record

        if fingerprints is not None:
            fingerprint = get_object(fingerprints, name)

            require(
                rows == get_int(fingerprint, "rows"),
                f"{name}: provenance row mismatch",
            )

        schema = check_parquet(
            directory / name,
            rows,
            get_text(fingerprint, "sha256"),
        )

        require(
            len(schema) == expected_columns,
            f"{directory / name}: unexpected column count",
        )

        if reference_schema is None:
            reference_schema = schema
        else:
            require(
                schema.equals(reference_schema, check_metadata=False),
                f"{directory / name}: schema differs between parts",
            )

        total += rows

    require(
        total == PAIR_COUNT,
        f"{directory}: {total} != {PAIR_COUNT} total rows",
    )

    print(f"Total rows OK: {total:,}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument(
        "--root",
        type=Path,
        default=Path("/srv/satelliteml"),
    )
    _ = parser.add_argument("--tle-zip", type=Path, required=True)

    args = Arguments()
    _ = parser.parse_args(namespace=args)

    tle_zip = args.tle_zip
    if tle_zip is None:
        parser.error("--tle-zip is required")

    root = args.root
    datasets = root / "datasets"
    forecasting = root / "results" / "forecasting"

    omni_dir = datasets / "environmental" / "omni2_2025_v1"
    tle_dir = datasets / "orbital" / "space_track_tle_2025_v1"
    canonical_dir = datasets / "orbital" / "space_track_tle_2025_canonical_v1"
    weather_dir = datasets / "environmental" / "weather_states_2025_v2"

    omni = check_dataset(omni_dir, 8_760)

    check_hash(
        root / "sources" / "omni2" / "omni2_2025.dat",
        get_text(omni, "source_sha256"),
    )

    tle = check_dataset(tle_dir, 20_779_601)

    require(
        get_text(tle, "source_archive_sha256") == TLE_ZIP,
        "TLE archive manifest pin mismatch",
    )
    require(
        get_text(tle, "parquet_sha256") == TLE_PARQUET,
        "TLE Parquet manifest pin mismatch",
    )

    check_hash(tle_zip, TLE_ZIP)

    canonical = check_dataset(
        canonical_dir,
        17_644_640,
        row_key="rows",
    )

    require(
        get_text(canonical, "source_parquet_sha256") == TLE_PARQUET,
        "Canonical provenance mismatch",
    )

    weather = check_dataset(weather_dir, 8_760)

    require(
        get_text(weather, "parquet_sha256") == WEATHER_PARQUET,
        "Weather manifest pin mismatch",
    )
    require(
        get_text(weather, "source_parquet_sha256") == get_text(omni, "parquet_sha256"),
        "Weather source mismatch",
    )

    check_hash(
        omni_dir / "manifest.json",
        get_text(weather, "source_manifest_sha256"),
    )

    print("\n=== Archived duplicate weather-state copy ===")

    copy_dir = forecasting / "weather_states_2025_v2"

    check_hash(
        copy_dir / "manifest.json",
        sha256(weather_dir / "manifest.json"),
    )
    check_hash(
        copy_dir / "observations.parquet",
        WEATHER_PARQUET,
    )

    pairs_dir = forecasting / "forecast_pairs_2025_v1"
    revised_dir = forecasting / "forecast_weather_2025_v2"

    check_hash(
        revised_dir / "manifest.json",
        FORECAST_MANIFEST,
    )

    revised = read_manifest(revised_dir)

    require(
        get_int(revised, "row_count") == PAIR_COUNT,
        "Revised manifest row mismatch",
    )
    require(
        get_text(revised, "environment_parquet_sha256") == WEATHER_PARQUET,
        "Revised weather provenance mismatch",
    )

    check_hash(
        weather_dir / "manifest.json",
        get_text(revised, "environment_manifest_sha256"),
    )
    check_hash(
        pairs_dir / "manifest.json",
        get_text(revised, "forecast_source_manifest_sha256"),
    )

    pairs = read_manifest(pairs_dir)

    require(
        get_text(pairs, "dataset_version") == pairs_dir.name,
        "Forecast-pair version mismatch",
    )
    require(
        get_text(revised, "dataset_version") == revised_dir.name,
        "Revised forecast version mismatch",
    )

    check_monthly(
        pairs_dir,
        pairs,
        "pairs",
        13,
        get_object(revised, "forecast_source_files"),
    )
    check_monthly(revised_dir, revised, "samples", 33)

    print("\n=== Historical weather v1 (no recorded manifest in inventory) ===")

    _ = check_parquet(
        forecasting / "forecast_weather_2025_v1.parquet",
        PAIR_COUNT,
    )

    for run in CLUSTER_RUNS:
        print(f"\n=== {run} ===")

        directory = (
            root / "results" / "weather-clustering" / "completed_intervals_v2" / run
        )

        manifest = read_manifest(directory)

        require(
            get_text(manifest, "clustering_run_id") == run,
            "Cluster run ID mismatch",
        )
        require(
            get_int(manifest, "row_count") == 8_760,
            "Cluster manifest row mismatch",
        )
        require(
            get_text(manifest, "environment_parquet_sha256") == WEATHER_PARQUET,
            "Cluster provenance mismatch",
        )
        require(
            get_text(manifest, "fit_split") == "train",
            "Cluster fit split mismatch",
        )

        dataset = get_object(manifest, "dataset")

        _ = check_parquet(
            directory / get_text(dataset, "file"),
            8_760,
            get_text(dataset, "sha256"),
        )

        artifacts = [
            as_object(value, name)
            for name, value in get_object(manifest, "models").items()
        ]

        require(
            {Path(get_text(artifact, "path")).name for artifact in artifacts}
            == {"kmeans.joblib", "preprocessor.joblib", "fcm_centers.npy"},
            "Unexpected clustering model artifacts",
        )

        for artifact in artifacts:
            check_hash(
                root / "models" / get_text(artifact, "path"),
                get_text(artifact, "sha256"),
            )

    print("\nPASS: Selected 2025 reference artifact checks completed.")
    print(
        "This does not independently verify the scientific construction of the datasets."
    )


if __name__ == "__main__":
    main()
