# 03 — Modules & Component Reference

> **Status:** Phase 10 Complete (All six core modules implemented, including historical trend charts and CSV download in `app.py`)

## Module Index

| Module | Path | Responsibility | Phase 1 Status |
| :--- | :--- | :--- | :--- |
| Package Init | `src/air_quality/__init__.py` | Package docstring, version (`0.1.0`), and `__all__` exports | Scaffolded |
| Dashboard App | `src/air_quality/app.py` | Interactive Streamlit dashboard with historical trend charts and read-only CSV export | Implemented (Phase 10) |
| Sensor Simulator | `src/air_quality/sensor_simulator.py` | Software simulation of 6 environmental parameters | Implemented (Phase 2) |
| Data Processor | `src/air_quality/data_processor.py` | Reading validation, DataFrame formatting, and summary stats | Implemented (Phase 3) |
| AQI Calculator | `src/air_quality/aqi_calculator.py` | Educational PM-based indicative AQI estimate using CPCB PM₂.₅/PM₁₀ breakpoints | Implemented (Phase 5) |
| Pollution Alerts | `src/air_quality/pollution_alerts.py` | Rule-based educational alert mapping from indicative AQI categories | Implemented (Phase 6) |
| Data Manager | `src/air_quality/data_manager.py` | Safe local CSV persistence, duplicate/conflict protection, and chronological loading | Implemented (Phase 7) |

---

## Planned Module Specifications (Phase 2+)

### 1. `sensor_simulator.py` *(Implemented — Phase 2)*
- **Constants:**
  - `SENSOR_RANGES`: Proposed min/max bounds and units for `pm25` (0–300 µg/m³), `pm10` (0–500 µg/m³), `co` (0–50 ppm), `co2` (350–2500 ppm), `temperature` (10–45 °C), and `humidity` (15–95 %).
  - `DATA_SOURCE_LABEL = "simulated"`: Explicit marker included in every generated record.
- **Public Functions:**
  - `generate_sensor_reading(seed=None, timestamp=None) -> dict`: Generates one synthetic reading dictionary with an ISO 8601 UTC timestamp, `data_source="simulated"`, and the six simulated parameters.
  - `generate_multiple_readings(count, seed=None, interval_seconds=60, start_time=None) -> list[dict]`: Generates `count` sequential synthetic readings spaced by `interval_seconds` using a single seeded `random.Random` instance.
- **Internal Working:** Uses Python's standard library (`random.Random`, `datetime`, `timezone`, `timedelta`) with uniform sampling rounded to 2 decimal places. `pm25` is generated first, and `pm10` is drawn from `[pm25, 500]` so `pm10 >= pm25` always holds. Invalid arguments raise `ValueError`.
- **Dependencies:** Python standard library only (`datetime`, `random`, `typing`).
- **Limitation:** Values are synthetic software outputs and do not represent real-world physical sensor measurements.

### 2. `data_processor.py` *(Implemented — Phase 3)*
- **Constants:**
  - `SENSOR_FIELDS`: `("pm25", "pm10", "co", "co2", "temperature", "humidity")`
  - `REQUIRED_COLUMNS`: `("timestamp", "data_source", *SENSOR_FIELDS)`
- **Public Functions:**
  - `validate_sensor_record(record) -> dict`: Validates a single record against all required keys, rejects unexpected keys, enforces timezone-aware ISO 8601 `timestamp`, requires `data_source="simulated"`, rejects non-numeric/boolean/NaN/infinite values, checks `SENSOR_RANGES` bounds, enforces `pm10 >= pm25`, and returns a clean copy without mutating the input.
  - `validate_sensor_records(records) -> list[dict]`: Validates an iterable of records (handling empty collections safely) and includes the failing record index in `ValueError` messages.
  - `readings_to_dataframe(records) -> pd.DataFrame`: Validates records first and converts them into a Pandas DataFrame with consistent `REQUIRED_COLUMNS`, preserving timestamps, `data_source`, and `float64` measurements (or an empty DataFrame with matching schema for empty input).
  - `compute_summary_statistics(data) -> dict`: Computes `count`, `mean`, `min`, `max`, and population standard deviation (`std`, `ddof=0`) for all six sensor parameters from either a DataFrame or raw record collection, returning `count=0` and `None` metrics for empty datasets. Does not compute AQI or pollution categories.
- **Error Handling:** Raises descriptive `ValueError` exceptions naming the affected field and problem; never silently replaces invalid values with zero or arbitrary defaults.
- **Dependencies:** Python standard library (`collections.abc`, `datetime`, `math`, `typing`), `pandas`, and `air_quality.sensor_simulator`.
- **Important Note:** Validated records and DataFrames remain **software-simulated data** (`data_source="simulated"`), not real physical sensor measurements.

### 3. `aqi_calculator.py` *(Implemented — Phase 5)*
- **Design Reference:** [06-aqi-methodology.md](06-aqi-methodology.md)
- **Public Functions:**
  - `calculate_pm25_subindex(pm25) -> float`: Computes CPCB PM₂.₅ sub-index with `I_LO - 1` when `I_LO > 50`; returns `500.0` for `pm25 > 250.0` (educational Severe convention).
  - `calculate_pm10_subindex(pm10) -> float`: Computes CPCB PM₁₀ sub-index with `I_LO - 1` when `I_LO > 50`; returns `500.0` for `pm10 > 430.0` (educational Severe convention).
  - `get_aqi_category(aqi_value) -> str`: Maps `0–500` to the six CPCB categories (`Good` through `Severe`).
  - `calculate_indicative_aqi(record) -> dict`: Validates `record` via `data_processor.validate_sensor_record()` without mutating inputs, computes `max(pm25_subindex, pm10_subindex)`, identifies `dominant_pollutant`, assigns `category`, and tags `is_official_cpcb_aqi=False`, `methodology="indicative_pm_based_cpcb_educational"`, and an explicit educational disclaimer.
- **Excluded Parameters:** `co`, `co2`, `temperature`, and `humidity` are intentionally excluded from AQI calculation.
- **Dependencies:** Python standard library (`collections.abc`, `math`, `typing`) and `air_quality.data_processor`.
- **Important Note:** Produces an **indicative educational estimate** from simulated single readings—never an official CPCB AQI measurement.

### 4. `pollution_alerts.py` *(Implemented — Phase 6)*
- **Constants:**
  - `ALERT_LEVEL_MAP`: Maps `Good → Normal`, `Satisfactory → Normal`, `Moderately Polluted → Advisory`, `Poor → Warning`, `Very Poor → High Alert`, `Severe → Critical`.
  - `ALERT_DISCLAIMER`: Explicit notice that alerts are educational outputs from simulated data, not official CPCB warnings or medical recommendations.
- **Public Function:**
  - `generate_pollution_alert(aqi_result, timestamp=None) -> dict`: Validates the `aqi_result` dictionary from `calculate_indicative_aqi()` (checking required fields, numeric bounds, category consistency with `get_aqi_category()`, valid particulate `dominant_pollutant`, and `is_official_cpcb_aqi is False`) without mutating inputs. Returns `timestamp`, `alert_level`, `aqi_value`, `category`, `dominant_pollutant`, `message`, `data_source="simulated"`, `is_official_warning=False`, and `disclaimer`.
- **Dependencies:** Python standard library (`collections.abc`, `datetime`, `math`, `typing`), `air_quality.aqi_calculator`, and `air_quality.sensor_simulator`.
- **Limitation:** Educational demonstration only—not an official government warning or health advisory.

### 5. `data_manager.py` *(Implemented — Phase 7)*
- **Constants:**
  - `CSV_COLUMNS`: `("timestamp", "pm25", "pm10", "co", "co2", "temperature", "humidity", "data_source")`
  - `DEFAULT_DATA_FILE`: `<project_root>/data/simulated_readings.csv` (importing the module never creates or modifies files).
- **Public Functions:**
  - `save_sensor_reading(record, file_path=None) -> bool`: Validates `record` via `validate_sensor_record()`, creates parent directories if needed, preserves existing history, skips identical duplicates (`False`), rejects conflicting sensor values sharing an existing timestamp (`ValueError`), sorts chronologically, writes to a temporary file in the target directory, and atomically replaces the CSV via `os.replace()` with guaranteed temp-file cleanup.
  - `load_sensor_readings(file_path=None) -> list[dict]`: Safely returns `[]` for missing or empty files, strictly validates CSV headers and every row (raising `ValueError` on malformed/invalid stored records instead of silently discarding them), and returns chronologically sorted records compatible with `data_processor`.
- **Dependencies:** Python standard library (`collections.abc`, `csv`, `datetime`, `os`, `pathlib`, `tempfile`, `typing`) and `air_quality.data_processor`.
- **Important Note:** All stored and loaded CSV records are software-simulated readings (`data_source="simulated"`).

### 6. `app.py` *(Implemented — Phases 8, 9 & 10)*
- **Launch Command (Windows PowerShell):**
  ```powershell
  $env:PYTHONPATH = "src"
  streamlit run src/air_quality/app.py
  ```
- **Integration, Chart & Export Helpers:**
  - `evaluate_reading(record) -> dict`: Validates a record and computes its indicative AQI and educational pollution alert.
  - `generate_and_store_reading(file_path=None, seed=None) -> dict`: Generates one simulated reading, evaluates it, and saves it via `save_sensor_reading()`.
  - `load_dashboard_history(file_path=None) -> dict`: Loads historical CSV readings (read-only) and computes summary counts, latest timestamp, and latest snapshot.
  - `prepare_historical_chart_data(records) -> pd.DataFrame`: Validates saved records without mutating inputs, computes each record's educational PM-based indicative AQI via `calculate_indicative_aqi()`, converts timestamps to UTC `datetime64[ns, UTC]`, and returns a chronologically sorted DataFrame with columns `("timestamp", "pm25", "pm10", "indicative_aqi", "co", "co2", "temperature", "humidity")`.
  - `prepare_csv_download_bytes(records) -> Optional[bytes]`: Validates saved records in memory (never touching disk or mutating inputs) and serializes them to UTF-8 CSV bytes in exact `CSV_COLUMNS` order (`timestamp, pm25, pm10, co, co2, temperature, humidity, data_source`) sorted chronologically, returning `None` for empty datasets. Excludes calculated AQI/alert fields.
- **UI Entry Point (`main(data_file=None)`):**
  - Renders the header and *"Simulation Only — Not Real-Time Environmental Monitoring."* banner, six sensor metric cards, indicative AQI section, educational alert section, **Generate New Reading** button, historical record summary, **Historical Air Quality Trends** (7 built-in `st.line_chart` plots), and **Download Historical Data** (`st.download_button` exporting `simulated_air_quality_history.csv` when valid history exists; hidden on empty or corrupt CSVs).
  - Handles empty (0 records), single-record (1 record), multi-record, and invalid-CSV states gracefully without fabricating data or modifying the CSV.
  - Uses `st.session_state` (`latest_snapshot`, `initialized_from_history`) to preserve displayed readings across reruns and prevent automatic generation or CSV writes on import, initial load, or rerun.
  - Guarded by `if __name__ == "__main__":` so importing `air_quality.app` has zero side effects.
- **Dependencies:** `streamlit` (imported inside `main()`), `pandas`, Python standard library (`collections.abc`, `csv`, `datetime`, `io`, `pathlib`, `sys`, `typing`), and all five internal `air_quality` modules. No extra dependencies required.
