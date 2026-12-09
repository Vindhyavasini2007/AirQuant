# AirQuant — Data Cleaning & Preparation Report

**Original Dataset:** `dataset/airquant_ghaziabad_hourly_2024_2026_merged.csv` (unchanged)  
**Cleaned Dataset:** `dataset/airquant_ghaziabad_cleaned.csv`  
**Cleaning Script:** `src/data_cleaning.py`

---

## 1. Summary of Changes Made

| Check / Action | Before Cleaning | After Cleaning | Rows / Values Changed |
| :--- | ---: | ---: | ---: |
| Row & column count | 25,711 × 7 | 25,711 × 7 | **0 rows added or deleted** |
| `hour_ending` format | String (`object`) | Parsed `datetime64[ns]` (`YYYY-MM-DD HH:MM:SS`) | **0 timestamp values altered** |
| Missing `PM2.5` values | 1 | 0 | **1 filled** (1-hr boundary forward-fill) |
| Missing `PM10` values | 9 | 0 | **9 filled** (time-based linear interpolation) |
| Missing `SO2` values | 1 | 0 | **1 filled** (time-based linear interpolation) |
| Missing `NO2`, `CO`, `O3` | 0 | 0 | **0 changed** |
| `23:59:00` timestamps | 31 | 31 | **0 changed** (preserved for review) |
| `PM2.5 > PM10` rows | 38 | 38 | **0 changed** (preserved for review) |
| `CO == 0.0` rows | 188 | 188 | **0 changed** (preserved as valid low/rounded values) |
| High pollution spikes | Preserved | Preserved | **0 removed** |

**Total modified cells:** **11** out of 179,977 cells (`0.006%`). All `25,711` timestamps and all `154,255` original non-missing pollutant readings are preserved identically.

---

## 2. How the 11 Missing Pollutant Values Were Handled

Missing values were **not** replaced with zero or overall dataset averages, because air quality changes gradually hour by hour and varies strongly by season and time of day. Instead:

1. **Time-Based Linear Interpolation (`method="time"`) — 10 values (`PM10`: 9, `SO2`: 1):**  
   Uses the exact time gap between neighboring valid hours to connect before-and-after measurements smoothly, preserving local pollution levels:
   - `SO2` at `2024-09-16 03:00:00` (1-hour gap between `3.00` and `4.00`) → **`3.5000`**
   - `PM10` at `2025-05-15 01:00:00` to `08:00:00` (8-hour gap between `848.67` at `00:00` and `905.00` at `09:00`) → **`854.9259` to `898.7407`**
   - `PM10` at `2026-04-03 09:00:00` (1-hour gap between `690.00` and `985.00`) → **`837.5000`**
2. **1-Hour Boundary Forward-Fill (`ffill`) — 1 value (`PM2.5`: 1):**  
   - `PM2.5` at `2026-12-08 00:00:00` is the **final row** of the dataset, so there is no later hour to interpolate from. Carrying forward the preceding hour (`2026-12-07 23:00:00` = `68.7675`) keeps the reading realistic without introducing an artificial drop to `0` or jump to the multi-year mean (`85.53`).

---

## 3. Investigation Findings (Preserved Without Automatic Modification)

### A. 31 Timestamps Ending at `23:59:00`
- **What we found:** All 31 occur at chunk/month boundaries (end of months from Jan 2024 to May 2026, plus `2026-05-10` and `2026-06-20`). Every single one sits between `23:00:00` and `01:00:00` of the next day, and **0** of those `00:00:00` slots already exist in the dataset (`0` collisions if shifted by `+1 minute`).
- **Interpretation:** Monitoring portals commonly export the midnight `24:00` boundary as `23:59:00` instead of `00:00:00` the next day.
- **Action taken:** Left unchanged to preserve original timestamps.

### B. 17 Missing Hourly Timestamps
- **What we found:** Once the 31 `23:59:00` midnight labels are accounted for, only **17 hourly timestamps** are genuinely absent across nearly 3 years, in two short July 2026 outages:
  - `2026-07-04 15:00:00` through `2026-07-05 00:00:00` (**10 consecutive hours**)
  - `2026-07-05 18:00:00` through `2026-07-06 00:00:00` (**7 consecutive hours**)
- **Action taken:** No synthetic rows were inserted so original timestamps remain intact.

### C. 38 Rows Where `PM2.5 > PM10`
- **What we found:** `PM2.5` exceeds `PM10` by `2.17` to `270.83` (median `83.75`), e.g. `2024-11-21 16:00:00` (`PM2.5 = 357.33`, `PM10 = 86.50`).
- **Interpretation:** Because this dataset is a city-wide average across multiple Ghaziabad stations, if some high-pollution stations report `PM2.5` while their `PM10` channel is offline, the averaged `PM2.5` can exceed the averaged `PM10` (or reflect sensor calibration drift).
- **Action taken:** Left unchanged; not deleted or capped automatically.

### D. 188 `CO == 0.0` Rows
- **What we found:** Concentrated mostly in 2024 and early 2025 (`2024-01`: 29 rows, `2024-02`: 25 rows, `2024-08`: 18 rows), often preceded by `0.33` or `0.25`.
- **Interpretation:** Earlier station CO readings appear to be quantized (rounded to whole numbers before city averaging), so low ambient CO hours naturally round to `0.00`. They are not assumed to be errors.
- **Action taken:** Left unchanged.

### E. Negative, Infinite, and High Pollution Values
- **Negative values (`< 0`):** `0` across all 6 pollutants.
- **Infinite values (`inf`):** `0` across all 6 pollutants.
- **High pollution episodes:** Preserved untouched (e.g., winter smog and dust peaks), since they are real environmental events that an air-quality model must learn to represent.

---

## 4. Decisions to Review Before Step 6 (Feature Engineering)

Before creating time-series lag features (e.g., `t-1h`, `t-24h`), please let me know if you want to keep everything as-is or apply any of these optional adjustments later:
1. **31 `23:59:00` timestamps:** Shift them by `+1 minute` to `00:00:00` of the next day so every row lies on an exact `:00:00` hour grid (safe, zero collisions).
2. **17 missing July 2026 hours:** Keep as-is and handle lag gaps cleanly during feature creation, or reindex onto a continuous 1-hour grid later.
3. **38 `PM2.5 > PM10` rows:** Leave untouched (or flag them with an indicator feature during modeling).
