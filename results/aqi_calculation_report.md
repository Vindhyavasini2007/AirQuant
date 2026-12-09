# AirQuant — CPCB AQI Calculation Report

**Input Dataset:** `dataset/airquant_ghaziabad_cleaned.csv` (read-only; unchanged)  
**Output Dataset:** `dataset/airquant_ghaziabad_aqi.csv` (`25,711` rows × `25` columns)  
**Calculation Script:** `src/aqi_calculation.py`

---

## 1. Decisions Applied

- **31 timestamps ending at `23:59:00`:** Preserved identically in `hour_ending` (`31` rows verified unchanged). During rolling-window grouping in memory, they were aligned by `+1 minute` (`00:00:00`) solely so each 24-hour and 8-hour window spans its exact 24 or 8 hourly slots instead of accidentally capturing 25 or 9 rows.
- **38 rows where `PM2.5 > PM10`:** Preserved intact and explicitly flagged in the boolean column `flag_pm25_gt_pm10` (`38` `True` rows).
- **Raw & cleaned CSVs untouched:** Neither `airquant_ghaziabad_hourly_2024_2026_merged.csv` nor `airquant_ghaziabad_cleaned.csv` was modified.

---

## 2. Pollutant Units Verification

Before applying CPCB breakpoints, observed concentration ranges were verified against CPCB units:

| Pollutant | Observed Min | Observed Median | Observed Max | Verified Unit | Averaging Window |
| :--- | ---: | ---: | ---: | :--- | :--- |
| `PM2.5` | 2.500 | 62.000 | 702.333 | $\mu\text{g/m}^3$ | 24-hour rolling |
| `PM10` | 4.625 | 160.192 | 985.000 | $\mu\text{g/m}^3$ | 24-hour rolling |
| `NO2` | 4.000 | 37.066 | 209.750 | $\mu\text{g/m}^3$ | 24-hour rolling |
| `SO2` | 1.333 | 11.750 | 153.667 | $\mu\text{g/m}^3$ | 24-hour rolling |
| `CO` | 0.000 | 1.000 | 7.500 | $\text{mg/m}^3$ | 8-hour rolling |
| `O3` | 1.333 | 22.500 | 235.333 | $\mu\text{g/m}^3$ | 8-hour rolling |

- **CO unit check:** Values range from `0.000` to `7.500` (median `1.000`), confirming **$\text{mg/m}^3$** (matching the CPCB source header and CPCB's `0–1.0`, `1.1–2.0`, `2.1–10`, ... $\text{mg/m}^3$ breakpoint scale). No unit conversion was required.

---

## 3. Official CPCB Methodology & Breakpoints

### A. Continuous Breakpoints Table (IND-AQI)

| AQI Category | AQI Range | `PM2.5` (24h, $\mu\text{g/m}^3$) | `PM10` (24h, $\mu\text{g/m}^3$) | `NO2` (24h, $\mu\text{g/m}^3$) | `SO2` (24h, $\mu\text{g/m}^3$) | `CO` (8h, $\text{mg/m}^3$) | `O3` (8h, $\mu\text{g/m}^3$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Good** | 0–50 | 0–30 | 0–50 | 0–40 | 0–40 | 0–1.0 | 0–50 |
| **Satisfactory** | 51–100 | 30–60 | 50–100 | 40–80 | 40–80 | 1.0–2.0 | 50–100 |
| **Moderate** | 101–200 | 60–90 | 100–250 | 80–180 | 80–380 | 2.0–10.0 | 100–168 |
| **Poor** | 201–300 | 90–120 | 250–350 | 180–280 | 380–800 | 10.0–17.0 | 168–208 |
| **Very Poor** | 301–400 | 120–250 | 350–430 | 280–400 | 800–1600 | 17.0–34.0 | 208–748 |
| **Severe** | 401–500 | 250+ | 430+ | 400+ | 1600+ | 34.0+ | 748+ |

*(Continuous band boundaries are used so decimal concentrations between integer table rows—such as `PM2.5 = 30.4` or `CO = 1.05`—interpolate smoothly without dead zones. Above the Severe threshold, slopes extend linearly and sub-indices/overall AQI are hard-capped at **500** per CPCB's 0–500 scale.)*

### B. Sub-Index & Overall AQI Formulas

For each pollutant concentration $C_p$ (its 24-hour or 8-hour past rolling average) falling in $[BP_{LO}, BP_{HI}]$:

$$I_p = I_{LO} + \frac{I_{HI} - I_{LO}}{BP_{HI} - BP_{LO}} \times (C_p - BP_{LO})$$

Overall AQI is the **maximum** valid sub-index (never an average), rounded to the nearest whole integer and capped at `500`:

$$\text{AQI} = \min\Big(500,\; \text{round}\big(\max_p I_p\big)\Big)$$

### C. Past-Only Rolling Averages & Data-Availability Rules

1. **No Future Leakage:** Time-aware rolling windows (`"24h"` and `"8h"`) include only past observations up to `hour_ending` (`(t - window, t]`).
2. **Minimum Window Completeness:**
   - **24-hour pollutants (`PM2.5`, `PM10`, `NO2`, `SO2`):** Require at least **16 valid hours** (`min_periods=16`) in the past 24 hours (official CPCB 16/24-hour rule).
   - **8-hour pollutants (`CO`, `O3`):** Require at least **6 valid hours** (`min_periods=6`, 75% completeness) in the past 8 hours.
   - Incomplete windows are left as `NaN` rather than inventing synthetic readings.
3. **Overall AQI Adequacy:** Overall `AQI` is calculated only when **at least 3 pollutant sub-indices are valid**, AND **at least one of them is `PM2.5` or `PM10`**. Otherwise, `AQI` is `NaN` and `AQI_Category` is `"Insufficient Data"`.

---

## 4. Important Caveat: Hourly City Average vs. Official CPCB Station AQI

This dataset contains **city-averaged hourly concentrations** across Ghaziabad's monitoring stations, whereas official CPCB daily AQI bulletins are computed at individual monitoring stations (often reporting a daily AQI using the day's 24-hour averages and maximum 8-hour CO/O3 blocks). Therefore, the AQI column here represents a **CPCB-compliant hourly rolling AQI over city-average concentrations**—consistent for hourly ML modeling, while not strictly identical to a single-station official CPCB daily bulletin.

---

## 5. Results Summary

- **Total rows:** `25,711`
  - **Valid AQI rows:** `25,681` (`99.88%`)
  - **Insufficient Data rows:** `30` (`0.12%` — first 15 hours on `2024-01-01 01:00–15:00` and 15 hours on `2026-07-05 01:00–15:00` following the July 4 outage)
- **AQI Statistics (Valid Rows):** Mean = `190.65`, Median = `159.00`, Min = `20`, Max = `500` (`285` hours hit the official `500` ceiling).

### Category Breakdown

| AQI Category | Count | Share (%) |
| :--- | ---: | ---: |
| **Moderate** (101–200) | 10,877 | 42.30% |
| **Very Poor** (301–400) | 5,059 | 19.68% |
| **Satisfactory** (51–100) | 4,571 | 17.78% |
| **Poor** (201–300) | 3,615 | 14.06% |
| **Severe** (401–500) | 802 | 3.12% |
| **Good** (0–50) | 757 | 2.94% |
| **Insufficient Data** | 30 | 0.12% |

### Dominant Pollutant (Which Pollutant Drove the Max Sub-Index)
- `PM10`: `14,723` hours (`57.33%` of valid hours)
- `PM2.5`: `10,021` hours (`39.02%`)
- `CO`: `819` hours (`3.19%`)
- `O3`: `110` hours (`0.43%`)
- `NO2`: `8` hours (`0.03%`)

---

## 6. Manually Verified Calculation Examples

### Example 1 — `Good` (`2025-07-15 05:00:00`)
- Rolling averages: `PM2.5_24h = 15.0278`, `PM10_24h = 37.7153`, `NO2_24h = 15.7778`, `SO2_24h = 5.8403`, `CO_8h = 0.7917`, `O3_8h = 28.0625`
- Sub-index calculations:
  - `CO_SubIndex`: $0 + \frac{50 - 0}{1.0 - 0} \times (0.791667 - 0) = \mathbf{39.5833}$
  - `PM10_SubIndex`: $0 + \frac{50 - 0}{50 - 0} \times 37.715278 = \mathbf{37.7153}$
  - `PM2.5_SubIndex`: $0 + \frac{50 - 0}{30 - 0} \times 15.027778 = \mathbf{25.0463}$
- Maximum sub-index = `39.5833` (`CO`) → Rounded `AQI = 40` → Category = **`Good`**.

### Example 2 — `Poor` (`2025-10-15 05:00:00`)
- Rolling averages: `PM2.5_24h = 112.1667`, `PM10_24h = 295.0035`, `NO2_24h = 52.6563`, `SO2_24h = 11.9931`, `CO_8h = 1.8125`, `O3_8h = 11.8438`
- Sub-index calculations:
  - `PM2.5_SubIndex` (band `90–120` → `200–300`): $200 + \frac{300 - 200}{120 - 90} \times (112.166667 - 90) = 200 + 73.8889 = \mathbf{273.8889}$
  - `PM10_SubIndex` (band `250–350` → `200–300`): $200 + \frac{300 - 200}{350 - 250} \times (295.003472 - 250) = \mathbf{245.0035}$
  - `CO_SubIndex` (band `1.0–2.0` → `50–100`): $50 + \frac{100 - 50}{2.0 - 1.0} \times (1.8125 - 1.0) = \mathbf{90.6250}$
- Maximum sub-index = `273.8889` (`PM2.5`) → Rounded `AQI = 274` → Category = **`Poor`**.

### Example 3 — `Severe` (`2025-11-22 19:00:00`)
- Rolling averages: `PM2.5_24h = 293.5833`, `PM10_24h = 505.4688`, `NO2_24h = 82.5868`, `SO2_24h = 17.9618`, `CO_8h = 1.8125`, `O3_8h = 68.8438`
- Sub-index calculations:
  - `PM10_SubIndex` (band `430–510` → `400–500`): $400 + \frac{500 - 400}{510 - 430} \times (505.46875 - 430) = 400 + 94.3359 = \mathbf{494.3359}$
  - `PM2.5_SubIndex` (band `250–380` → `400–500`): $400 + \frac{500 - 400}{380 - 250} \times (293.583333 - 250) = 400 + 33.5256 = \mathbf{433.5256}$
  - `NO2_SubIndex` (band `80–180` → `100–200`): $100 + (82.586806 - 80) = \mathbf{102.5868}$
- Maximum sub-index = `494.3359` (`PM10`) → Rounded `AQI = 494` → Category = **`Severe`**.
