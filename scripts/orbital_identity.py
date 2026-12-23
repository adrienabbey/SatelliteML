"""Supporting diagnostics for historical orbital object identities."""

# cspell:ignore norad

from pathlib import Path

import duckdb
from verify_canonical_tle import CANONICAL_ROWS, check_counts


def register_designator_macros(
    con: duckdb.DuckDBPyConnection,
) -> None:
    """Register the historical designator normalization policy."""

    _ = con.execute("""
        CREATE TEMP MACRO compact_designator(v) AS
            regexp_replace(
                UPPER(TRIM(COALESCE(v, ''))),
                '[- ]',
                '',
                'g'
            )
    """)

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


def prepare_pair_identity_audit(
    con: duckdb.DuckDBPyConnection,
    source: Path,
) -> None:
    """Prepare historical identities without modifying source data."""

    register_designator_macros(con)

    _ = con.execute(
        """
        CREATE TEMP TABLE canonical_identities AS
        SELECT
            source_pair_no,
            norad_id,
            epoch_utc,
            normalized_designator(international_designator)
                AS designator
        FROM read_parquet(?)
        """,
        [str(source)],
    )

    check_counts(
        con,
        """
        SELECT
            COUNT(*),
            COUNT(DISTINCT source_pair_no)
        FROM canonical_identities
        """,
        [],
        {
            "Canonical identity records": CANONICAL_ROWS,
            "Distinct canonical source IDs": CANONICAL_ROWS,
        },
    )

    _ = con.execute("""
        CREATE TEMP TABLE identity_pair_counts (
            split VARCHAR,
            norad_id UINTEGER,
            analyst_range BOOLEAN,
            designator_status VARCHAR,
            pairs BIGINT
        )
    """)


def audit_pair_identity_month(
    con: duckdb.DuckDBPyConnection,
    path: Path,
    pair_count: int,
) -> None:
    """Compare the source observations underlying each forecast pair."""

    _ = con.execute(
        """
        CREATE OR REPLACE TEMP TABLE pair_identity_month AS
        SELECT
            p.split,
            p.norad_id,
            p.input_source_pair_no,
            i.source_pair_no AS input_found,
            t.source_pair_no AS target_found,
            i.norad_id AS input_norad,
            t.norad_id AS target_norad,
            p.input_epoch,
            p.target_epoch,
            i.epoch_utc AS input_source_epoch,
            t.epoch_utc AS target_source_epoch,
            p.norad_id BETWEEN 80000 AND 89999 AS analyst_range,
            CASE
                WHEN i.designator IS NULL
                 AND t.designator IS NULL
                    THEN 'Both unusable'
                WHEN i.designator IS NULL
                  OR t.designator IS NULL
                    THEN 'One unusable'
                WHEN i.designator <> t.designator
                    THEN 'Conflict'
                ELSE 'Agreement'
            END AS designator_status
        FROM read_parquet(?) p
        LEFT JOIN canonical_identities i
            ON p.input_source_pair_no = i.source_pair_no
        LEFT JOIN canonical_identities t
            ON p.target_source_pair_no = t.source_pair_no
        """,
        [str(path)],
    )

    check_counts(
        con,
        """
        SELECT
            COUNT(*),
            COUNT(DISTINCT input_source_pair_no),
            COUNT(*) FILTER (
                WHERE input_found IS NULL
                   OR target_found IS NULL
            ),
            COUNT(*) FILTER (
                WHERE norad_id IS DISTINCT FROM input_norad
                   OR norad_id IS DISTINCT FROM target_norad
            ),
            COUNT(*) FILTER (
                WHERE input_epoch IS DISTINCT FROM input_source_epoch
                   OR target_epoch IS DISTINCT FROM target_source_epoch
            )
        FROM pair_identity_month
        """,
        [],
        {
            "Identity pairs accounted for": pair_count,
            "Distinct forecast origins": pair_count,
            "Missing canonical endpoints": 0,
            "NORAD ID mismatches": 0,
            "Source epoch mismatches": 0,
        },
    )

    _ = con.execute("""
        INSERT INTO identity_pair_counts
        SELECT
            split,
            norad_id,
            analyst_range,
            designator_status,
            COUNT(*) AS pairs
        FROM pair_identity_month
        GROUP BY
            split,
            norad_id,
            analyst_range,
            designator_status
    """)


def report_pair_identity(
    con: duckdb.DuckDBPyConnection,
    total: int,
) -> None:
    """Summarize identity evidence across verified forecast pairs."""

    check_counts(
        con,
        "SELECT SUM(pairs) FROM identity_pair_counts",
        [],
        {"Total forecast pairs classified": total},
    )

    print("\n=== Forecast-pair identity evidence ===")

    con.sql("""
        SELECT
            COALESCE(split, 'all') AS period,
            analyst_range,
            designator_status,
            COUNT(DISTINCT norad_id) AS objects,
            SUM(pairs) AS pairs
        FROM identity_pair_counts
        GROUP BY GROUPING SETS (
            (split, analyst_range, designator_status),
            (analyst_range, designator_status)
        )
        ORDER BY period, analyst_range, designator_status
    """).show(
        max_rows=50,
        max_width=160,
        max_col_width=40,
    )

    print(
        "Designator agreement supports identity consistency but does not independently establish physical identity."
    )
