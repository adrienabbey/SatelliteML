"""Stream a verified Space-Track annual 2LE ZIP directly into versioned Parquet."""

import argparse
import hashlib
import json
import math
import re
import shutil
import sys
import tempfile
from collections import Counter
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import TypedDict, cast
from zipfile import ZipFile, ZipInfo

import pyarrow as pa
import pyarrow.parquet as pq


class OrbitalFields[RealT, IntT](TypedDict):
    mean_motion_dot_half_rev_day2: RealT
    mean_motion_ddot_sixth_rev_day3: RealT
    bstar: RealT
    ephemeris_type: IntT
    element_set_number: IntT
    inclination_deg: RealT
    raan_deg: RealT
    eccentricity: RealT
    arg_perigee_deg: RealT
    mean_anomaly_deg: RealT
    mean_motion_rev_day: RealT
    rev_number_at_epoch: IntT


class TleRow(OrbitalFields[float | None, int | None]):
    source_pair_no: int
    archive_year: int | None
    source_line1_no: int | None
    source_line2_no: int | None
    normalization_flags: int
    norad_id: int
    epoch_utc: datetime
    available_at_utc: datetime | None
    classification: str
    international_designator: str
    orbital_parse_ok: bool
    orbital_physical_ok: bool
    orbital_parse_error: str | None
    checksum_flags: int
    line1: str
    line2: str


class ExportManifest(TypedDict):
    dataset: str
    version: str
    exported_at_utc: str
    source: str
    archive_year: int
    source_archive: str
    source_archive_sha256: str
    source_archive_bytes: int
    source_member: str
    source_member_sha256: str
    source_member_bytes: int
    source_member_zip_crc32: str
    row_count: int
    source_pair_count: int
    quarantined_pair_count: int
    quarantine_file: str | None
    quarantine_sha256: str | None
    physical_line_count: int
    skipped_blank_lines: int
    normalized_backslash_lines: int
    normalized_epoch_space_lines: int
    skipped_separator_lines: int
    unique_norad_ids: int
    earliest_epoch_utc: str
    latest_epoch_utc: str
    epoch_year_counts: dict[str, int]
    missing_checksum_lines: int
    mismatched_checksum_lines: int
    valid_checksum_lines: int
    orbital_parse_failures: int
    orbital_physical_warnings: int
    availability_policy: str
    validation: str
    parquet_sha256: str
    exporter_script_sha256: str


class QuarantinedPair(TypedDict):
    archive_year: int
    source_archive_sha256: str
    source_member_sha256: str
    source_pair_no: int
    source_line1_no: int
    source_line2_no: int
    reason: str
    first_line_hex: str
    second_line_hex: str


ALPHA5 = "ABCDEFGHJKLMNPQRSTUVWXYZ"
MAX_LINE_BYTES = 128
MAX_MEMBER_BYTES = 8 * 1024**3
BATCH_SIZE = 50_000

NORMALIZED_LINE1_BACKSLASH = 1
NORMALIZED_INNER_BLANK = 2
NORMALIZED_EPOCH_SPACE = 4
NORMALIZED_INNER_SEPARATOR = 8

QUARANTINE_REASONS = (
    "unexpected_two_line1_sequence",
    "unexpected_line2_width_70",
    "unexpected_line2_width_67",
    "catalog_id_mismatch",
)

NUMERIC_FIELDS = (
    "mean_motion_dot_half_rev_day2",
    "mean_motion_ddot_sixth_rev_day3",
    "bstar",
    "ephemeris_type",
    "element_set_number",
    "inclination_deg",
    "raan_deg",
    "eccentricity",
    "arg_perigee_deg",
    "mean_anomaly_deg",
    "mean_motion_rev_day",
    "rev_number_at_epoch",
)

SCHEMA = pa.schema(
    [
        ("source_pair_no", pa.uint64()),
        ("archive_year", pa.uint16()),
        ("source_line1_no", pa.uint64()),
        ("source_line2_no", pa.uint64()),
        ("normalization_flags", pa.uint8()),
        ("norad_id", pa.uint32()),
        ("epoch_utc", pa.timestamp("us", tz="UTC")),
        ("available_at_utc", pa.timestamp("us", tz="UTC")),
        ("classification", pa.string()),
        ("international_designator", pa.string()),
        ("mean_motion_dot_half_rev_day2", pa.float64()),
        ("mean_motion_ddot_sixth_rev_day3", pa.float64()),
        ("bstar", pa.float64()),
        ("ephemeris_type", pa.uint8()),
        ("element_set_number", pa.uint16()),
        ("inclination_deg", pa.float64()),
        ("raan_deg", pa.float64()),
        ("eccentricity", pa.float64()),
        ("arg_perigee_deg", pa.float64()),
        ("mean_anomaly_deg", pa.float64()),
        ("mean_motion_rev_day", pa.float64()),
        ("rev_number_at_epoch", pa.uint32()),
        ("orbital_parse_ok", pa.bool_()),
        ("orbital_physical_ok", pa.bool_()),
        ("orbital_parse_error", pa.string()),
        ("checksum_flags", pa.uint8()),
        ("line1", pa.string()),
        ("line2", pa.string()),
    ]
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_signature(path: Path) -> tuple[int, int, int, int]:
    stat = path.stat()
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


def decode_id(field: str) -> int:
    if len(field) != 5:
        raise ValueError("Invalid catalog number width")
    if re.fullmatch(r" *[0-9]+", field):
        result = int(field)
    elif field[0] in ALPHA5 and re.fullmatch(r"[0-9]{4}", field[1:]):
        result = (10 + ALPHA5.index(field[0])) * 10_000 + int(field[1:])
    else:
        raise ValueError(f"Invalid catalog number {field!r}")
    if result <= 0:
        raise ValueError("Catalog number must be positive")
    return result


def checksum_status(line: str) -> str:
    if len(line) == 68:
        return "missing"
    if len(line) != 69 or not line[-1].isdigit():
        raise ValueError("TLE line must be 68 characters plus optional checksum")
    computed = (
        sum(int(char) for char in line[:68] if char.isdigit()) + line[:68].count("-")
    ) % 10
    return "valid" if computed == int(line[-1]) else "mismatch"


def parse_epoch(first: str) -> datetime:
    year_field, day_field = first[18:20], first[20:32]
    if not re.fullmatch(r"[0-9]{2}", year_field) or not re.fullmatch(
        r"[0-9]{3}\.[0-9]{8}", day_field
    ):
        raise ValueError("Invalid TLE epoch")

    short_year = int(year_field)
    year = (2000 if short_year <= 56 else 1900) + short_year
    day = int(day_field[:3])
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    if not 1 <= day <= (366 if leap else 365):
        raise ValueError("Epoch day outside calendar year")

    fraction = int(day_field[4:])
    micros = fraction * 864

    return datetime(year, 1, 1, tzinfo=UTC) + timedelta(
        days=day - 1, microseconds=micros
    )


def parse_float(field: str, name: str) -> float:
    if not field.strip():
        raise ValueError(f"Missing {name}")
    try:
        value = float(field)
    except ValueError as error:
        raise ValueError(f"Invalid {name}: {field!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {name}")
    return value


def parse_int(field: str, name: str) -> int:
    if not re.fullmatch(r" *[0-9]+", field):
        raise ValueError(f"Invalid {name}: {field!r}")
    return int(field)


def parse_exponent(field: str, name: str) -> float:
    match = re.fullmatch(r"([ +\-])([0-9]{5})([+\-])([0-9])", field)
    if match is None:
        raise ValueError(f"Invalid: {name}: {field!r}")

    sign, digits, exp_sign, exp = match.groups()

    exponent = int(exp) * (-1 if exp_sign == "-" else 1)

    return (-1 if sign == "-" else 1) * (int(digits) / 100_000) * (10.0**exponent)


def parse_orbital_fields(a: str, b: str) -> OrbitalFields[float, int]:
    ecc = b[26:33]
    if not re.fullmatch(r"[0-9]{7}", ecc):
        raise ValueError(f"Invalid eccentricity: {ecc!r}")

    return {
        "mean_motion_dot_half_rev_day2": parse_float(a[33:43], "mean motion dot"),
        "mean_motion_ddot_sixth_rev_day3": parse_exponent(a[44:52], "mean motion ddot"),
        "bstar": parse_exponent(a[53:61], "BSTAR"),
        "ephemeris_type": parse_int(a[62:63], "ephemeris type"),
        "element_set_number": parse_int(a[64:68], "element set number"),
        "inclination_deg": parse_float(b[8:16], "inclination"),
        "raan_deg": parse_float(b[17:25], "RAAN"),
        "eccentricity": int(ecc) / 10_000_000,
        "arg_perigee_deg": parse_float(b[34:42], "argument of perigee"),
        "mean_anomaly_deg": parse_float(b[43:51], "mean anomaly"),
        "mean_motion_rev_day": parse_float(b[52:63], "mean motion"),
        "rev_number_at_epoch": parse_int(b[63:68], "revolution number"),
    }


def physical_ok(data: OrbitalFields[float, int]) -> bool:
    """Check basic orbital ranges; this is not SGP4 propagation validation."""
    return (
        0 <= data["inclination_deg"] <= 180
        and 0 <= data["raan_deg"] <= 360
        and 0 <= data["eccentricity"] < 1
        and 0 <= data["arg_perigee_deg"] <= 360
        and 0 <= data["mean_anomaly_deg"] <= 360
        and data["mean_motion_rev_day"] > 0
    )


def parse_pair(
    first: bytes,
    second: bytes,
    pair_no: int,
    *,
    archive_year: int | None = None,
    source_line1_no: int | None = None,
    source_line2_no: int | None = None,
    allow_line1_backslash: bool = False,
    allow_epoch_space: bool = False,
    has_inner_separator: bool = False,
) -> TleRow:
    try:
        a = first.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
        b = second.removesuffix(b"\n").removesuffix(b"\r").decode("ascii")
    except UnicodeError as exc:
        raise ValueError(f"Non-ASCII TLE pair {pair_no}") from exc

    if not a.startswith("1 ") or not b.startswith("2 "):
        raise ValueError(f"Unexpected line numbers at pair {pair_no}")

    raw_a = a
    normalization_flags = 0

    # The observed separator consists of a CR before the line-1 backslash
    # followed by a separate backslash-only physical line. Export verifies
    # the latter before passing this flag.
    if has_inner_separator:
        if (
            not allow_line1_backslash
            or not first.endswith(b"\r\\\n")
            or len(b) not in (68, 69)
            or len(a) != len(b) + 2
        ):
            raise ValueError(f"Invalid inner separator pattern at pair {pair_no}")
        a = a[:-2] + "\\"
        normalization_flags |= NORMALIZED_INNER_SEPARATOR

    # Recognize only the observed single padding character at column 19,
    # with an otherwise fixed-width epoch and a trailing backslash.
    if (
        allow_epoch_space
        and allow_line1_backslash
        and not has_inner_separator
        and a.endswith("\\")
        and not a.endswith("\\\\")
        and len(b) in (68, 69)
        and len(a) == len(b) + 2
        and a[18:19] == " "
        and re.fullmatch(r"[0-9]{5}\.[0-9]{8}", a[19:33]) is not None
    ):
        a = a[:18] + a[19:]
        normalization_flags |= NORMALIZED_EPOCH_SPACE

    if (
        allow_line1_backslash
        and a.endswith("\\")
        and not a.endswith("\\\\")
        and len(a) in (69, 70)
    ):
        a = a[:-1]
        normalization_flags |= NORMALIZED_LINE1_BACKSLASH

    if (
        not has_inner_separator
        and source_line1_no is not None
        and source_line2_no is not None
        and source_line2_no > source_line1_no + 1
    ):
        normalization_flags |= NORMALIZED_INNER_BLANK

    flag_a, flag_b = checksum_status(a), checksum_status(b)
    flags = (
        (1 if flag_a == "missing" else 0)
        | (2 if flag_b == "missing" else 0)
        | (4 if flag_a == "mismatch" else 0)
        | (8 if flag_b == "mismatch" else 0)
    )

    sat = decode_id(a[2:7])
    if decode_id(b[2:7]) != sat:
        raise ValueError(f"Catalog IDs disagree at pair {pair_no}")

    epoch = parse_epoch(a)

    orbital: OrbitalFields[float, int] | None

    try:
        orbital = parse_orbital_fields(a, b)
        parsed_ok, is_physical, error = True, physical_ok(orbital), None
    except ValueError as exc:
        orbital = None
        parsed_ok, is_physical, error = False, False, str(exc)

    return {
        "source_pair_no": pair_no,
        "archive_year": archive_year,
        "source_line1_no": source_line1_no,
        "source_line2_no": source_line2_no,
        "normalization_flags": normalization_flags,
        "norad_id": sat,
        "epoch_utc": epoch,
        "available_at_utc": None,
        "classification": a[7:8],
        "international_designator": a[9:17].strip(),
        "mean_motion_dot_half_rev_day2": (
            orbital["mean_motion_dot_half_rev_day2"] if orbital is not None else None
        ),
        "mean_motion_ddot_sixth_rev_day3": (
            orbital["mean_motion_ddot_sixth_rev_day3"] if orbital is not None else None
        ),
        "bstar": orbital["bstar"] if orbital is not None else None,
        "ephemeris_type": (orbital["ephemeris_type"] if orbital is not None else None),
        "element_set_number": (
            orbital["element_set_number"] if orbital is not None else None
        ),
        "inclination_deg": (
            orbital["inclination_deg"] if orbital is not None else None
        ),
        "raan_deg": orbital["raan_deg"] if orbital is not None else None,
        "eccentricity": (orbital["eccentricity"] if orbital is not None else None),
        "arg_perigee_deg": (
            orbital["arg_perigee_deg"] if orbital is not None else None
        ),
        "mean_anomaly_deg": (
            orbital["mean_anomaly_deg"] if orbital is not None else None
        ),
        "mean_motion_rev_day": (
            orbital["mean_motion_rev_day"] if orbital is not None else None
        ),
        "rev_number_at_epoch": (
            orbital["rev_number_at_epoch"] if orbital is not None else None
        ),
        "orbital_parse_ok": parsed_ok,
        "orbital_physical_ok": is_physical,
        "orbital_parse_error": error,
        "checksum_flags": flags,
        "line1": raw_a,
        "line2": b,
    }


def matches_quarantine_pattern(first: bytes, second: bytes, reason: str) -> bool:
    """Recognize only explicitly designated, observed structural anomalies."""
    a = first.removesuffix(b"\n").removesuffix(b"\r")
    b = second.removesuffix(b"\n").removesuffix(b"\r")

    if not (
        a.isascii()
        and b.isascii()
        and a.startswith(b"1 ")
        and a.endswith(b"\\")
        and not a.endswith(b"\\\\")
        and a[-2:-1].isdigit()
        and b[-1:].isdigit()
    ):
        return False

    if reason == "unexpected_two_line1_sequence":
        return (
            b.startswith(b"1 ")
            and len(a) == 70
            and len(b) == 69
            and a[2:7] == b[2:7]
            and a[:-1] != b
        )

    if not b.startswith(b"2 "):
        return False

    try:
        first_id = decode_id(a[2:7].decode("ascii"))
        second_id = decode_id(b[2:7].decode("ascii"))
    except ValueError:
        return False

    if reason == "unexpected_line2_width_70":
        return len(a) == 70 and len(b) == 70 and first_id == second_id
    if reason == "unexpected_line2_width_67":
        return len(a) == 69 and len(b) == 67 and first_id == second_id
    if reason == "catalog_id_mismatch":
        return len(a) == 70 and len(b) == 69 and first_id != second_id

    return False


def select_tle_member(archive: ZipFile, year: int) -> ZipInfo:
    """Select an unambiguous TLE member from a supported archive layout."""
    archive_filename = archive.filename
    filename = Path(archive_filename).name if archive_filename is not None else ""
    multipart = re.fullmatch(r"tle2004_[0-9]+of[0-9]+\.txt\.zip", filename) is not None

    if multipart:
        if (
            year != 2004
            or re.fullmatch(r"tle2004_[1-8]of8\.txt\.zip", filename) is None
        ):
            raise ValueError("Unsupported multipart archive identity")

        basename = filename.removesuffix(".zip")
        supported_names = {basename}
    else:
        basename = f"tle{year}.txt"
        supported_names = {basename, f"data/exports/{basename}"}

    entries = archive.infolist()

    if len(entries) != len({entry.filename for entry in entries}):
        raise ValueError("Duplicate ZIP member names")

    candidates = [entry for entry in entries if entry.filename in supported_names]

    if len(candidates) != 1:
        raise ValueError("Expected exactly one supported TLE member")

    member = candidates[0]

    allowed_metadata: set[str] = (
        {"__MACOSX/", f"__MACOSX/._{basename}"}
        if not multipart and member.filename == basename
        else set()
    )

    unexpected = [
        entry.filename
        for entry in entries
        if entry is not member and entry.filename not in allowed_metadata
    ]

    if unexpected:
        raise ValueError(f"Unexpected ZIP members: {unexpected}")

    if member.is_dir() or not 0 < member.file_size <= MAX_MEMBER_BYTES:
        raise ValueError("ZIP member is empty or too large")

    return member


def export(
    *,
    archive_path: Path,
    output_root: Path,
    year: int,
    version: str,
    expected_zip_sha256: str,
    expected_member_sha256: str,
    expected_pairs: int,
    expected_backslash_lines: int = 0,
    expected_blank_lines: int = 0,
    expected_epoch_space_lines: int = 0,
    expected_separator_lines: int = 0,
    quarantine_pair_no: int | None = None,
    quarantine_reason: str | None = None,
) -> ExportManifest:
    if not 1957 <= year <= 2056:
        raise ValueError("Year outside supported two-digit TLE epoch range")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", version):
        raise ValueError("Invalid dataset version")

    for name, digest in (
        ("zip", expected_zip_sha256),
        ("member", expected_member_sha256),
    ):
        if not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            raise ValueError(f"Invalid expected {name} SHA-256")

    if not 1 <= expected_pairs <= 2**32 - 1:
        raise ValueError("Expected pair count out of range.")

    if not 0 <= expected_backslash_lines <= expected_pairs:
        raise ValueError("Expected backslash count out of range")

    if expected_blank_lines < 0:
        raise ValueError("Expected blank line count must be nonnegative")

    if not 0 <= expected_epoch_space_lines <= expected_backslash_lines:
        raise ValueError("Expected epoch-space count out of range")

    if not 0 <= expected_separator_lines <= expected_backslash_lines:
        raise ValueError("Expected separator count out of range")

    if expected_epoch_space_lines + expected_separator_lines > expected_backslash_lines:
        raise ValueError("Combined normalization counts exceed expected backslashes")

    if quarantine_pair_no is not None and not 1 <= quarantine_pair_no <= expected_pairs:
        raise ValueError("Quarantine pair number out of range")

    if quarantine_reason is not None and quarantine_pair_no is None:
        raise ValueError("Quarantine reason requires a designated pair")

    reason = (
        "unexpected_two_line1_sequence"
        if quarantine_reason is None
        else quarantine_reason
    )
    if reason not in QUARANTINE_REASONS:
        raise ValueError("Unsupported quarantine reason")

    archive_path = archive_path.resolve(strict=True)
    if not archive_path.is_file():
        raise ValueError("Source must be a regular ZIP file.")

    before = file_signature(archive_path)
    zip_sha256 = sha256_file(archive_path)

    if zip_sha256 != expected_zip_sha256.lower():
        raise ValueError(f"ZIP SHA-256 mismatch: {zip_sha256}")
    if file_signature(archive_path) != before:
        raise ValueError("ZIP changed while hashing.")

    with ZipFile(archive_path) as archive:
        info = select_tle_member(archive, year)
        member_name = info.filename

    output_root.mkdir(parents=True, exist_ok=True)
    destination = output_root / version
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite {destination}")

    staging = Path(tempfile.mkdtemp(prefix=f".{version}-", dir=output_root))

    try:
        parquet_path = staging / "observations.parquet"
        row_count = 0
        source_pair_count = 0
        quarantine: QuarantinedPair | None = None
        physical_line_count = 0
        skipped_blank_lines = 0
        normalized_backslash_lines = 0
        normalized_epoch_space_lines = 0
        skipped_separator_lines = 0
        byte_count = 0
        missing_checksums = 0
        mismatched_checksums = 0
        parse_failures = 0
        unphysical = 0
        min_epoch = max_epoch = None

        satellite_ids: set[int] = set()
        epoch_years: Counter[int] = Counter()
        member_digest = hashlib.sha256()
        rows: list[TleRow] = []

        with (
            ZipFile(archive_path) as archive,
            archive.open(member_name) as stream,
            pq.ParquetWriter(parquet_path, SCHEMA, compression="zstd") as writer,
        ):
            while True:
                first = stream.readline(MAX_LINE_BYTES + 1)
                if not first:
                    break

                if len(first) > MAX_LINE_BYTES:
                    raise ValueError(
                        f"Orphaned/oversized TLE near pair {source_pair_count + 1}"
                    )

                physical_line_count += 1
                first_no = physical_line_count
                member_digest.update(first)
                byte_count += len(first)

                second = stream.readline(MAX_LINE_BYTES + 1)

                while second == b"\n":
                    if (
                        not first.startswith(b"1 ")
                        or skipped_blank_lines >= expected_blank_lines
                    ):
                        raise ValueError(
                            f"Unexpected blank line near pair {source_pair_count + 1}"
                        )

                    skipped_blank_lines += 1
                    physical_line_count += 1
                    member_digest.update(second)
                    byte_count += len(second)

                    second = stream.readline(MAX_LINE_BYTES + 1)

                has_inner_separator = False
                if second == b"\\\n":
                    if (
                        not first.startswith(b"1 ")
                        or not first.endswith(b"\r\\\n")
                        or physical_line_count != first_no
                        or skipped_separator_lines >= expected_separator_lines
                    ):
                        raise ValueError(
                            f"Unexpected inner separator near pair {source_pair_count + 1}"
                        )
                    has_inner_separator = True
                    skipped_separator_lines += 1
                    physical_line_count += 1
                    member_digest.update(second)
                    byte_count += len(second)
                    second = stream.readline(MAX_LINE_BYTES + 1)

                if not second or len(second) > MAX_LINE_BYTES:
                    raise ValueError(
                        f"Orphaned/oversized TLE near pair {source_pair_count + 1}"
                    )

                physical_line_count += 1
                member_digest.update(second)
                byte_count += len(second)

                source_pair_count += 1

                if source_pair_count > expected_pairs:
                    raise ValueError("More source pairs than expected")

                if source_pair_count == quarantine_pair_no:
                    if (
                        physical_line_count != first_no + 1
                        or not matches_quarantine_pattern(first, second, reason)
                    ):
                        raise ValueError(
                            f"Designated quarantine pair {source_pair_count} does not match the expected structural anomaly"
                        )

                    quarantine = {
                        "archive_year": year,
                        "source_archive_sha256": zip_sha256,
                        "source_member_sha256": expected_member_sha256.lower(),
                        "source_pair_no": source_pair_count,
                        "source_line1_no": first_no,
                        "source_line2_no": physical_line_count,
                        "reason": reason,
                        "first_line_hex": first.hex(),
                        "second_line_hex": second.hex(),
                    }
                    continue

                row = parse_pair(
                    first,
                    second,
                    source_pair_count,
                    archive_year=year,
                    source_line1_no=first_no,
                    source_line2_no=physical_line_count,
                    allow_line1_backslash=expected_backslash_lines > 0,
                    allow_epoch_space=expected_epoch_space_lines > 0,
                    has_inner_separator=has_inner_separator,
                )

                row_count += 1

                normalized_backslash_lines += int(
                    bool(row["normalization_flags"] & NORMALIZED_LINE1_BACKSLASH)
                )

                if normalized_backslash_lines > expected_backslash_lines:
                    raise ValueError("More line-1 backslashes than expected")

                normalized_epoch_space_lines += int(
                    bool(row["normalization_flags"] & NORMALIZED_EPOCH_SPACE)
                )
                if normalized_epoch_space_lines > expected_epoch_space_lines:
                    raise ValueError("More epoch-space lines than expected")

                flags = row["checksum_flags"]
                missing_checksums += int(bool(flags & 1)) + int(bool(flags & 2))
                mismatched_checksums += int(bool(flags & 4)) + int(bool(flags & 8))
                parse_failures += not row["orbital_parse_ok"]
                unphysical += row["orbital_parse_ok"] and not row["orbital_physical_ok"]

                satellite_ids.add(row["norad_id"])
                epoch = row["epoch_utc"]
                epoch_years[epoch.year] += 1

                min_epoch = (
                    epoch if min_epoch is None or epoch < min_epoch else min_epoch
                )
                max_epoch = (
                    epoch if max_epoch is None or epoch > max_epoch else max_epoch
                )

                rows.append(row)

                if len(rows) >= BATCH_SIZE:
                    writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))
                    rows.clear()

                if source_pair_count % 1_000_000 == 0:
                    print(
                        f"Processed {source_pair_count:,} source TLE pairs",
                        file=sys.stderr,
                    )

            if rows:
                writer.write_table(pa.Table.from_pylist(rows, schema=SCHEMA))

        actual_member_sha256 = member_digest.hexdigest()

        if actual_member_sha256 != expected_member_sha256.lower():
            raise ValueError(f"Member SHA-256 mismatch: {actual_member_sha256}")

        if byte_count != info.file_size:
            raise ValueError(
                f"ZIP member size mismatch: {byte_count} != {info.file_size}"
            )

        if source_pair_count != expected_pairs:
            raise ValueError(
                f"Pair count mismatch: {source_pair_count} != {expected_pairs}"
            )

        quarantined_pair_count = int(quarantine is not None)

        if quarantined_pair_count != int(quarantine_pair_no is not None):
            raise ValueError("Quarantine count mismatch")

        if row_count + quarantined_pair_count != source_pair_count:
            raise ValueError("Source pair accounting mismatch")

        if skipped_blank_lines != expected_blank_lines:
            raise ValueError("Blank line count mismatch")

        if normalized_backslash_lines != expected_backslash_lines:
            raise ValueError("Line-1 backslash count mismatch")

        if normalized_epoch_space_lines != expected_epoch_space_lines:
            raise ValueError("Epoch-space line count mismatch")

        if skipped_separator_lines != expected_separator_lines:
            raise ValueError("Separator line count mismatch")

        if physical_line_count != (
            2 * source_pair_count + skipped_blank_lines + skipped_separator_lines
        ):
            raise ValueError("Physical line count mismatch")

        if min_epoch is None or max_epoch is None:
            raise ValueError("No valid TLE epochs found")

        if file_signature(archive_path) != before:
            raise ValueError("ZIP source changed during conversion")

        if pq.read_metadata(parquet_path).num_rows != row_count:  # pyright: ignore[reportUnknownMemberType]
            raise ValueError("Parquet row count mismatch")

        quarantine_file: str | None = None
        quarantine_sha256: str | None = None

        if quarantine is not None:
            quarantine_file = "quarantine.json"
            quarantine_path = staging / quarantine_file

            _ = quarantine_path.write_text(
                json.dumps(quarantine, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )

            quarantine_sha256 = sha256_file(quarantine_path)

        manifest: ExportManifest = {
            "dataset": "space_track_tle",
            "version": version,
            "exported_at_utc": datetime.now(UTC).isoformat(),
            "source": "Space-Track annual GP-history 2LE ZIP",
            "archive_year": year,
            "source_archive": archive_path.name,
            "source_archive_sha256": zip_sha256,
            "source_archive_bytes": before[2],
            "source_member": member_name,
            "source_member_sha256": actual_member_sha256,
            "source_member_bytes": byte_count,
            "source_member_zip_crc32": f"{info.CRC:08x}",
            "row_count": row_count,
            "source_pair_count": source_pair_count,
            "quarantined_pair_count": quarantined_pair_count,
            "quarantine_file": quarantine_file,
            "quarantine_sha256": quarantine_sha256,
            "physical_line_count": physical_line_count,
            "skipped_blank_lines": skipped_blank_lines,
            "normalized_backslash_lines": normalized_backslash_lines,
            "normalized_epoch_space_lines": normalized_epoch_space_lines,
            "skipped_separator_lines": skipped_separator_lines,
            "unique_norad_ids": len(satellite_ids),
            "earliest_epoch_utc": min_epoch.isoformat(),
            "latest_epoch_utc": max_epoch.isoformat(),
            "epoch_year_counts": {str(k): v for k, v in sorted(epoch_years.items())},
            "missing_checksum_lines": missing_checksums,
            "mismatched_checksum_lines": mismatched_checksums,
            "valid_checksum_lines": (
                2 * row_count - missing_checksums - mismatched_checksums
            ),
            "orbital_parse_failures": parse_failures,
            "orbital_physical_warnings": unphysical,
            "availability_policy": "Publication time unknown; TLE epoch is not availability time",
            "validation": (
                "ZIP SHA-256 and member SHA-256, ZIP CRC, fixed-width TLE "
                "pairs, expected normalization counts, catalog ID and epoch, "
                "checksums and orbital field flags for exported observations, "
                "source pair accounting, explicitly designated quarantine, "
                "Parquet row count"
            ),
            "parquet_sha256": sha256_file(parquet_path),
            "exporter_script_sha256": sha256_file(Path(__file__)),
        }

        _ = (staging / "manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

        if destination.exists():
            raise FileExistsError(f"Refusing to overwrite {destination}")

        staging.chmod(0o750)
        _ = staging.rename(destination)
        return manifest

    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


class ExportArguments(TypedDict):
    archive: Path
    output_root: Path
    year: int
    version: str
    expected_zip_sha256: str
    expected_member_sha256: str
    expected_pairs: int
    expected_backslash_lines: int
    expected_blank_lines: int
    expected_epoch_space_lines: int
    expected_separator_lines: int
    quarantine_pair_no: int | None
    quarantine_reason: str | None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)

    _ = parser.add_argument("--archive", type=Path, required=True)
    _ = parser.add_argument(
        "--output-root", type=Path, default=Path("/exports/orbital")
    )
    _ = parser.add_argument("--year", type=int, required=True)
    _ = parser.add_argument("--version", required=True)
    _ = parser.add_argument("--expected-zip-sha256", required=True)
    _ = parser.add_argument("--expected-member-sha256", required=True)
    _ = parser.add_argument("--expected-pairs", type=int, required=True)
    _ = parser.add_argument("--expected-backslash-lines", type=int, default=0)
    _ = parser.add_argument("--expected-blank-lines", type=int, default=0)
    _ = parser.add_argument("--expected-epoch-space-lines", type=int, default=0)
    _ = parser.add_argument("--expected-separator-lines", type=int, default=0)
    _ = parser.add_argument("--quarantine-pair-no", type=int, default=None)
    _ = parser.add_argument("--quarantine-reason", choices=QUARANTINE_REASONS)

    args = cast(ExportArguments, cast(object, vars(parser.parse_args())))

    manifest = export(
        archive_path=args["archive"],
        output_root=args["output_root"],
        year=args["year"],
        version=args["version"],
        expected_zip_sha256=args["expected_zip_sha256"],
        expected_member_sha256=args["expected_member_sha256"],
        expected_pairs=args["expected_pairs"],
        expected_backslash_lines=args["expected_backslash_lines"],
        expected_blank_lines=args["expected_blank_lines"],
        expected_epoch_space_lines=args["expected_epoch_space_lines"],
        expected_separator_lines=args["expected_separator_lines"],
        quarantine_pair_no=args["quarantine_pair_no"],
        quarantine_reason=args["quarantine_reason"],
    )

    print(json.dumps(manifest, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
