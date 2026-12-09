# AirQuant — Feature Engineering Report (Step 7)

**Input Dataset:** `dataset/airquant_ghaziabad_aqi.csv` (read-only; unchanged)  
**Output Dataset:** `dataset/airquant_features.csv` (`25,583` rows × `107` columns)  
**Script:** `src/feature_engineering.py`

---

## 1. Timestamp Handling & Exact Offset Design

- **Original Timestamps Preserved:** All original `hour_ending` values (including all **31** timestamps ending in `23:59:00`) are preserved untouched in `dataset/airquant_features.csv`.
- **In-Memory Alignment:** Following Step 6, `23:59:00` rows are aligned in memory by `+1 minute` (`00:00:00` of the next day) onto a continuous `1h` calendar grid (`2024-01-01 01:00:00` to `2026-12-08 00:00:00`, `25,728` hourly slots).
- **Why Grid Lookup Matters:** Instead of shifting CSV row indices (`df.shift(k)`), every lag, rolling window, and future target uses exact timestamp offsets on the 1-hour grid. Across the two July 4–5, 2026 outages (`17` missing hours), missing timestamps stay `NaN` rather than silently pulling older or further-future readings across the gap.

---

## 2. Engineered Columns Breakdown (`107` Total Columns)

1. **Preserved Source & AQI Columns (`25` columns):**  
   `hour_ending`, `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`, `flag_pm25_gt_pm10`, 24h/8h rolling averages (`6`), sub-indices (`6`), `valid_subindex_count`, `AQI_valid`, `AQI`, `Dominant_Pollutant`, `AQI_Category`.
2. **Time / Calendar Features (`5` columns, from aligned forecast origin):**  
   - `hour` (`0–23`)
   - `day` (`1–31`)
   - `day_of_week` (`0=Monday` … `6=Sunday`)
   - `month` (`1–12`)
   - `is_weekend` (`1` for Saturday/Sunday, else `0`)
3. **Past-Only Lag Features (`35` columns):**  
   Exact past values at `t - 1h`, `t - 3h`, `t - 6h`, `t - 12h`, and `t - 24h` for all **7** variables (`AQI`, `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`):
   - `{var}_lag_1h`, `{var}_lag_3h`, `{var}_lag_6h`, `{var}_lag_12h`, `{var}_lag_24h`
4. **Shifted Past-Only Rolling Mean Features (`28` columns):**  
   Shifted by `1 hour` before rolling (`[t - w, ..., t - 1h]`, strictly `< t`, requiring all `w` valid hours with `min_periods=w`) for all **7** variables across windows `3h`, `6h`, `12h`, and `24h`:
   - `{var}_roll_mean_3h`, `{var}_roll_mean_6h`, `{var}_roll_mean_12h`, `{var}_roll_mean_24h`
5. **Prediction Target Columns (`14` columns):**  
   Exact future targets at `t + 1h` and `t + 24h` for `AQI` and all 6 pollutants:
   - Next-hour (`+1h`): `target_AQI_1h`, `target_PM2.5_1h`, `target_PM10_1h`, `target_NO2_1h`, `target_SO2_1h`, `target_CO_1h`, `target_O3_1h`
   - 24-hour-ahead (`+24h`): `target_AQI_24h`, `target_PM2.5_24h`, `target_PM10_24h`, `target_NO2_24h`, `target_SO2_24h`, `target_CO_24h`, `target_O3_24h`

---

## 3. Usable Rows per Prediction Task & Removed Rows

Out of `25,711` total rows in `airquant_ghaziabad_aqi.csv`:

| Prediction Task | Usable Rows | % of Total |
| :--- | ---: | ---: |
| Complete Past Input Features (no targets checked yet) | 25,631 | 99.69% |
| **Next-Hour AQI (`target_AQI_1h`)** | **25,629** | **99.68%** |
| **Next-Hour Pollutants (`target_*_1h`)** | **25,629** | **99.68%** |
| **Next-24h Pollutants (`target_*_24h`)** | **25,597** | **99.56%** |
| **Next-24h AQI (`target_AQI_24h`)** | **25,583** | **99.50%** |
| **All 14 Targets Simultaneously (`airquant_features.csv`)** | **25,583** | **99.50%** |

### Explanation of the `128` Removed Rows (`25,711 → 25,583`)

No missing values were invented. Rows were dropped strictly because required past history or future targets did not exist:

1. **80 rows removed for unavailable past features:**
   - **39 rows (`2024-01-01 01:00:00` to `2024-01-02 15:00:00`):** First 15 hours lack CPCB's 16-hour minimum for `AQI`, and the next 24 hours lack a complete 24-hour past window of valid `AQI` (`AQI_lag_24h`, `AQI_roll_mean_24h`).
   - **41 rows (`2026-07-05 01:00:00` to `2026-07-07 00:00:00`):** Follow the July 4–5 outages (`17` missing hours + `15` `Insufficient Data` AQI rows), so their 24-hour past lags or rolling windows intersect missing observations.
2. **48 additional rows removed for unavailable future targets:**
   - **24 rows (`2026-07-03 15:00:00` to `2026-07-04 14:00:00`):** Their `+24h` targets land inside the July 4–5 outage / insufficient-data window.
   - **24 rows (`2026-12-07 01:00:00` to `2026-12-08 00:00:00`):** End-of-dataset rows whose `+24h` (and for the final row, `+1h`) future timestamps lie beyond `2026-12-08 00:00:00`.

---

## 4. Data Leakage & Offset Validation Results

Every row in `dataset/airquant_features.csv` passed automated assertions in `src/feature_engineering.py`:
- **Zero NaNs:** `0` missing values across all `68` input features (`5` time + `35` lags + `28` rolling means) and all `14` target columns.
- **Exact past-only lags:** Every `{var}_lag_{k}h` equals the source value at exact timestamp `t - k hours`.
- **Shifted rolling windows (no target/current leakage):** Every `{var}_roll_mean_{w}h` equals the exact arithmetic mean of `[t - w hours, ..., t - 1 hour]`, strictly excluding `t`, `t + 1h`, and `t + 24h`.
- **Exact future target alignment:** Every `target_{var}_1h` matches `t + 1h`, and every `target_{var}_24h` matches `t + 24h`.
- **Previous datasets untouched:** `airquant_ghaziabad_hourly_2024_2026_merged.csv`, `airquant_ghaziabad_cleaned.csv`, and `airquant_ghaziabad_aqi.csv` remain unmodified.

> **Important Note for Step 8 (Model Training):** When selecting model inputs from `airquant_features.csv`, use the `5` time features, `63` lag/rolling features (and optionally current-hour `PM2.5`–`O3`, `AQI`, `flag_pm25_gt_pm10`, and rolling averages at `t`), and strictly **exclude** all `target_*` columns and post-hoc text labels (`AQI_Category`, `Dominant_Pollutant`) from `X`.
