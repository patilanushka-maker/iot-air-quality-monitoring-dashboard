# 06 — CPCB AQI Methodology & Educational Design (Phase 4)

> **Status:** Phase 5 Complete — CPCB Methodology Documented & Educational PM-Based Calculator Implemented in `src/air_quality/aqi_calculator.py`
>
> **Disclaimer:** This project calculates an educational indicative PM-based AQI estimate. It does not calculate or report an official CPCB AQI.

## 1. Official Reference Sources

This methodology specification is based on India's **Central Pollution Control Board (CPCB) National Air Quality Index (NAQI)** official publications:

1. **CPCB — About AQI:** `https://airquality.cpcb.gov.in/ccr_docs/About_AQI.pdf`
2. **CPCB — How AQI is Calculated:** `https://www.cpcb.nic.in/displaypdf.php?id=bmF0aW9uYWwtYWlyLXF1YWxpdHktaW5kZXgvSG93X0FRSV9DYWxjdWxhdGVkLnBkZg%3D%3D`
3. **CPCB — National Air Quality Index Final Report:** `https://app.cpcbccr.com/ccr_docs/FINAL-REPORT_AQI_.pdf`

---

## 2. Official CPCB National AQI Methodology

### 2.1 Six Official AQI Categories & Index Ranges

| AQI Category | AQI Index Range |
| :--- | :---: |
| **Good** | `0 – 50` |
| **Satisfactory** | `51 – 100` |
| **Moderately Polluted** | `101 – 200` |
| **Poor** | `201 – 300` |
| **Very Poor** | `301 – 400` |
| **Severe** | `401 – 500` |

### 2.2 Official CPCB Pollutants, Units & Averaging Periods

CPCB defines health breakpoints for **eight** pollutants:

| Pollutant | Unit | Required Averaging Period |
| :--- | :---: | :---: |
| **PM₁₀** | µg/m³ | 24-hour average |
| **PM₂.₅** | µg/m³ | 24-hour average |
| **NO₂** | µg/m³ | 24-hour average |
| **O₃** | µg/m³ | 8-hour average |
| **CO** | **mg/m³** | **8-hour average** |
| **SO₂** | µg/m³ | 24-hour average |
| **NH₃** | µg/m³ | 24-hour average |
| **Pb** | µg/m³ | 24-hour average |

### 2.3 Complete Official PM₂.₅ and PM₁₀ Breakpoint Tables

#### PM₂.₅ (24-hour average, µg/m³)

| AQI Category | AQI Sub-Index Range ($I_{LO}$ – $I_{HI}$) | PM₂.₅ Concentration Range ($B_{LO}$ – $B_{HI}$, µg/m³) |
| :--- | :---: | :---: |
| **Good** | `0 – 50` | `0 – 30` |
| **Satisfactory** | `51 – 100` | `31 – 60` |
| **Moderately Polluted** | `101 – 200` | `61 – 90` |
| **Poor** | `201 – 300` | `91 – 120` |
| **Very Poor** | `301 – 400` | `121 – 250` |
| **Severe** | `401 – 500` | `250+` *(open-ended; also printed as `251+` in summary tables)* |

#### PM₁₀ (24-hour average, µg/m³)

| AQI Category | AQI Sub-Index Range ($I_{LO}$ – $I_{HI}$) | PM₁₀ Concentration Range ($B_{LO}$ – $B_{HI}$, µg/m³) |
| :--- | :---: | :---: |
| **Good** | `0 – 50` | `0 – 50` |
| **Satisfactory** | `51 – 100` | `51 – 100` |
| **Moderately Polluted** | `101 – 200` | `101 – 250` |
| **Poor** | `201 – 300` | `251 – 350` |
| **Very Poor** | `301 – 400` | `351 – 430` |
| **Severe** | `401 – 500` | `430+` *(open-ended; also printed as `431+` in summary tables)* |

*(For reference, CPCB CO breakpoints for 8-hour average in mg/m³ are `0–1.0`, `1.1–2.0`, `2.1–10`, `10.1–17`, `17.1–34`, and `34+`.)*

### 2.4 Linear Interpolation Formula & Overall AQI Rule

For each pollutant $p$, the sub-index $I_p$ is calculated using piecewise-linear interpolation:

$$I_p = \left[ \frac{I_{HI} - I_{LO}}{B_{HI} - B_{LO}} \times (C_p - B_{LO}) \right] + I_{LO}$$

Where:
- $C_p$ = concentration of pollutant $p$ (over its official averaging period),
- $B_{LO}$ = concentration breakpoint $\le C_p$,
- $B_{HI}$ = concentration breakpoint $\ge C_p$,
- $I_{LO}$ = AQI index value corresponding to $B_{LO}$,
- $I_{HI}$ = AQI index value corresponding to $B_{HI}$.

The overall AQI is determined by the **maximum (worst)** valid sub-index:

$$\text{AQI} = \max(I_1, I_2, \dots, I_n)$$

### 2.5 Official Minimum Pollutant & Data Availability Rules

1. **Minimum pollutants:** At least **3 pollutants** must have valid data to compute an official CPCB AQI.
2. **Mandatory particulate:** Out of those minimum 3 pollutants, **at least one must be PM₂.₅ or PM₁₀**.
3. **Minimum data duration:** A minimum of **16 hours** of valid monitoring data is required to compute a 24-hour pollutant sub-index.
4. **Scale cap:** The CPCB National AQI scale runs from `0` to `500`.

### 2.6 Implementation Conventions for CPCB Boundary Details

1. **Official CPCB `I_LO > 50` Adjustment:** Per the CPCB technical report (`FINAL-REPORT_AQI_.pdf`), when interpolating across continuous concentration segments (`0–30`, `30–60`, `60–90`, `90–120`, `120–250` for PM₂.₅; `0–50`, `50–100`, `100–250`, `250–350`, `350–430` for PM₁₀), `1` is subtracted from `I_LO` whenever `I_LO > 50` (`51 → 50`, `101 → 100`, `201 → 200`, `301 → 300`) before applying the linear interpolation formula. This ensures seamless continuity across all finite breakpoint boundaries and eliminates gaps for fractional simulated values (such as `30.5` µg/m³).
2. **Open-Ended `Severe` Band Software Convention (`PM2.5 > 250` µg/m³, `PM10 > 430` µg/m³):** Because the published CPCB table leaves the `Severe` concentration band open-ended (`250+` / `430+`) with no finite upper concentration $B_{HI}$, our educational software implementation returns an indicative sub-index of **`500.0`** for concentrations strictly above the Severe threshold (`> 250.0` for PM₂.₅, `> 430.0` for PM₁₀). This is explicitly documented as a **software implementation convention** for the open-ended band, not a separately specified CPCB interpolation formula. Concentrations exactly at `250.0` µg/m³ (PM₂.₅) or `430.0` µg/m³ (PM₁₀) map to `400.0` (`Very Poor`).
3. **Rounding & Category Consistency Policy:** Sub-indices are rounded to **2 decimal places** (`round(subindex, 2)`) before selecting `indicative_aqi` and passing it to `get_aqi_category()`. Categories use contiguous half-open intervals (`[0.00, 50.00]` Good, `(50.00, 100.00]` Satisfactory, `(100.00, 200.00]` Moderately Polluted, `(200.00, 300.00]` Poor, `(300.00, 400.00]` Very Poor, `(400.00, 500.00]` Severe) so displayed 2-decimal AQI scores and assigned categories are always 100% consistent with zero gaps.

---

## 3. Compatibility Analysis with Our Current Simulator

Our current simulator (`src/air_quality/sensor_simulator.py`) generates individual timestamped synthetic readings with six parameters: `pm25` (µg/m³), `pm10` (µg/m³), `co` (ppm), `co2` (ppm), `temperature` (°C), and `humidity` (%).

| Requirement | Official CPCB NAQI | Current Software Simulation | Compatible? |
| :--- | :--- | :--- | :---: |
| **Data Origin** | Calibrated physical ambient monitoring stations | Synthetic Python random numbers (`data_source="simulated"`) | **No** |
| **Averaging Period** | 24-hr average (PM₂.₅, PM₁₀) & 8-hr average (CO) with $\ge 16$ hrs valid data | Single instantaneous timestamped readings | **No** |
| **Pollutant Count** | Minimum 3 of 8 CPCB pollutants (including PM₂.₅ or PM₁₀) | Only 2 pollutants (`PM2.5`, `PM10`) share CPCB units | **No** |
| **CO Unit & Period** | **mg/m³** over an **8-hour average** | **ppm** as an **instantaneous reading** | **No** |
| **CO₂, Temp, Humidity** | Not part of CPCB AQI | Included as general environmental parameters | **Not applicable to AQI** |

### Why Our Data Cannot Be Represented as an Official CPCB AQI Measurement
1. **Synthetic values:** Readings are randomly generated in software, not measured by calibrated regulatory instruments.
2. **Missing averaging windows:** Individual simulated snapshots do not represent 24-hour or 8-hour time-weighted averages with 16-hour data completeness.
3. **CO unit and averaging mismatch:** Converting `CO` from `ppm` to `mg/m³` depends on temperature and atmospheric pressure, and instantaneous simulated `CO` readings still lack the required 8-hour averaging period. Including `CO` without proper averaging would misrepresent CPCB methodology.
4. **Fewer than 3 CPCB pollutants:** With `CO` excluded due to unit/averaging mismatch and `NO₂`, `O₃`, `SO₂`, `NH₃`, `Pb` absent, only `PM2.5` and `PM10` are available—below CPCB's 3-pollutant minimum.
5. **CO₂ is not an AQI pollutant:** `CO₂`, `Temperature`, and `Humidity` are useful environmental context metrics and must be displayed separately, never folded into AQI.

---

## 4. Recommended Educational Implementation (Phase 5 Design)

For Phase 5 (`src/air_quality/aqi_calculator.py`), we recommend implementing an **Indicative PM-Based AQI Estimate (Educational Demonstration)** using CPCB's `PM2.5` and `PM10` breakpoint tables:

1. Compute individual sub-indices for `pm25` and `pm10` using the CPCB linear interpolation formula.
2. Select the higher of the two particulate sub-indices: $\text{indicative\_aqi} = \max(I_{\text{PM2.5}}, I_{\text{PM10}})$.
3. Identify the dominant particulate (`"pm25"`, `"pm10"`, or `"pm25, pm10"` on a tie).
4. Map the resulting indicative score to the corresponding CPCB category name (`Good`, `Satisfactory`, `Moderately Polluted`, `Poor`, `Very Poor`, `Severe`).
5. Tag every result explicitly with:
   - `methodology = "indicative_pm_based_cpcb_educational"`
   - `is_official_cpcb_aqi = False`
   - A clear human-readable disclaimer noting it is an educational/indicative PM-based estimate from simulated data, **not** an official CPCB AQI measurement.
6. Keep `CO`, `CO₂`, `Temperature`, and `Humidity` as separate displayed measurements; **never include `CO₂` in the AQI calculation**.

---

## 5. Worked Examples (Hypothetical Values Only)

> **Note:** All concentrations below are **purely hypothetical numbers** chosen to illustrate the CPCB interpolation math.

### Example 1 — `Good` vs `Satisfactory`
- **Hypothetical Input:** `PM2.5 = 15 µg/m³`, `PM10 = 75 µg/m³`
- **PM₂.₅ Sub-Index** (`0–30` $\rightarrow$ `0–50`, $I_{LO}=0$):
  $$I_{\text{PM2.5}} = \frac{50 - 0}{30 - 0} \times (15 - 0) + 0 = 25.0$$
- **PM₁₀ Sub-Index** (`50–100` $\rightarrow$ `51–100`, adjusted $I_{LO} = 51 - 1 = 50$):
  $$I_{\text{PM10}} = \frac{100 - 50}{100 - 50} \times (75 - 50) + 50 = 75.0$$
- **Result:** $\max(25.0, 75.0) = 75.0$ $\rightarrow$ **Satisfactory** (dominant particulate: `pm10`, indicative educational estimate).

### Example 2 — `Moderately Polluted`
- **Hypothetical Input:** `PM2.5 = 75 µg/m³`, `PM10 = 175 µg/m³`
- **PM₂.₅ Sub-Index** (`60–90` $\rightarrow$ `101–200`, adjusted $I_{LO} = 101 - 1 = 100$):
  $$I_{\text{PM2.5}} = \frac{200 - 100}{90 - 60} \times (75 - 60) + 100 = 150.0$$
- **PM₁₀ Sub-Index** (`100–250` $\rightarrow$ `101–200`, adjusted $I_{LO} = 101 - 1 = 100$):
  $$I_{\text{PM10}} = \frac{200 - 100}{250 - 100} \times (175 - 100) + 100 = 150.0$$
- **Result:** $\max(150.0, 150.0) = 150.0$ $\rightarrow$ **Moderately Polluted** (dominant particulate: `pm25, pm10`, indicative educational estimate).

### Example 3 — Open-Ended `Severe` Band Convention
- **Hypothetical Input:** `PM2.5 = 280 µg/m³` (`> 250`), `PM10 = 300 µg/m³` (`250–350` $\rightarrow$ `201–300`, adjusted $I_{LO} = 200$, $I_{\text{PM10}} = 250.0$)
- **PM₂.₅ Sub-Index:** Strictly exceeds `250.0 µg/m³`, returning **`500.0`** under our documented educational software convention for the open-ended Severe band.
- **Result:** $\max(500.0, 250.0) = 500.0$ $\rightarrow$ **Severe** (dominant particulate: `pm25`, `is_official_cpcb_aqi = False`).

---

## 6. Implemented Phase 5 Function Interface (`aqi_calculator.py`)

Keep the interface simple and functional (no unnecessary classes):

- **`calculate_pm25_subindex(pm25: float) -> float`** — Validates finite non-negative `pm25` and returns the CPCB PM₂.₅ sub-index (0–500; returns `500.0` for `pm25 > 250.0`).
- **`calculate_pm10_subindex(pm10: float) -> float`** — Validates finite non-negative `pm10` and returns the CPCB PM₁₀ sub-index (0–500; returns `500.0` for `pm10 > 430.0`).
- **`get_aqi_category(aqi_value: float) -> str`** — Maps a `0–500` AQI score to one of the six official CPCB category names.
- **`calculate_indicative_aqi(record: Mapping[str, Any]) -> dict[str, Any]`** — Validates `record` via `validate_sensor_record()` without mutating caller inputs and returns:
  ```python
  {
      "pm25_subindex": ...,
      "pm10_subindex": ...,
      "indicative_aqi": ...,
      "category": ...,
      "dominant_pollutant": ...,
      "is_official_cpcb_aqi": False,
      "methodology": "indicative_pm_based_cpcb_educational",
      "disclaimer": "Educational PM-based indicative AQI estimate derived from simulated particulate readings using CPCB PM2.5 and PM10 breakpoints; not an official CPCB AQI measurement.",
  }
  ```

---

## 7. Planned Phase 5 Testing Requirements (`tests/test_aqi_calculator.py`)

- Exact boundary checks at every official PM₂.₅ (`0, 30, 60, 90, 120, 250`) and PM₁₀ (`0, 50, 100, 250, 350, 430`) breakpoint.
- Mid-range linear interpolation verification against hand-calculated worked examples.
- Fractional boundary handling (e.g., `30.5` µg/m³) verified against the documented rule.
- Open-ended `Severe` (`> 250` PM₂.₅, `> 430` PM₁₀) handling and `500` cap behavior.
- Dominant particulate selection (`pm25` higher, `pm10` higher, and tie cases).
- Category mapping across all six CPCB categories (`Good` through `Severe`).
- Verification that `is_official_cpcb_aqi` is always `False` and `CO₂`/`CO`/`Temperature`/`Humidity` do not alter the PM-based indicative score.
- Error handling (`ValueError`) for negative, `NaN`, infinite, or non-numeric inputs.
