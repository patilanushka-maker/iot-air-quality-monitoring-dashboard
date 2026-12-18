"""Rule-based educational pollution alert evaluator.

This module maps the indicative PM-based AQI results produced by
``air_quality.aqi_calculator.calculate_indicative_aqi()`` into beginner-friendly
alert levels and structured messages.

Important:
    All alerts produced by this module are derived from software-simulated
    particulate readings for educational and portfolio demonstration purposes.
    They are **not** official CPCB warnings or medical recommendations.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime, timezone
import math
from typing import Any, Optional

from air_quality.aqi_calculator import get_aqi_category
from air_quality.sensor_simulator import DATA_SOURCE_LABEL

ALERT_LEVEL_MAP: dict[str, str] = {
    "Good": "Normal",
    "Satisfactory": "Normal",
    "Moderately Polluted": "Advisory",
    "Poor": "Warning",
    "Very Poor": "High Alert",
    "Severe": "Critical",
}

VALID_DOMINANT_POLLUTANTS: frozenset[str] = frozenset(
    {"pm25", "pm10", "pm25, pm10"}
)

REQUIRED_AQI_FIELDS: tuple[str, ...] = (
    "indicative_aqi",
    "category",
    "dominant_pollutant",
    "is_official_cpcb_aqi",
)

ALERT_DISCLAIMER = (
    "Educational alert generated from software-simulated particulate data; "
    "not an official CPCB warning or medical recommendation."
)

_MESSAGE_TEMPLATES: dict[str, str] = {
    "Good": (
        "Simulated air quality is Good (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). No pollution alert triggered."
    ),
    "Satisfactory": (
        "Simulated air quality is Satisfactory (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). Conditions remain within normal alert bounds."
    ),
    "Moderately Polluted": (
        "Simulated air quality is Moderately Polluted (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). Educational advisory issued for elevated particulate levels."
    ),
    "Poor": (
        "Simulated air quality is Poor (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). Educational warning triggered for high simulated particulate levels."
    ),
    "Very Poor": (
        "Simulated air quality is Very Poor (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). Educational high alert triggered for very high simulated particulate levels."
    ),
    "Severe": (
        "Simulated air quality is Severe (indicative AQI {aqi_value}; "
        "dominant: {dominant_pollutant}). Educational critical alert triggered for extreme simulated particulate levels."
    ),
}


def _normalize_timestamp(timestamp: Optional[datetime]) -> str:
    """Validate and format an optional datetime as an ISO 8601 UTC string."""
    if timestamp is None:
        return datetime.now(timezone.utc).isoformat()
    if not isinstance(timestamp, datetime):
        raise ValueError("timestamp must be a datetime instance or None.")
    if timestamp.tzinfo is None:
        return timestamp.replace(tzinfo=timezone.utc).isoformat()
    return timestamp.astimezone(timezone.utc).isoformat()


def _validate_aqi_result(aqi_result: Mapping[str, Any]) -> tuple[float, str, str]:
    """Validate an indicative AQI result mapping and extract core fields."""
    if not isinstance(aqi_result, Mapping):
        raise ValueError(
            f"aqi_result must be a mapping/dictionary, got {type(aqi_result).__name__}."
        )

    missing_fields = [
        field for field in REQUIRED_AQI_FIELDS if field not in aqi_result
    ]
    if missing_fields:
        raise ValueError(
            f"Missing required AQI result field(s): {', '.join(missing_fields)}."
        )

    raw_aqi = aqi_result["indicative_aqi"]
    if isinstance(raw_aqi, bool) or not isinstance(raw_aqi, (int, float)):
        raise ValueError(
            f"Field 'indicative_aqi' must be a numeric value, got {type(raw_aqi).__name__}."
        )
    aqi_value = float(raw_aqi)
    if not math.isfinite(aqi_value) or aqi_value < 0.0 or aqi_value > 500.0:
        raise ValueError(
            f"Field 'indicative_aqi' must be a finite number between 0 and 500, got {raw_aqi!r}."
        )

    category = aqi_result["category"]
    if not isinstance(category, str) or category not in ALERT_LEVEL_MAP:
        raise ValueError(
            f"Field 'category' must be a valid CPCB AQI category, got {category!r}."
        )

    expected_category = get_aqi_category(aqi_value)
    if category != expected_category:
        raise ValueError(
            f"Field 'category' ({category!r}) does not match 'indicative_aqi' "
            f"({aqi_value}, expected {expected_category!r})."
        )

    dominant_pollutant = aqi_result["dominant_pollutant"]
    if (
        not isinstance(dominant_pollutant, str)
        or dominant_pollutant not in VALID_DOMINANT_POLLUTANTS
    ):
        raise ValueError(
            f"Field 'dominant_pollutant' must be one of "
            f"{sorted(VALID_DOMINANT_POLLUTANTS)}, got {dominant_pollutant!r}."
        )

    if aqi_result["is_official_cpcb_aqi"] is not False:
        raise ValueError(
            "Field 'is_official_cpcb_aqi' must be False for simulated educational AQI results."
        )

    return aqi_value, category, dominant_pollutant


def generate_pollution_alert(
    aqi_result: Mapping[str, Any],
    timestamp: Optional[datetime] = None,
) -> dict[str, Any]:
    """Generate a structured educational pollution alert from an indicative AQI result.

    The original ``aqi_result`` mapping is never modified.

    Args:
        aqi_result: Output dictionary produced by
            :func:`air_quality.aqi_calculator.calculate_indicative_aqi`.
        timestamp: Optional UTC/timezone-aware datetime for the alert. Defaults
            to the current UTC time.

    Returns:
        A dictionary containing ``timestamp``, ``alert_level``, ``aqi_value``,
        ``category``, ``dominant_pollutant``, ``message``, ``data_source``
        (``"simulated"``), ``is_official_warning`` (``False``), and
        ``disclaimer``.

    Raises:
        ValueError: If ``aqi_result`` is missing required fields, has invalid
            types/values, has an inconsistent category, or if ``timestamp`` is
            not a valid datetime/None.
    """
    aqi_value, category, dominant_pollutant = _validate_aqi_result(aqi_result)
    alert_timestamp = _normalize_timestamp(timestamp)
    alert_level = ALERT_LEVEL_MAP[category]
    message = _MESSAGE_TEMPLATES[category].format(
        aqi_value=aqi_value,
        dominant_pollutant=dominant_pollutant,
    )

    return {
        "timestamp": alert_timestamp,
        "alert_level": alert_level,
        "aqi_value": aqi_value,
        "category": category,
        "dominant_pollutant": dominant_pollutant,
        "message": message,
        "data_source": DATA_SOURCE_LABEL,
        "is_official_warning": False,
        "disclaimer": ALERT_DISCLAIMER,
    }
