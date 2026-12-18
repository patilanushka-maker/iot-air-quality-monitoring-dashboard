"""Unit tests for the educational PM-based CPCB indicative AQI calculator."""

import copy
import pytest

from air_quality.aqi_calculator import (
    EDUCATIONAL_DISCLAIMER,
    METHODOLOGY_LABEL,
    calculate_indicative_aqi,
    calculate_pm10_subindex,
    calculate_pm25_subindex,
    get_aqi_category,
)


def _make_record(**overrides) -> dict:
    """Create a predictable valid simulated sensor reading for AQI tests."""
    record = {
        "timestamp": "2026-01-01T12:00:00+00:00",
        "data_source": "simulated",
        "pm25": 15.0,
        "pm10": 25.0,
        "co": 1.5,
        "co2": 500.0,
        "temperature": 25.0,
        "humidity": 50.0,
    }
    record.update(overrides)
    return record


@pytest.mark.parametrize(
    ("pm25", "expected"),
    [
        (0.0, 0.0),
        (30.0, 50.0),
        (60.0, 100.0),
        (90.0, 200.0),
        (120.0, 300.0),
        (250.0, 400.0),
    ],
)
def test_pm25_exact_breakpoints(pm25, expected):
    """Exact CPCB PM2.5 breakpoint concentrations map to exact index endpoints."""
    assert calculate_pm25_subindex(pm25) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("pm10", "expected"),
    [
        (0.0, 0.0),
        (50.0, 50.0),
        (100.0, 100.0),
        (250.0, 200.0),
        (350.0, 300.0),
        (430.0, 400.0),
    ],
)
def test_pm10_exact_breakpoints(pm10, expected):
    """Exact CPCB PM10 breakpoint concentrations map to exact index endpoints."""
    assert calculate_pm10_subindex(pm10) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("pm25", "expected"),
    [
        (15.0, 25.0),   # Good: (50 - 0)/(30 - 0) * 15 + 0 = 25.0
        (45.0, 75.0),   # Satisfactory (I_LO=51 -> 50): (100 - 50)/30 * 15 + 50 = 75.0
        (75.0, 150.0),  # Moderately Polluted (I_LO=101 -> 100): (200 - 100)/30 * 15 + 100 = 150.0
        (105.0, 250.0), # Poor (I_LO=201 -> 200): (300 - 200)/30 * 15 + 200 = 250.0
        (185.0, 350.0), # Very Poor (I_LO=301 -> 300): (400 - 300)/130 * 65 + 300 = 350.0
    ],
)
def test_pm25_interpolation_and_ilo_adjustment(pm25, expected):
    """PM2.5 interpolation across every finite band applies the CPCB I_LO > 50 adjustment."""
    assert calculate_pm25_subindex(pm25) == pytest.approx(expected)


@pytest.mark.parametrize(
    ("pm10", "expected"),
    [
        (25.0, 25.0),   # Good: (50 - 0)/50 * 25 + 0 = 25.0
        (75.0, 75.0),   # Satisfactory (I_LO=51 -> 50): (100 - 50)/50 * 25 + 50 = 75.0
        (175.0, 150.0), # Moderately Polluted (I_LO=101 -> 100): (200 - 100)/150 * 75 + 100 = 150.0
        (300.0, 250.0), # Poor (I_LO=201 -> 200): (300 - 200)/100 * 50 + 200 = 250.0
        (390.0, 350.0), # Very Poor (I_LO=301 -> 300): (400 - 300)/80 * 40 + 300 = 350.0
    ],
)
def test_pm10_interpolation_and_ilo_adjustment(pm10, expected):
    """PM10 interpolation across every finite band applies the CPCB I_LO > 50 adjustment."""
    assert calculate_pm10_subindex(pm10) == pytest.approx(expected)


@pytest.mark.parametrize("pm25_severe", [250.01, 251.0, 300.0, 600.0])
def test_pm25_severe_open_ended_convention(pm25_severe):
    """PM2.5 strictly above 250 µg/m³ returns the educational Severe ceiling of 500.0."""
    assert calculate_pm25_subindex(pm25_severe) == 500.0


@pytest.mark.parametrize("pm10_severe", [430.01, 431.0, 500.0, 900.0])
def test_pm10_severe_open_ended_convention(pm10_severe):
    """PM10 strictly above 430 µg/m³ returns the educational Severe ceiling of 500.0."""
    assert calculate_pm10_subindex(pm10_severe) == 500.0


@pytest.mark.parametrize(
    ("aqi", "expected_category"),
    [
        (0, "Good"),
        (50, "Good"),
        (50.5, "Satisfactory"),
        (51, "Satisfactory"),
        (100, "Satisfactory"),
        (101, "Moderately Polluted"),
        (200, "Moderately Polluted"),
        (201, "Poor"),
        (300, "Poor"),
        (301, "Very Poor"),
        (400, "Very Poor"),
        (401, "Severe"),
        (500, "Severe"),
    ],
)
def test_all_six_cpcb_category_boundaries(aqi, expected_category):
    """All six CPCB categories classify boundary values accurately."""
    assert get_aqi_category(aqi) == expected_category


def test_overall_aqi_uses_max_subindex_and_identifies_dominant_pollutant():
    """Combined result picks max(pm25_subindex, pm10_subindex) and names dominant pollutant."""
    # PM2.5 dominates: PM2.5=75 -> 150.0, PM10=100 -> 100.0
    res_pm25 = calculate_indicative_aqi(_make_record(pm25=75.0, pm10=100.0))
    assert res_pm25["pm25_subindex"] == pytest.approx(150.0)
    assert res_pm25["pm10_subindex"] == pytest.approx(100.0)
    assert res_pm25["indicative_aqi"] == pytest.approx(150.0)
    assert res_pm25["dominant_pollutant"] == "pm25"
    assert res_pm25["category"] == "Moderately Polluted"

    # PM10 dominates: PM2.5=30 -> 50.0, PM10=300 -> 250.0
    res_pm10 = calculate_indicative_aqi(_make_record(pm25=30.0, pm10=300.0))
    assert res_pm10["pm25_subindex"] == pytest.approx(50.0)
    assert res_pm10["pm10_subindex"] == pytest.approx(250.0)
    assert res_pm10["indicative_aqi"] == pytest.approx(250.0)
    assert res_pm10["dominant_pollutant"] == "pm10"
    assert res_pm10["category"] == "Poor"

    # Tie: PM2.5=15 -> 25.0, PM10=25 -> 25.0
    res_tie = calculate_indicative_aqi(_make_record(pm25=15.0, pm10=25.0))
    assert res_tie["indicative_aqi"] == pytest.approx(25.0)
    assert res_tie["dominant_pollutant"] == "pm25, pm10"
    assert res_tie["category"] == "Good"


def test_educational_metadata_and_disclaimer_present():
    """Result explicitly marks is_official_cpcb_aqi=False, methodology, and disclaimer."""
    result = calculate_indicative_aqi(_make_record(pm25=45.0, pm10=75.0))

    assert result["is_official_cpcb_aqi"] is False
    assert result["methodology"] == METHODOLOGY_LABEL == "indicative_pm_based_cpcb_educational"
    assert result["disclaimer"] == EDUCATIONAL_DISCLAIMER
    assert "not an official CPCB AQI measurement" in result["disclaimer"]


def test_co2_and_other_non_pm_parameters_are_excluded():
    """Changing CO2, CO, temperature, and humidity has zero effect on indicative AQI."""
    low_non_pm = calculate_indicative_aqi(
        _make_record(pm25=45.0, pm10=75.0, co=0.0, co2=350.0, temperature=10.0, humidity=15.0)
    )
    high_non_pm = calculate_indicative_aqi(
        _make_record(pm25=45.0, pm10=75.0, co=50.0, co2=2500.0, temperature=45.0, humidity=95.0)
    )

    assert low_non_pm == high_non_pm


def test_original_input_record_not_modified():
    """calculate_indicative_aqi does not mutate the caller's input dictionary."""
    record = _make_record(pm25=60, pm10=120)
    snapshot = copy.deepcopy(record)

    _ = calculate_indicative_aqi(record)

    assert record == snapshot
    assert isinstance(record["pm25"], int)


@pytest.mark.parametrize("bad_val", [-1.0, -0.01, float("nan"), float("inf"), float("-inf"), "50", True, None])
def test_invalid_concentrations_raise_value_error(bad_val):
    """Negative, NaN, infinite, boolean, and non-numeric concentrations raise ValueError."""
    with pytest.raises(ValueError):
        calculate_pm25_subindex(bad_val)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        calculate_pm10_subindex(bad_val)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_aqi", [-1, 500.1, float("nan"), float("inf"), "100", False, None])
def test_invalid_aqi_category_values_raise_value_error(bad_aqi):
    """Out-of-range or invalid AQI scores raise ValueError."""
    with pytest.raises(ValueError):
        get_aqi_category(bad_aqi)  # type: ignore[arg-type]


def test_missing_fields_and_invalid_record_rejected():
    """Missing required fields or non-mapping inputs raise ValueError."""
    incomplete = _make_record()
    del incomplete["pm25"]

    with pytest.raises(ValueError, match="pm25"):
        calculate_indicative_aqi(incomplete)

    with pytest.raises(ValueError):
        calculate_indicative_aqi("not a record")  # type: ignore[arg-type]
