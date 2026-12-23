"""Independently audit the archived cadence-aware weather alignment."""

# cspell:ignore satelliteml OMNI ASOF geomagnetic f107

import argparse
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

import duckdb
from verify_canonical_tle import check_counts
from verify_reference_artifacts import (
    FORECAST_MANIFEST,
    PAIR_COUNT,
    WEATHER_PARQUET,
    JsonObject,
    check_hash,
    get_int,
    get_object,
    get_records,
    get_text,
    read_manifest,
    require,
)

HOURLY = (
    "bt_nt",
    "bz_gsm_nt",
    "proton_density_cm3",
    "solar_wind_speed_kms",
    "dst_nt",
)

GEOMAGNETIC = ("kp", "ap")
DAILY = ("f107_sfu",)

FEATURES = HOURLY + GEOMAGNETIC + DAILY

SOURCE_COLUMNS = (
    "time_utc",
    "weather_row_id",
    "available_at_utc",
) + FEATURES

STATE_COLUMNS = (
    "weather_state_id",
    "state_time_utc",
    "split",
    "hourly_interval_start_utc",
    "hourly_interval_end_utc",
    "geomagnetic_interval_start_utc",
    "geomagnetic_interval_end_utc",
    "f107_source_day_utc",
    "f107_nominal_measurement_utc",
    "hourly_source_row_id",
    "geomagnetic_source_row_id",
    "f107_source_row_id",
    "missing_feature_count",
) + FEATURES

# Independent attachment: find the latest state at or before each origin.
# The verified state grid is complete and hourly.
ATTACHMENT_SQL = """
    WITH expected AS (
        SELECT f.*,
               s.weather_state_id,
               s.state_time_utc AS weather_state_time_utc,
               s.hourly_interval_start_utc,
               s.hourly_interval_end_utc,
               s.geomagnetic_interval_start_utc,
               s.geomagnetic_interval_end_utc,
               s.f107_source_day_utc,
               s.f107_nominal_measurement_utc,
               s.hourly_source_row_id,
               s.geomagnetic_source_row_id,
               s.f107_source_row_id,
               s.missing_feature_count AS weather_missing_feature_count,
               s.bt_nt AS weather_bt_nt,
               s.bz_gsm_nt AS weather_bz_gsm_nt,
               s.proton_density_cm3 AS weather_proton_density_cm3,
               s.solar_wind_speed_kms AS weather_solar_wind_speed_kms,
               s.kp AS weather_kp,
               s.dst_nt AS weather_dst_nt,
               s.ap AS weather_ap,
               s.f107_sfu AS weather_f107_sfu
        FROM read_parquet(?) f
        ASOF LEFT JOIN read_parquet(?) s
          ON f.input_epoch >= s.state_time_utc
    )
    SELECT
        COUNT(*),
        COUNT(*) FILTER (WHERE o.input_source_pair_no IS NULL),
        COUNT(*) FILTER (WHERE e.input_source_pair_no IS NULL),
        COUNT(*) FILTER (WHERE e.weather_state_id IS NULL),
        COUNT(*) FILTER (WHERE e IS DISTINCT FROM o),
        COUNT(*) FILTER (
            WHERE o.hourly_interval_end_utc > o.input_epoch
               OR o.geomagnetic_interval_end_utc > o.input_epoch
               OR o.f107_nominal_measurement_utc > o.input_epoch
        ),
        COUNT(*) FILTER (
            WHERE o.weather_missing_feature_count = 0
        ),
        COUNT(*) FILTER (
            WHERE o.weather_missing_feature_count BETWEEN 1 AND 7
        ),
        COUNT(*) FILTER (
            WHERE o.weather_missing_feature_count = 8
        )
    FROM expected e
    FULL OUTER JOIN read_parquet(?) o
        ON e.input_source_pair_no = o.input_source_pair_no
"""


def read_rows(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    columns: tuple[str, ...],
) -> list[JsonObject]:
    column_sql = ", ".join(columns)

    rows = cast(
        list[tuple[object, ...]],
        con.execute(
            f"SELECT {column_sql} FROM read_parquet(?)",
            [str(path)],
        ).fetchall(),
    )

    return [dict(zip(columns, row, strict=True)) for row in rows]


def index_by_time(
    rows: list[JsonObject],
    field: str,
) -> dict[datetime, JsonObject]:
    indexed: dict[datetime, JsonObject] = {}

    for row in rows:
        stamp = row[field]

        if not isinstance(stamp, datetime):
            raise TypeError(f"{field}: expected a datetime")

        require(
            stamp.utcoffset() == timedelta(0),
            f"{field}: expected UTC",
        )
        require(
            stamp not in indexed,
            f"{field}: duplicate timestamp {stamp}",
        )

        indexed[stamp] = row

    return indexed


def weather_value(value: object) -> float | None:
    if value is None:
        return None

    if not isinstance(value, float):
        raise TypeError("Weather feature must be a floating-point value")

    if math.isnan(value):
        return None

    require(math.isfinite(value), "Infinite weather measurement")

    return value


def expected_state(
    stamp: datetime,
    source: dict[datetime, JsonObject],
) -> JsonObject:
    hourly_start = stamp - timedelta(hours=1)

    geo_end = stamp.replace(hour=stamp.hour - stamp.hour % 3)
    geo_start = geo_end - timedelta(hours=3)

    daily_start = stamp.replace(hour=0) - timedelta(days=1)

    if stamp.month <= 8:
        split = "train"
    elif stamp.month <= 10:
        split = "validation"
    else:
        split = "test"

    expected: JsonObject = {
        "weather_state_id": f"completed_intervals_v2:{stamp:%Y%m%dT%H%M%SZ}",
        "state_time_utc": stamp,
        "split": split,
        "hourly_interval_start_utc": hourly_start,
        "hourly_interval_end_utc": stamp,
        "geomagnetic_interval_start_utc": geo_start,
        "geomagnetic_interval_end_utc": geo_end,
        "f107_source_day_utc": daily_start,
        "f107_nominal_measurement_utc": daily_start + timedelta(hours=20),
    }

    # Missing prior-year source records remain missing, not backfilled.
    groups = (
        ("hourly_source_row_id", hourly_start, HOURLY),
        ("geomagnetic_source_row_id", geo_start, GEOMAGNETIC),
        ("f107_source_row_id", daily_start, DAILY),
    )

    for id_field, source_time, features in groups:
        row = source.get(source_time, {})
        expected[id_field] = row.get("weather_row_id")

        for feature in features:
            expected[feature] = weather_value(row.get(feature))

    expected["missing_feature_count"] = sum(
        expected[feature] is None for feature in FEATURES
    )

    return expected


def check_state(
    observed: JsonObject,
    expected: JsonObject,
) -> None:
    for field in STATE_COLUMNS:
        actual = observed[field]

        if field in FEATURES:
            actual = weather_value(actual)

        require(
            actual == expected[field],
            f"{expected['state_time_utc']}: incorrect {field}",
        )


def verify_states(
    con: duckdb.DuckDBPyConnection,
    omni: Path,
    states: Path,
) -> None:
    source = index_by_time(
        read_rows(con, omni, SOURCE_COLUMNS),
        "time_utc",
    )
    observed = index_by_time(
        read_rows(con, states, STATE_COLUMNS),
        "state_time_utc",
    )

    start = datetime(2025, 1, 1, tzinfo=UTC)

    hours = [start + timedelta(hours=hour) for hour in range(8_760)]

    require(
        set(source) == set(hours),
        "Original OMNI2 hourly grid mismatch",
    )
    require(
        set(observed) == set(hours),
        "Derived weather-state grid mismatch",
    )
    require(
        len({get_text(row, "weather_row_id") for row in source.values()}) == 8_760,
        "Duplicate OMNI2 source ID",
    )
    require(
        all(row["available_at_utc"] is None for row in source.values()),
        "Unexpected source availability-time metadata",
    )

    coverage = {
        "train": [0, 0, 0],
        "validation": [0, 0, 0],
        "test": [0, 0, 0],
    }

    for stamp in hours:
        expected = expected_state(stamp, source)

        check_state(observed[stamp], expected)

        missing = get_int(expected, "missing_feature_count")
        category = 0 if missing == 0 else 2 if missing == 8 else 1

        coverage[get_text(expected, "split")][category] += 1

    require(
        coverage
        == {
            "train": [5_755, 76, 1],
            "validation": [1_451, 13, 0],
            "test": [1_457, 7, 0],
        },
        "Historical state coverage mismatch",
    )

    print("\n=== Independently verified hourly weather states ===")

    for split, (complete, partial, missing) in coverage.items():
        print(
            f"{split}: {complete:,} complete, {partial:,} partial, {missing:,} missing"
        )

    print("PASS: All 8,760 states match the historical alignment policy.")


class Arguments(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()

        self.root: Path = Path("/srv/satelliteml")
        self.month: int | None = None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument(
        "--root",
        type=Path,
        default=Path("/srv/satelliteml"),
    )
    _ = parser.add_argument("--month", type=int, choices=range(1, 13))

    args = Arguments()
    _ = parser.parse_args(namespace=args)

    environmental = args.root / "datasets" / "environmental"

    omni = environmental / "omni2_2025_v1" / "observations.parquet"
    state_dir = environmental / "weather_states_2025_v2"
    states = state_dir / "observations.parquet"

    results = args.root / "results"
    original_dir = results / "forecasting" / "forecast_pairs_2025_v1"
    revised_dir = results / "forecasting" / "forecast_weather_2025_v2"

    check_hash(
        revised_dir / "manifest.json",
        FORECAST_MANIFEST,
    )

    revised = read_manifest(revised_dir)

    check_hash(
        state_dir / "manifest.json",
        get_text(revised, "environment_manifest_sha256"),
    )
    check_hash(states, WEATHER_PARQUET)

    state_manifest = read_manifest(state_dir)

    check_hash(
        omni,
        get_text(state_manifest, "source_parquet_sha256"),
    )

    fingerprints = get_object(revised, "forecast_source_files")
    records = get_records(revised, "files")

    files = {get_text(record, "file"): record for record in records}

    expected_files = {f"part_{month:02d}.parquet" for month in range(1, 13)}

    require(
        len(records) == 12 and set(files) == expected_files,
        "Unexpected forecast parts",
    )

    months = range(1, 13) if args.month is None else [args.month]
    total = 0

    with (
        TemporaryDirectory(
            prefix=".weather-audit-",
            dir=results,
        ) as temp,
        duckdb.connect(
            config={
                "threads": "8",
                "memory_limit": "24GB",
                "temp_directory": temp,
            }
        ) as con,
    ):
        _ = con.execute("SET TimeZone = 'UTC'")

        verify_states(con, omni, states)

        for month in months:
            name = f"part_{month:02d}.parquet"
            record = files[name]

            original = original_dir / name
            enriched = revised_dir / name

            pair_count = get_int(record, "samples")

            print(f"\n=== Weather attachment: 2025-{month:02d} ===")

            check_hash(
                original,
                get_text(get_object(fingerprints, name), "sha256"),
            )
            check_hash(
                enriched,
                get_text(record, "sha256"),
            )

            check_counts(
                con,
                ATTACHMENT_SQL,
                [original, states, enriched],
                {
                    "Joined forecast rows": pair_count,
                    "Missing forecast rows": 0,
                    "Unexpected forecast rows": 0,
                    "Missing state matches": 0,
                    "Changed or incorrectly attached rows": 0,
                    "Future nominal measurement violations": 0,
                    "Complete weather": get_int(record, "complete_weather"),
                    "Partially missing weather": get_int(
                        record, "partially_missing_weather"
                    ),
                    "Entirely missing weather": get_int(
                        record, "entirely_missing_weather"
                    ),
                },
            )

            total += pair_count

    if args.month is None:
        require(total == PAIR_COUNT, "Unexpected annual pair count")

    print(
        f"\nPASS: Independently verified weather attachment for {total:,} forecast pairs."
    )
    print("Nominal timing verified; operational data availability remains unknown.")


if __name__ == "__main__":
    main()
