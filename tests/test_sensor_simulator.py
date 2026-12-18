"""Unit tests for the simulated environmental sensor module."""

from datetime import datetime, timedelta, timezone
import pytest

from air_quality.sensor_simulator import (
    DATA_SOURCE_LABEL,
    SENSOR_RANGES,
    generate_multiple_readings,
    generate_sensor_reading,
)

SENSOR_FIELDS = ("pm25", "pm10", "co", "co2", "temperature", "humidity")
EXPECTED_KEYS = {"timestamp", "data_source", *SENSOR_FIELDS}


def _extract_sensor_values(reading: dict) -> dict:
    """Return only the six numeric sensor measurements for seed comparisons."""
    return {field: reading[field] for field in SENSOR_FIELDS}


def test_generate_single_reading_structure():
    """A single reading is generated with all expected keys and numeric values."""
    reading = generate_sensor_reading(seed=42)

    assert isinstance(reading, dict)
    assert set(reading.keys()) == EXPECTED_KEYS
    for field in SENSOR_FIELDS:
        assert isinstance(reading[field], float)


def test_generate_multiple_readings_count_and_structure():
    """Multiple readings are returned as a list with consistent dictionary keys."""
    readings = generate_multiple_readings(count=5, seed=101)

    assert isinstance(readings, list)
    assert len(readings) == 5
    for reading in readings:
        assert set(reading.keys()) == EXPECTED_KEYS


def test_all_values_within_specified_ranges():
    """All six simulated parameters stay strictly within their configured bounds."""
    readings = generate_multiple_readings(count=200, seed=7)

    for reading in readings:
        for field, bounds in SENSOR_RANGES.items():
            assert bounds["min"] <= reading[field] <= bounds["max"], (
                f"{field}={reading[field]} outside [{bounds['min']}, {bounds['max']}]"
            )


def test_pm10_always_greater_than_or_equal_to_pm25():
    """PM10 must always be greater than or equal to PM2.5 across many samples."""
    readings = generate_multiple_readings(count=250, seed=12345)

    for reading in readings:
        assert reading["pm10"] >= reading["pm25"]


def test_data_source_is_always_simulated():
    """Every single and batch reading must explicitly mark data_source='simulated'."""
    single = generate_sensor_reading(seed=1)
    assert single["data_source"] == DATA_SOURCE_LABEL == "simulated"

    batch = generate_multiple_readings(count=10, seed=2)
    for reading in batch:
        assert reading["data_source"] == "simulated"


def test_timestamps_are_valid_iso8601_utc():
    """Generated timestamps parse as timezone-aware UTC ISO 8601 datetimes."""
    readings = generate_multiple_readings(count=4, seed=99, interval_seconds=30)

    parsed_times = []
    for reading in readings:
        ts_str = reading["timestamp"]
        assert isinstance(ts_str, str)
        parsed = datetime.fromisoformat(ts_str)
        assert parsed.tzinfo is not None
        assert parsed.utcoffset() == timedelta(0)
        parsed_times.append(parsed)

    # Consecutive readings should be spaced by the requested interval.
    for prev, curr in zip(parsed_times, parsed_times[1:]):
        assert curr - prev == timedelta(seconds=30)


def test_same_seed_produces_reproducible_sensor_values():
    """Using the same seed reproduces identical sensor values independently of clock time."""
    first_single = generate_sensor_reading(seed=2026)
    second_single = generate_sensor_reading(seed=2026)
    assert _extract_sensor_values(first_single) == _extract_sensor_values(second_single)

    fixed_start = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    first_batch = generate_multiple_readings(count=5, seed=2026, start_time=fixed_start)
    second_batch = generate_multiple_readings(count=5, seed=2026, start_time=fixed_start)
    assert first_batch == second_batch


def test_different_seeds_produce_different_readings():
    """Different random seeds produce distinct simulated sensor values."""
    reading_a = generate_sensor_reading(seed=10)
    reading_b = generate_sensor_reading(seed=20)
    assert _extract_sensor_values(reading_a) != _extract_sensor_values(reading_b)


@pytest.mark.parametrize("bad_count", [0, -1, -100, 2.5, "5", True, None])
def test_invalid_count_raises_value_error(bad_count):
    """Non-positive or non-integer counts raise ValueError."""
    with pytest.raises(ValueError, match="count"):
        generate_multiple_readings(count=bad_count)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_seed", ["42", 3.14, True, [1]])
def test_invalid_seed_raises_value_error(bad_seed):
    """Non-integer seeds (including booleans) raise ValueError."""
    with pytest.raises(ValueError, match="seed"):
        generate_sensor_reading(seed=bad_seed)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="seed"):
        generate_multiple_readings(count=2, seed=bad_seed)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_interval", [-1, -0.5, "60", True])
def test_invalid_interval_raises_value_error(bad_interval):
    """Negative or non-numeric interval_seconds raise ValueError."""
    with pytest.raises(ValueError, match="interval_seconds"):
        generate_multiple_readings(count=2, interval_seconds=bad_interval)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_time", ["2026-01-01T00:00:00Z", 1234567890, []])
def test_invalid_timestamp_raises_value_error(bad_time):
    """Non-datetime timestamp or start_time values raise ValueError."""
    with pytest.raises(ValueError, match="timestamp"):
        generate_sensor_reading(timestamp=bad_time)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="start_time"):
        generate_multiple_readings(count=2, start_time=bad_time)  # type: ignore[arg-type]
