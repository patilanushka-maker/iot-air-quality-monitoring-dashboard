# 02 — System Architecture Guide

This guide gives a beginner-friendly walkthrough of how the project is structured. For full technical diagrams, schemas, and module specs, refer to [docs/01-architecture.md](../docs/01-architecture.md), [docs/02-data-flow.md](../docs/02-data-flow.md), and [docs/03-modules.md](../docs/03-modules.md).

## 1. Why a Modular Layout?

Instead of placing all logic into one large script, the codebase under `src/air_quality/` is split into six focused modules. Each module handles a single step of the monitoring workflow using straightforward Python functions rather than complex classes or design patterns:

| Module | Plain-English Role |
| :--- | :--- |
| `sensor_simulator.py` | *(Implemented — Phase 2)* Creates realistic, bounded synthetic readings for the 6 environmental parameters. |
| `data_processor.py` | *(Implemented — Phase 3)* Strictly validates simulated readings (rejecting missing/extra fields, NaN/inf, out-of-range values, `pm10 < pm25`, or invalid timestamps), converts them to a schema-consistent Pandas DataFrame, and computes basic descriptive statistics (`count`, `mean`, `min`, `max`, `std`). Validated outputs remain simulated data. |
| `aqi_calculator.py` | *(Implemented — Phase 5)* Computes an educational PM-based indicative AQI score and CPCB category from validated simulated `PM2.5` and `PM10` readings (`is_official_cpcb_aqi=False`). |
| `pollution_alerts.py` | *(Implemented — Phase 6)* Maps indicative AQI categories to educational alert levels (`Normal` through `Critical`) with `data_source="simulated"` and `is_official_warning=False`. |
| `data_manager.py` | *(Implemented — Phase 7)* Validates and safely saves simulated readings to `data/simulated_readings.csv` using atomic temp-file writes, skips identical duplicates, rejects conflicting same-timestamp records, and reloads validated records in chronological order. |
| `app.py` | *(Implemented — Phases 8, 9 & 10)* Interactive Streamlit dashboard launched via `$env:PYTHONPATH = "src"; streamlit run src/air_quality/app.py`. Preserves state across reruns, generates/saves readings only on explicit button click, renders seven built-in time-series trend charts, and provides read-only in-memory UTF-8 CSV download (`simulated_air_quality_history.csv`) without modifying stored history. |

## 2. Educational AQI Calculation Approach (CPCB Reference — Implemented in Phase 5)

Air quality is estimated using a **deterministic, educational PM-based AQI demonstration** in `src/air_quality/aqi_calculator.py` based on India's CPCB National AQI breakpoint tables (no AI/ML):
- Individual sub-indices are computed for simulated `PM2.5` and `PM10` (µg/m³) via CPCB's piecewise-linear interpolation formula, applying the official `I_LO - 1` adjustment whenever `I_LO > 50`.
- For the open-ended `Severe` band (`PM2.5 > 250` µg/m³ or `PM10 > 430` µg/m³), the module returns `500.0` as an explicit educational software convention.
- The higher particulate sub-index becomes the indicative PM-based AQI score, mapped to the six CPCB categories (`Good`, `Satisfactory`, `Moderately Polluted`, `Poor`, `Very Poor`, `Severe`).
- `CO`, `CO₂`, `Temperature`, and `Humidity` are kept as separate displayed parameters and excluded from the AQI formula.
- Every output is explicitly labeled as an **educational/indicative PM-based estimate** (`is_official_cpcb_aqi = False`), never as an official CPCB AQI measurement.

See [docs/06-aqi-methodology.md](../docs/06-aqi-methodology.md) for official CPCB sources, full PM₂.₅/PM₁₀ breakpoint tables, compatibility analysis, and worked examples.

## 3. Educational Pollution Alert Mechanism (Implemented in Phase 6)

Alerts are generated in `src/air_quality/pollution_alerts.py` via `generate_pollution_alert(aqi_result)` using a simple, transparent category mapping:
- `Good` / `Satisfactory` → `Normal`
- `Moderately Polluted` → `Advisory`
- `Poor` → `Warning`
- `Very Poor` → `High Alert`
- `Severe` → `Critical`

Every alert validates the input AQI result without mutating it and returns a structured dictionary containing `timestamp`, `alert_level`, `aqi_value`, `category`, `dominant_pollutant`, `message`, `data_source="simulated"`, `is_official_warning=False`, and an explicit disclaimer that the alert is educational and not an official CPCB warning or medical recommendation.
