"""Unit tests for rule-based educational pollution alerts."""

import copy
from datetime import datetime, timedelta, timezone
import pytest

from air_quality.aqi_calculator import calculate_indicative_aqi
from air_quality.pollution_alerts import (
    ALERT_DISCLAIMER,
    ALERT_LEVEL_MAP,
    REQUIRED_AQI_FIELDS,
    generate_pollution_alert,
)

EXPECTED_ALERT_KEYS = {
    "timestamp",
    "alert_level",
    "aqi_value",
    "category",
    "dominant_pollutant",
    "message",
    "data_source",
    "is_official_warning",
    "disclaimer",
}


def _make_sensor_record(pm25: float, pm10: float) -> dict:
    """Create a valid simulated sensor reading for end-to-end AQI -> Alert tests."""
    return {
        "timestamp": "2026-01-01T12:00:00+00:00",
        "data_source": "simulated",
        "pm25": pm25,
        "pm10": pm10,
        "co": 1.0,
        "co2": 500.0,
        "temperature": 25.0,
        "humidity": 50.0,
    }


@pytest.mark.parametrize(
    ("pm25", "pm10", "expected_category", "expected_alert_level", "expected_dominant"),
    [
        (15.0, 25.0, "Good", "Normal", "pm25, pm10"),
        (45.0, 50.0, "Satisfactory", "Normal", "pm25"),
        (75.0, 100.0, "Moderately Polluted", "Advisory", "pm25"),
        (30.0, 300.0, "Poor", "Warning", "pm10"),
        (185.0, 250.0, "Very Poor", "High Alert", "pm25"),
        (260.0, 300.0, "Severe", "Critical", "pm25"),
    ],
)
def test_all_six_aqi_categories_map_to_expected_alert_levels(
    pm25, pm10, expected_category, expected_alert_level, expected_dominant
):
    """Every CPCB category maps to its exact educational alert level, AQI, and dominant pollutant."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=pm25, pm10=pm10))
    alert = generate_pollution_alert(aqi_result)

    assert set(alert.keys()) == EXPECTED_ALERT_KEYS
    assert alert["category"] == expected_category
    assert alert["alert_level"] == expected_alert_level
    assert alert["aqi_value"] == pytest.approx(aqi_result["indicative_aqi"])
    assert alert["dominant_pollutant"] == expected_dominant
    assert alert["data_source"] == "simulated"
    assert alert["is_official_warning"] is False
    assert alert["disclaimer"] == ALERT_DISCLAIMER
    assert "simulated" in alert["message"].lower()


def test_timestamp_is_valid_iso8601_utc():
    """Default and explicit timestamps are formatted as timezone-aware UTC ISO 8601 strings."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=15.0, pm10=25.0))

    default_alert = generate_pollution_alert(aqi_result)
    parsed_default = datetime.fromisoformat(default_alert["timestamp"])
    assert parsed_default.tzinfo is not None
    assert parsed_default.utcoffset() == timedelta(0)

    fixed_ts = datetime(2026, 1, 1, 12, 30, 0, tzinfo=timezone.utc)
    fixed_alert = generate_pollution_alert(aqi_result, timestamp=fixed_ts)
    assert fixed_alert["timestamp"] == "2026-01-01T12:30:00+00:00"


def test_input_aqi_result_not_modified():
    """generate_pollution_alert never mutates the caller's AQI result dictionary."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=75.0, pm10=120.0))
    snapshot = copy.deepcopy(aqi_result)

    _ = generate_pollution_alert(aqi_result)

    assert aqi_result == snapshot


@pytest.mark.parametrize("missing_field", REQUIRED_AQI_FIELDS)
def test_missing_required_fields_raise_value_error(missing_field):
    """Omitting any required AQI result field raises ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=45.0, pm10=75.0))
    del aqi_result[missing_field]

    with pytest.raises(ValueError, match=missing_field):
        generate_pollution_alert(aqi_result)


@pytest.mark.parametrize("bad_category", ["Hazardous", "Moderate", "", None, 123])
def test_invalid_category_raises_value_error(bad_category):
    """Unknown or non-string category names raise ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=45.0, pm10=75.0))
    aqi_result["category"] = bad_category

    with pytest.raises(ValueError, match="category"):
        generate_pollution_alert(aqi_result)


def test_mismatched_category_and_aqi_value_raises_value_error():
    """An AQI result whose category contradicts its indicative_aqi raises ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=15.0, pm10=25.0))
    aqi_result["category"] = "Severe"

    with pytest.raises(ValueError, match="does not match"):
        generate_pollution_alert(aqi_result)


@pytest.mark.parametrize("bad_input", [None, "not a dict", [], 42])
def test_non_mapping_aqi_result_raises_value_error(bad_input):
    """Non-mapping AQI results raise ValueError."""
    with pytest.raises(ValueError, match="mapping"):
        generate_pollution_alert(bad_input)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_aqi", [-1.0, 500.1, float("nan"), float("inf"), "50", True])
def test_invalid_aqi_value_raises_value_error(bad_aqi):
    """Invalid indicative_aqi values raise ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=15.0, pm10=25.0))
    aqi_result["indicative_aqi"] = bad_aqi

    with pytest.raises(ValueError, match="indicative_aqi"):
        generate_pollution_alert(aqi_result)


def test_invalid_dominant_pollutant_and_official_flag_rejected():
    """Invalid dominant_pollutant or is_official_cpcb_aqi=True raises ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=15.0, pm10=25.0))

    bad_dom = dict(aqi_result, dominant_pollutant="co2")
    with pytest.raises(ValueError, match="dominant_pollutant"):
        generate_pollution_alert(bad_dom)

    official_claim = dict(aqi_result, is_official_cpcb_aqi=True)
    with pytest.raises(ValueError, match="is_official_cpcb_aqi"):
        generate_pollution_alert(official_claim)


def test_invalid_timestamp_raises_value_error():
    """Passing a non-datetime timestamp raises ValueError."""
    aqi_result = calculate_indicative_aqi(_make_sensor_record(pm25=15.0, pm10=25.0))

    with pytest.raises(ValueError, match="timestamp"):
        generate_pollution_alert(aqi_result, timestamp="2026-01-01T00:00:00+00:00")  # type: ignore[arg-type]


def test_alert_level_map_covers_all_six_cpcb_categories():
    """ALERT_LEVEL_MAP explicitly covers all six CPCB categories."""
    assert set(ALERT_LEVEL_MAP.keys()) == {
        "Good",
        "Satisfactory",
        "Moderately Polluted",
        "Poor",
        "Very Poor",
        "Severe",
    }
