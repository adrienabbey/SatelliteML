"""Independently verify the archived 2025 orbital forecast pairs."""

# cspell:ignore satelliteml norad bstar ASOF TIMESTAMPTZ

import argparse
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from orbital_identity import (
    audit_pair_identity_month,
    prepare_pair_identity_audit,
    report_pair_identity,
)
from verify_canonical_tle import CANONICAL_PARQUET, check_counts
from verify_reference_artifacts import (
    FORECAST_MANIFEST,
    PAIR_COUNT,
    check_hash,
    get_int,
    get_object,
    get_records,
    get_text,
    read_manifest,
    require,
)

ELIGIBLE_SQL = """
    CREATE TEMP TABLE eligible AS
    SELECT norad_id, source_pair_no, epoch_utc, mean_motion_rev_day,
           eccentricity, inclination_deg, bstar
    FROM read_parquet(?)
    WHERE orbital_parse_ok AND mean_motion_rev_day > 0
"""

CANDIDATES_SQL = """
    CREATE OR REPLACE TEMP TABLE candidates AS
    SELECT * FROM eligible
    WHERE epoch_utc >= ? AND epoch_utc < ?
"""

ANCHORS_SQL = """
    CREATE OR REPLACE TEMP TABLE anchors AS
    WITH earliest AS (
        SELECT norad_id, MIN(epoch_utc) AS epoch_utc
        FROM candidates
        WHERE epoch_utc < ?
        GROUP BY norad_id, DATE_TRUNC('hour', epoch_utc)
    )
    SELECT c.*,
           c.epoch_utc + INTERVAL '24 hours' AS ideal_epoch,
           CAST(? AS VARCHAR) AS split
    FROM earliest e
    JOIN candidates c
      ON c.norad_id = e.norad_id AND c.epoch_utc = e.epoch_utc
"""

# Only the nearest eligible candidate on either side of the ideal
# timestamp can win. An equal-distance tie prefers the earlier epoch.
PAIR_SQL = """
    WITH neighbors AS (
        SELECT a.*,
               p.source_pair_no AS previous_id,
               p.epoch_utc AS previous_epoch,
               n.source_pair_no AS next_id,
               n.epoch_utc AS next_epoch
        FROM anchors a
        ASOF LEFT JOIN candidates p
          ON a.norad_id = p.norad_id AND a.ideal_epoch >= p.epoch_utc
        ASOF LEFT JOIN candidates n
          ON a.norad_id = n.norad_id AND a.ideal_epoch <= n.epoch_utc
    ),
    selected AS (
        SELECT *,
            CASE
                WHEN previous_epoch >= ideal_epoch - INTERVAL '1 hour'
                 AND (
                     next_epoch IS NULL
                     OR ideal_epoch - previous_epoch <= next_epoch - ideal_epoch
                 )
                THEN previous_id
                WHEN next_epoch <= ideal_epoch + INTERVAL '1 hour'
                THEN next_id
                ELSE NULL
            END AS selected_id
        FROM neighbors
    ),
    expected AS (
        SELECT a.split, a.norad_id,
               a.source_pair_no AS input_source_pair_no,
               t.source_pair_no AS target_source_pair_no,
               a.epoch_utc AS input_epoch,
               t.epoch_utc AS target_epoch,
               a.mean_motion_rev_day, a.eccentricity, a.inclination_deg, a.bstar,
               t.mean_motion_rev_day AS target_mean_motion,
               t.mean_motion_rev_day - a.mean_motion_rev_day AS delta_mean_motion,
               (epoch_us(t.epoch_utc) - epoch_us(a.epoch_utc))
                   / 3600000000.0 AS actual_horizon_hours
        FROM selected a
        JOIN candidates t ON a.selected_id = t.source_pair_no
    )
    SELECT
        COUNT(*),
        COUNT(*) FILTER (WHERE o.input_source_pair_no IS NULL),
        COUNT(*) FILTER (WHERE e.input_source_pair_no IS NULL),
        COUNT(*) FILTER (
            WHERE e.target_source_pair_no IS DISTINCT FROM o.target_source_pair_no
        ),
        COUNT(*) FILTER (WHERE e IS DISTINCT FROM o)
    FROM expected e
    FULL OUTER JOIN read_parquet(?) o
        ON e.input_source_pair_no = o.input_source_pair_no
"""


class Arguments(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()
        self.root: Path = Path("/srv/satelliteml")
        self.month: int | None = None
        self.identity: bool = False


def month_window(month: int) -> tuple[datetime, datetime, str, datetime]:
    start = datetime(2025, month, 1, tzinfo=UTC)

    end = (
        datetime(2026, 1, 1, tzinfo=UTC)
        if month == 12
        else datetime(2025, month + 1, 1, tzinfo=UTC)
    )

    if month <= 8:
        return start, end, "train", datetime(2025, 9, 1, tzinfo=UTC)

    if month <= 10:
        return start, end, "validation", datetime(2025, 11, 1, tzinfo=UTC)

    return start, end, "test", datetime(2026, 1, 1, tzinfo=UTC)


def prepare_month(
    con: duckdb.DuckDBPyConnection,
    start: datetime,
    end: datetime,
    split: str,
    split_end: datetime,
) -> None:
    # Two extra days are sufficient for all eligible 23-25 hour targets.
    # Never include targets from a later chronological partition.
    candidate_end = min(end + timedelta(days=2), split_end)

    _ = con.execute(CANDIDATES_SQL, [start, candidate_end])
    _ = con.execute(ANCHORS_SQL, [end, split])


def verify_month(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    anchor_count: int,
    pair_count: int,
) -> None:
    check_counts(
        con,
        "SELECT COUNT(*) FROM anchors",
        [],
        {"Eligible hourly inputs": anchor_count},
    )

    check_counts(
        con,
        PAIR_SQL,
        [path],
        {
            "Joined forecast pairs": pair_count,
            "Missing forecast pairs": 0,
            "Unexpected forecast pairs": 0,
            "Incorrect target IDs": 0,
            "Changed or incorrect forecast rows": 0,
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument(
        "--root",
        type=Path,
        default=Path("/srv/satelliteml"),
    )
    _ = parser.add_argument("--month", type=int, choices=range(1, 13))
    _ = parser.add_argument("--identity", action="store_true")

    args = Arguments()
    _ = parser.parse_args(namespace=args)

    source = (
        args.root
        / "datasets"
        / "orbital"
        / "space_track_tle_2025_canonical_v1"
        / "observations.parquet"
    )

    results = args.root / "results"
    pairs_dir = results / "forecasting" / "forecast_pairs_2025_v1"
    revised_dir = results / "forecasting" / "forecast_weather_2025_v2"

    check_hash(source, CANONICAL_PARQUET)
    check_hash(revised_dir / "manifest.json", FORECAST_MANIFEST)

    revised = read_manifest(revised_dir)

    check_hash(
        pairs_dir / "manifest.json",
        get_text(revised, "forecast_source_manifest_sha256"),
    )

    fingerprints = get_object(revised, "forecast_source_files")
    records = get_records(read_manifest(pairs_dir), "files")
    files = {get_text(record, "file"): record for record in records}

    expected_files = {f"part_{month:02d}.parquet" for month in range(1, 13)}

    require(
        len(records) == 12 and set(files) == expected_files,
        "Unexpected forecast parts",
    )

    months = range(1, 13) if args.month is None else [args.month]
    total = 0

    with (
        TemporaryDirectory(prefix=".forecast-pair-audit-", dir=results) as temp,
        duckdb.connect(
            config={
                "threads": "8",
                "memory_limit": "24GB",
                "temp_directory": temp,
            }
        ) as con,
    ):
        _ = con.execute("SET TimeZone = 'UTC'")
        _ = con.execute(ELIGIBLE_SQL, [str(source)])
        if args.identity:
            prepare_pair_identity_audit(con, source)

        for month in months:
            start, end, split, split_end = month_window(month)

            name = f"part_{month:02d}.parquet"
            path = pairs_dir / name

            record = files[name]
            fingerprint = get_object(fingerprints, name)
            pair_count = get_int(record, "pairs")

            print(f"\n=== 2025-{month:02d} ({split}) ===")

            require(
                get_text(record, "split") == split,
                "Manifest split mismatch",
            )
            require(
                pair_count == get_int(fingerprint, "rows"),
                "Manifest pair count mismatch",
            )

            check_hash(path, get_text(fingerprint, "sha256"))
            prepare_month(con, start, end, split, split_end)
            verify_month(con, path, get_int(record, "anchors"), pair_count)

            if args.identity:
                audit_pair_identity_month(con, path, pair_count)

            total += pair_count

        if args.identity:
            report_pair_identity(con, total)

    if args.month is None:
        require(total == PAIR_COUNT, "Unexpected annual pair count")

    print(f"\nPASS: Verified {total:,} historical forecast pairs.")


if __name__ == "__main__":
    main()
