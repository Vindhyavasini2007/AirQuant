# AirQuant — Exploratory Data Analysis (EDA) Report

**Dataset:** `dataset/airquant_ghaziabad_hourly_2024_2026_merged.csv` (read-only; original file unchanged)  
**Analysis Script:** `src/eda.py`  
**Generated Charts:** `results/eda/`

---

## 1. Dataset Overview & Structure

- **Shape:** `25,711` rows × `7` columns
- **Date Range (`hour_ending`):** `2024-01-01 01:00:00` to `2026-12-08 00:00:00`
- **Columns & Data Types:**
  - `hour_ending`: stored as text (`object`) in the CSV, parsed cleanly into `datetime64[ns]` (`0` invalid dates)
  - `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`: all numeric (`float64`)

### First 5 Rows

| hour_ending | PM2.5 | PM10 | NO2 | SO2 | CO | O3 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `2024-01-01 01:00:00` | 96.00 | 158.75 | 48.25 | 10.750 | 0.750 | 18.50 |
| `2024-01-01 02:00:00` | 99.00 | 163.00 | 47.00 | 10.000 | 0.750 | 22.00 |
| `2024-01-01 03:00:00` | 99.00 | 164.25 | 31.00 | 8.667 | 0.667 | 26.00 |
| `2024-01-01 04:00:00` | 96.50 | 160.00 | 42.75 | 9.000 | 0.500 | 19.50 |
| `2024-01-01 05:00:00` | 94.75 | 156.00 | 39.25 | 8.250 | 0.250 | 16.75 |

---

## 2. Data Quality Checks (Missing Values, Duplicates & Time Gaps)

- **Duplicate Rows:** `0` exact duplicate rows and `0` duplicate timestamps.
- **Missing Values:** Only **11 missing cells** out of 179,977 total cells (over 99.9% complete):
  - `PM10`: **9** missing (`0.04%` — 8 consecutive hours on `2025-05-15 01:00–08:00`, plus `2026-04-03 09:00`)
  - `PM2.5`: **1** missing (`0.00%` — `2026-12-08 00:00`)
  - `SO2`: **1** missing (`0.00%` — `2024-09-16 03:00`)
  - `hour_ending`, `NO2`, `CO`, `O3`: **0** missing (`0.00%`)
- **Hourly Timeline Notes:**
  - Expected continuous hours between start and end: `25,728` hours (`25,711` present → **17 missing hour slots**, occurring on `2026-07-04 15:00` to `2026-07-05 00:00` and `2026-07-05 18:00` to `2026-07-06 00:00`).
  - **31 rows** have timestamps ending in `23:59:00` (at month boundaries plus `2026-05-10` and `2026-06-20`) instead of `00:00:00` the next day—a common monitoring-portal export pattern to normalize during preprocessing.

---

## 3. Basic Statistics (All Pollutant Columns)

| Pollutant | Count | Mean | Std Dev | Min | 25% | Median (50%) | 75% | Max |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `PM2.5` | 25,710 | 85.525 | 71.995 | 2.500 | 36.255 | 62.000 | 113.000 | 702.333 |
| `PM10` | 25,702 | 185.767 | 119.737 | 4.625 | 100.750 | 160.000 | 241.750 | 985.000 |
| `NO2` | 25,711 | 43.950 | 24.834 | 4.000 | 24.830 | 37.066 | 57.000 | 209.750 |
| `SO2` | 25,710 | 13.320 | 7.123 | 1.333 | 8.750 | 11.750 | 15.875 | 153.667 |
| `CO` | 25,711 | 1.193 | 0.754 | 0.000 | 0.750 | 1.000 | 1.333 | 7.500 |
| `O3` | 25,711 | 32.890 | 27.987 | 1.333 | 13.000 | 22.500 | 44.000 | 235.333 |

---

## 4. Unusual & Negative Values Check

*(No values were modified or removed during EDA.)*

- **Negative Values (`< 0`):** **0** across all six pollutants.
- **Zero Values (`== 0`):** **188** hourly records of `CO = 0.000` (all other pollutants are strictly positive).
- **High Pollution Spikes (Right-Skewed Distributions):** All pollutants have means noticeably higher than their medians due to severe pollution episodes (especially winter peaks):
  - Extreme upper-tail counts (`> Q3 + 3.0 × IQR`): `CO` (789), `PM2.5` (299, max `702.33`), `SO2` (299, max `153.67`), `O3` (130, max `235.33`), `PM10` (118, max `985.00`), `NO2` (51, max `209.75`).
- **Physical Consistency Check (`PM2.5 > PM10`):** **38 rows** have `PM2.5` greater than `PM10`. Because fine particles (`PM2.5`) are physically a subset of coarse-and-fine particles (`PM10`), these likely reflect sensor noise or station-averaging differences across sites when one pollutant had missing stations.

---

## 5. Key Patterns from Visualizations

1. **Missing Values (`results/eda/missing_values.png`):** Missingness is tiny (`0.00%` to `0.04%`), making imputation straightforward in the preprocessing step.
2. **Distributions (`results/eda/pollutant_distributions.png`):** Every pollutant is **right-skewed** (most hours are moderate, with a long tail of high-concentration episodes).
3. **Long-Term & Diurnal Trends (`results/eda/hourly_timeseries_trends.png`, `results/eda/hourly_diurnal_trends.png`):**
   - **Seasonal pattern:** `PM2.5`, `PM10`, `NO2`, and `CO` rise sharply in late autumn and winter (Oct–Jan) and drop during monsoon (Jul–Sep). `O3` peaks in warmer/sunnier spring and pre-monsoon months (Mar–Jun).
   - **Daily cycle:** `PM2.5`, `PM10`, `NO2`, and `CO` are lowest in the afternoon (~14:00–17:00) and highest at night and morning rush hour (~21:00–00:00 and ~08:00–10:00). `O3` shows the opposite pattern—peaking in the afternoon (~14:00–16:00) due to sunlight-driven photochemical reactions.
4. **Correlations (`results/eda/correlation_heatmap.png`):**
   - `PM2.5` and `PM10` are strongly correlated (**r = 0.88**).
   - `NO2` and `CO` correlate moderately with each other (**r = 0.64**) and with particulate matter (**r = 0.58–0.62**).
   - `O3` is negatively correlated with `NO2` (**r = -0.30**) and `CO` (**r = -0.26**), reflecting their opposite day/night cycles.
