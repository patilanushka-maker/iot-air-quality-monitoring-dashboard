# IoT-Based Air Quality and Pollution Monitoring Dashboard

**Project Type:** Python Software Simulation (Educational and Portfolio Project)  
**Status:** Complete (All 10 Development Phases Implemented and Verified with 201 Passing Tests)

---

## Executive Summary

The **IoT-Based Air Quality and Pollution Monitoring Dashboard** is a modular Python software simulation that demonstrates how an environmental telemetry pipeline operates from data generation through analytics, alerting, historical storage, and executive visualization.

For engineering and management stakeholders, the project demonstrates:
- Clean separation of concerns across six focused Python modules.
- Strict input validation and atomic file-based persistence to prevent data corruption or silent errors.
- Transparent, rule-based air quality scoring aligned with India's CPCB National Air Quality Index (NAQI) breakpoint methodology for particulate matter.
- Interactive monitoring, historical trend visualization, and read-only CSV data export through a Streamlit web interface.
- Automated verification with 201 unit and integration tests using Pytest.

> **Simulation Notice:** This project is a pure software simulation. It does not connect to physical IoT hardware (such as ESP32, Arduino, or real gas/particulate sensors), MQTT brokers, cloud IoT platforms, or external environmental APIs. All readings are synthetically generated in Python and explicitly labeled `data_source="simulated"`.

---

## Dashboard Preview

### 1. Header, Simulation Notice, and Latest Simulated Sensor Readings
![Dashboard Header and Sensor Readings](Images/P3%20Out%20S1.jpg)

### 2. Indicative PM-Based AQI Estimate and Educational Pollution Alert
![Indicative AQI and Educational Pollution Alert](Images/P3%20Out%20S2.jpg)

### 3. Historical Record Summary and Particulate Concentration Trends
![Historical Record Summary and Particulate Trends](Images/P3%20Out%20S3.jpg)

### 4. Indicative PM-Based AQI and CO Concentration Trends
![Indicative AQI and CO Trend Charts](Images/P3%20Out%20S4.jpg)

---

## Key Features

1. **Synthetic Multi-Sensor Simulation (`sensor_simulator.py`):**
   - Generates bounded, UTC ISO 8601 timestamped synthetic readings for six parameters: `PM2.5` (ug/m3), `PM10` (ug/m3, enforced `PM10 >= PM2.5`), `CO` (ppm), `CO2` (ppm), `Temperature` (C), and `Humidity` (%).
   - Supports an optional integer random `seed` for reproducible sequences and tags every record with `data_source="simulated"`.

2. **Strict Data Validation and Processing (`data_processor.py`):**
   - Validates every record for exact required fields, valid data types, finite numeric values (rejecting booleans, `NaN`, and infinity), configured physical ranges, `pm10 >= pm25`, and timezone-aware ISO 8601 timestamps.
   - Converts validated collections into schema-consistent Pandas DataFrames and computes summary statistics (`count`, `mean`, `min`, `max`, `std`) without mutating caller inputs.

3. **Educational PM-Based Indicative AQI (`aqi_calculator.py`):**
   - Calculates `PM2.5` and `PM10` sub-indices using India's CPCB National AQI breakpoint tables and piecewise-linear interpolation, applying the official `I_LO - 1` adjustment whenever `I_LO > 50`.
   - Applies a documented software convention (`500.0`) for the open-ended `Severe` band (`PM2.5 > 250` ug/m3 or `PM10 > 430` ug/m3).
   - Selects the higher particulate sub-index, identifies the dominant particulate, assigns the CPCB category (`Good`, `Satisfactory`, `Moderately Polluted`, `Poor`, `Very Poor`, `Severe`), and explicitly sets `is_official_cpcb_aqi=False`.
   - Excludes `CO`, `CO2`, `Temperature`, and `Humidity` from the AQI calculation.

4. **Rule-Based Educational Pollution Alerts (`pollution_alerts.py`):**
   - Maps CPCB categories to clear alert levels: `Good` and `Satisfactory` -> `Normal`, `Moderately Polluted` -> `Advisory`, `Poor` -> `Warning`, `Very Poor` -> `High Alert`, and `Severe` -> `Critical`.
   - Returns structured alerts with UTC timestamps, `data_source="simulated"`, `is_official_warning=False`, and an explicit non-official disclaimer.

5. **Safe Local CSV Storage (`data_manager.py`):**
   - Persists validated readings to `data/simulated_readings.csv` using a temporary file and atomic replacement (`os.replace()`), cleaning up temporary files on both success and failure.
   - Skips identical duplicate records, rejects conflicting sensor readings that share an existing timestamp, and reloads validated records in chronological order.

6. **Interactive Streamlit Dashboard (`app.py`):**
   - Displays a prominent simulation disclaimer banner and six sensor metric cards.
   - Generates and saves new readings only when the user explicitly clicks **Generate New Reading** (never on module import, initial page load, or normal Streamlit reruns).
   - Preserves the active reading across reruns using Streamlit session state.
   - Renders seven built-in Streamlit time-series line charts (`PM2.5`, `PM10`, `Indicative PM-Based AQI`, `CO`, `CO2`, `Temperature`, `Humidity`) strictly from saved CSV history.
   - Provides a read-only, in-memory UTF-8 CSV export (`simulated_air_quality_history.csv`) without modifying the stored history file.

---

## AQI Methodology Disclaimer

> This project calculates an educational indicative PM-based AQI estimate. It does not calculate or report an official CPCB AQI.

Official CPCB National AQI reporting requires calibrated physical monitoring stations, 24-hour and 8-hour averaging periods (with at least 16 hours of valid data), and at least 3 of 8 regulated pollutants (including `CO` in 8-hour `mg/m3`). Full CPCB references, breakpoint tables, and compatibility analysis are documented in [docs/06-aqi-methodology.md](docs/06-aqi-methodology.md).

---

## System Architecture

```text
sensor_simulator.py -> data_processor.py -> aqi_calculator.py -> pollution_alerts.py
                                |                   |                     |
                                v                   v                     v
                        data_manager.py --------> app.py (Streamlit Dashboard, Charts, CSV Export)
                     (data/simulated_readings.csv)
```

---

## Technology Stack

- **Language:** Python 3.x (standard library: `random`, `datetime`, `csv`, `io`, `math`, `os`, `pathlib`, `tempfile`)
- **Dashboard and Built-in Charts:** Streamlit
- **Tabular Data Processing:** Pandas
- **Persistence:** Local UTF-8 CSV (`data/simulated_readings.csv`)
- **Testing:** Pytest

---

## Installation and Usage

### 1. Install Dependencies

From the project root directory:

```powershell
pip install -r requirements.txt
```

### 2. Run the Streamlit Dashboard (Windows PowerShell)

From the project root directory:

```powershell
$env:PYTHONPATH = "src"
streamlit run src/air_quality/app.py
```

The dashboard will open at `http://localhost:8501`.

### 3. Run the Automated Test Suite (Windows PowerShell)

From the project root directory:

```powershell
$env:PYTHONPATH = "src"
pytest -q
```

---

## CSV Storage and Export Schema

- **Local Storage Path:** `data/simulated_readings.csv` (created only after the user clicks **Generate New Reading**; ignored by Git so personal runtime data is not committed).
- **Download Filename:** `simulated_air_quality_history.csv` (UTF-8 encoded, prepared in memory without altering the stored CSV file).
- **Column Order:** `timestamp, pm25, pm10, co, co2, temperature, humidity, data_source`
- Calculated AQI and alert fields are intentionally excluded from the stored sensor-history CSV and derived deterministically from validated records.

---

## Repository Structure

```text
IoT-Based Air Quality & Pollution Monitoring Dashboard/
├── src/
│   └── air_quality/
│       ├── __init__.py
│       ├── app.py
│       ├── sensor_simulator.py
│       ├── data_processor.py
│       ├── aqi_calculator.py
│       ├── pollution_alerts.py
│       └── data_manager.py
├── data/
│   └── .gitkeep
├── Images/
│   ├── .gitkeep
│   ├── P3 Out S1.jpg
│   ├── P3 Out S2.jpg
│   ├── P3 Out S3.jpg
│   └── P3 Out S4.jpg
├── tests/
│   ├── __init__.py
│   ├── test_sensor_simulator.py
│   ├── test_data_processor.py
│   ├── test_aqi_calculator.py
│   ├── test_pollution_alerts.py
│   ├── test_data_manager.py
│   └── test_app.py
├── docs/
│   ├── README.md
│   ├── 01-architecture.md
│   ├── 02-data-flow.md
│   ├── 03-modules.md
│   ├── 04-dataset-and-model.md
│   ├── 05-execution-and-validation-log.md
│   └── 06-aqi-methodology.md
├── technical-docs/
│   ├── 01-project-overview.md
│   ├── 02-system-architecture.md
│   └── 03-testing.md
├── .gitignore
├── requirements.txt
├── LICENSE
└── README.md
```

---

## Technical Documentation

- [docs/README.md](docs/README.md): Master technical documentation index.
- [docs/01-architecture.md](docs/01-architecture.md): System architecture, software layers, and design decisions.
- [docs/02-data-flow.md](docs/02-data-flow.md): End-to-end data flow, CSV schema, and error handling.
- [docs/03-modules.md](docs/03-modules.md): Detailed module reference and public function interfaces.
- [docs/04-dataset-and-model.md](docs/04-dataset-and-model.md): Simulated sensor ranges, CSV storage rules, and rule-based logic.
- [docs/05-execution-and-validation-log.md](docs/05-execution-and-validation-log.md): Chronological implementation and verification log across all phases.
- [docs/06-aqi-methodology.md](docs/06-aqi-methodology.md): Official CPCB NAQI reference, PM2.5/PM10 breakpoint tables, and educational calculation conventions.
- [technical-docs/01-project-overview.md](technical-docs/01-project-overview.md): Beginner-friendly overview, industry relevance, and limitations.
- [technical-docs/02-system-architecture.md](technical-docs/02-system-architecture.md): Plain-English component guide and alert rules.
- [technical-docs/03-testing.md](technical-docs/03-testing.md): Automated Pytest strategy and test coverage overview.

---

## Scope and Limitations

- **Synthetic Data Only:** Outputs are software-generated (`data_source="simulated"`) and must not be used for real-world health, medical, safety, or regulatory decisions.
- **Deterministic Logic:** Uses rule-based CPCB PM2.5/PM10 breakpoints and category-to-alert mappings with no AI or machine learning models.
- **Local Persistence:** Stores historical readings in local CSV files rather than a cloud or time-series database.
- **No External Credentials Required:** The project runs fully offline with no API keys, cloud accounts, or hardware dependencies.

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
