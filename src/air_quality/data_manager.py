"""Safe local CSV storage and retrieval for validated simulated sensor readings.

This module persists validated synthetic sensor readings to a local CSV file
inside the project's ``data/`` directory (or a custom path for testing) using
Python's standard library. Writes use a temporary file and atomic replacement
to protect existing historical records from corruption.

Important:
    All records stored and loaded by this module are software-simulated
    synthetic readings (``data_source="simulated"``), not real physical
    sensor measurements.
"""

from __future__ import annotations

from collections.abc import Mapping
import csv
from datetime import datetime
import os
from pathlib import Path
import tempfile
from typing import Any, Optional

from air_quality.data_processor import SENSOR_FIELDS, validate_sensor_record

CSV_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "pm25",
    "pm10",
    "co",
    "co2",
    "temperature",
    "humidity",
    "data_source",
)

# Default storage path inside the project's data/ directory.
# Importing this module does not create or modify any files or directories.
DEFAULT_DATA_FILE: Path = (
    Path(__file__).resolve().parents[2] / "data" / "simulated_readings.csv"
)


def _resolve_path(file_path: Optional[str | Path]) -> Path:
    """Resolve an optional custom path or fall back to DEFAULT_DATA_FILE."""
    if file_path is None:
        return DEFAULT_DATA_FILE
    if isinstance(file_path, (str, Path)):
        resolved = Path(file_path)
        if not str(resolved).strip():
            raise ValueError("file_path must not be empty.")
        return resolved
    raise ValueError(
        f"file_path must be a string, Path, or None, got {type(file_path).__name__}."
    )


def _parse_timestamp_key(record: Mapping[str, Any]) -> datetime:
    """Parse a validated record's ISO 8601 timestamp for chronological sorting."""
    return datetime.fromisoformat(record["timestamp"])


def _records_have_same_values(
    first: Mapping[str, Any], second: Mapping[str, Any]
) -> bool:
    """Return True if two validated records have identical sensor values and data_source."""
    if first["data_source"] != second["data_source"]:
        return False
    return all(first[field] == second[field] for field in SENSOR_FIELDS)


def load_sensor_readings(
    file_path: Optional[str | Path] = None,
) -> list[dict[str, Any]]:
    """Load and validate historical simulated sensor readings from a CSV file.

    Returns an empty list if the CSV file does not exist or is empty. Every
    stored row is strictly validated; malformed rows or invalid values raise
    a clear ``ValueError`` instead of being silently discarded.

    Args:
        file_path: Optional custom CSV path. Defaults to
            ``<project_root>/data/simulated_readings.csv``.

    Returns:
        A chronologically sorted list of validated sensor reading dictionaries
        compatible with ``air_quality.data_processor``.

    Raises:
        ValueError: If the CSV header is invalid, any row is malformed, or any
            stored record fails ``validate_sensor_record()``.
    """
    target_path = _resolve_path(file_path)
    if not target_path.exists():
        return []

    if target_path.stat().st_size == 0:
        return []

    records: list[dict[str, Any]] = []
    with target_path.open("r", encoding="utf-8", newline="") as handle:
        # Handle files containing only whitespace/newlines safely.
        content_preview = handle.read()
        if not content_preview.strip():
            return []
        handle.seek(0)

        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            return []

        if tuple(reader.fieldnames) != CSV_COLUMNS:
            raise ValueError(
                f"Malformed CSV header in '{target_path}': expected {list(CSV_COLUMNS)}, "
                f"got {list(reader.fieldnames)}."
            )

        for line_number, raw_row in enumerate(reader, start=2):
            if None in raw_row or any(value is None for value in raw_row.values()):
                raise ValueError(
                    f"Malformed CSV row at line {line_number}: column count does not match header."
                )

            parsed_row: dict[str, Any] = {
                "timestamp": raw_row["timestamp"],
                "data_source": raw_row["data_source"],
            }
            for field in SENSOR_FIELDS:
                raw_val = raw_row[field]
                try:
                    parsed_row[field] = float(raw_val)
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"Malformed CSV row at line {line_number}: field '{field}' "
                        f"is not a valid number ({raw_val!r})."
                    ) from exc

            try:
                validated = validate_sensor_record(parsed_row)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid stored record at line {line_number}: {exc}"
                ) from exc

            records.append(validated)

    records.sort(key=_parse_timestamp_key)
    return records


def save_sensor_reading(
    record: Mapping[str, Any],
    file_path: Optional[str | Path] = None,
) -> bool:
    """Validate and safely save a simulated sensor reading to a CSV file.

    Safeguards:
        - Validates ``record`` with ``validate_sensor_record()`` before saving.
        - Preserves all existing historical records.
        - Skips identical duplicate records (returns ``False``).
        - Rejects conflicting readings that share an existing timestamp but
          have different sensor values (raises ``ValueError``).
        - Writes to a temporary file and atomically replaces the target CSV,
          cleaning up temporary files on success or failure.

    Args:
        record: Simulated sensor reading dictionary to validate and persist.
        file_path: Optional custom CSV path. Defaults to
            ``<project_root>/data/simulated_readings.csv``.

    Returns:
        ``True`` if the reading was newly saved; ``False`` if an identical
        duplicate record already existed and was skipped.

    Raises:
        ValueError: If ``record`` is invalid, ``file_path`` is invalid, an
            existing CSV file is malformed, or a record with the same timestamp
            exists with different sensor values.
    """
    validated = validate_sensor_record(record)
    target_path = _resolve_path(file_path)

    existing_records = load_sensor_readings(target_path) if target_path.exists() else []

    new_ts = _parse_timestamp_key(validated)
    for existing in existing_records:
        if _parse_timestamp_key(existing) == new_ts:
            if _records_have_same_values(existing, validated):
                return False
            raise ValueError(
                f"Conflicting sensor reading for timestamp {validated['timestamp']!r}: "
                "an existing record with this timestamp has different sensor values."
            )

    updated_records = [*existing_records, validated]
    updated_records.sort(key=_parse_timestamp_key)

    target_path.parent.mkdir(parents=True, exist_ok=True)

    temp_path: Optional[Path] = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=target_path.parent,
            prefix=".tmp_sensor_readings_",
            suffix=".csv",
            delete=False,
        ) as tmp_file:
            temp_path = Path(tmp_file.name)
            writer = csv.DictWriter(tmp_file, fieldnames=list(CSV_COLUMNS))
            writer.writeheader()
            for item in updated_records:
                writer.writerow({col: item[col] for col in CSV_COLUMNS})

        os.replace(temp_path, target_path)
        temp_path = None
    finally:
        if temp_path is not None and temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

    return True
