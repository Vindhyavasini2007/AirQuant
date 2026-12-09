# AirQuant — Prediction Sanity Checks & Error Analysis Report (Step 12)

**Analysis Script:** `src/error_analysis.py`  
**Selected Models Evaluated:** `Linear Regression (+1h)` and `Linear Regression (+24h)`  
**Comparison Model Included:** `XGBoost (+1h)` and `XGBoost (+24h)`  
**Outputs Saved:** `results/error_analysis/predictions_1h.csv`, `predictions_24h.csv`, and `7` diagnostic PNG charts  
**Integrity Guarantee:** Models were not retrained, scalers and test splits were not modified, and negative predictions were **not** clipped during analysis.

---

## 1. Error Metrics Summary (Unmodified Test Predictions)

### A. Next-Hour Forecast (`+1h` — `3,838` Test Hours)

| Model | Target | MAE | RMSE | Max Abs Error | Mean Bias (`Pred - Act`) | R² | MAPE (%) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Linear Regression** | AQI | **1.0217** | **1.4327** | **8.8461** | -0.0232 | **0.9998** | **0.85%** |
| **Linear Regression** | PM2.5 | **6.0517** | **9.8779** | **125.1227** | +0.6985 | **0.9632** | **12.56%** |
| **Linear Regression** | PM10 | **12.6319** | **20.3773** | **192.6382** | +0.0707 | **0.9498** | **10.93%** |
| **Linear Regression** | NO2 | 3.4419 | 5.3461 | 67.6842 | +0.0098 | 0.9066 | **10.95%** |
| **Linear Regression** | SO2 | 1.2914 | 2.2391 | **23.8613** | +0.0478 | 0.7211 | 12.46% |
| **Linear Regression** | CO | **0.1225** | **0.1794** | **1.2996** | -0.0247 | **0.8684** | **9.67%*** |
| **Linear Regression** | O3 | 3.5695 | 4.9703 | **27.1207** | +0.2867 | 0.9207 | 19.02% |
| XGBoost | AQI | 1.4024 | 1.9998 | 17.3788 | +0.0904 | 0.9995 | 1.17% |
| XGBoost | PM2.5 | 6.3011 | 10.8711 | 134.0994 | +0.3915 | 0.9554 | 13.20% |
| XGBoost | PM10 | 13.1732 | 21.2574 | 193.8830 | +0.0158 | 0.9454 | 11.59% |
| XGBoost | NO2 | **3.4229** | **5.2722** | **66.1101** | +0.3227 | **0.9092** | 11.01% |
| XGBoost | SO2 | **1.1588** | **2.1293** | 24.6535 | +0.0552 | **0.7477** | **11.13%** |
| XGBoost | CO | 0.1673 | 0.2250 | 1.4399 | -0.1239 | 0.7930 | 12.66%* |
| XGBoost | O3 | **3.0260** | **4.3556** | 28.1667 | +0.8269 | **0.9391** | **15.64%** |

### B. Next-24-Hour Forecast (`+24h` — `3,838` Test Hours)

| Model | Target | MAE | RMSE | Max Abs Error | Mean Bias (`Pred - Act`) | R² | MAPE (%) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Linear Regression** | AQI | **28.9045** | **40.8750** | **197.5307** | -3.2998 | **0.7978** | **22.45%** |
| **Linear Regression** | PM2.5 | 21.2738 | **31.1204** | 316.3223 | +1.8035 | **0.6338** | 50.90% |
| **Linear Regression** | PM10 | 46.5053 | **65.5921** | **363.2872** | +0.1971 | **0.4784** | **51.91%** |
| **Linear Regression** | NO2 | **7.2835** | **10.1207** | 68.0043 | -0.0579 | **0.6654** | **24.69%** |
| **Linear Regression** | SO2 | 2.1163 | 3.0639 | 33.1789 | +0.2334 | 0.4768 | **22.03%** |
| **Linear Regression** | CO | **0.2602** | **0.3767** | **2.3313** | -0.0912 | **0.4244** | **19.88%*** |
| **Linear Regression** | O3 | **6.5960** | **9.2781** | **53.0308** | +1.4679 | **0.7198** | **35.79%** |
| XGBoost | AQI | 31.4423 | 44.0370 | 210.6649 | -2.3821 | 0.7653 | 22.86% |
| XGBoost | PM2.5 | **21.1335** | 31.5807 | **288.5222** | +5.3371 | 0.6229 | **50.37%** |
| XGBoost | PM10 | **46.3519** | 65.9981 | 407.2754 | +5.6444 | 0.4719 | 52.88% |
| XGBoost | NO2 | 7.4448 | 10.3459 | **66.3540** | +1.9169 | 0.6503 | 26.01% |
| XGBoost | SO2 | **2.0975** | **3.0215** | **30.4720** | +0.4013 | **0.4912** | 22.36% |
| XGBoost | CO | 0.2747 | 0.4113 | 2.5871 | -0.0930 | 0.3138 | 20.41%* |
| XGBoost | O3 | 6.9860 | 9.5349 | 66.4644 | +3.2172 | 0.7041 | 43.29% |

> **\*Note on MAPE Limitations Near Zero:** MAPE divides $|y_{\text{pred}} - y_{\text{actual}}|$ by $|y_{\text{actual}}|$. Although the test set happens to have `0` exact zeros, **`CO` has `1,105` (+1h) / `1,129` (+24h) hours below `1.0 mg/m³`** (down to `0.38 mg/m³`), and `O3`, `SO2`, and `PM2.5` also reach low single-digit values during clean monsoon hours. In those low-concentration hours, a small absolute error (e.g. `10 µg/m³` on `PM2.5 = 5 µg/m³`) produces a `200%` percentage error—inflating `+24h` MAPE for `PM2.5` (`50.9%`) and `PM10` (`51.9%`) even when MAE/RMSE are moderate. Therefore, **MAE, RMSE, and R² are more reliable than MAPE** for low-value pollutants.

---

## 2. Error Patterns, Periods, Sudden Changes & Bias

### A. Best and Worst Prediction Periods (Observed by Month)
- **`+1h` Linear Regression:**
  - **Best months:** `2026-12` (`MAE = 0.65`, `RMSE = 0.83`, 145 hrs) and `2026-09` (`MAE = 0.74`, `RMSE = 0.96`) / `2026-08` (`MAE = 0.81`, `RMSE = 1.11`).
  - **Worst month:** `2026-10` (`MAE = 1.38`, `RMSE = 1.88`) — though still under 2 AQI points on average!
- **`+24h` Linear Regression:**
  - **Best month:** `2026-08` (`MAE = 13.69`, `RMSE = 17.95`, `mean actual AQI = 87.39`) and `2026-09` (`MAE = 19.30`, `RMSE = 24.54`).
  - **Worst months:** `2026-10` (`MAE = 45.42`, `RMSE = 56.59`) and `2026-12` (`RMSE = 58.12`, driven by the sharp Dec 6 cleanup episode; `MAE = 30.39`), plus `2026-11` (`MAE = 34.47`, `RMSE = 43.73`, vs. XGBoost `MAE = 47.62`, `RMSE = 57.31`).

### B. Largest AQI Errors & Sudden AQI Changes
- **Observed facts (`+1h`):** The largest Linear Regression AQI error in the entire 3,838-hour test set was only **`+8.85` AQI points** (`2026-10-25 00:00:00`, where actual AQI dropped from `211` to `202` and LR predicted `210.85`). There were **`0` hours** with a 1-hour AQI jump `>= 20` points.
- **Observed facts (`+24h`):** Across `200` test hours where AQI changed by `>= 100` points over 24 hours, Linear Regression's MAE jumped to **`104.28`** (vs. `28.90` overall). The top errors occurred during abrupt 24-hour regime reversals:
  1. `2026-12-06 17:00`–`22:00`: Actual AQI plunged from `311–312` down to `89–112` (`Δ = -200` to `-222` points), while LR predicted `282.39–296.41` (**error `+183.36` to `+197.53`**).
  2. `2026-07-12 09:00:00`: Actual AQI jumped from `232` to `317` (`Δ = +85`), while LR predicted `135.85` (**error `-181.15`**).
  3. `2026-10-31 17:00:00`: Actual AQI jumped from `94` to `285` (`Δ = +191`), while LR predicted `104.21` (**error `-180.79`**).
- **Possible explanation:** Because the models only receive past pollutant history and calendar features (without wind speed, rain, or atmospheric boundary-layer forecasts), they rely heavily on 24-hour persistence and cannot anticipate sudden weather-driven dispersion (e.g., strong winds/rain clearing smog on Dec 6) or sudden inversion/stagnation build-ups (Oct 31).

### C. Underestimation vs. Overestimation & Category Performance
- **Overall AQI Bias (`Pred - Actual`):**
  - **`+1h` Linear Regression:** Virtually unbiased (`mean = -0.023`, `median = -0.041`, `48.4%` overestimated / `51.6%` underestimated). XGBoost `+1h`: `+0.090` (`54.8%` overestimated).
  - **`+24h` Linear Regression:** Slight overall underestimation (`mean = -3.300`, `median = -3.387`, `44.5%` overestimated / `55.5%` underestimated). XGBoost `+24h`: `-2.382` (`55.9%` underestimated).
- **By Actual CPCB AQI Category (`+24h` Linear Regression vs. XGBoost):**
  - `Good` (`186` hrs): **Overestimates** (`LR bias = +24.65`, `MAE = 25.03`; `XGB bias = +22.73`, `MAE = 22.73`)
  - `Satisfactory` (`1,176` hrs): Slight overestimation (`LR bias = +9.07`, `MAE = 19.12`; `XGB bias = +6.81`, `MAE = 17.61`)
  - `Moderate` (`1,318` hrs): Nearly unbiased (`LR bias = +0.65`, `MAE = 29.24`; `XGB bias = -1.52`, `MAE = 31.35`)
  - `Poor` (`657` hrs): **Underestimates** (`LR bias = -21.02`, `MAE = 41.09`; `XGB bias = -2.39`, `MAE = 44.90`)
  - `Very Poor` (`492` hrs): **Underestimates** (`LR bias = -29.79`, `MAE = 36.48`; `XGB bias = -34.96`, `MAE = 49.45`)
  - `Severe` (`9` hrs): **Underestimates** (`LR bias = -33.73`, `MAE = 33.73`; `XGB bias = -66.38`, `MAE = 66.38`)
  - **Possible explanation:** This pattern—overpredicting the cleanest hours and underpredicting the most polluted hours—is classic **regression toward the mean** under 24-hour uncertainty when future weather drivers are unobserved. Note that **Linear Regression** handles `Very Poor` and `Severe` hours noticeably better than XGBoost (`MAE 33.73` vs. `66.38` on `Severe`), because tree models are bounded by training leaf averages.

---

## 3. Prediction Reasonableness Checks

All unmodified test predictions were checked:
- **NaN / Infinite Predictions:** **`0`** across both Linear Regression and XGBoost at both `+1h` and `+24h`.
- **AQI Range (`0–500`):** **`0`** predictions below `0` and **`0`** above `500` across all models (`LR +1h`: `[34.69, 420.00]`; `XGB +1h`: `[33.73, 415.87]`; `LR +24h`: `[35.36, 470.85]`; `XGB +24h`: `[47.62, 412.15]`, matching actual test AQI `[35.00, 415.00]`).
- **Negative Pollutant Predictions:**
  - `Linear Regression (+1h)` produced **`3`** negative `O3` predictions (`min = -1.57 µg/m³` at `2026-11-25 19:00`, plus `-0.70` and `-0.30`) during low-ozone evening/night hours (kept unclipped here as required).
  - All other pollutants in `LR +1h`, all 7 targets in `LR +24h`, and all 7 targets in `XGBoost (+1h, +24h)` had **`0`** negative predictions.
- **Range Consistency:** Predicted means align closely with actual test means (e.g., `LR +1h` `PM2.5` mean `66.48` vs. actual `65.78`; `PM10` `144.46` vs. `144.39`; `NO2` `32.63` vs. `32.62`). For `+24h`, extreme single-hour pollutant spikes (`PM2.5` max `558.98`, `PM10` max `725.93`) are smoothed (`LR` max `372.83` and `533.23`), which is expected for 24-hour conditional mean forecasts.

---

## 4. Saved Visualizations & Files

- `src/error_analysis.py`
- `results/error_analysis/predictions_1h.csv` and `predictions_24h.csv`
- Graphs in `results/error_analysis/`:
  - `actual_vs_predicted_aqi_1h.png`
  - `actual_vs_predicted_aqi_24h.png`
  - `actual_vs_predicted_scatter.png`
  - `aqi_error_distribution.png`
  - `pollutants_actual_vs_predicted_1h.png`
  - `pollutants_actual_vs_predicted_24h.png`
  - `error_by_aqi_category.png`
