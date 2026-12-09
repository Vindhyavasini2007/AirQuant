# AirQuant — Persistence Baseline Comparison Report (Step 14, Part 1)

**Analysis Script:** `src/persistence_baseline.py`  
**CSV Outputs:** `results/persistence_baseline/persistence_metrics.csv`, `results/persistence_baseline/model_vs_baseline.csv`  
**Mode:** Analysis-only (models, scalers, datasets, and existing prediction scripts unchanged)

---

## 1. Baseline Definition & Alignment Verification

- **Persistence Baseline ($\hat{y}_{t+h} = \text{AQI}_t$):** For both `+1h` and `+24h`, predicts future AQI using only the `AQI` observed at the forecast origin `t` (`current_AQI`), with zero future information.
- **Validation Checks Passed (`3,838` test rows per horizon):**
  - Exact row-for-row timestamp alignment between `dataset/splits/test_{1h,24h}.csv` and `results/error_analysis/predictions_{1h,24h}.csv`.
  - `test["AQI"] == predictions["current_AQI"]` (`1e-12` tolerance) and `test["target_AQI_{1h,24h}"] == predictions["actual_AQI"]`.
  - Cross-checked against `dataset/airquant_ghaziabad_aqi.csv` confirming `current_AQI` matches origin timestamp `t` and `actual_AQI` matches `t + h`.

---

## 2. Persistence Baseline vs. Linear Regression Metrics

| Horizon | Method | MAE | RMSE | R² | MAPE (%)* | Rows |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: |
| **+1h** | Persistence Baseline | 1.9640 | 2.9102 | 0.9990 | 1.5446% | 3,838 |
| **+1h** | **Linear Regression** | **1.0217** | **1.4327** | **0.9998** | **0.8477%** | 3,838 |
| **+24h** | Persistence Baseline | 32.0722 | 46.5266 | 0.7380 | 25.3265% | 3,838 |
| **+24h** | **Linear Regression** | **28.9045** | **40.8750** | **0.7978** | **22.4452%** | 3,838 |

### Relative Improvement of Linear Regression Over Persistence

| Horizon | MAE Improvement | RMSE Improvement | R² Gain | Hours LR Beats Persistence |
| :---: | :---: | :---: | :---: | :---: |
| **+1h** | **-0.9423** (**47.98% reduction**) | **-1.4775** (**50.77% reduction**) | **+0.0008** | **65.06%** (0.0% ties) |
| **+24h** | **-3.1677** (**9.88% reduction**) | **-5.6516** (**12.15% reduction**) | **+0.0598** | **56.70%** (0.0% ties) |

> **\*Note on MAPE:** On the test set, actual `AQI` ranges strictly from `35.0` to `415.0` (no zeros or near-zero values), so AQI MAPE is mathematically well-defined here. However, MAPE still weights errors at lower AQI levels (e.g., `AQI = 40`) much more heavily than equal-sized errors at high AQI (`AQI = 350`), and remains unsuitable for near-zero pollutant targets like `CO`. Therefore, MAE, RMSE, and R² remain the primary evaluation metrics.

---

## 3. Analysis Across Horizons

### A. Why Is `+1h` AQI R² So High (`0.9998`), and Does Linear Regression Truly Improve?
1. **Hourly AQI Stability Explains the `0.999` Baseline:**  
   Because CPCB AQI is computed from 24-hour (and 8-hour) rolling averages, consecutive hours `t` and `t + 1h` share `23` of `24` hours. In the test set, `|AQI(t+1h) - AQI(t)|` averages only **`1.96`** points (`55.7%` of hours change by `<= 1` point; `92.9%` by `<= 5` points). Consequently, even naive persistence achieves **`R² = 0.9990`**. So `R² = 0.9998` should **not** be interpreted as predicting sudden shocks from scratch—it largely reflects rolling-window inertia.
2. **Genuine Skill Gain Over Persistence:**  
   Even against that very strong `0.9990` baseline, Linear Regression **cuts `+1h` MAE by `47.98%` and RMSE by `50.77%`** (`2.91 → 1.43`), beating persistence in **`65.06%`** of test hours. Because Linear Regression sees both the current hourly pollutant levels and the `t - 24h` lag leaving the CPCB window, it learns the rolling-window update dynamics rather than blindly copying `AQI(t)`.

### B. `+24h` Comparison & Limitations
- Over 24 hours, rolling-window overlap disappears (`|AQI(t+24h) - AQI(t)|` averages **`32.07`** points; only `5.1%` stay within `1` point).
- Linear Regression beats Persistence across every metric (`RMSE` down **`12.15%`**, `MAE` down **`9.88%`**, `R²` up **`+0.0598`** from `0.7380` to `0.7978`, winning `56.70%` of hours) by capturing diurnal patterns and mean-reversion from extreme readings.
- **Limitations:** A `+24h` MAE reduction of `3.17` AQI points (`9.88%`) is meaningful yet modest. Without external meteorological forecasts (wind speed, rainfall, temperature inversions), neither persistence nor Linear Regression can anticipate abrupt weather-driven cleanups or stagnation episodes 24 hours ahead.
