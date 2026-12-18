"""Data validation, DataFrame conversion, and summary statistics for sensor readings.

This module validates synthetic sensor readings produced by
``air_quality.sensor_simulator``, converts validated collections into a
consistent Pandas DataFrame, and computes basic descriptive statistics for
the six simulated environmental parameters.

Important:
    Validated records processed by this module remain software-simulated
    synthetic data (``data_source="simulated"``) and do not represent actual
    environmental measurements.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import datetime
import math
from typing import Any, Optional

import pandas as pd

from air_quality.sensor_simulator import DATA_SOURCE_LABEL, SENSOR_RANGES

SENSOR_FIELDS: tuple[str, ...] = (
    "pm25",
    "pm10",
    "co",
    "co2",
    "temperature",
    "humidity",
)

REQUIRED_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "data_source",
    *SENSOR_FIELDS,
)


def _validate_timestamp(value: Any) -> str:
    """Validate an ISO 8601 timestamp string that includes timezone information."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError(
            "Field 'timestamp' must be a non-empty ISO 8601 string with timezone information."
        )

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"Field 'timestamp' is not a valid ISO 8601 timestamp: {value!r}."
        ) from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(
            f"Field 'timestamp' must include timezone information: {value!r}."
        )

    return value


def _validate_sensor_value(field: str, value: Any) -> float:
    """Validate that a sensor measurement is a finite number within SENSOR_RANGES."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(
            f"Field '{field}' must be a numeric value, got {type(value).__name__}."
        )

    numeric_value = float(value)
    if not math.isfinite(numeric_value):
        raise ValueError(
            f"Field '{field}' must be a finite number (NaN and infinity are not allowed)."
        )

    bounds = SENSOR_RANGES[field]
    min_val = bounds["min"]
    max_val = bounds["max"]
    if not (min_val <= numeric_value <= max_val):
        raise ValueError(
            f"Field '{field}' value {numeric_value} is outside allowed range "
            f"[{min_val}, {max_val}]."
        )

    return numeric_value


def validate_sensor_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a single simulated sensor reading and return a clean copy.

    The original ``record`` mapping is never modified.

    Args:
        record: Mapping containing the eight required sensor reading fields.

    Returns:
        A new dictionary with consistent key order and float-normalized
        sensor values.

    Raises:
        ValueError: If ``record`` is not a mapping, has missing or unexpected
            fields, contains invalid types/NaN/infinity, violates
            ``SENSOR_RANGES`` or ``pm10 >= pm25``, has an invalid timestamp,
            or does not have ``data_source="simulated"``.
    """
    if not isinstance(record, Mapping):
        raise ValueError(
            f"Sensor record must be a mapping/dictionary, got {type(record).__name__}."
        )

    missing_fields = [field for field in REQUIRED_COLUMNS if field not in record]
    if missing_fields:
        raise ValueError(
            f"Missing required field(s): {', '.join(missing_fields)}."
        )

    unexpected_fields = sorted(set(record.keys()) - set(REQUIRED_COLUMNS))
    if unexpected_fields:
        raise ValueError(
            f"Unexpected field(s): {', '.join(unexpected_fields)}."
        )

    validated: dict[str, Any] = {}
    validated["timestamp"] = _validate_timestamp(record["timestamp"])

    data_source = record["data_source"]
    if not isinstance(data_source, str) or data_source != DATA_SOURCE_LABEL:
        raise ValueError(
            f"Field 'data_source' must be {DATA_SOURCE_LABEL!r}, got {data_source!r}."
        )
    validated["data_source"] = data_source

    for field in SENSOR_FIELDS:
        validated[field] = _validate_sensor_value(field, record[field])

    if validated["pm10"] < validated["pm25"]:
        raise ValueError(
            f"Field 'pm10' ({validated['pm10']}) must be greater than or equal to "
            f"'pm25' ({validated['pm25']})."
        )

    return validated


def validate_sensor_records(
    records: Iterable[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Validate a collection of simulated sensor records without mutating inputs.

    Args:
        records: An iterable (such as a list or tuple) of sensor record dicts.

    Returns:
        A new list of validated record copies. Returns an empty list for an
        empty collection.

    Raises:
        ValueError: If ``records`` is not a valid collection of mappings or if
            any record fails validation.
    """
    if (
        records is None
        or isinstance(records, (str, bytes, Mapping))
        or not isinstance(records, Iterable)
    ):
        raise ValueError(
            "records must be an iterable collection of sensor record dictionaries."
        )

    validated_records: list[dict[str, Any]] = []
    for index, record in enumerate(records):
        try:
            validated_records.append(validate_sensor_record(record))
        except ValueError as exc:
            raise ValueError(f"Invalid record at index {index}: {exc}") from exc

    return validated_records


def readings_to_dataframe(records: Iterable[Mapping[str, Any]]) -> pd.DataFrame:
    """Validate simulated sensor readings and convert them into a Pandas DataFrame.

    The original input records are not modified. Empty collections return an
    empty DataFrame with the standard column schema.

    Args:
        records: An iterable of sensor reading dictionaries.

    Returns:
        A Pandas DataFrame with columns ``REQUIRED_COLUMNS`` preserving
        timestamps, ``data_source``, and float64 sensor measurements.

    Raises:
        ValueError: If ``records`` is invalid or any record fails validation.
    """
    validated_records = validate_sensor_records(records)

    if not validated_records:
        empty_data: dict[str, pd.Series] = {
            "timestamp": pd.Series(dtype="object"),
            "data_source": pd.Series(dtype="object"),
        }
        for field in SENSOR_FIELDS:
            empty_data[field] = pd.Series(dtype="float64")
        return pd.DataFrame(empty_data, columns=list(REQUIRED_COLUMNS))

    df = pd.DataFrame(validated_records, columns=list(REQUIRED_COLUMNS))
    for field in SENSOR_FIELDS:
        df[field] = df[field].astype("float64")
    return df


def compute_summary_statistics(
    data: pd.DataFrame | Iterable[Mapping[str, Any]],
) -> dict[str, dict[str, Optional[float | int]]]:
    """Compute basic descriptive statistics for the six simulated sensor parameters.

    Returns count, mean, minimum, maximum, and population standard deviation
    (``ddof=0``) for each parameter. Empty datasets safely return ``count=0``
    and ``None`` for mean, min, max, and std.

    Note:
        This function intentionally does not calculate AQI or pollution
        categories.

    Args:
        data: Either a Pandas DataFrame containing ``REQUIRED_COLUMNS`` or an
            iterable of raw sensor reading dictionaries (which will be
            validated before computing statistics).

    Returns:
        A dictionary keyed by each parameter in ``SENSOR_FIELDS`` mapping to
        ``{"count", "mean", "min", "max", "std"}``.

    Raises:
        ValueError: If a DataFrame is missing required columns, contains
            invalid values, or if an iterable of records fails validation.
    """
    if isinstance(data, pd.DataFrame):
        missing_cols = [col for col in REQUIRED_COLUMNS if col not in data.columns]
        if missing_cols:
            raise ValueError(
                f"DataFrame is missing required column(s): {', '.join(missing_cols)}."
            )
        # Validate rows when non-empty so invalid DataFrames are never silently accepted.
        if not data.empty:
            df = readings_to_dataframe(data[list(REQUIRED_COLUMNS)].to_dict(orient="records"))
        else:
            df = data
    else:
        df = readings_to_dataframe(data)

    summary: dict[str, dict[str, Optional[float | int]]] = {}
    for field in SENSOR_FIELDS:
        series = df[field]
        count = int(series.count())
        if count == 0:
            summary[field] = {
                "count": 0,
                "mean": None,
                "min": None,
                "max": None,
                "std": None,
            }
        else:
            summary[field] = {
                "count": count,
                "mean": float(series.mean()),
                "min": float(series.min()),
                "max": float(series.max()),
                "std": float(series.std(ddof=0)),
            }

    return summary
