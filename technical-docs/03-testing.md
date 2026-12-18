# 03 — Testing Strategy

> **Status:** Phase 10 Complete — Full unit, integration, chart-data, and CSV-export test suite implemented for all six modules

## 1. Testing Philosophy

Automated testing with **Pytest** ensures that each module behaves predictably as features are added in Phase 2+. Because the application is cleanly separated into pure-Python logic modules (`sensor_simulator`, `data_processor`, `aqi_calculator`, `pollution_alerts`, `data_manager`) and a thin UI layer (`app`), almost all core behavior can be verified quickly without launching the Streamlit browser UI.

## 2. Planned Test Suite Structure

As each module is implemented in `src/air_quality/`, a matching test file will be added under `tests/`:

| Planned Test File | Target Module | What It Will Verify |
| :--- | :--- | :--- |
| `tests/test_sensor_simulator.py` *(Implemented — Phase 2)* | `sensor_simulator.py` | All 6 parameters present, values within expected bounds, `pm10 >= pm25`, valid UTC ISO 8601 timestamps, `data_source == "simulated"`, deterministic seed behavior, and invalid-input `ValueError` checks. |
| `tests/test_data_processor.py` *(Implemented — Phase 3)* | `data_processor.py` | Strict schema validation (missing/unexpected fields, non-numeric, NaN/inf, out-of-range, `pm10 < pm25`, invalid `data_source`/timestamp), empty-input handling, DataFrame column consistency, exact summary statistics, and caller input immutability. |
| `tests/test_aqi_calculator.py` *(Implemented — Phase 5)* | `aqi_calculator.py` | Official CPCB PM₂.₅ (`0, 30, 60, 90, 120, 250`) and PM₁₀ (`0, 50, 100, 250, 350, 430`) breakpoints, linear interpolation with `I_LO > 50` adjustment, open-ended `Severe` convention (`500.0`), dominant particulate selection, all 6 CPCB categories, `is_official_cpcb_aqi == False`, CO/CO₂ exclusion, input immutability, and invalid-input `ValueError` checks. |
| `tests/test_pollution_alerts.py` *(Implemented — Phase 6)* | `pollution_alerts.py` | All 6 category-to-alert mappings (`Good`/`Satisfactory → Normal`, `Moderately Polluted → Advisory`, `Poor → Warning`, `Very Poor → High Alert`, `Severe → Critical`), AQI/dominant pollutant passthrough, UTC ISO 8601 timestamps, `data_source="simulated"`, `is_official_warning=False`, immutability, and invalid/mismatched/missing field `ValueError` checks. |
| `tests/test_data_manager.py` *(Implemented — Phase 7)* | `data_manager.py` | Valid CSV saves/loads in `tmp_path`, missing parent directory creation, exact column order, identical duplicate skipping, same-timestamp conflict rejection, malformed CSV rejection, chronological sorting, atomic temp-file cleanup on success/failure, and side-effect-free module imports. |
| `tests/test_app.py` *(Implemented — Phases 8, 9 & 10)* | `app.py` | End-to-end dashboard integration (`evaluate_reading`, `generate_and_store_reading`, `load_dashboard_history`), `prepare_historical_chart_data()` (7 charts, empty/single/multi-record, chronological AQI), `prepare_csv_download_bytes()` (exact `CSV_COLUMNS`, UTF-8, `simulated_air_quality_history.csv`, read-only byte integrity, empty/corrupt safety), and session-state persistence using `tmp_path`. |

## 3. Verification Checks by Phase

- **Phase 1 (Current):** Verify that the `air_quality` package and all 6 submodules under `src/air_quality/` are importable without errors and that the project directory structure matches specification.
- **Phase 2+ (Upcoming):** Run `pytest` from the project root after each module is implemented, using `tmp_path` fixtures so tests never pollute the real `data/` directory.

## 4. Planned Test Commands

Once dependencies are installed in Phase 2:

```powershell
# Run all tests with verbose output
$env:PYTHONPATH = "src"
pytest -v
```
