"""Streamlit dashboard for the IoT-Based Air Quality & Pollution Monitoring Dashboard.

This module connects the existing software-simulation pipeline:
- ``sensor_simulator``: generates synthetic environmental readings
- ``data_processor``: validates sensor records
- ``aqi_calculator``: computes educational PM-based indicative AQI estimates
- ``pollution_alerts``: maps AQI categories to educational alert levels
- ``data_manager``: persists and loads historical simulated CSV readings

Important:
    Simulation Only — Not Real-Time Environmental Monitoring.
    Importing this module does not generate or save any sensor readings.
    New readings are generated and saved only when the user explicitly clicks
    the "Generate New Reading" button in the Streamlit interface.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import csv
from datetime import datetime
import io
from pathlib import Path
import sys
from typing import Any, Optional

import pandas as pd

# Ensure ``src/`` is importable when launched directly via ``streamlit run src/air_quality/app.py``.
_SRC_DIR = str(Path(__file__).resolve().parents[1])
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from air_quality.aqi_calculator import calculate_indicative_aqi
from air_quality.data_manager import (
    CSV_COLUMNS,
    DEFAULT_DATA_FILE,
    load_sensor_readings,
    save_sensor_reading,
)
from air_quality.data_processor import validate_sensor_record, validate_sensor_records
from air_quality.pollution_alerts import generate_pollution_alert
from air_quality.sensor_simulator import generate_sensor_reading

SIMULATION_BANNER_TEXT = "Simulation Only — Not Real-Time Environmental Monitoring."
DOWNLOAD_FILENAME = "simulated_air_quality_history.csv"

CHART_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "pm25",
    "pm10",
    "indicative_aqi",
    "co",
    "co2",
    "temperature",
    "humidity",
)

HISTORICAL_CHART_SPECS: tuple[tuple[str, str, str], ...] = (
    ("pm25", "PM2.5 Concentration (µg/m³)", "PM2.5 (µg/m³)"),
    ("pm10", "PM10 Concentration (µg/m³)", "PM10 (µg/m³)"),
    ("indicative_aqi", "Indicative PM-Based AQI (Educational)", "Indicative AQI (0–500)"),
    ("co", "CO Concentration (ppm)", "CO (ppm)"),
    ("co2", "CO₂ Concentration (ppm)", "CO₂ (ppm)"),
    ("temperature", "Temperature (°C)", "Temperature (°C)"),
    ("humidity", "Humidity (%)", "Humidity (%)"),
)


def evaluate_reading(record: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a sensor record and compute its indicative AQI and educational alert.

    Args:
        record: Simulated sensor reading dictionary.

    Returns:
        A dictionary with ``reading``, ``aqi``, and ``alert`` keys.

    Raises:
        ValueError: If validation, AQI calculation, or alert generation fails.
    """
    validated = validate_sensor_record(record)
    aqi_result = calculate_indicative_aqi(validated)
    alert_result = generate_pollution_alert(aqi_result)
    return {
        "reading": validated,
        "aqi": aqi_result,
        "alert": alert_result,
    }


def generate_and_store_reading(
    file_path: Optional[str | Path] = None,
    seed: Optional[int] = None,
) -> dict[str, Any]:
    """Generate one simulated reading, evaluate it, and save it to CSV storage.

    Intended to be called only after an explicit user action (such as clicking
    the "Generate New Reading" button).

    Args:
        file_path: Optional custom CSV path (defaults to ``DEFAULT_DATA_FILE``).
        seed: Optional integer seed for reproducible sensor generation.

    Returns:
        A dictionary containing ``reading``, ``aqi``, ``alert``, and ``saved``
        (``True`` if newly stored, ``False`` if an identical duplicate already
        existed).

    Raises:
        ValueError: If generation, validation, or duplicate-conflict checks fail.
        OSError: If writing to disk fails.
    """
    raw_reading = generate_sensor_reading(seed=seed)
    snapshot = evaluate_reading(raw_reading)
    saved = save_sensor_reading(snapshot["reading"], file_path=file_path)
    return {
        **snapshot,
        "saved": saved,
    }


def load_dashboard_history(
    file_path: Optional[str | Path] = None,
) -> dict[str, Any]:
    """Load saved CSV history and prepare summary metadata for the dashboard.

    Never creates, generates, or modifies CSV files.

    Args:
        file_path: Optional custom CSV path (defaults to ``DEFAULT_DATA_FILE``).

    Returns:
        A dictionary containing ``records``, ``total_count``, ``has_history``,
        ``latest_timestamp``, and ``latest_snapshot`` (or ``None`` if empty).

    Raises:
        ValueError: If stored CSV records are malformed or invalid.
        OSError: If reading the CSV file fails.
    """
    records = load_sensor_readings(file_path=file_path)
    if not records:
        return {
            "records": [],
            "total_count": 0,
            "has_history": False,
            "latest_timestamp": None,
            "latest_snapshot": None,
        }

    latest_record = records[-1]
    return {
        "records": records,
        "total_count": len(records),
        "has_history": True,
        "latest_timestamp": latest_record["timestamp"],
        "latest_snapshot": evaluate_reading(latest_record),
    }


def prepare_historical_chart_data(
    records: Iterable[Mapping[str, Any]],
) -> pd.DataFrame:
    """Prepare a chronologically ordered Pandas DataFrame for historical trend charts.

    Validates all records, computes the educational PM-based indicative AQI for
    each record via :func:`calculate_indicative_aqi`, converts timestamps to
    UTC ``datetime64[ns, UTC]``, and preserves chronological order without
    mutating the caller's input records.

    Args:
        records: Iterable of saved simulated sensor reading dictionaries.

    Returns:
        A Pandas DataFrame with columns ``CHART_COLUMNS``. Returns an empty
        schema-consistent DataFrame when ``records`` is empty.

    Raises:
        ValueError: If any record is invalid.
    """
    validated_records = validate_sensor_records(records)
    if not validated_records:
        empty_data: dict[str, pd.Series] = {
            "timestamp": pd.Series(dtype="datetime64[ns, UTC]")
        }
        for col in CHART_COLUMNS[1:]:
            empty_data[col] = pd.Series(dtype="float64")
        return pd.DataFrame(empty_data, columns=list(CHART_COLUMNS))

    rows: list[dict[str, Any]] = []
    for rec in validated_records:
        aqi_result = calculate_indicative_aqi(rec)
        rows.append(
            {
                "timestamp": rec["timestamp"],
                "pm25": rec["pm25"],
                "pm10": rec["pm10"],
                "indicative_aqi": aqi_result["indicative_aqi"],
                "co": rec["co"],
                "co2": rec["co2"],
                "temperature": rec["temperature"],
                "humidity": rec["humidity"],
            }
        )

    df = pd.DataFrame(rows, columns=list(CHART_COLUMNS))
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    for col in CHART_COLUMNS[1:]:
        df[col] = df[col].astype("float64")

    return df.sort_values("timestamp", kind="mergesort").reset_index(drop=True)


def prepare_csv_download_bytes(
    records: Iterable[Mapping[str, Any]],
) -> Optional[bytes]:
    """Serialize validated historical sensor readings into UTF-8 CSV bytes in memory.

    Preserves the established ``CSV_COLUMNS`` order and chronological sorting
    by timestamp without mutating caller inputs or touching files on disk.
    Calculated AQI and alert fields are intentionally excluded.

    Args:
        records: Iterable of saved simulated sensor reading dictionaries.

    Returns:
        UTF-8 encoded CSV bytes when at least one valid record is provided, or
        ``None`` when ``records`` is empty.

    Raises:
        ValueError: If any record fails validation.
    """
    validated_records = validate_sensor_records(records)
    if not validated_records:
        return None

    ordered_records = sorted(
        validated_records,
        key=lambda rec: datetime.fromisoformat(rec["timestamp"]),
    )

    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=list(CSV_COLUMNS),
        lineterminator="\n",
    )
    writer.writeheader()
    for rec in ordered_records:
        writer.writerow({col: rec[col] for col in CSV_COLUMNS})

    return buffer.getvalue().encode("utf-8")


def _render_alert_banner(st: Any, alert: Mapping[str, Any]) -> None:
    """Render the educational pollution alert using an appropriate Streamlit callout."""
    level = alert["alert_level"]
    headline = f"**Educational Alert Level: {level}** — {alert['message']}"
    if level == "Normal":
        st.success(headline)
    elif level in ("Advisory", "Warning"):
        st.warning(headline)
    else:
        st.error(headline)


def main(data_file: Optional[str | Path] = None) -> None:
    """Render the Streamlit IoT Air Quality & Pollution Monitoring Dashboard."""
    import streamlit as st

    target_file = Path(data_file) if data_file is not None else DEFAULT_DATA_FILE

    st.set_page_config(
        page_title="IoT-Based Air Quality & Pollution Monitoring Dashboard",
        layout="wide",
    )

    # A. Project Header
    st.title("IoT-Based Air Quality & Pollution Monitoring Dashboard")
    st.write(
        "A beginner-friendly Python software simulation that generates synthetic "
        "environmental sensor readings, validates them, computes an educational "
        "PM-based indicative AQI estimate, evaluates rule-based pollution alerts, "
        "and stores historical records in local CSV format."
    )
    st.warning(SIMULATION_BANNER_TEXT)

    # Initialize session state without generating or saving any readings.
    if "latest_snapshot" not in st.session_state:
        st.session_state["latest_snapshot"] = None
    if "initialized_from_history" not in st.session_state:
        st.session_state["initialized_from_history"] = False

    # E. Explicit User Action — Generate New Reading
    action_feedback: Optional[tuple[str, str]] = None
    if st.button("Generate New Reading", type="primary"):
        try:
            result = generate_and_store_reading(file_path=target_file)
            st.session_state["latest_snapshot"] = {
                "reading": result["reading"],
                "aqi": result["aqi"],
                "alert": result["alert"],
            }
            st.session_state["initialized_from_history"] = True
            if result["saved"]:
                action_feedback = (
                    "success",
                    "Generated, validated, and saved a new simulated sensor reading.",
                )
            else:
                action_feedback = (
                    "info",
                    "An identical simulated reading already existed in storage and was not duplicated.",
                )
        except (ValueError, OSError) as exc:
            action_feedback = (
                "error",
                f"Could not generate or save simulated reading: {exc}",
            )

    if action_feedback is not None:
        kind, text = action_feedback
        if kind == "success":
            st.success(text)
        elif kind == "info":
            st.info(text)
        else:
            st.error(text)

    # Load historical summary (read-only; never generates or writes records).
    history: Optional[dict[str, Any]] = None
    history_error: Optional[str] = None
    try:
        history = load_dashboard_history(file_path=target_file)
    except (ValueError, OSError) as exc:
        history_error = str(exc)

    # On initial page load only, populate latest_snapshot from existing CSV history.
    if not st.session_state["initialized_from_history"]:
        if history is not None and history["latest_snapshot"] is not None:
            st.session_state["latest_snapshot"] = history["latest_snapshot"]
        st.session_state["initialized_from_history"] = True

    snapshot = st.session_state["latest_snapshot"]

    st.divider()

    if snapshot is None:
        st.info(
            "No simulated sensor readings are available yet. "
            "Click **Generate New Reading** above to create and store the first reading."
        )
    else:
        reading = snapshot["reading"]
        aqi = snapshot["aqi"]
        alert = snapshot["alert"]

        # B. Sensor Readings
        st.subheader("Latest Simulated Sensor Readings")
        st.caption(
            f"Timestamp (UTC): `{reading['timestamp']}` | "
            f"Data Source: `{reading['data_source']}` (Synthetic Software Simulation)"
        )

        row1 = st.columns(3)
        row1[0].metric("PM2.5 (µg/m³)", f"{reading['pm25']:.2f}")
        row1[1].metric("PM10 (µg/m³)", f"{reading['pm10']:.2f}")
        row1[2].metric("CO (ppm)", f"{reading['co']:.2f}")

        row2 = st.columns(3)
        row2[0].metric("CO₂ (ppm)", f"{reading['co2']:.2f}")
        row2[1].metric("Temperature (°C)", f"{reading['temperature']:.2f}")
        row2[2].metric("Humidity (%)", f"{reading['humidity']:.2f}")

        st.divider()

        # C. AQI Information
        st.subheader("Indicative PM-Based AQI Estimate (Educational)")
        aqi_cols = st.columns(3)
        aqi_cols[0].metric("Indicative AQI", f"{aqi['indicative_aqi']:.2f}")
        aqi_cols[1].metric("CPCB Category", aqi["category"])
        aqi_cols[2].metric("Dominant Particulate", aqi["dominant_pollutant"])
        st.info(
            f"{aqi['disclaimer']} "
            "(Calculated from simulated PM2.5 and PM10 values only; CO, CO₂, "
            "temperature, and humidity are displayed separately and excluded from AQI.)"
        )

        st.divider()

        # D. Pollution Alert
        st.subheader("Educational Pollution Alert")
        _render_alert_banner(st, alert)
        st.caption(
            f"Alert Timestamp (UTC): `{alert['timestamp']}` | "
            f"Data Source: `{alert['data_source']}` | "
            f"Official Warning: `{alert['is_official_warning']}`"
        )
        st.caption(alert["disclaimer"])

    st.divider()

    # Historical Record Summary
    st.subheader("Historical Record Summary")
    if history_error is not None:
        st.error(
            f"Unable to load historical CSV records from `{target_file}`: {history_error}"
        )
    elif history is not None:
        summary_cols = st.columns(3)
        summary_cols[0].metric("Total Saved Readings", history["total_count"])
        summary_cols[1].metric(
            "Latest Saved Timestamp (UTC)",
            history["latest_timestamp"] if history["latest_timestamp"] else "None yet",
        )
        summary_cols[2].metric(
            "Historical Records Available",
            "Yes" if history["has_history"] else "No",
        )
        st.caption(f"Local CSV storage path: `{target_file}` (simulated records only)")

    st.divider()

    # Historical Data Charts
    st.subheader("Historical Air Quality Trends")
    st.caption(
        "Time-series charts below use saved software-simulated readings only "
        "(`data_source='simulated'`). Indicative AQI is an educational PM-based "
        "estimate computed from PM2.5 and PM10, not an official CPCB AQI."
    )
    if history_error is not None:
        st.error(
            f"Historical charts cannot be displayed because saved CSV records are invalid: {history_error}"
        )
    elif history is None or history["total_count"] == 0:
        st.info(
            "No historical readings are saved yet. Click **Generate New Reading** "
            "above to create simulated readings and view historical air quality trends."
        )
    else:
        chart_df = prepare_historical_chart_data(history["records"])
        if len(chart_df) == 1:
            st.info(
                "Showing 1 saved simulated reading. Generate additional readings to "
                "observe multi-point trends over time."
            )

        for idx in range(0, len(HISTORICAL_CHART_SPECS), 2):
            pair = HISTORICAL_CHART_SPECS[idx : idx + 2]
            cols = st.columns(len(pair))
            for col_container, (field, title, y_label) in zip(cols, pair):
                col_container.markdown(f"**{title}**")
                col_container.line_chart(
                    chart_df,
                    x="timestamp",
                    y=field,
                    x_label="Timestamp (UTC)",
                    y_label=y_label,
                )

    st.divider()

    # Download Historical Data
    st.subheader("Download Historical Data")
    st.caption(
        f"Download all saved simulated sensor readings as UTF-8 CSV "
        f"(`{DOWNLOAD_FILENAME}`). Exporting reads existing history in memory "
        "and never modifies the stored CSV file."
    )
    if history_error is not None:
        st.error(
            f"CSV download is unavailable because saved historical records are invalid: {history_error}"
        )
    elif history is None or history["total_count"] == 0:
        st.info(
            "No historical sensor readings are available to download yet. "
            "Click **Generate New Reading** above to create simulated records first."
        )
    else:
        csv_bytes = prepare_csv_download_bytes(history["records"])
        if csv_bytes is not None:
            st.download_button(
                label="Download Historical CSV",
                data=csv_bytes,
                file_name=DOWNLOAD_FILENAME,
                mime="text/csv",
            )


if __name__ == "__main__":
    main()
