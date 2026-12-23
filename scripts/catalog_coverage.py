"""Audit retrospective catalog identities and forecast coverage."""

# cspell:ignore satelliteml norad satcat satname starlink

from pathlib import Path

import duckdb
from verify_canonical_tle import CANONICAL_ROWS, SATELLITES, check_counts
from verify_reference_artifacts import check_hash


def report_catalog_orbital(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Report coverage jointly by catalog category and orbital period."""

    check_counts(
        con,
        """
        WITH expected AS (
            SELECT norad_id, origins, matched
            FROM object_counts
            WHERE period = 'all'
        ),
        actual AS (
            SELECT
                norad_id,
                SUM(origins) AS origins,
                SUM(matched) AS matched
            FROM orbital_counts
            WHERE characteristic = 'period_min'
            GROUP BY norad_id
        )
        SELECT COUNT(*)
        FROM expected e
        FULL OUTER JOIN actual a USING (norad_id)
        WHERE e.origins IS DISTINCT FROM a.origins
           OR e.matched IS DISTINCT FROM a.matched
        """,
        [],
        {"Object-level orbital coverage mismatches": 0},
    )

    print("\n=== Coverage by orbital period and catalog category ===")

    con.sql("""
            WITH grouped AS (
                SELECT
                    o.band,
                    i.category,
                    COUNT(DISTINCT o.norad_id) AS objects,
                    SUM(o.origins) AS origins,
                    SUM(o.matched) AS matched
                FROM orbital_counts o
                JOIN catalog_identity i USING (norad_id)
                WHERE o.characteristic = 'period_min'
                GROUP BY o.band, i.category
            )
            SELECT
                band,
                category,
                objects,
                origins,
                matched,
                ROUND(100.0 * matched / origins, 2)
                    AS coverage_pct,
                ROUND(
                    100.0 * origins
                    / SUM(origins) OVER (PARTITION BY band),
                    2
                ) AS origin_share_pct,
                ROUND(
                    100.0 * matched
                    / NULLIF(
                        SUM(matched) OVER (PARTITION BY band),
                        0
                    ),
                    2
                ) AS pair_share_pct
            FROM grouped
            ORDER BY
                CASE band
                    WHEN '<120' THEN 1
                    WHEN '120-<360' THEN 2
                    WHEN '360-<720' THEN 3
                    WHEN '720-<1380' THEN 4
                    WHEN '1380-<1500' THEN 5
                    WHEN '1500+' THEN 6
                    ELSE 7
                END,
                matched DESC
        """).show(
        max_rows=100,
        max_width=180,
        max_col_width=40,
    )


def prepare_catalog(
    con: duckdb.DuckDBPyConnection,
    source: Path,
    catalog: Path,
    sha256: str,
) -> None:
    """Load and conservatively associate catalog identities."""

    print("\n=== Retrospective catalog identity audit ===")
    check_hash(catalog, sha256)

    _ = con.execute(
        """
        CREATE TEMP TABLE catalog AS
        SELECT *
        FROM read_json(
            ?,
            format = 'newline_delimited',
            columns = {
                norad_cat_id: 'UINTEGER',
                intl_des: 'VARCHAR',
                satname: 'VARCHAR',
                object_type: 'VARCHAR',
                expected_catalog_rows: 'BIGINT'
            }
        )
        """,
        [str(catalog)],
    )

    check_counts(
        con,
        """
        SELECT
            CASE WHEN COUNT(*) = 0 THEN 1 ELSE 0 END,
            COUNT(*) - COUNT(DISTINCT norad_cat_id),
            COUNT(*) FILTER (
                WHERE expected_catalog_rows IS DISTINCT FROM (
                    SELECT COUNT(*) FROM catalog
                )
            )
        FROM catalog
        """,
        [],
        {
            "Empty catalog": 0,
            "Duplicate or null catalog IDs": 0,
            "Catalog size mismatches": 0,
        },
    )

    # Remove formatting differences between TLE and SATCAT designators.
    _ = con.execute("""
        CREATE TEMP MACRO compact_designator(v) AS
            regexp_replace(
                UPPER(TRIM(COALESCE(v, ''))),
                '[- ]',
                '',
                'g'
            )
    """)

    # Expand two-digit launch years. This convention is bounded to
    # the historical observations and the December 2026 catalog.
    _ = con.execute("""
        CREATE TEMP MACRO expanded_designator(v) AS
            CASE
                WHEN regexp_full_match(
                    compact_designator(v),
                    '[0-9]{5}[A-HJ-NP-Z]{1,3}'
                )
                THEN
                    CASE
                        WHEN TRY_CAST(
                            SUBSTR(compact_designator(v), 1, 2)
                            AS INTEGER
                        ) >= 57
                        THEN '19'
                        ELSE '20'
                    END || compact_designator(v)
                ELSE compact_designator(v)
            END
    """)

    # Reject incomplete and synthetic launch-zero designators.
    _ = con.execute("""
        CREATE TEMP MACRO normalized_designator(v) AS
            CASE
                WHEN regexp_full_match(
                    expanded_designator(v),
                    '[0-9]{7}[A-HJ-NP-Z]{1,3}'
                )
                AND TRY_CAST(
                    SUBSTR(expanded_designator(v), 1, 4)
                    AS INTEGER
                ) BETWEEN 1957 AND 2026
                AND SUBSTR(expanded_designator(v), 5, 3) <> '000'
                THEN expanded_designator(v)
            END
    """)

    _ = con.execute(
        """
        CREATE TEMP TABLE catalog_identity AS
        WITH tle AS (
            SELECT
                norad_id,
                normalized_designator(international_designator)
                    AS designator
            FROM read_parquet(?)
        ),
        objects AS (
            SELECT
                norad_id,
                COUNT(*) AS observations,
                COUNT(*) FILTER (WHERE designator IS NULL)
                    AS missing_designators,
                COUNT(DISTINCT designator)
                    AS distinct_designators,
                MIN(designator) AS designator
            FROM tle
            GROUP BY norad_id
        ),
        normalized_catalog AS (
            SELECT *,
                   normalized_designator(intl_des) AS designator
            FROM catalog
        ),
        assessed AS (
            SELECT
                o.norad_id,
                o.observations,
                o.distinct_designators,
                c.norad_cat_id IS NOT NULL AS catalog_present,
                CASE
                    WHEN o.norad_id BETWEEN 80000 AND 89999
                        THEN 'Analyst-range ID'
                    WHEN c.norad_cat_id IS NULL
                        THEN 'No catalog ID'
                    WHEN o.distinct_designators > 1
                        THEN 'Designator conflict'
                    WHEN o.designator IS NULL
                      OR c.designator IS NULL
                        THEN 'Missing/unusable designator'
                    WHEN o.designator <> c.designator
                        THEN 'Designator conflict'
                    WHEN o.missing_designators > 0
                        THEN 'Partial agreement'
                    ELSE 'Designator agreement'
                END AS identity_status,
                CASE
                    WHEN c.object_type = 'PAYLOAD'
                     AND UPPER(c.satname) LIKE 'STARLINK%'
                        THEN 'Starlink-named payload'
                    WHEN c.object_type = 'PAYLOAD'
                        THEN 'Other payload'
                    ELSE COALESCE(c.object_type, 'UNKNOWN')
                END AS candidate_category
            FROM objects o
            LEFT JOIN normalized_catalog c
                ON o.norad_id = c.norad_cat_id
        )
        SELECT *,
               CASE
                   WHEN identity_status = 'Designator agreement'
                       THEN candidate_category
                   ELSE 'Unresolved identity'
               END AS category
        FROM assessed
        """,
        [str(source)],
    )

    check_counts(
        con,
        """
        SELECT
            COUNT(*),
            SUM(observations),
            COUNT(*) - COUNT(DISTINCT norad_id)
        FROM catalog_identity
        """,
        [],
        {
            "Canonical object identities": SATELLITES,
            "Canonical observations accounted for": CANONICAL_ROWS,
            "Duplicate or null object identities": 0,
        },
    )


def report_catalog(con: duckdb.DuckDBPyConnection) -> None:
    """Report identity quality and coverage without filtering objects."""

    check_counts(
        con,
        """
        SELECT COUNT(*)
        FROM object_counts o
        LEFT JOIN catalog_identity i USING (norad_id)
        WHERE o.period = 'all'
          AND i.norad_id IS NULL
        """,
        [],
        {"Unaccounted-for eligible objects": 0},
    )

    print("\n=== Catalog identity quality: full-year reference ===")
    print(
        con.sql("""
            SELECT
                identity_status,
                COUNT(*) AS objects,
                SUM(observations) AS observations,
                COUNT(*) FILTER (WHERE NOT catalog_present)
                    AS missing_catalog,
                COUNT(*) FILTER (WHERE distinct_designators > 1)
                    AS multiple_designators
            FROM catalog_identity
            GROUP BY identity_status
            ORDER BY objects DESC
        """)
    )

    print("\n=== Coverage by retrospective catalog category ===")
    print(
        con.sql("""
            SELECT
                i.category,
                COUNT(*) AS objects,
                COUNT(*) FILTER (WHERE o.matched > 0)
                    AS with_pairs,
                SUM(o.origins) AS origins,
                SUM(o.matched) AS matched,
                ROUND(100.0 * SUM(o.matched) / SUM(o.origins), 2)
                    AS origin_pct,
                ROUND(100.0 * AVG(o.matched::DOUBLE / o.origins), 2)
                    AS mean_pct
            FROM object_counts o
            JOIN catalog_identity i USING (norad_id)
            WHERE o.period = 'all'
            GROUP BY i.category
            ORDER BY origins DESC
        """)
    )

    print(
        "Catalog classifications are retrospective.  Historical operational status remains unknown."
    )
