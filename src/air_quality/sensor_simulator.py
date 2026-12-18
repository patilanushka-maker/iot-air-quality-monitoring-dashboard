"""Simulated environmental sensor data generator.

This module provides beginner-friendly, standard-library-only functions to
generate synthetic air-quality and environmental readings for six parameters:
PM2.5, PM10, CO, CO2, Temperature, and Humidity.

Important:
    All readings produced by this module are software-simulated synthetic
    values created for educational and portfolio demonstration purposes.
    They do not represent actual physical sensor measurements.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import random
from typing import Any, Optional

# Proposed simulation ranges for each environmental parameter.
SENSOR_RANGES: dict[str, dict[str, Any]] = {
    "pm25": {"unit": "µg/m³", "min": 0.0, "max": 300.0},
    "pm10": {"unit": "µg/m³", "min": 0.0, "max": 500.0},
    "co": {"unit": "ppm", "min": 0.0, "max": 50.0},
    "co2": {"unit": "ppm", "min": 350.0, "max": 2500.0},
    "temperature": {"unit": "°C", "min": 10.0, "max": 45.0},
    "humidity": {"unit": "%", "min": 15.0, "max": 95.0},
}

DATA_SOURCE_LABEL = "simulated"


def _validate_seed(seed: Optional[int]) -> None:
    """Validate that ``seed`` is either ``None`` or an integer (not a bool)."""
    if seed is not None and (isinstance(seed, bool) or not isinstance(seed, int)):
        raise ValueError("seed must be an integer or None.")


def _normalize_utc_timestamp(ts: Optional[datetime], param_name: str) -> datetime:
    """Validate and convert an optional datetime into a UTC timezone-aware datetime."""
    if ts is None:
        return datetime.now(timezone.utc)
    if not isinstance(ts, datetime):
        raise ValueError(f"{param_name} must be a datetime instance or None.")
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)


def _build_reading(rng: random.Random, timestamp: datetime) -> dict[str, Any]:
    """Build a single simulated sensor reading using the given RNG and UTC timestamp."""
    pm25_min = SENSOR_RANGES["pm25"]["min"]
    pm25_max = SENSOR_RANGES["pm25"]["max"]
    pm10_max = SENSOR_RANGES["pm10"]["max"]

    # Generate PM2.5 first, then draw PM10 from [pm25, pm10_max] so PM10 >= PM2.5 always holds.
    pm25 = round(rng.uniform(pm25_min, pm25_max), 2)
    pm10 = round(rng.uniform(pm25, pm10_max), 2)

    co = round(rng.uniform(SENSOR_RANGES["co"]["min"], SENSOR_RANGES["co"]["max"]), 2)
    co2 = round(rng.uniform(SENSOR_RANGES["co2"]["min"], SENSOR_RANGES["co2"]["max"]), 2)
    temperature = round(
        rng.uniform(SENSOR_RANGES["temperature"]["min"], SENSOR_RANGES["temperature"]["max"]),
        2,
    )
    humidity = round(
        rng.uniform(SENSOR_RANGES["humidity"]["min"], SENSOR_RANGES["humidity"]["max"]),
        2,
    )

    return {
        "timestamp": timestamp.isoformat(),
        "data_source": DATA_SOURCE_LABEL,
        "pm25": pm25,
        "pm10": pm10,
        "co": co,
        "co2": co2,
        "temperature": temperature,
        "humidity": humidity,
    }


def generate_sensor_reading(
    seed: Optional[int] = None,
    timestamp: Optional[datetime] = None,
) -> dict[str, Any]:
    """Generate a single simulated air-quality sensor reading.

    Args:
        seed: Optional integer seed for reproducible random sensor values.
        timestamp: Optional datetime for the reading. Defaults to the current
            UTC time. Naive datetimes are treated as UTC; timezone-aware
            datetimes are converted to UTC.

    Returns:
        A dictionary containing the ISO 8601 UTC timestamp,
        ``data_source="simulated"``, and synthetic values for ``pm25``,
        ``pm10``, ``co``, ``co2``, ``temperature``, and ``humidity``.

    Raises:
        ValueError: If ``seed`` is not an integer/None or ``timestamp`` is not
            a datetime/None.
    """
    _validate_seed(seed)
    utc_ts = _normalize_utc_timestamp(timestamp, "timestamp")
    rng = random.Random(seed)
    return _build_reading(rng, utc_ts)


def generate_multiple_readings(
    count: int,
    seed: Optional[int] = None,
    interval_seconds: int = 60,
    start_time: Optional[datetime] = None,
) -> list[dict[str, Any]]:
    """Generate a sequence of simulated air-quality sensor readings.

    Args:
        count: Number of readings to generate (must be an integer >= 1).
        seed: Optional integer seed for reproducible sensor value sequences.
        interval_seconds: Seconds between consecutive readings (must be >= 0).
            Defaults to 60 seconds.
        start_time: Optional starting datetime. Defaults to the current UTC
            time.

    Returns:
        A list of ``count`` reading dictionaries, each formatted identically
        to the output of :func:`generate_sensor_reading`.

    Raises:
        ValueError: If ``count`` is not a positive integer, ``seed`` is invalid,
            ``interval_seconds`` is negative or non-numeric, or ``start_time``
            is not a datetime/None.
    """
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer (>= 1).")
    if (
        isinstance(interval_seconds, bool)
        or not isinstance(interval_seconds, (int, float))
        or interval_seconds < 0
    ):
        raise ValueError("interval_seconds must be a non-negative number.")

    _validate_seed(seed)
    base_time = _normalize_utc_timestamp(start_time, "start_time")
    rng = random.Random(seed)

    readings: list[dict[str, Any]] = []
    for index in range(count):
        reading_time = base_time + timedelta(seconds=index * interval_seconds)
        readings.append(_build_reading(rng, reading_time))
    return readings
