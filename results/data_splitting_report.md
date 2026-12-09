# AirQuant — Chronological Data Splitting Report (Step 8)

**Input Dataset:** `dataset/airquant_features.csv` (`25,583` rows, read-only; unchanged)  
**Output Directory:** `dataset/splits/`  
**Splitting Script:** `src/data_splitting.py`

---

## 1. Splitting Strategy & Confirmations

- **No Random Shuffling:** Confirmed. Data was sorted strictly chronologically by the Step 6/7 aligned timestamp (`23:59:00` aligned `+1 minute` in memory while keeping original `hour_ending` strings untouched), and `train_test_split` / random sampling was **never** used.
- **No Scaling / Normalization:** Confirmed. Feature values remain in their original physical units; scaling (if needed by a specific model) will be fitted strictly on `train` during Step 9/10.
- **70% / 15% / 15% Cutoffs (before purging):**
  - Train slice: rows `0` to `17,907` (`17,908` rows, `70.00%`)
  - Validation slice: rows `17,908` to `21,744` (`3,837` rows, `15.00%`; starts at `2026-01-17 20:00:00`)
  - Test slice: rows `21,745` to `25,582` (`3,838` rows, `15.00%`; starts at `2026-06-26 17:00:00`)
- **Zero Target-Boundary Leakage Confirmed:** Programmatic assertions verified that:
  - In every split, `aligned_dt` is strictly monotonic increasing, and `max(Train) < min(Validation) < min(Test)`.
  - For **+1h splits**, every sample's target timestamp (`t + 1h`) is strictly `< next_split_start_time` (`1` row purged at Train→Validation and `1` row purged at Validation→Test).
  - For **+24h splits**, a **24-hour purge gap** was enforced so every sample's target timestamp (`t + 24h`) is strictly `< next_split_start_time` (`24` rows purged at Train→Validation and `24` rows purged at Validation→Test).

---

## 2. Split Breakdown — Next-Hour Prediction (`+1h`)

| Split | File | Rows | % of `25,583` | Purged Rows | Date Range (`hour_ending`) | Max Target Timestamp (`t + 1h`) |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| **Train** | `dataset/splits/train_1h.csv` | 17,907 | 70.00% | 1 | `2024-01-02 16:00:00` → `2026-01-17 18:00:00` | `2026-01-17 19:00:00` (`< 20:00:00`) |
| **Validation** | `dataset/splits/validation_1h.csv` | 3,836 | 14.99% | 1 | `2026-01-17 20:00:00` → `2026-06-26 15:00:00` | `2026-06-26 16:00:00` (`< 17:00:00`) |
| **Test** | `dataset/splits/test_1h.csv` | 3,838 | 15.00% | 0 | `2026-06-26 17:00:00` → `2026-12-07 00:00:00` | `2026-12-07 01:00:00` |

**Total purged for `+1h`:** **2 rows** (`0.008%`).

---

## 3. Split Breakdown — Next-24-Hour Prediction (`+24h`)

| Split | File | Rows | % of `25,583` | Purged Rows | Date Range (`hour_ending`) | Max Target Timestamp (`t + 24h`) |
| :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| **Train** | `dataset/splits/train_24h.csv` | 17,884 | 69.91% | 24 | `2024-01-02 16:00:00` → `2026-01-16 19:00:00` | `2026-01-17 19:00:00` (`< 20:00:00`) |
| **Validation** | `dataset/splits/validation_24h.csv` | 3,813 | 14.90% | 24 | `2026-01-17 20:00:00` → `2026-06-25 16:00:00` | `2026-06-26 16:00:00` (`< 17:00:00`) |
| **Test** | `dataset/splits/test_24h.csv` | 3,838 | 15.00% | 0 | `2026-06-26 17:00:00` → `2026-12-07 00:00:00` | `2026-12-08 00:00:00` |

**Total purged for `+24h`:** **48 rows** (`0.19%`).

*(Note on seasonal coverage: `Train` spans roughly two full years [Jan 2024 – Jan 2026], `Validation` covers late winter through summer [Jan – Jun 2026], and `Test` covers monsoon through early winter [Jun – Dec 2026].)*

---

## 4. Input Features & Target Columns

All 6 split files share the exact same **`hour_ending`** identifier column and the exact same **88 input feature columns** (with zero target columns and zero constant/text metadata columns included in the feature list).

### A. Input Features (`88` columns — identical across all 6 files)
- **Current-hour pollutants & quality flag (`7`):**  
  `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`, `flag_pm25_gt_pm10`
- **Past-only rolling pollutant averages from Step 6 (`6`):**  
  `PM2.5_24h_avg`, `PM10_24h_avg`, `NO2_24h_avg`, `SO2_24h_avg`, `CO_8h_avg`, `O3_8h_avg`
- **Current pollutant sub-indices & overall AQI (`7`):**  
  `PM2.5_SubIndex`, `PM10_SubIndex`, `NO2_SubIndex`, `SO2_SubIndex`, `CO_SubIndex`, `O3_SubIndex`, `AQI`
- **Time / calendar features (`5`):**  
  `hour`, `day`, `day_of_week`, `month`, `is_weekend`
- **Past-only lag features (`35` = `7 variables × 5 lags`):**  
  `{AQI, PM2.5, PM10, NO2, SO2, CO, O3}_lag_{1h, 3h, 6h, 12h, 24h}`
- **Shifted past-only rolling mean features (`28` = `7 variables × 4 windows`):**  
  `{AQI, PM2.5, PM10, NO2, SO2, CO, O3}_roll_mean_{3h, 6h, 12h, 24h}`

### B. Target Columns (`7` per horizon)
- **In `*_1h.csv` (`+1h` splits):**  
  `target_AQI_1h`, `target_PM2.5_1h`, `target_PM10_1h`, `target_NO2_1h`, `target_SO2_1h`, `target_CO_1h`, `target_O3_1h`
- **In `*_24h.csv` (`+24h` splits):**  
  `target_AQI_24h`, `target_PM2.5_24h`, `target_PM10_24h`, `target_NO2_24h`, `target_SO2_24h`, `target_CO_24h`, `target_O3_24h`
