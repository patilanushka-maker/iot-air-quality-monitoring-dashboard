# 01 — System Architecture

> **Status:** Complete — All 10 Development Phases Implemented & Verified

## 1. High-Level Overview

The application is a **local, modular Python software simulation** of an IoT air quality monitoring pipeline. Rather than connecting to physical microcontrollers (e.g., ESP32) or cloud brokers (e.g., MQTT), a dedicated standard-library simulator module produces clearly labeled synthetic sensor telemetry (`data_source="simulated"`) that flows through clean, single-responsibility Python modules into an interactive Streamlit dashboard.

## 2. Software Layers

| Layer | Module(s) | Responsibility |
| :--- | :--- | :--- |
| **Simulation Layer** | `sensor_simulator.py` | Generates bounded, UTC-timestamped synthetic readings for 6 environmental parameters using Python's standard library. |
| **Processing Layer** | `data_processor.py` | Validates reading schemas/types/ranges, converts records to Pandas DataFrames, and computes basic summary statistics. |
| **Analytics & Rules Layer** | `aqi_calculator.py`, `pollution_alerts.py` | Computes educational PM-based indicative AQI sub-indices/categories (CPCB PM₂.₅/PM₁₀ breakpoints) and maps categories to educational alert levels. |
| **Persistence Layer** | `data_manager.py` | Safely saves and loads historical simulated records in `data/simulated_readings.csv` using atomic temp-file replacement, duplicate skipping, and conflict rejection. |
| **Presentation Layer** | `app.py` | Renders the interactive Streamlit dashboard with session-state persistence, 7 built-in `st.line_chart` historical trend charts, and read-only in-memory CSV download (`simulated_air_quality_history.csv`). |

## 3. Architecture Diagram

```mermaid
flowchart LR
    SIM["sensor_simulator.py<br/>(Simulated 6 Sensors)"] --> PROC["data_processor.py<br/>(Validation & Summary Stats)"]
    PROC --> AQI["aqi_calculator.py<br/>(Educational PM-Based AQI)"]
    AQI --> ALERT["pollution_alerts.py<br/>(Rule-Based Educational Alerts)"]
    PROC --> MGR["data_manager.py<br/>(Atomic CSV in data/)"]
    MGR --> APP["app.py<br/>(Streamlit + Built-in Charts + CSV Export)"]
    AQI --> APP
    ALERT --> APP
```

## 4. Technology Stack & Design Decisions

| Component | Technology | Rationale |
| :--- | :--- | :--- |
| Core Language | Python 3.x (stdlib: `random`, `datetime`, `csv`, `io`, `math`, `os`, `pathlib`, `tempfile`) | Readable, beginner-friendly, zero unnecessary external dependencies |
| Dashboard & Charts | Streamlit (built-in `st.metric`, `st.line_chart`, `st.download_button`) | Fast interactive dashboard and time-series charts in pure Python without extra charting libraries |
| Data Handling | Pandas | Clean tabular DataFrame conversion, summary statistics, and UTC datetime handling for charts |
| Storage | Local UTF-8 CSV (`data/simulated_readings.csv`) | Zero-setup, human-inspectable persistence with atomic replacement |
| Testing | Pytest | Simple, expressive unit and integration testing |

## 5. Design Principles

- **Beginner-friendly simplicity:** Plain functions and straightforward data structures (`dict`, `DataFrame`) without complex OOP hierarchies or unnecessary design patterns.
- **Clear separation of concerns:** Each module has one well-defined responsibility and can be unit-tested independently.
- **Strict simulation transparency:** Explicit `data_source="simulated"`, `is_official_cpcb_aqi=False`, and `is_official_warning=False` markers throughout; no physical hardware claims, no invented sensor calibration, and no AI/ML complexity.
