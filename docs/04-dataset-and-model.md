# 04 — Simulated Dataset & Rule-Based Model

> **Status:** Phase 7 — Sensor Simulation, Data Validation, Educational PM-Based AQI, Rule-Based Pollution Alerts, and Safe Local CSV Storage Implemented

## 1. No AI / Machine Learning Scope

This project intentionally uses **deterministic software simulation and rule-based domain logic** rather than AI or machine learning. There is no model training, neural network, or predictive ML pipeline. All air quality classifications and alerts are computed transparently from standard AQI breakpoint tables and explicit threshold rules.

## 2. Proposed Simulated Sensor Parameters (Implemented in Phase 2)

All six parameters are synthetically generated in `src/air_quality/sensor_simulator.py` using Python's standard library (`random.Random` and `datetime`). Values represent **synthetic software outputs** and do not represent actual environmental measurements or calibrated physical sensor readings.

| Parameter | Key | Unit | Minimum | Maximum | Environmental Significance |
| :--- | :--- | :--- | ---: | ---: | :--- |
| **PM2.5** | `pm25` | µg/m³ | `0` | `300` | Fine inhalable particles that penetrate deep into the lungs |
| **PM10** | `pm10` | µg/m³ | `0` | `500` | Coarse dust, pollen, and smoke particles (always generated with `PM10 >= PM2.5`) |
| **CO** | `co` | ppm | `0` | `50` | Carbon monoxide from incomplete combustion |
| **CO₂** | `co2` | ppm | `350` | `2500` | Indoor/ambient ventilation and air freshness indicator |
| **Temperature** | `temperature` | °C | `10` | `45` | Ambient thermal context affecting air dispersion |
| **Humidity** | `humidity` | % | `15` | `95` | Relative moisture level affecting comfort and particulate behavior |

### Simulation Mechanics
- **Generation Method:** Uniform random sampling within each parameter's proposed range (rounded to 2 decimal places). `pm25` is sampled first, then `pm10` is sampled from `[pm25, 500]` to preserve the physical constraint `PM10 >= PM2.5`.
- **Random Seed Support:** Both `generate_sensor_reading()` and `generate_multiple_readings()` accept an optional integer `seed` to create a local `random.Random(seed)` instance so sequences are fully reproducible.
- **Timestamp Format:** Every record includes a UTC timestamp formatted as an ISO 8601 string (e.g., `2026-01-01T12:00:00+00:00`).
- **Explicit Source Tag:** Every record includes `data_source = "simulated"` to unambiguously distinguish synthetic readings from real hardware measurements.

### Validation, DataFrame Conversion & Summary Statistics (Implemented in Phase 3)
- **Strict Validation (`data_processor.py`):** Every record must contain the exact 8 required fields (`timestamp`, `data_source`, `pm25`, `pm10`, `co`, `co2`, `temperature`, `humidity`) with no missing or unexpected keys, a timezone-aware ISO 8601 timestamp, `data_source == "simulated"`, finite numeric values (no booleans, strings, `NaN`, or `inf`) within `SENSOR_RANGES`, and `pm10 >= pm25`. Invalid records raise clear `ValueError` exceptions rather than silently substituting zeros or defaults.
- **DataFrame Schema:** `readings_to_dataframe()` validates inputs before conversion, preserves timestamps and `data_source`, stores the six sensor columns as `float64`, leaves caller inputs unmodified, and returns an empty schema-consistent DataFrame for empty inputs.
- **Descriptive Statistics:** `compute_summary_statistics()` returns `count`, `mean`, `min`, `max`, and population standard deviation (`ddof=0`) for each of the six parameters (and `count=0` with `None` metrics on empty datasets). Validated datasets remain strictly simulated data.

## 3. Historical CSV Storage (Implemented in Phase 7)

- **Default Storage Location:** `data/simulated_readings.csv` (custom path supported for testing; importing `data_manager.py` never creates or modifies files).
- **CSV Column Order:** `timestamp, pm25, pm10, co, co2, temperature, humidity, data_source` (UTF-8 encoded).
- **Validation & Safety:** `save_sensor_reading()` validates every record with `validate_sensor_record()`, preserves existing historical rows, writes via a temporary file and atomic `os.replace()`, and cleans up temp files on both success and failure.
- **Duplicate & Conflict Handling:** Identical duplicate records are skipped without re-appending (returns `False`). Different sensor values sharing an existing timestamp raise a `ValueError` rather than silently overwriting history.
- **Loading Behavior:** `load_sensor_readings()` safely returns `[]` for missing/empty files, validates every stored row (rejecting malformed CSVs with `ValueError`), and returns chronologically sorted records compatible with `data_processor`.
- **Simulated Data Notice:** Every stored row is software-simulated (`data_source = "simulated"`), not a physical sensor measurement.

## 4. Proposed AQI Calculation Approach (CPCB Reference — Not Yet Implemented)

> **Note:** Full methodology, official CPCB breakpoint tables, worked examples, and simulator compatibility limitations are documented in [06-aqi-methodology.md](06-aqi-methodology.md). No AQI code is implemented yet (planned for Phase 5).

Because our simulator produces instantaneous synthetic readings (not 24-hour/8-hour averages) and outputs `CO` in `ppm` rather than CPCB's 8-hour `mg/m³` requirement, `aqi_calculator.py` is designed as an **indicative PM-based educational AQI estimate** using only CPCB's `PM2.5` and `PM10` breakpoint tables (`CO`, `CO₂`, `Temperature`, and `Humidity` remain separate displayed measurements; `CO₂` is never included in AQI):

$$I_p = \left[ \frac{I_{HI} - I_{LO}}{B_{HI} - B_{LO}} \times (C_p - B_{LO}) \right] + I_{LO}$$

The higher of the `PM2.5` and `PM10` sub-indices is mapped to India's six official CPCB National AQI categories (explicitly flagged `is_official_cpcb_aqi = False`):

| AQI Range | Official CPCB Category |
| :--- | :--- |
| `0 – 50` | Good |
| `51 – 100` | Satisfactory |
| `101 – 200` | Moderately Polluted |
| `201 – 300` | Poor |
| `301 – 400` | Very Poor |
| `401 – 500` | Severe |

## 5. Educational Pollution Alert Mechanism (Implemented in Phase 6)

> **Important:** Alerts generated by `src/air_quality/pollution_alerts.py` are **educational demonstrations based on simulated particulate data** (`data_source="simulated"`, `is_official_warning=False`). They are **not** official government/CPCB warnings or medical recommendations.

`generate_pollution_alert(aqi_result)` validates the output of `calculate_indicative_aqi()` without modifying caller inputs and maps the CPCB AQI category to a clear alert level:

| CPCB AQI Category | Educational Alert Level |
| :--- | :--- |
| **Good** | `Normal` |
| **Satisfactory** | `Normal` |
| **Moderately Polluted** | `Advisory` |
| **Poor** | `Warning` |
| **Very Poor** | `High Alert` |
| **Severe** | `Critical` |

Each alert dictionary includes `timestamp` (ISO 8601 UTC), `alert_level`, `aqi_value`, `category`, `dominant_pollutant`, `message`, `data_source="simulated"`, `is_official_warning=False`, and an explicit educational `disclaimer`.
