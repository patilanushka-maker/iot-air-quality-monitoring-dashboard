# 01 — Project Overview

## 1. Project Objective

The objective of the **IoT-Based Air Quality & Pollution Monitoring Dashboard** is to build a clean, beginner-friendly Python software simulation that models how an environmental monitoring system works end-to-end:

1. Simulating multi-sensor air quality readings (`PM2.5`, `PM10`, `CO`, `CO₂`, `Temperature`, and `Humidity`).
2. Validating and structuring readings with Pandas.
3. Computing rule-based Air Quality Index (AQI) scores and categories.
4. Detecting pollution threshold breaches and generating alerts.
5. Saving and loading historical readings in CSV format.
6. Presenting live-style metrics, alerts, and trend charts in an interactive Streamlit dashboard.

## 2. Real-World Problem

Air pollution is a major environmental and public-health challenge in urban centers, industrial zones, and poorly ventilated indoor spaces. Fine particulates (`PM2.5`, `PM10`) and gases (`CO`, `CO₂`) can fluctuate rapidly based on traffic, weather, industrial output, or indoor occupancy. Without continuous monitoring, clear AQI interpretation, and timely alerts, communities and facility operators lack actionable visibility into air quality conditions.

## 3. Industry Relevance

In smart cities, industrial safety, HVAC/building automation, and environmental telemetry, software pipelines sit behind every sensor network. Even before deploying physical hardware, engineers build **digital software simulations** to:
- Design and test data schemas, AQI formulas, and alert thresholds safely.
- Validate dashboard UX and historical analytics workflows without hardware procurement delays.
- Practice modular software engineering and automated testing (`pytest`).

## 4. Software Simulation Approach

This project is strictly a **Python software simulation**—not a physical IoT hardware build:
- **No physical hardware:** No ESP32, Arduino, physical gas/particulate sensors, MQTT brokers, cloud IoT platforms, or external APIs are connected.
- **Standard-library synthetic generation (Phase 2):** `src/air_quality/sensor_simulator.py` uses Python's `random.Random` (with optional integer `seed` for reproducibility) to sample bounded synthetic values for `PM2.5` (0–300 µg/m³), `PM10` (0–500 µg/m³, always `>= PM2.5`), `CO` (0–50 ppm), `CO₂` (350–2500 ppm), `Temperature` (10–45 °C), and `Humidity` (15–95 %), tagged with ISO 8601 UTC timestamps.
- **Explicit data labeling:** Every generated record includes `data_source = "simulated"`, and the Streamlit dashboard displays a prominent *"Simulation Only — Not Real-Time Environmental Monitoring."* banner.
- **No fabricated accuracy:** Synthetic readings are not real sensor measurements, and the project makes no claims about real-world sensor calibration, hardware precision, or live environmental monitoring.

For full parameter ranges and simulation details, see [docs/04-dataset-and-model.md](../docs/04-dataset-and-model.md).

## 5. Project Limitations

- **Synthetic data only:** Output cannot be used for real-world health, safety, or regulatory compliance decisions.
- **Deterministic & rule-based:** Intentionally excludes AI/machine learning forecasting to keep the logic transparent and beginner-friendly.
- **Local CSV storage:** Designed for local single-user portfolio demonstration rather than high-throughput distributed time-series databases.
- **Educational scope only:** All 10 planned development phases (simulation, validation, indicative PM-based CPCB AQI, rule-based alerts, safe local CSV storage, Streamlit dashboard, historical trend charts, and read-only CSV export) are implemented strictly as an educational software simulation, not an official monitoring or alerting system.
