"""Describe coverage of the verified 2025 forecast-pair population."""

# cspell:ignore satelliteml norad

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb
from catalog_coverage import (
    prepare_catalog,
    report_catalog,
    report_catalog_orbital,
)
from verify_canonical_tle import CANONICAL_PARQUET, SATELLITES, check_counts
from verify_forecast_pairs import ELIGIBLE_SQL, month_window, prepare_month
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

ORIGIN_COUNT = 16_781_145

MONTH_SQL = """
    CREATE OR REPLACE TEMP TABLE month_counts AS
    SELECT a.split, a.norad_id,
           COUNT(*) AS origins,
           COUNT(p.input_source_pair_no) AS matched
    FROM anchors a
    LEFT JOIN read_parquet(?) p
      ON a.source_pair_no = p.input_source_pair_no
    GROUP BY a.split, a.norad_id
"""

OBJECT_SQL = """
    CREATE TEMP TABLE object_counts AS
    SELECT split AS period, norad_id,
           SUM(origins) AS origins, SUM(matched) AS matched
    FROM monthly_counts
    GROUP BY split, norad_id
    UNION ALL
    SELECT 'all' AS period, norad_id,
           SUM(origins) AS origins, SUM(matched) AS matched
    FROM monthly_counts
    GROUP BY norad_id
"""


class Arguments(argparse.Namespace):
    def __init__(self) -> None:
        super().__init__()
        self.root: Path = Path("/srv/satelliteml")
        self.month: int | None = None
        self.orbital: bool = False
        self.catalog: Path | None = None
        self.catalog_sha256: str | None = None


def report(con: duckdb.DuckDBPyConnection) -> None:
    _ = con.execute(OBJECT_SQL)

    print("\n=== Satellite participation ===")
    print(f"Canonical satellites in full-year reference: {SATELLITES:,}")
    print(
        con.sql("""
            SELECT period,
                   COUNT(*) AS eligible_objects,
                   COUNT(*) FILTER (WHERE matched = 0) AS no_pairs,
                   COUNT(*) FILTER (WHERE matched > 0) AS with_pairs,
                   COUNT(*) FILTER (WHERE matched = origins) AS all_paired
            FROM object_counts
            GROUP BY period
            ORDER BY period
        """)
    )

    print("\n=== Origin-weighted and satellite-weighted coverage (%) ===")
    print(
        con.sql("""
            SELECT period,
                   SUM(origins) AS origins,
                   SUM(matched) AS matched,
                   ROUND(100.0 * SUM(matched) / SUM(origins), 2) AS origin_pct,
                   ROUND(100.0 * AVG(matched::DOUBLE / origins), 2) AS mean_pct,
                   ROUND(100.0 * MEDIAN(matched::DOUBLE / origins), 2)
                       AS median_pct
            FROM object_counts
            GROUP BY period
            ORDER BY period
        """)
    )

    print("\n=== Satellite coverage distribution (selected period) ===")
    print(
        con.sql("""
            WITH bands AS (
                SELECT *,
                       CASE
                           WHEN matched = 0 THEN '0%'
                           WHEN matched = origins THEN '100%'
                           WHEN 4 * matched < origins THEN '0-<25%'
                           WHEN 2 * matched < origins THEN '25-<50%'
                           WHEN 4 * matched < 3 * origins THEN '50-<75%'
                           ELSE '75-<100%'
                       END AS band
                FROM object_counts
                WHERE period = 'all'
            )
            SELECT band, COUNT(*) AS objects,
                   SUM(origins) AS origins, SUM(matched) AS matched
            FROM bands
            GROUP BY band
            ORDER BY MIN(matched::DOUBLE / origins)
        """)
    )

    print("\n=== Coverage by number of eligible origins per satellite ===")
    print(
        con.sql("""
            WITH bands AS (
                SELECT *,
                       CASE
                           WHEN origins < 10 THEN '1-9'
                           WHEN origins < 100 THEN '10-99'
                           WHEN origins < 1000 THEN '100-999'
                           ELSE '1000+'
                       END AS band
                FROM object_counts
                WHERE period = 'all'
            )
            SELECT band, COUNT(*) AS objects,
                   SUM(origins) AS origins, SUM(matched) AS matched,
                   ROUND(100.0 * SUM(matched) / SUM(origins), 2) AS origin_pct
            FROM bands
            GROUP BY band
            ORDER BY MIN(origins)
        """)
    )


def audit_orbital_month(
    con: duckdb.DuckDBPyConnection,
    path: Path,
) -> None:
    _ = con.execute(
        """
        CREATE OR REPLACE TEMP TABLE orbital_month AS
        WITH joined AS (
            SELECT a.norad_id,
                   CASE
                       WHEN isfinite(a.mean_motion_rev_day)
                        AND a.mean_motion_rev_day > 0
                       THEN 1440.0 / a.mean_motion_rev_day
                   END AS period_min,
                   a.inclination_deg,
                   a.eccentricity,
                   p.input_source_pair_no IS NOT NULL AS matched
            FROM anchors a
            LEFT JOIN read_parquet(?) p
              ON a.source_pair_no = p.input_source_pair_no
        ),
        strata AS (
            SELECT norad_id, matched,
                   'period_min' AS characteristic,
                   period_min AS feature_value,
                   CASE
                       WHEN period_min IS NULL
                         OR NOT isfinite(period_min)
                         OR period_min <= 0 THEN 'invalid'
                       WHEN period_min < 120 THEN '<120'
                       WHEN period_min < 360 THEN '120-<360'
                       WHEN period_min < 720 THEN '360-<720'
                       WHEN period_min < 1380 THEN '720-<1380'
                       WHEN period_min < 1500 THEN '1380-<1500'
                       ELSE '1500+'
                   END AS band
            FROM joined
            UNION ALL
            SELECT norad_id, matched,
                   'inclination_deg', inclination_deg,
                   CASE
                       WHEN inclination_deg IS NULL
                         OR NOT isfinite(inclination_deg)
                         OR inclination_deg < 0
                         OR inclination_deg > 180 THEN 'invalid'
                       WHEN inclination_deg < 30 THEN '0-<30'
                       WHEN inclination_deg < 60 THEN '30-<60'
                       WHEN inclination_deg < 85 THEN '60-<85'
                       WHEN inclination_deg < 95 THEN '85-<95'
                       WHEN inclination_deg < 120 THEN '95-<120'
                       WHEN inclination_deg < 150 THEN '120-<150'
                       ELSE '150-180'
                   END
            FROM joined
            UNION ALL
            SELECT norad_id, matched,
                   'eccentricity', eccentricity,
                   CASE
                       WHEN eccentricity IS NULL
                         OR NOT isfinite(eccentricity)
                         OR eccentricity < 0
                         OR eccentricity >= 1 THEN 'invalid'
                       WHEN eccentricity < 0.01 THEN '0-<0.01'
                       WHEN eccentricity < 0.10 THEN '0.01-<0.10'
                       WHEN eccentricity < 0.30 THEN '0.10-<0.30'
                       WHEN eccentricity < 0.70 THEN '0.30-<0.70'
                       ELSE '0.70-<1'
                   END
            FROM joined
        )
        SELECT characteristic, band, norad_id,
               COUNT(*) AS origins,
               COUNT(*) FILTER (WHERE matched) AS matched,
               MIN(feature_value) AS min_value
        FROM strata
        GROUP BY characteristic, band, norad_id
        """,
        [str(path)],
    )

    check_counts(
        con,
        """
        WITH totals AS (
            SELECT characteristic,
                   SUM(origins) AS origins, SUM(matched) AS matched
            FROM orbital_month
            GROUP BY characteristic
        ),
        reference_counts AS (
            SELECT SUM(origins) AS origins, SUM(matched) AS matched
            FROM month_counts
        )
        SELECT COUNT(*),
               COUNT(*) FILTER (
                   WHERE t.origins IS DISTINCT FROM r.origins
                      OR t.matched IS DISTINCT FROM r.matched
               )
        FROM totals t
        CROSS JOIN reference_counts r
        """,
        [],
        {
            "Orbital characteristics reconciled": 3,
            "Orbital coverage count mismatches": 0,
        },
    )

    _ = con.execute("""
        CREATE TEMP TABLE IF NOT EXISTS orbital_counts AS
        SELECT * FROM orbital_month WHERE FALSE
    """)
    _ = con.execute("INSERT INTO orbital_counts SELECT * FROM orbital_month")


def report_orbital(con: duckdb.DuckDBPyConnection) -> None:
    for characteristic in ("period_min", "inclination_deg", "eccentricity"):
        print(f"\n=== Coverage by {characteristic} ===")
        print(
            con.sql(
                """
                WITH by_object AS (
                    SELECT band, norad_id,
                           SUM(origins) AS origins,
                           SUM(matched) AS matched,
                           MIN(min_value) AS min_value
                    FROM orbital_counts
                    WHERE characteristic = ?
                    GROUP BY band, norad_id
                )
                SELECT band,
                       COUNT(*) AS objects,
                       COUNT(*) FILTER (WHERE matched > 0) AS with_pairs,
                       SUM(origins) AS origins,
                       SUM(matched) AS matched,
                       ROUND(100.0 * SUM(matched) / SUM(origins), 2)
                           AS origin_pct,
                       ROUND(100.0 * AVG(matched::DOUBLE / origins), 2)
                           AS mean_pct
                FROM by_object
                GROUP BY band
                ORDER BY band = 'invalid', MIN(min_value)
                """,
                params=[characteristic],
            )
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument("--root", type=Path, default=Path("/srv/satelliteml"))
    _ = parser.add_argument("--month", type=int, choices=range(1, 13))
    _ = parser.add_argument("--orbital", action="store_true")
    _ = parser.add_argument("--catalog", type=Path)
    _ = parser.add_argument("--catalog-sha256")
    args = Arguments()
    _ = parser.parse_args(namespace=args)

    if (args.catalog is None) != (args.catalog_sha256 is None):
        parser.error("--catalog and --catalog-sha256 must be supplied together")

    source = (
        args.root
        / "datasets/orbital/space_track_tle_2025_canonical_v1/observations.parquet"
    )
    results = args.root / "results"
    pairs_dir = results / "forecasting/forecast_pairs_2025_v1"
    revised_dir = results / "forecasting/forecast_weather_2025_v2"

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

    with (
        TemporaryDirectory(prefix=".coverage-audit-", dir=results) as temp,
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
        _ = con.execute("""
            CREATE TEMP TABLE monthly_counts (
                split VARCHAR,
                norad_id UINTEGER,
                origins BIGINT,
                matched BIGINT
            )
        """)

        for month in months:
            name = f"part_{month:02d}.parquet"
            path = pairs_dir / name
            record = files[name]
            fingerprint = get_object(fingerprints, name)
            start, end, split, split_end = month_window(month)

            print(f"\n=== 2025-{month:02d} ({split}) ===")
            require(get_text(record, "split") == split, "Incorrect split")
            require(
                get_int(record, "pairs") == get_int(fingerprint, "rows"),
                "Incorrect pair count",
            )
            check_hash(path, get_text(fingerprint, "sha256"))
            prepare_month(con, start, end, split, split_end)
            _ = con.execute(MONTH_SQL, [str(path)])

            check_counts(
                con,
                """
                SELECT SUM(origins), SUM(matched)
                FROM month_counts
                """,
                [],
                {
                    "Eligible hourly origins": get_int(record, "anchors"),
                    "Matched origins": get_int(record, "pairs"),
                },
            )
            _ = con.execute("INSERT INTO monthly_counts SELECT * FROM month_counts")
            if args.orbital:
                audit_orbital_month(con, path)

        if args.month is None:
            check_counts(
                con,
                "SELECT SUM(origins), SUM(matched) FROM monthly_counts",
                [],
                {
                    "Annual eligible origins": ORIGIN_COUNT,
                    "Annual matched origins": PAIR_COUNT,
                },
            )

        report(con)

        if args.catalog is not None and args.catalog_sha256 is not None:
            prepare_catalog(con, source, args.catalog, args.catalog_sha256)
            report_catalog(con)

            if args.orbital:
                report_catalog_orbital(con)

        if args.orbital:
            report_orbital(con)


if __name__ == "__main__":
    main()
