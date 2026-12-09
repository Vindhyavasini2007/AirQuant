# AirQuant — Feature Scaling & Preprocessing Report (Step 9)

**Input Splits:** `dataset/splits/` (read-only; retained unscaled for tree-based models)  
**Scaled Outputs:** `dataset/scaled/`  
**Saved Scalers:** `models/scalers/` (`scaler_1h.joblib`, `scaler_24h.joblib`)  
**Preprocessing Script:** `src/preprocessing.py`

---

## 1. Data Integrity & Schema Checks

Before scaling, all six split datasets (`train_1h`, `validation_1h`, `test_1h`, `train_24h`, `validation_24h`, `test_24h`) were checked:
- **Column structure:** `96` columns per file = `1` timestamp (`hour_ending`) + `88` input features + `7` target columns (`target_*_1h` or `target_*_24h`).
- **Missing values:** `0` across all 6 files.
- **Infinite values (`Inf` / `-Inf`):** `0` across all 6 files.
- **Data types:** `hour_ending` (`object`), `flag_pm25_gt_pm10` (`bool`, cast to `float64` alongside numerical features before scaling), `5` integer calendar features (`int64`), and `89` `float64` columns (`82` continuous features + `7` target columns). No unexpected or zero-variance columns were found.

---

## 2. Scaling Method & Leakage Prevention

1. **Separate Pipelines by Horizon:** `+1h` and `+24h` datasets were processed independently (`scaler_1h.joblib` and `scaler_24h.joblib`) so each scaler uses only its own training split (`17,907` rows for `+1h`; `17,884` rows for `+24h`).
2. **Fit Only on Training Data:** `StandardScaler.fit()` was called exclusively on `train_X` (`88` input features). Validation and Test feature matrices were transformed using `.transform()` with that same training scaler.
3. **Timestamps & Targets Preserved Unscaled:** `hour_ending` and all `7` target columns (`target_AQI_*`, `target_PM2.5_*`, `target_PM10_*`, `target_NO2_*`, `target_SO2_*`, `target_CO_*`, `target_O3_*`) were **not** scaled and remain in their original units.
4. **Unscaled Splits Retained:** All six files in `dataset/splits/` remain unchanged for tree-based models (e.g., Random Forest, XGBoost) that do not require feature scaling.

---

## 3. Verification Results

### A. Next-Hour Prediction (`+1h`) — Scaler: `models/scalers/scaler_1h.joblib`

| Split | Output File | Rows × Cols | Scaled Feature Mean Range | Scaled Feature Std Range |
| :--- | :--- | :---: | :---: | :---: |
| **Train** | `dataset/scaled/train_1h_scaled.csv` | 17,907 × 96 | `[-0.000000, +0.000000]` | `[1.000000, 1.000000]` |
| **Validation** | `dataset/scaled/validation_1h_scaled.csv` | 3,836 × 96 | `[-0.771878, +0.515030]` | `[0.365516, 1.030412]` |
| **Test** | `dataset/scaled/test_1h_scaled.csv` | 3,838 × 96 | `[-0.712584, +0.758192]` | `[0.442903, 1.032501]` |

### B. Next-24-Hour Prediction (`+24h`) — Scaler: `models/scalers/scaler_24h.joblib`

| Split | Output File | Rows × Cols | Scaled Feature Mean Range | Scaled Feature Std Range |
| :--- | :--- | :---: | :---: | :---: |
| **Train** | `dataset/scaled/train_24h_scaled.csv` | 17,884 × 96 | `[-0.000000, +0.000000]` | `[1.000000, 1.000000]` |
| **Validation** | `dataset/scaled/validation_24h_scaled.csv` | 3,813 × 96 | `[-0.778513, +0.521072]` | `[0.366381, 1.031507]` |
| **Test** | `dataset/scaled/test_24h_scaled.csv` | 3,838 × 96 | `[-0.711420, +0.756882]` | `[0.443299, 1.031851]` |

### C. Automated Assertions Passed
- **Scaler fit provenance:** `scaler.n_samples_seen_` equals exact training row count (`17,907` for 1h, `17,884` for 24h), and `scaler.mean_` / `scaler.scale_` match `train_X` exactly (`1e-12` tolerance).
- **Scaled training stats:** Every scaled training feature has mean `0.0` and population standard deviation `1.0` (`< 1e-12` error).
- **Validation & Test transformation:** Non-zero means and non-unit standard deviations in Validation and Test confirm they were transformed using the training distribution rather than refitted separately (reflecting natural seasonal shifts across Jan–Jun and Jun–Dec 2026).
- **Target & Timestamp preservation:** All row counts, `hour_ending` strings, and target values match `dataset/splits/` within `1e-12`.
- **No issues found:** `0` NaNs, `0` infinities, and `0` constant features.
