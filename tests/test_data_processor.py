"""Unit tests for data validation, DataFrame conversion, and summary statistics."""

import copy
import math
import pandas as pd
import pytest

from air_quality.data_processor import (
    REQUIRED_COLUMNS,
    SENSOR_FIELDS,
    compute_summary_statistics,
    readings_to_dataframe,
    validate_sensor_record,
    validate_sensor_records,
)


def _make_valid_record(**overrides) -> dict:
    """Create a small, predictable valid simulated sensor record."""
    record = {
        "timestamp": "2026-01-01T12:00:00+00:00",
        "data_source": "simulated",
        "pm25": 20.0,
        "pm10": 40.0,
        "co": 2.0,
        "co2": 500.0,
        "temperature": 25.0,
        "humidity": 50.0,
    }
    record.update(overrides)
    return record


def test_valid_record_accepted():
    """A valid simulated record passes validation and preserves values."""
    record = _make_valid_record(pm25=10, pm10=10)
    validated = validate_sensor_record(record)

    assert tuple(validated.keys()) == REQUIRED_COLUMNS
    assert validated["timestamp"] == "2026-01-01T12:00:00+00:00"
    assert validated["data_source"] == "simulated"
    assert validated["pm25"] == 10.0
    assert validated["pm10"] == 10.0


@pytest.mark.parametrize("missing_field", REQUIRED_COLUMNS)
def test_missing_required_field_rejected(missing_field):
    """Omitting any required field raises a ValueError naming the field."""
    record = _make_valid_record()
    del record[missing_field]

    with pytest.raises(ValueError, match=missing_field):
        validate_sensor_record(record)


def test_unexpected_field_rejected():
    """Extra unknown fields are rejected with a clear ValueError."""
    record = _make_valid_record(extra_sensor=123.4)

    with pytest.raises(ValueError, match="Unexpected field"):
        validate_sensor_record(record)


def test_non_mapping_record_rejected():
    """Passing a non-dictionary record raises ValueError."""
    with pytest.raises(ValueError, match="mapping"):
        validate_sensor_record(["not", "a", "dict"])  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_value", ["25.0", None, True, False, [10], {"v": 1}])
def test_invalid_numeric_values_rejected(bad_value):
    """Non-numeric and boolean sensor values raise ValueError."""
    record = _make_valid_record(co=bad_value)

    with pytest.raises(ValueError, match="co"):
        validate_sensor_record(record)


@pytest.mark.parametrize("non_finite", [float("nan"), float("inf"), float("-inf")])
def test_nan_and_infinite_values_rejected(non_finite):
    """NaN and infinite numeric values raise ValueError."""
    record = _make_valid_record(temperature=non_finite)

    with pytest.raises(ValueError, match="finite"):
        validate_sensor_record(record)


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("pm25", -0.1),
        ("pm25", 300.1),
        ("pm10", -1.0),
        ("pm10", 500.5),
        ("co", -0.5),
        ("co", 50.1),
        ("co2", 349.9),
        ("co2", 2500.1),
        ("temperature", 9.9),
        ("temperature", 45.1),
        ("humidity", 14.9),
        ("humidity", 95.1),
    ],
)
def test_out_of_range_values_rejected(field, bad_value):
    """Values outside SENSOR_RANGES raise ValueError naming the field."""
    overrides = {field: bad_value}
    if field == "pm25" and bad_value > 40.0:
        overrides["pm10"] = 500.0
    record = _make_valid_record(**overrides)

    with pytest.raises(ValueError, match=field):
        validate_sensor_record(record)


def test_pm10_lower_than_pm25_rejected():
    """A record with pm10 < pm25 raises ValueError."""
    record = _make_valid_record(pm25=80.0, pm10=50.0)

    with pytest.raises(ValueError, match="pm10"):
        validate_sensor_record(record)


@pytest.mark.parametrize("bad_source", ["real", "esp32", "", None, 123])
def test_invalid_data_source_rejected(bad_source):
    """Any data_source other than 'simulated' raises ValueError."""
    record = _make_valid_record(data_source=bad_source)

    with pytest.raises(ValueError, match="data_source"):
        validate_sensor_record(record)


@pytest.mark.parametrize(
    "bad_timestamp",
    [
        "",
        "   ",
        "not-a-timestamp",
        "2026-01-01 12:00:00",  # missing timezone
        "2026-01-01T12:00:00",  # missing timezone
        1700000000,
        None,
    ],
)
def test_invalid_timestamps_rejected(bad_timestamp):
    """Invalid or timezone-naive timestamps raise ValueError."""
    record = _make_valid_record(timestamp=bad_timestamp)

    with pytest.raises(ValueError, match="timestamp"):
        validate_sensor_record(record)


def test_empty_input_handled_safely():
    """Empty collections return an empty list, empty DataFrame with schema, and None stats."""
    assert validate_sensor_records([]) == []

    df = readings_to_dataframe([])
    assert isinstance(df, pd.DataFrame)
    assert df.empty
    assert tuple(df.columns) == REQUIRED_COLUMNS

    stats = compute_summary_statistics([])
    assert tuple(stats.keys()) == SENSOR_FIELDS
    for field in SENSOR_FIELDS:
        assert stats[field] == {
            "count": 0,
            "mean": None,
            "min": None,
            "max": None,
            "std": None,
        }


def test_multiple_valid_records_and_dataframe_consistency():
    """Multiple valid records convert into a DataFrame with exact columns and values."""
    records = [
        _make_valid_record(
            timestamp="2026-01-01T12:00:00+00:00",
            pm25=10.0,
            pm10=20.0,
            co=1.0,
            co2=400.0,
            temperature=20.0,
            humidity=40.0,
        ),
        _make_valid_record(
            timestamp="2026-01-01T12:01:00+00:00",
            pm25=30.0,
            pm10=60.0,
            co=3.0,
            co2=800.0,
            temperature=30.0,
            humidity=60.0,
        ),
    ]

    df = readings_to_dataframe(records)
    assert len(df) == 2
    assert tuple(df.columns) == REQUIRED_COLUMNS
    assert list(df["timestamp"]) == [
        "2026-01-01T12:00:00+00:00",
        "2026-01-01T12:01:00+00:00",
    ]
    assert list(df["data_source"]) == ["simulated", "simulated"]
    for field in SENSOR_FIELDS:
        assert df[field].dtype == "float64"


def test_summary_statistics_correctness():
    """Summary statistics match exact expected count, mean, min, max, and std."""
    records = [
        _make_valid_record(
            timestamp="2026-01-01T12:00:00+00:00",
            pm25=10.0,
            pm10=20.0,
            co=1.0,
            co2=400.0,
            temperature=20.0,
            humidity=40.0,
        ),
        _make_valid_record(
            timestamp="2026-01-01T12:01:00+00:00",
            pm25=20.0,
            pm10=40.0,
            co=2.0,
            co2=600.0,
            temperature=25.0,
            humidity=50.0,
        ),
        _make_valid_record(
            timestamp="2026-01-01T12:02:00+00:00",
            pm25=30.0,
            pm10=60.0,
            co=3.0,
            co2=800.0,
            temperature=30.0,
            humidity=60.0,
        ),
    ]

    df = readings_to_dataframe(records)
    stats_from_df = compute_summary_statistics(df)
    stats_from_records = compute_summary_statistics(records)
    assert stats_from_df == stats_from_records

    # For [10, 20, 30]: mean=20, min=10, max=30, population std = sqrt(200/3)
    expected_pm25_std = math.sqrt(200.0 / 3.0)
    assert stats_from_df["pm25"]["count"] == 3
    assert stats_from_df["pm25"]["mean"] == pytest.approx(20.0)
    assert stats_from_df["pm25"]["min"] == pytest.approx(10.0)
    assert stats_from_df["pm25"]["max"] == pytest.approx(30.0)
    assert stats_from_df["pm25"]["std"] == pytest.approx(expected_pm25_std)

    # For [400, 600, 800]: mean=600, min=400, max=800, population std = sqrt(80000/3)
    assert stats_from_df["co2"]["mean"] == pytest.approx(600.0)
    assert stats_from_df["co2"]["min"] == pytest.approx(400.0)
    assert stats_from_df["co2"]["max"] == pytest.approx(800.0)
    assert stats_from_df["co2"]["std"] == pytest.approx(math.sqrt(80000.0 / 3.0))


def test_original_input_records_not_modified():
    """Validation, DataFrame conversion, and summary stats never mutate caller inputs."""
    original = [
        _make_valid_record(pm25=15, pm10=30, co=1, co2=450, temperature=22, humidity=48),
        _make_valid_record(
            timestamp="2026-01-01T12:01:00+00:00",
            pm25=25,
            pm10=50,
            co=2,
            co2=550,
            temperature=24,
            humidity=52,
        ),
    ]
    snapshot = copy.deepcopy(original)

    validated = validate_sensor_records(original)
    df = readings_to_dataframe(original)
    _ = compute_summary_statistics(original)

    # Mutating returned copies or DataFrame should not affect original input.
    validated[0]["pm25"] = 999.0
    df.loc[0, "pm25"] = 888.0

    assert original == snapshot
    assert isinstance(original[0]["pm25"], int)
