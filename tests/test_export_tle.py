"""Tests for the Space-Track ZIP-to-Parquet exporter."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path
from typing import TypedDict, cast

import pyarrow.parquet as pq
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import export_tle as tle

LINE1 = "1 53714U 22107Q   25001.00717115  .07656503  12199-4  77600-3 0   523"
LINE2 = "2 53714  53.1947 349.0621 0004642 190.2532 274.5489 16.37188990129300"

QUARANTINE_FIRST = LINE1[:-1] + "0\\"
QUARANTINE_SECOND = LINE1


def checksum(line: str) -> str:
    digits = sum(int(char) for char in line[:68] if char.isdigit())
    return line[:68] + str((digits + line[:68].count("-")) % 10)


class ExportParams(TypedDict):
    archive_path: Path
    output_root: Path
    year: int
    version: str
    expected_zip_sha256: str
    expected_member_sha256: str
    expected_pairs: int


def fixture_zip(
    tmp_path: Path,
    pairs: list[tuple[str, str]],
) -> tuple[Path, ExportParams]:
    raw = "".join(f"{a}\n{b}\n" for a, b in pairs).encode("ascii")
    path = tmp_path / "2025.zip"

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data/exports/tle2025.txt", raw)

    return path, {
        "archive_path": path,
        "output_root": tmp_path / "output",
        "year": 2025,
        "version": "space_track_tle_2025_test",
        "expected_zip_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "expected_member_sha256": hashlib.sha256(raw).hexdigest(),
        "expected_pairs": len(pairs),
    }


def test_sample_fields_and_epoch():
    row = tle.parse_pair(LINE1.encode(), LINE2.encode(), 1)

    assert row["norad_id"] == 53714
    assert row["epoch_utc"].year == 2025
    assert row["epoch_utc"].tzinfo is not None
    assert row["source_pair_no"] == 1
    assert row["archive_year"] is None
    assert row["source_line1_no"] is None
    assert row["source_line2_no"] is None
    assert row["normalization_flags"] == 0
    assert row["available_at_utc"] is None
    assert row["eccentricity"] == pytest.approx(0.0004642)  # pyright: ignore[reportUnknownMemberType]
    assert row["mean_motion_rev_day"] == pytest.approx(16.37188990)  # pyright: ignore[reportUnknownMemberType]
    assert row["bstar"] == pytest.approx(0.000776)  # pyright: ignore[reportUnknownMemberType]
    assert row["orbital_parse_ok"]
    assert row["orbital_physical_ok"]
    assert row["checksum_flags"] == 0
    assert row["ephemeris_type"] == 0
    assert row["element_set_number"] == 52
    assert row["rev_number_at_epoch"] == 12930


def test_quality_flags_and_alpha5():
    first = checksum(LINE1[:2] + "A0000" + LINE1[7:])
    second = checksum(LINE2[:2] + "A0000" + LINE2[7:])

    assert tle.parse_pair(first.encode(), second.encode(), 1)["norad_id"] == 100000
    assert (
        tle.parse_pair(LINE1[:-1].encode(), LINE2[:-1].encode(), 2)["checksum_flags"]
        == 3
    )

    mismatch = LINE1[:-1] + ("0" if LINE1[-1] != "0" else "1")
    assert tle.parse_pair(mismatch.encode(), LINE2.encode(), 3)["checksum_flags"] == 4


def test_preserve_unparseable_fields():
    corrupt = checksum(LINE2[:26] + "???????" + LINE2[33:])
    row = tle.parse_pair(LINE1.encode(), corrupt.encode(), 1)

    assert row["orbital_parse_error"] is not None
    assert "eccentricity" in row["orbital_parse_error"]
    assert not row["orbital_parse_ok"]
    assert not row["orbital_physical_ok"]
    assert row["eccentricity"] is None
    assert row["line2"] == corrupt
    assert "eccentricity" in row["orbital_parse_error"]


def test_reject_mismatched_ids():
    other = checksum(LINE2[:2] + "00029" + LINE2[7:])

    with pytest.raises(ValueError, match="disagree"):
        _ = tle.parse_pair(LINE1.encode(), other.encode(), 1)


def test_export_preserves_duplicates_and_manifest(tmp_path: Path) -> None:
    altered = LINE1[:-1] + "0"
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1, LINE2),
            (LINE1, LINE2),
            (altered, LINE2),
            (LINE1[:-1], LINE2[:-1]),
        ],
    )

    result = tle.export(**params)

    assert result["row_count"] == 4
    assert result["source_pair_count"] == 4
    assert result["quarantined_pair_count"] == 0
    assert result["quarantine_file"] is None
    assert result["quarantine_sha256"] is None
    assert result["physical_line_count"] == 8
    assert result["skipped_blank_lines"] == 0
    assert result["normalized_backslash_lines"] == 0
    assert result["unique_norad_ids"] == 1
    assert result["missing_checksum_lines"] == 2
    assert result["mismatched_checksum_lines"] == 1
    assert result["valid_checksum_lines"] == 5

    dest = params["output_root"] / params["version"]
    assert (dest / "observations.parquet").is_file()
    assert not (dest / "quarantine.json").exists()

    manifest = cast(
        tle.ExportManifest,
        json.loads((dest / "manifest.json").read_text()),
    )
    assert manifest == result
    assert pq.read_metadata(dest / "observations.parquet").num_rows == 4  # pyright: ignore[reportUnknownMemberType]

    with pytest.raises(FileExistsError, match="overwrite"):
        _ = tle.export(**params)


def test_failed_archive_does_not_publish(tmp_path: Path) -> None:
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    params["expected_member_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="Member SHA-256 mismatch"):
        _ = tle.export(**params)

    assert not (params["output_root"] / params["version"]).exists()


def test_range_warning_without_dropping_record():
    impossible = checksum(LINE2[:52] + " 0.00000000" + LINE2[63:])
    row = tle.parse_pair(LINE1.encode(), impossible.encode(), 1)

    assert row["orbital_parse_ok"]
    assert not row["orbital_physical_ok"]
    assert row["mean_motion_rev_day"] == 0
    assert row["line2"] == impossible


def test_archive_hash_mismatch_before_publication(tmp_path: Path) -> None:
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    params["expected_zip_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="ZIP SHA-256 mismatch"):
        _ = tle.export(**params)

    assert not params["output_root"].exists()


def test_orphan_line_refuses_publication(tmp_path: Path) -> None:
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])
    raw = (LINE1 + "\n" + LINE2 + "\n" + LINE1 + "\n").encode("ascii")

    with zipfile.ZipFile(params["archive_path"], "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("data/exports/tle2025.txt", raw)

    params["expected_zip_sha256"] = hashlib.sha256(
        params["archive_path"].read_bytes()
    ).hexdigest()
    params["expected_member_sha256"] = hashlib.sha256(raw).hexdigest()

    with pytest.raises(ValueError, match="Orphaned/oversized"):
        _ = tle.export(**params)

    assert not (params["output_root"] / params["version"]).exists()


def test_negative_scientific_notation():
    assert tle.parse_exponent("-12345-4", "BSTAR") == pytest.approx(-0.000012345)  # pyright: ignore[reportUnknownMemberType]


def test_reject_wrong_line_numbers():
    incorrect_line2 = "1" + LINE2[1:]

    with pytest.raises(ValueError, match="line numbers"):
        _ = tle.parse_pair(
            LINE1.encode(),
            incorrect_line2.encode(),
            1,
        )


def test_cli_accepts_member_checksum(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_tle.py",
            "--archive",
            str(params["archive_path"]),
            "--output-root",
            str(params["output_root"]),
            "--year",
            str(params["year"]),
            "--version",
            params["version"],
            "--expected-zip-sha256",
            params["expected_zip_sha256"],
            "--expected-member-sha256",
            params["expected_member_sha256"],
            "--expected-pairs",
            str(params["expected_pairs"]),
        ],
    )

    tle.main()

    output = cast(
        tle.ExportManifest,
        json.loads(capsys.readouterr().out),
    )
    assert output["row_count"] == 1
    assert output["normalized_backslash_lines"] == 0
    assert output["skipped_blank_lines"] == 0


@pytest.mark.parametrize(
    "member_name, metadata",
    [
        ("data/exports/tle2017.txt", []),
        ("tle2017.txt", []),
        (
            "tle2017.txt",
            ["__MACOSX/", "__MACOSX/._tle2017.txt"],
        ),
    ],
)
def test_select_supported_archive_member(
    tmp_path: Path,
    member_name: str,
    metadata: list[str],
) -> None:
    path = tmp_path / "fixture.zip"

    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(member_name, "fixture")

        for name in metadata:
            archive.writestr(name, b"")

    with zipfile.ZipFile(path) as archive:
        member = tle.select_tle_member(archive, 2017)

    assert member.filename == member_name
    assert member.file_size == len("fixture")


@pytest.mark.parametrize(
    "members",
    [
        ["tle2016.txt"],
        ["tle2017.txt", "data/exports/tle2017.txt"],
        ["tle2017.txt", "unexpected.txt"],
    ],
)
def test_reject_unexpected_archive_layout(
    tmp_path: Path,
    members: list[str],
) -> None:
    path = tmp_path / "fixture.zip"

    with zipfile.ZipFile(path, "w") as archive:
        for name in members:
            archive.writestr(name, "fixture")

    with zipfile.ZipFile(path) as archive, pytest.raises(ValueError):
        _ = tle.select_tle_member(archive, 2017)


def test_historical_normalization_and_provenance(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1 + "\\", LINE2),
            (LINE1[:-1] + "\\\n", LINE2[:-1]),
            (LINE1, LINE2),
        ],
    )

    result = tle.export(
        **params,
        expected_backslash_lines=2,
        expected_blank_lines=1,
    )

    assert result["row_count"] == 3
    assert result["physical_line_count"] == 7
    assert result["skipped_blank_lines"] == 1
    assert result["normalized_backslash_lines"] == 2
    assert result["missing_checksum_lines"] == 2
    assert result["mismatched_checksum_lines"] == 0
    assert result["valid_checksum_lines"] == 4

    dest = params["output_root"] / params["version"]
    rows = pq.read_table(dest / "observations.parquet").to_pylist()  # pyright: ignore[reportUnknownMemberType]

    assert [row["normalization_flags"] for row in rows] == [1, 3, 0]

    assert [(row["source_line1_no"], row["source_line2_no"]) for row in rows] == [
        (1, 2),
        (3, 5),
        (6, 7),
    ]

    assert [row["source_pair_no"] for row in rows] == [1, 2, 3]

    assert rows[0]["line1"] == LINE1 + "\\"
    assert rows[1]["line1"] == LINE1[:-1] + "\\"
    assert rows[2]["line1"] == LINE1
    assert all(row["archive_year"] == 2025 for row in rows)
    assert all(row["orbital_parse_ok"] for row in rows)

    assert result["source_member_sha256"] == params["expected_member_sha256"]


@pytest.mark.parametrize(
    "backslashes, blanks",
    [(0, 0), (1, 0), (0, 1), (2, 1), (1, 2)],
)
def test_reject_unexpected_normalization_counts(
    tmp_path: Path,
    backslashes: int,
    blanks: int,
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1 + "\\\n", LINE2),
            (LINE1, LINE2),
        ],
    )

    with pytest.raises(ValueError):
        _ = tle.export(
            **params,
            expected_backslash_lines=backslashes,
            expected_blank_lines=blanks,
        )

    assert not (params["output_root"] / params["version"]).exists()


def test_reject_blank_line_between_pairs(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1, LINE2 + "\n"),
            (LINE1, LINE2),
        ],
    )

    with pytest.raises(ValueError, match="line numbers"):
        _ = tle.export(
            **params,
            expected_blank_lines=1,
        )

    assert not (params["output_root"] / params["version"]).exists()


def test_reject_backslash_on_line2(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1 + "\\", LINE2 + "\\"),
        ],
    )

    with pytest.raises(ValueError, match="TLE line must be"):
        _ = tle.export(
            **params,
            expected_backslash_lines=1,
        )

    assert not (params["output_root"] / params["version"]).exists()


def test_quarantine_preserves_source_accounting(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1 + "\\", LINE2),
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (LINE1, LINE2),
        ],
    )

    result = tle.export(
        **params,
        expected_backslash_lines=1,
        quarantine_pair_no=2,
    )

    assert result["source_pair_count"] == 3
    assert result["row_count"] == 2
    assert result["quarantined_pair_count"] == 1
    assert result["physical_line_count"] == 6
    assert result["normalized_backslash_lines"] == 1
    assert result["valid_checksum_lines"] == 4
    assert result["mismatched_checksum_lines"] == 0

    dest = params["output_root"] / params["version"]
    rows = pq.read_table(dest / "observations.parquet").to_pylist()  # pyright: ignore[reportUnknownMemberType]

    assert [row["source_pair_no"] for row in rows] == [1, 3]

    assert [(row["source_line1_no"], row["source_line2_no"]) for row in rows] == [
        (1, 2),
        (5, 6),
    ]

    path = dest / "quarantine.json"

    assert result["quarantine_file"] == path.name
    assert result["quarantine_sha256"] == tle.sha256_file(path)

    record = cast(
        tle.QuarantinedPair,
        json.loads(path.read_text()),
    )

    assert record["archive_year"] == 2025
    assert record["source_pair_no"] == 2
    assert record["source_line1_no"] == 3
    assert record["source_line2_no"] == 4
    assert record["source_archive_sha256"] == params["expected_zip_sha256"]
    assert record["source_member_sha256"] == params["expected_member_sha256"]
    assert record["reason"] == "unexpected_two_line1_sequence"

    assert bytes.fromhex(record["first_line_hex"]) == (QUARANTINE_FIRST + "\n").encode(
        "ascii"
    )

    assert bytes.fromhex(record["second_line_hex"]) == (
        QUARANTINE_SECOND + "\n"
    ).encode("ascii")


@pytest.mark.parametrize("pair_no", [None, 1, 3])
def test_quarantine_requires_exact_designation(
    tmp_path: Path,
    pair_no: int | None,
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1, LINE2),
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (LINE1, LINE2),
        ],
    )

    with pytest.raises(ValueError):
        _ = tle.export(**params, quarantine_pair_no=pair_no)

    assert not (params["output_root"] / params["version"]).exists()


@pytest.mark.parametrize(
    "malformed_pair",
    [
        (LINE1, LINE2),
        (LINE1, QUARANTINE_SECOND),
        (LINE1 + "\\", LINE1),
        (QUARANTINE_FIRST, checksum(LINE1[:2] + "00029" + LINE1[7:])),
    ],
)
def test_designated_quarantine_requires_observed_pattern(
    tmp_path: Path,
    malformed_pair: tuple[str, str],
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [malformed_pair, (LINE1, LINE2)],
    )

    with pytest.raises(ValueError, match="does not match"):
        _ = tle.export(**params, quarantine_pair_no=1)

    assert not (params["output_root"] / params["version"]).exists()


def test_quarantine_refuses_additional_malformed_pair(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (LINE1, LINE2),
        ],
    )

    with pytest.raises(ValueError, match="line numbers"):
        _ = tle.export(**params, quarantine_pair_no=1)

    assert not (params["output_root"] / params["version"]).exists()


def test_quarantine_does_not_bypass_member_hash(tmp_path: Path) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (LINE1, LINE2),
        ],
    )

    params["expected_member_sha256"] = "0" * 64

    with pytest.raises(ValueError, match="Member SHA-256 mismatch"):
        _ = tle.export(**params, quarantine_pair_no=1)

    assert not (params["output_root"] / params["version"]).exists()


def test_cli_accepts_quarantine_pair(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (QUARANTINE_FIRST, QUARANTINE_SECOND),
            (LINE1, LINE2),
        ],
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_tle.py",
            "--archive",
            str(params["archive_path"]),
            "--output-root",
            str(params["output_root"]),
            "--year",
            str(params["year"]),
            "--version",
            params["version"],
            "--expected-zip-sha256",
            params["expected_zip_sha256"],
            "--expected-member-sha256",
            params["expected_member_sha256"],
            "--expected-pairs",
            str(params["expected_pairs"]),
            "--quarantine-pair-no",
            "1",
        ],
    )

    tle.main()

    output = cast(
        tle.ExportManifest,
        json.loads(capsys.readouterr().out),
    )

    assert output["source_pair_count"] == 2
    assert output["row_count"] == 1
    assert output["quarantined_pair_count"] == 1


@pytest.mark.parametrize("part", range(1, 9))
def test_select_2004_multipart_member(
    tmp_path: Path,
    part: int,
) -> None:
    basename = f"tle2004_{part}of8.txt"
    path = tmp_path / f"{basename}.zip"

    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(basename, b"fixture")

    with zipfile.ZipFile(path) as archive:
        member = tle.select_tle_member(archive, 2004)

    assert member.filename == basename


@pytest.mark.parametrize(
    "filename, year, members",
    [
        (
            "tle2004_3of8.txt.zip",
            2004,
            ["tle2004_4of8.txt"],
        ),
        (
            "tle2004_3of8.txt.zip",
            2004,
            ["tle2004.txt"],
        ),
        (
            "tle2004_3of8.txt.zip",
            2004,
            ["data/exports/tle2004_3of8.txt"],
        ),
        (
            "tle2004_3of8.txt.zip",
            2004,
            ["tle2004_3of8.txt", "tle2004_4of8.txt"],
        ),
        (
            "tle2004_3of8.txt.zip",
            2005,
            ["tle2005.txt"],
        ),
        (
            "tle2004_9of8.txt.zip",
            2004,
            ["tle2004_9of8.txt"],
        ),
        (
            "tle2004_3of7.txt.zip",
            2004,
            ["tle2004_3of7.txt"],
        ),
        (
            "fixture.zip",
            2004,
            ["tle2004_3of8.txt"],
        ),
    ],
)
def test_reject_unexpected_multipart_identity(
    tmp_path: Path,
    filename: str,
    year: int,
    members: list[str],
) -> None:
    path = tmp_path / filename

    with zipfile.ZipFile(path, "w") as archive:
        for member in members:
            archive.writestr(member, b"fixture")

    with zipfile.ZipFile(path) as archive, pytest.raises(ValueError):
        _ = tle.select_tle_member(archive, year)


def test_export_2004_part_preserves_provenance(
    tmp_path: Path,
) -> None:
    # Synthetic observation with an epoch preceding its archive year.
    first = checksum(LINE1[:18] + "03001.00717115" + LINE1[32:])

    member = "tle2004_6of8.txt"
    archive_path = tmp_path / f"{member}.zip"
    raw = (first + "\\\n" + LINE2 + "\n").encode("ascii")

    with zipfile.ZipFile(
        archive_path,
        "w",
        zipfile.ZIP_DEFLATED,
    ) as archive:
        archive.writestr(member, raw)

    output_root = tmp_path / "output"
    version = "space_track_tle_2004_part06_test"

    result = tle.export(
        archive_path=archive_path,
        output_root=output_root,
        year=2004,
        version=version,
        expected_zip_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        expected_member_sha256=hashlib.sha256(raw).hexdigest(),
        expected_pairs=1,
        expected_backslash_lines=1,
    )

    assert result["source_archive"] == archive_path.name
    assert result["source_member"] == member
    assert result["archive_year"] == 2004
    assert result["epoch_year_counts"] == {"2003": 1}
    assert result["row_count"] == 1

    rows = pq.read_table(output_root / version / "observations.parquet").to_pylist()  # pyright: ignore[reportUnknownMemberType]

    assert rows[0]["archive_year"] == 2004
    assert rows[0]["epoch_utc"].year == 2003  # pyright: ignore[reportAny]
    assert rows[0]["source_pair_no"] == 1
    assert rows[0]["line1"] == first + "\\"


@pytest.mark.parametrize("with_checksums", [True, False])
def test_export_epoch_space(tmp_path: Path, with_checksums: bool) -> None:
    first = LINE1 if with_checksums else LINE1[:-1]
    second = LINE2 if with_checksums else LINE2[:-1]
    padded = first[:18] + " " + first[18:] + "\\"
    _, params = fixture_zip(tmp_path, [(padded, second)])

    manifest = tle.export(
        **params,
        expected_backslash_lines=1,
        expected_epoch_space_lines=1,
    )

    rows = pq.read_table(  # pyright: ignore[reportUnknownMemberType]
        params["output_root"] / params["version"] / "observations.parquet"
    ).to_pylist()
    canonical = tle.parse_pair(first.encode(), second.encode(), 1)

    assert manifest["normalized_epoch_space_lines"] == 1
    assert manifest["skipped_separator_lines"] == 0
    assert manifest["physical_line_count"] == 2
    assert rows[0]["line1"] == padded
    assert rows[0]["normalization_flags"] == 5
    assert rows[0]["epoch_utc"] == canonical["epoch_utc"]
    assert rows[0]["checksum_flags"] == canonical["checksum_flags"]
    assert rows[0]["orbital_parse_ok"]
    assert rows[0]["orbital_physical_ok"]
    for field in tle.NUMERIC_FIELDS:
        assert rows[0][field] == dict(canonical)[field]


@pytest.mark.parametrize("checksum_flags", [0, 3, 4])
def test_export_inner_separator(tmp_path: Path, checksum_flags: int) -> None:
    first, second = LINE1, LINE2
    if checksum_flags == 3:
        first, second = first[:-1], second[:-1]
    elif checksum_flags == 4:
        first = first[:-1] + str((int(first[-1]) + 1) % 10)

    raw_first = first + "\r\\"
    _, params = fixture_zip(
        tmp_path,
        [(raw_first + "\n\\", second)],
    )

    manifest = tle.export(
        **params,
        expected_backslash_lines=1,
        expected_separator_lines=1,
    )

    rows = pq.read_table(  # pyright: ignore[reportUnknownMemberType]
        params["output_root"] / params["version"] / "observations.parquet"
    ).to_pylist()
    canonical = tle.parse_pair(first.encode(), second.encode(), 1)

    assert manifest["skipped_separator_lines"] == 1
    assert manifest["skipped_blank_lines"] == 0
    assert manifest["normalized_backslash_lines"] == 1
    assert manifest["physical_line_count"] == 3
    assert manifest["source_member_sha256"] == params["expected_member_sha256"]
    assert rows[0]["source_line1_no"] == 1
    assert rows[0]["source_line2_no"] == 3
    assert rows[0]["line1"] == raw_first
    assert rows[0]["normalization_flags"] == 9
    assert rows[0]["epoch_utc"] == canonical["epoch_utc"]
    assert rows[0]["checksum_flags"] == checksum_flags
    assert rows[0]["orbital_parse_ok"]
    assert rows[0]["orbital_physical_ok"]
    for field in tle.NUMERIC_FIELDS:
        assert rows[0][field] == dict(canonical)[field]


@pytest.mark.parametrize("kind", ["epoch_space", "separator"])
@pytest.mark.parametrize("expected", [0, 2])
def test_reject_new_normalization_count_mismatch(
    tmp_path: Path,
    kind: str,
    expected: int,
) -> None:
    first = (
        LINE1[:18] + " " + LINE1[18:] + "\\"
        if kind == "epoch_space"
        else LINE1 + "\r\\\n\\"
    )

    _, params = fixture_zip(
        tmp_path,
        [(first, LINE2), (LINE1 + "\\", LINE2)],
    )

    with pytest.raises(ValueError):
        _ = tle.export(
            **params,
            expected_backslash_lines=2,
            expected_epoch_space_lines=expected if kind == "epoch_space" else 0,
            expected_separator_lines=expected if kind == "separator" else 0,
        )

    assert not (params["output_root"] / params["version"]).exists()


@pytest.mark.parametrize(
    "first",
    [
        LINE1 + "\\\n\\",
        LINE1 + "\r\\\n\\\n\\",
        LINE1 + "\r\\\n\n\\",
        LINE1 + "\r\\",
    ],
)
def test_reject_unexpected_separator_pattern(tmp_path: Path, first: str) -> None:
    _, params = fixture_zip(tmp_path, [(first, LINE2)])

    with pytest.raises(ValueError):
        _ = tle.export(
            **params,
            expected_backslash_lines=1,
            expected_blank_lines=int("\n\n" in first),
            expected_separator_lines=1,
        )

    assert not (params["output_root"] / params["version"]).exists()


@pytest.mark.parametrize(
    "first, second",
    [
        (LINE1[:18] + " " + LINE1[18:], LINE2),
        (LINE1[:19] + " " + LINE1[19:] + "\\", LINE2),
        (LINE1[:18] + " " + LINE1[18:] + "\\", LINE2[:-1]),
    ],
)
def test_reject_unexpected_epoch_padding(
    tmp_path: Path,
    first: str,
    second: str,
) -> None:
    _, params = fixture_zip(tmp_path, [(first, second)])

    with pytest.raises(ValueError):
        _ = tle.export(
            **params,
            expected_backslash_lines=1,
            expected_epoch_space_lines=1,
        )

    assert not (params["output_root"] / params["version"]).exists()


def test_cli_accepts_new_normalization_counts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [
            (LINE1[:18] + " " + LINE1[18:] + "\\", LINE2),
            (LINE1 + "\r\\\n\\", LINE2),
        ],
    )

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_tle.py",
            "--archive",
            str(params["archive_path"]),
            "--output-root",
            str(params["output_root"]),
            "--year",
            str(params["year"]),
            "--version",
            str(params["version"]),
            "--expected-zip-sha256",
            params["expected_zip_sha256"],
            "--expected-member-sha256",
            params["expected_member_sha256"],
            "--expected-pairs",
            "2",
            "--expected-backslash-lines",
            "2",
            "--expected-epoch-space-lines",
            "1",
            "--expected-separator-lines",
            "1",
        ],
    )

    tle.main()

    manifest = cast(tle.ExportManifest, json.loads(capsys.readouterr().out))
    assert manifest["row_count"] == 2
    assert manifest["normalized_epoch_space_lines"] == 1
    assert manifest["skipped_separator_lines"] == 1
    assert manifest["physical_line_count"] == 5


@pytest.mark.parametrize(
    "reason, first, second",
    [
        ("unexpected_line2_width_70", LINE1 + "\\", LINE2 + "6"),
        ("unexpected_line2_width_67", LINE1[:-1] + "\\", LINE2[:-2]),
        (
            "catalog_id_mismatch",
            LINE1 + "\\",
            checksum(LINE2[:2] + "00029" + LINE2[7:]),
        ),
    ],
)
def test_quarantine_new_historical_anomalies(
    tmp_path: Path,
    reason: str,
    first: str,
    second: str,
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [(LINE1 + "\\", LINE2), (first, second)],
    )
    dest = params["output_root"] / params["version"]

    # No automatic quarantine, wrong position, or wrong anomaly declaration.
    with pytest.raises(ValueError):
        _ = tle.export(**params, expected_backslash_lines=1)
    assert not dest.exists()

    with pytest.raises(ValueError, match="does not match"):
        _ = tle.export(
            **params,
            expected_backslash_lines=1,
            quarantine_pair_no=1,
            quarantine_reason=reason,
        )
    assert not dest.exists()

    wrong_reason = (
        "unexpected_line2_width_67"
        if reason == "unexpected_line2_width_70"
        else "unexpected_line2_width_70"
    )
    with pytest.raises(ValueError, match="does not match"):
        _ = tle.export(
            **params,
            expected_backslash_lines=1,
            quarantine_pair_no=2,
            quarantine_reason=wrong_reason,
        )
    assert not dest.exists()

    result = tle.export(
        **params,
        expected_backslash_lines=1,
        quarantine_pair_no=2,
        quarantine_reason=reason,
    )

    assert result["source_pair_count"] == 2
    assert result["row_count"] == 1
    assert result["quarantined_pair_count"] == 1
    assert result["physical_line_count"] == 4
    assert result["normalized_backslash_lines"] == 1

    path = dest / "quarantine.json"
    record = cast(tle.QuarantinedPair, json.loads(path.read_text()))
    assert record["reason"] == reason
    assert record["source_pair_no"] == 2
    assert record["source_line1_no"] == 3
    assert record["source_line2_no"] == 4
    assert record["source_member_sha256"] == params["expected_member_sha256"]
    assert bytes.fromhex(record["first_line_hex"]) == (first + "\n").encode()
    assert bytes.fromhex(record["second_line_hex"]) == (second + "\n").encode()
    assert result["quarantine_sha256"] == tle.sha256_file(path)

    rows = pq.read_table(dest / "observations.parquet").to_pylist()  # pyright: ignore[reportUnknownMemberType]
    assert rows[0]["source_pair_no"] == 1
    assert rows[0]["source_line1_no"] == 1
    assert rows[0]["source_line2_no"] == 2


@pytest.mark.parametrize(
    "pair_no, reason",
    [(None, "catalog_id_mismatch"), (1, "unrecognized_reason")],
)
def test_reject_invalid_quarantine_declaration(
    tmp_path: Path,
    pair_no: int | None,
    reason: str,
) -> None:
    _, params = fixture_zip(tmp_path, [(LINE1, LINE2)])

    with pytest.raises(ValueError):
        _ = tle.export(
            **params,
            quarantine_pair_no=pair_no,
            quarantine_reason=reason,
        )

    assert not (params["output_root"] / params["version"]).exists()


def test_cli_accepts_explicit_quarantine_reason(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, params = fixture_zip(
        tmp_path,
        [(LINE1 + "\\", LINE2 + "6"), (LINE1, LINE2)],
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export_tle.py",
            "--archive",
            str(params["archive_path"]),
            "--output-root",
            str(params["output_root"]),
            "--year",
            str(params["year"]),
            "--version",
            str(params["version"]),
            "--expected-zip-sha256",
            params["expected_zip_sha256"],
            "--expected-member-sha256",
            params["expected_member_sha256"],
            "--expected-pairs",
            "2",
            "--quarantine-pair-no",
            "1",
            "--quarantine-reason",
            "unexpected_line2_width_70",
        ],
    )

    tle.main()

    manifest = cast(tle.ExportManifest, json.loads(capsys.readouterr().out))
    assert manifest["row_count"] == 1
    assert manifest["quarantined_pair_count"] == 1
