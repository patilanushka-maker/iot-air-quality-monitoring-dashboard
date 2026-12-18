"""Unit tests for safe local CSV storage and retrieval in data_manager.py."""

import csv
import importlib
import os
from pathlib import Path
import pytest

from air_quality import data_manager
from air_quality.data_manager import (
    CSV_COLUMNS,
    DEFAULT_DATA_FILE,
    load_sensor_readings,
    save_sensor_reading,
)
from air_quality.data_processor import readings_to_dataframe


def _make_record(timestamp: str = "2026-01-01T12:00:00+00:00", **overrides) -> dict:
    """Create a predictable valid simulated sensor record."""
    record = {
        "timestamp": timestamp,
        "data_source": "simulated",
        "pm25": 25.0,
        "pm10": 50.0,
        "co": 1.5,
        "co2": 520.0,
        "temperature": 24.5,
        "humidity": 55.0,
    }
    record.update(overrides)
    return record


def test_save_and_load_single_valid_reading(tmp_path: Path):
    """Saving a valid reading creates a CSV with the exact column order and reloads cleanly."""
    csv_path = tmp_path / "readings.csv"
    record = _make_record()

    saved = save_sensor_reading(record, file_path=csv_path)
    assert saved is True
    assert csv_path.exists()

    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        header = next(csv.reader(handle))
    assert tuple(header) == CSV_COLUMNS

    loaded = load_sensor_readings(file_path=csv_path)
    assert len(loaded) == 1
    assert loaded[0]["timestamp"] == record["timestamp"]
    assert loaded[0]["pm25"] == 25.0
    assert loaded[0]["data_source"] == "simulated"

    # Loaded records must remain compatible with data_processor.
    df = readings_to_dataframe(loaded)
    assert len(df) == 1


def test_save_creates_missing_parent_directory(tmp_path: Path):
    """Saving to a nested non-existent directory creates parent directories automatically."""
    nested_csv = tmp_path / "nested" / "history" / "readings.csv"
    assert not nested_csv.parent.exists()

    saved = save_sensor_reading(_make_record(), file_path=nested_csv)
    assert saved is True
    assert nested_csv.exists()


def test_save_multiple_readings_preserves_existing_records(tmp_path: Path):
    """Multiple sequential saves preserve all previously stored records."""
    csv_path = tmp_path / "history.csv"
    r1 = _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=10.0, pm10=20.0)
    r2 = _make_record(timestamp="2026-01-01T12:01:00+00:00", pm25=20.0, pm10=40.0)
    r3 = _make_record(timestamp="2026-01-01T12:02:00+00:00", pm25=30.0, pm10=60.0)

    assert save_sensor_reading(r1, file_path=csv_path) is True
    assert save_sensor_reading(r2, file_path=csv_path) is True
    assert save_sensor_reading(r3, file_path=csv_path) is True

    loaded = load_sensor_readings(file_path=csv_path)
    assert len(loaded) == 3
    assert [r["pm25"] for r in loaded] == [10.0, 20.0, 30.0]


def test_identical_duplicate_record_is_not_appended_twice(tmp_path: Path):
    """Saving an identical record returns False and does not duplicate the row."""
    csv_path = tmp_path / "dedup.csv"
    record = _make_record()

    assert save_sensor_reading(record, file_path=csv_path) is True
    assert save_sensor_reading(record, file_path=csv_path) is False

    loaded = load_sensor_readings(file_path=csv_path)
    assert len(loaded) == 1


def test_conflicting_record_same_timestamp_raises_error_and_preserves_file(tmp_path: Path):
    """A different reading with an existing timestamp raises ValueError without modifying history."""
    csv_path = tmp_path / "conflict.csv"
    original = _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=25.0, pm10=50.0)
    conflicting = _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=99.0, pm10=120.0)

    save_sensor_reading(original, file_path=csv_path)

    with pytest.raises(ValueError, match="Conflicting sensor reading"):
        save_sensor_reading(conflicting, file_path=csv_path)

    loaded = load_sensor_readings(file_path=csv_path)
    assert len(loaded) == 1
    assert loaded[0]["pm25"] == 25.0


def test_invalid_sensor_reading_rejected_before_saving(tmp_path: Path):
    """Invalid readings raise ValueError and do not create a CSV file."""
    csv_path = tmp_path / "invalid.csv"
    bad_record = _make_record(pm25=-5.0)

    with pytest.raises(ValueError):
        save_sensor_reading(bad_record, file_path=csv_path)

    assert not csv_path.exists()


def test_load_missing_and_empty_csv_files_safely(tmp_path: Path):
    """Missing, 0-byte, and whitespace-only CSV files return empty lists."""
    missing = tmp_path / "does_not_exist.csv"
    assert load_sensor_readings(file_path=missing) == []

    empty_file = tmp_path / "empty.csv"
    empty_file.write_text("", encoding="utf-8")
    assert load_sensor_readings(file_path=empty_file) == []

    whitespace_file = tmp_path / "whitespace.csv"
    whitespace_file.write_text("   \n\n  ", encoding="utf-8")
    assert load_sensor_readings(file_path=whitespace_file) == []


@pytest.mark.parametrize(
    ("content", "match_text"),
    [
        ("wrong,header,columns\n1,2,3\n", "Malformed CSV header"),
        (
            "timestamp,pm25,pm10,co,co2,temperature,humidity,data_source\n"
            "2026-01-01T12:00:00+00:00,25.0,50.0\n",
            "column count",
        ),
        (
            "timestamp,pm25,pm10,co,co2,temperature,humidity,data_source\n"
            "2026-01-01T12:00:00+00:00,not_a_number,50.0,1.5,520.0,24.5,55.0,simulated\n",
            "not a valid number",
        ),
        (
            "timestamp,pm25,pm10,co,co2,temperature,humidity,data_source\n"
            "2026-01-01T12:00:00+00:00,80.0,40.0,1.5,520.0,24.5,55.0,simulated\n",
            "pm10",
        ),
        (
            "timestamp,pm25,pm10,co,co2,temperature,humidity,data_source\n"
            "2026-01-01T12:00:00+00:00,25.0,50.0,1.5,520.0,24.5,55.0,real_sensor\n",
            "data_source",
        ),
    ],
)
def test_load_rejects_malformed_or_invalid_csv_content(
    tmp_path: Path, content: str, match_text: str
):
    """Malformed headers, truncated rows, and invalid stored values raise ValueError."""
    bad_csv = tmp_path / "malformed.csv"
    bad_csv.write_text(content, encoding="utf-8")

    with pytest.raises(ValueError, match=match_text):
        load_sensor_readings(file_path=bad_csv)


def test_chronological_order_preserved(tmp_path: Path):
    """Records saved out of chronological order are stored and loaded sorted by timestamp."""
    csv_path = tmp_path / "chrono.csv"
    t3 = _make_record(timestamp="2026-01-01T12:05:00+00:00", pm25=30.0, pm10=60.0)
    t1 = _make_record(timestamp="2026-01-01T12:00:00+00:00", pm25=10.0, pm10=20.0)
    t2 = _make_record(timestamp="2026-01-01T12:02:00+00:00", pm25=20.0, pm10=40.0)

    save_sensor_reading(t3, file_path=csv_path)
    save_sensor_reading(t1, file_path=csv_path)
    save_sensor_reading(t2, file_path=csv_path)

    loaded = load_sensor_readings(file_path=csv_path)
    assert [r["timestamp"] for r in loaded] == [
        "2026-01-01T12:00:00+00:00",
        "2026-01-01T12:02:00+00:00",
        "2026-01-01T12:05:00+00:00",
    ]


def test_temp_files_cleaned_up_on_success_and_failure(tmp_path: Path, monkeypatch):
    """Temporary files are removed after successful writes and after replace failures."""
    csv_path = tmp_path / "atomic.csv"
    save_sensor_reading(_make_record(), file_path=csv_path)

    # Only the target CSV should exist in tmp_path after success.
    assert [p.name for p in tmp_path.iterdir()] == ["atomic.csv"]

    # Simulate an OS failure during atomic replacement.
    def _failing_replace(src, dst):
        raise OSError("Simulated atomic replace failure")

    monkeypatch.setattr(os, "replace", _failing_replace)

    with pytest.raises(OSError, match="Simulated atomic replace failure"):
        save_sensor_reading(
            _make_record(timestamp="2026-01-01T12:05:00+00:00"), file_path=csv_path
        )

    # Temp file must have been cleaned up and original file preserved.
    assert [p.name for p in tmp_path.iterdir()] == ["atomic.csv"]
    loaded = load_sensor_readings(file_path=csv_path)
    assert len(loaded) == 1


def test_importing_modules_does_not_create_or_modify_default_csv():
    """Reloading data_manager and package modules does not auto-generate or save CSV data."""
    existed_before = DEFAULT_DATA_FILE.exists()
    size_before = DEFAULT_DATA_FILE.stat().st_size if existed_before else None

    importlib.reload(data_manager)

    assert DEFAULT_DATA_FILE.exists() == existed_before
    if existed_before:
        assert DEFAULT_DATA_FILE.stat().st_size == size_before
