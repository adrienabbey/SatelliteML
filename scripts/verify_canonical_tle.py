"""Independently verify the archived 2025 TLE canonicalization."""

# cspell:ignore satelliteml norad bstar

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast

import duckdb
from verify_reference_artifacts import TLE_PARQUET, check_hash

CANONICAL_PARQUET = "c21184cc8c1baa6e7ca512f57f865bba41d59be9bf6d8865d440cdf18c109ddc"

SOURCE_ROWS = 20_779_601
CANONICAL_ROWS = 17_644_640
SATELLITES = 31_711

SOURCE_SQL = """
    SELECT
        COUNT(*),
        COUNT(DISTINCT source_pair_no),
        COUNT(DISTINCT norad_id),
        COUNT(*) FILTER (
            WHERE source_pair_no IS NULL
               OR norad_id IS NULL
               OR epoch_utc IS NULL
        )
    FROM read_parquet(?)
"""

# Independent selection: choose the minimum ID from the first nonempty
# priority category, rather than reproducing the generator's ROW_NUMBER.
CANONICAL_SQL = """
    WITH expected AS (
        SELECT
            norad_id,
            epoch_utc,
            COALESCE(
                MIN(source_pair_no) FILTER (
                    WHERE orbital_parse_ok AND checksum_flags = 0
                ),
                MIN(source_pair_no) FILTER (WHERE orbital_parse_ok),
                MIN(source_pair_no) FILTER (WHERE checksum_flags = 0),
                MIN(source_pair_no)
            ) AS expected_id,
            COUNT(*) AS source_count,
            MAX(mean_motion_rev_day) - MIN(mean_motion_rev_day) AS spread
        FROM read_parquet(?)
        GROUP BY norad_id, epoch_utc
    )
    SELECT
        COUNT(*),
        COUNT(*) FILTER (WHERE c.source_pair_no IS NULL),
        COUNT(*) FILTER (WHERE e.source_count IS NULL),
        COUNT(*) FILTER (
            WHERE c.source_pair_no IS DISTINCT FROM e.expected_id
        ),
        COUNT(*) FILTER (
            WHERE c.source_records_at_epoch IS DISTINCT FROM e.source_count
        ),
        COUNT(*) FILTER (
            WHERE c.mean_motion_spread_rev_day IS DISTINCT FROM e.spread
        )
    FROM expected e
    FULL OUTER JOIN read_parquet(?) c
        ON c.norad_id = e.norad_id
       AND c.epoch_utc = e.epoch_utc
"""

# Compare the entire original record, including the raw TLE text and
# nullable fields, after removing only the two derived canonical columns.
PRESERVATION_SQL = """
    WITH canonical_source_fields AS (
        SELECT * EXCLUDE (
            source_records_at_epoch,
            mean_motion_spread_rev_day
        )
        FROM read_parquet(?)
    )
    SELECT
        COUNT(*),
        COUNT(*) FILTER (WHERE s.source_pair_no IS NULL),
        COUNT(*) FILTER (
            WHERE s.source_pair_no IS NOT NULL
              AND c IS DISTINCT FROM s
        )
    FROM canonical_source_fields c
    LEFT JOIN read_parquet(?) s
        ON c.source_pair_no = s.source_pair_no
"""


class Arguments(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()
        self.root: Path = Path("/srv/satelliteml")


def check_counts(
    con: duckdb.DuckDBPyConnection,
    query: str,
    paths: list[Path],
    expected: dict[str, int],
) -> None:
    values = cast(
        tuple[object, ...] | None,
        con.execute(query, [str(path) for path in paths]).fetchone(),
    )

    if values is None or len(values) != len(expected):
        raise RuntimeError("Unexpected verification query result")

    failed: list[str] = []

    for (label, wanted), actual in zip(expected.items(), values, strict=True):
        if not isinstance(actual, int) or isinstance(actual, bool):
            raise TypeError(f"{label}: expected an integer result")

        print(f"{label}: {actual:,} (expected {wanted:,})")

        if actual != wanted:
            failed.append(label)

    if failed:
        raise ValueError(f"Verification failed: {', '.join(failed)}")


def verify(
    con: duckdb.DuckDBPyConnection,
    source: Path,
    canonical: Path,
    source_rows: int,
    canonical_rows: int,
    satellites: int,
) -> None:
    print("\n=== Source record identities ===")

    check_counts(
        con,
        SOURCE_SQL,
        [source],
        {
            "Source rows": source_rows,
            "Distinct source IDs": source_rows,
            "Distinct satellites": satellites,
            "Null source identity fields": 0,
        },
    )

    print("\n=== Independent representative selection ===")

    check_counts(
        con,
        CANONICAL_SQL,
        [source, canonical],
        {
            "Joined satellite-epoch rows": canonical_rows,
            "Missing canonical observations": 0,
            "Unexpected canonical observations": 0,
            "Incorrect representative IDs": 0,
            "Incorrect source-record counts": 0,
            "Incorrect mean-motion spreads": 0,
        },
    )

    print("\n=== Source record preservation ===")

    check_counts(
        con,
        PRESERVATION_SQL,
        [canonical, source],
        {
            "Joined source records": canonical_rows,
            "Missing source records": 0,
            "Changed source records": 0,
        },
    )

    print(f"\nSource records consolidated: {source_rows - canonical_rows:,}")
    print("PASS: Canonical observations match the historical selection policy.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument(
        "--root",
        type=Path,
        default=Path("/srv/satelliteml"),
    )

    args = Arguments()
    _ = parser.parse_args(namespace=args)

    orbital = args.root / "datasets" / "orbital"

    source = orbital / "space_track_tle_2025_v1" / "observations.parquet"
    canonical = orbital / "space_track_tle_2025_canonical_v1" / "observations.parquet"

    print("=== Reference dataset identities ===")

    check_hash(source, TLE_PARQUET)
    check_hash(canonical, CANONICAL_PARQUET)

    # Keep any DuckDB spill files separate from the immutable datasets.
    with (
        TemporaryDirectory(
            prefix=".canonical-audit-",
            dir=args.root / "results",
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

        verify(
            con,
            source,
            canonical,
            SOURCE_ROWS,
            CANONICAL_ROWS,
            SATELLITES,
        )


if __name__ == "__main__":
    main()
