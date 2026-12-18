"""Educational, indicative PM-based AQI calculator using CPCB breakpoints.

This module implements a transparent, deterministic PM2.5/PM10 sub-index
calculator based on India's Central Pollution Control Board (CPCB) National
Air Quality Index (NAQI) breakpoint tables and linear interpolation formula.

Important:
    All outputs from this module are **indicative educational estimates**
    derived from simulated instantaneous particulate readings. They must
    **never** be presented as official CPCB AQI measurements. CO, CO2,
    temperature, and humidity are intentionally excluded from AQI calculation.
"""

from __future__ import annotations

from collections.abc import Mapping
import math
from typing import Any

from air_quality.data_processor import validate_sensor_record

METHODOLOGY_LABEL = "indicative_pm_based_cpcb_educational"
EDUCATIONAL_DISCLAIMER = (
    "Educational PM-based indicative AQI estimate derived from simulated "
    "particulate readings using CPCB PM2.5 and PM10 breakpoints; not an "
    "official CPCB AQI measurement."
)

# Official CPCB finite breakpoint segments: (B_LO, B_HI, I_LO, I_HI).
# Per the CPCB technical report (FINAL-REPORT_AQI_.pdf), continuous
# concentration segments are paired with published index bands; when I_LO > 50,
# 1 is subtracted from I_LO before applying the linear interpolation formula.
PM25_BREAKPOINTS: tuple[tuple[float, float, int, int], ...] = (
    (0.0, 30.0, 0, 50),
    (30.0, 60.0, 51, 100),
    (60.0, 90.0, 101, 200),
    (90.0, 120.0, 201, 300),
    (120.0, 250.0, 301, 400),
)
PM25_SEVERE_THRESHOLD = 250.0

PM10_BREAKPOINTS: tuple[tuple[float, float, int, int], ...] = (
    (0.0, 50.0, 0, 50),
    (50.0, 100.0, 51, 100),
    (100.0, 250.0, 101, 200),
    (250.0, 350.0, 201, 300),
    (350.0, 430.0, 301, 400),
)
PM10_SEVERE_THRESHOLD = 430.0

# Software implementation convention for the open-ended Severe band (> 250 for
# PM2.5, > 430 for PM10): return the CPCB scale ceiling of 500.0.
SEVERE_OPEN_ENDED_SUBINDEX = 500.0


def _validate_concentration(value: Any, pollutant: str) -> float:
    """Validate that a pollutant concentration is a finite non-negative number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"{pollutant} concentration must be a numeric value, got {type(value).__name__}."
        )
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(
            f"{pollutant} concentration must be a finite number (NaN and infinity are not allowed)."
        )
    if numeric < 0.0:
        raise ValueError(
            f"{pollutant} concentration must be non-negative, got {numeric}."
        )
    return numeric


def _interpolate_subindex(
    concentration: float,
    breakpoints: tuple[tuple[float, float, int, int], ...],
    severe_threshold: float,
) -> float:
    """Compute a CPCB pollutant sub-index using piecewise-linear interpolation.

    For concentrations strictly above ``severe_threshold`` (the open-ended
    Severe band in CPCB's published table), returns ``500.0`` as an explicit
    educational software convention.
    """
    if concentration > severe_threshold:
        return SEVERE_OPEN_ENDED_SUBINDEX

    for b_lo, b_hi, i_lo, i_hi in breakpoints:
        if b_lo <= concentration <= b_hi:
            # Official CPCB technical report adjustment: subtract 1 from I_LO
            # whenever I_LO > 50 so continuous segments align seamlessly.
            adjusted_i_lo = i_lo - 1 if i_lo > 50 else i_lo
            subindex = ((i_hi - adjusted_i_lo) / (b_hi - b_lo)) * (
                concentration - b_lo
            ) + adjusted_i_lo
            return round(subindex, 2)

    return SEVERE_OPEN_ENDED_SUBINDEX


def calculate_pm25_subindex(pm25: float) -> float:
    """Calculate the CPCB PM2.5 sub-index for a concentration in µg/m³.

    Args:
        pm25: Non-negative finite PM2.5 concentration in µg/m³.

    Returns:
        Indicative PM2.5 sub-index on the 0–500 scale. Concentrations strictly
        above ``250.0`` µg/m³ return ``500.0`` as an educational software
        convention for CPCB's open-ended Severe band.

    Raises:
        ValueError: If ``pm25`` is non-numeric, boolean, NaN, infinite, or negative.
    """
    concentration = _validate_concentration(pm25, "PM2.5")
    return _interpolate_subindex(
        concentration, PM25_BREAKPOINTS, PM25_SEVERE_THRESHOLD
    )


def calculate_pm10_subindex(pm10: float) -> float:
    """Calculate the CPCB PM10 sub-index for a concentration in µg/m³.

    Args:
        pm10: Non-negative finite PM10 concentration in µg/m³.

    Returns:
        Indicative PM10 sub-index on the 0–500 scale. Concentrations strictly
        above ``430.0`` µg/m³ return ``500.0`` as an educational software
        convention for CPCB's open-ended Severe band.

    Raises:
        ValueError: If ``pm10`` is non-numeric, boolean, NaN, infinite, or negative.
    """
    concentration = _validate_concentration(pm10, "PM10")
    return _interpolate_subindex(
        concentration, PM10_BREAKPOINTS, PM10_SEVERE_THRESHOLD
    )


def get_aqi_category(aqi_value: float) -> str:
    """Map an AQI value (0–500) to its official CPCB National AQI category name.

    Args:
        aqi_value: Finite numeric AQI score between 0 and 500 inclusive.

    Returns:
        One of ``"Good"``, ``"Satisfactory"``, ``"Moderately Polluted"``,
        ``"Poor"``, ``"Very Poor"``, or ``"Severe"``.

    Raises:
        ValueError: If ``aqi_value`` is invalid or outside ``[0, 500]``.
    """
    if isinstance(aqi_value, bool) or not isinstance(aqi_value, (int, float)):
        raise ValueError(
            f"aqi_value must be a numeric value, got {type(aqi_value).__name__}."
        )
    score = float(aqi_value)
    if not math.isfinite(score):
        raise ValueError("aqi_value must be a finite number.")
    if score < 0.0 or score > 500.0:
        raise ValueError(f"aqi_value must be between 0 and 500, got {score}.")

    if score <= 50.0:
        return "Good"
    if score <= 100.0:
        return "Satisfactory"
    if score <= 200.0:
        return "Moderately Polluted"
    if score <= 300.0:
        return "Poor"
    if score <= 400.0:
        return "Very Poor"
    return "Severe"


def calculate_indicative_aqi(record: Mapping[str, Any]) -> dict[str, Any]:
    """Compute an educational PM-based indicative AQI estimate for a simulated record.

    Validates ``record`` via :func:`air_quality.data_processor.validate_sensor_record`
    without modifying the caller's original dictionary. Only ``pm25`` and ``pm10``
    are used; ``co``, ``co2``, ``temperature``, and ``humidity`` are excluded.

    Args:
        record: Simulated sensor reading dictionary.

    Returns:
        A structured dictionary containing ``pm25_subindex``, ``pm10_subindex``,
        ``indicative_aqi``, ``category``, ``dominant_pollutant``,
        ``is_official_cpcb_aqi`` (always ``False``), ``methodology``, and
        ``disclaimer``.

    Raises:
        ValueError: If ``record`` fails validation.
    """
    validated = validate_sensor_record(record)

    pm25_subindex = calculate_pm25_subindex(validated["pm25"])
    pm10_subindex = calculate_pm10_subindex(validated["pm10"])

    indicative_aqi = max(pm25_subindex, pm10_subindex)
    if pm25_subindex > pm10_subindex:
        dominant_pollutant = "pm25"
    elif pm10_subindex > pm25_subindex:
        dominant_pollutant = "pm10"
    else:
        dominant_pollutant = "pm25, pm10"

    category = get_aqi_category(indicative_aqi)

    return {
        "pm25_subindex": pm25_subindex,
        "pm10_subindex": pm10_subindex,
        "indicative_aqi": indicative_aqi,
        "category": category,
        "dominant_pollutant": dominant_pollutant,
        "is_official_cpcb_aqi": False,
        "methodology": METHODOLOGY_LABEL,
        "disclaimer": EDUCATIONAL_DISCLAIMER,
    }
