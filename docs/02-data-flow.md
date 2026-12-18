# 02 — Data Flow

> **Status:** Complete — Reflects Implemented End-to-End Pipeline

## 1. End-to-End Pipeline

Every simulated monitoring cycle triggered by clicking **Generate New Reading** in the Streamlit dashboard follows six stages:

```mermaid
flowchart TD
    S1["1. Sensor Simulation<br/>Generate 6 synthetic readings + UTC ISO 8601 timestamp + data_source='simulated'"] --> S2["2. Validation & Processing<br/>Verify schema, finite numeric bounds, pm10 >= pm25, and timezone"]
    S2 --> S3["3. Educational PM-Based AQI<br/>Compute PM2.5 & PM10 sub-indices (CPCB breakpoints), max score & category"]
    S3 --> S4["4. Educational Pollution Alert<br/>Map CPCB category to Normal / Advisory / Warning / High Alert / Critical"]
    S4 --> S5["5. Safe CSV Persistence<br/>Atomic write to data/simulated_readings.csv (dedup & conflict checks)"]
    S5 --> S6["6. Dashboard, Charts & Export<br/>Display metrics, 7 built-in line charts, and read-only in-memory CSV download"]
```

## 2. Stage-by-Stage Breakdown

1. **Data Generation (`sensor_simulator.py`):** Produces a dictionary with `timestamp` (UTC ISO 8601), `data_source="simulated"`, and bounded synthetic values for `pm25`, `pm10` (`>= pm25`), `co`, `co2`, `temperature`, and `humidity`.
2. **Validation & Processing (`data_processor.py`):** Enforces exact 8-field schema, rejects missing/unexpected fields, rejects non-numeric/boolean/NaN/infinite values, checks `SENSOR_RANGES` and `pm10 >= pm25`, and supports Pandas DataFrame conversion and descriptive statistics (`count`, `mean`, `min`, `max`, `std`) without mutating inputs.
3. **Educational Indicative AQI (`aqi_calculator.py`):** Computes PM₂.₅ and PM₁₀ sub-indices using CPCB breakpoints and the `I_LO - 1` adjustment when `I_LO > 50` (with `500.0` as an educational convention for the open-ended Severe band), excludes `CO`, `CO₂`, `Temperature`, and `Humidity`, and tags `is_official_cpcb_aqi=False`.
4. **Educational Pollution Alert (`pollution_alerts.py`):** Validates the AQI result and maps the CPCB category to `Normal`, `Advisory`, `Warning`, `High Alert`, or `Critical` with `data_source="simulated"` and `is_official_warning=False`.
5. **Safe CSV Storage (`data_manager.py`):** Persists the 8 validated sensor fields to `data/simulated_readings.csv` using a temporary file and atomic `os.replace()`, skips identical duplicates (`False`), rejects conflicting sensor values sharing an existing timestamp (`ValueError`), and reloads validated records in chronological order.
6. **Dashboard Visualization & Export (`app.py`):** Displays the latest reading via `st.session_state` (never auto-generating on import, initial load, or reruns), renders seven built-in `st.line_chart` historical trend plots (computing each historical point's indicative AQI on the fly via `calculate_indicative_aqi()`), and provides a read-only in-memory UTF-8 CSV download (`simulated_air_quality_history.csv`).

## 3. Stored Sensor CSV Schema (`data/simulated_readings.csv` & Export)

Calculated AQI and alert fields are intentionally **not** stored in the sensor-history CSV; they are derived deterministically from validated sensor records.

| Column Order | Field | Type | Example (Illustrative Only) | Description |
| :---: | :--- | :--- | :--- | :--- |
| 1 | `timestamp` | `str` (ISO 8601 UTC) | `2026-01-01T12:00:00+00:00` | UTC simulation timestamp |
| 2 | `pm25` | `float` | `28.4` | Simulated PM2.5 (µg/m³) |
| 3 | `pm10` | `float` | `52.1` | Simulated PM10 (µg/m³, always `>= pm25`) |
| 4 | `co` | `float` | `1.2` | Simulated Carbon Monoxide (ppm) |
| 5 | `co2` | `float` | `620.0` | Simulated Carbon Dioxide (ppm) |
| 6 | `temperature` | `float` | `26.5` | Simulated ambient temperature (°C) |
| 7 | `humidity` | `float` | `54.0` | Simulated relative humidity (%) |
| 8 | `data_source` | `str` | `simulated` | Explicit marker distinguishing synthetic data from hardware |

## 4. Error Handling & Data Safety

- Invalid, out-of-range, `NaN`, infinite, or `pm10 < pm25` inputs raise clear `ValueError` exceptions and are never silently replaced with zeros or defaults.
- Missing or empty CSV files safely return `[]` without auto-creating files or fabricating sample data.
- Malformed or corrupt CSV files raise `ValueError` and display clear error banners in the dashboard without offering invalid charts or downloads.
- Temporary write files are always cleaned up on both success and failure.
