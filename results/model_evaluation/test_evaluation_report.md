# AirQuant — Final Test Evaluation Report (Step 11)

**Evaluation Script:** `src/model_evaluation.py`  
**Test Datasets:** `dataset/splits/test_1h.csv` (`3,838` rows) and `dataset/splits/test_24h.csv` (`3,838` rows; `2026-06-26 17:00:00` → `2026-12-07 00:00:00`, completely untouched)  
**Saved Models Evaluated:** `models/1h/` and `models/24h/` (no retraining, no scaler refitting)  
**CSV Outputs:** `results/model_evaluation/test_metrics_1h.csv`, `test_metrics_24h.csv`, `test_summary_overall.csv`, `validation_vs_test.csv`

---

## 1. Test Performance Summary

| Horizon | Model | Mean R² (All 7) | Mean NRMSE (All 7) | AQI MAE | AQI RMSE | AQI R² |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: |
| **+1h** | **Linear Regression** | **0.9042** | **0.2728** | **1.0217** | **1.4327** | **0.9998** |
| **+1h** | Random Forest | 0.6678 | 0.4999 | 4.7974 | 7.3230 | 0.9935 |
| **+1h** | XGBoost | 0.8985 | 0.2817 | 1.4024 | 1.9998 | 0.9995 |
| **+24h** | **Linear Regression** | **0.5995** | **0.6238** | **28.9045** | **40.8750** | **0.7978** |
| **+24h** | Random Forest | 0.4588 | 0.7247 | 29.9820 | 43.4889 | 0.7711 |
| **+24h** | XGBoost | 0.5742 | 0.6432 | 31.4423 | 44.0370 | 0.7653 |

### Per-Target Test Metrics (`+1h`)

| Model | Target | MAE | RMSE | NRMSE | R² |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Linear Regression | AQI | **1.0217** | **1.4327** | **0.0158** | **0.9998** |
| Linear Regression | PM2.5 | **6.0517** | **9.8779** | **0.1919** | **0.9632** |
| Linear Regression | PM10 | **12.6319** | **20.3773** | **0.2240** | **0.9498** |
| Linear Regression | NO2 | 3.4419 | 5.3461 | 0.3056 | 0.9066 |
| Linear Regression | SO2 | 1.2914 | 2.2391 | 0.5281 | 0.7211 |
| Linear Regression | CO | **0.1225** | **0.1794** | **0.3628** | **0.8684** |
| Linear Regression | O3 | 3.5695 | 4.9703 | 0.2816 | 0.9207 |
| Random Forest | AQI | 4.7974 | 7.3230 | 0.0807 | 0.9935 |
| Random Forest | PM2.5 | 8.6026 | 15.6052 | 0.3031 | 0.9081 |
| Random Forest | PM10 | 15.2386 | 24.4761 | 0.2690 | 0.9276 |
| Random Forest | NO2 | 6.9885 | 9.8311 | 0.5619 | 0.6842 |
| Random Forest | SO2 | 3.0372 | 3.8391 | 0.9055 | 0.1800 |
| Random Forest | CO | 0.3180 | 0.4324 | 0.8744 | 0.2354 |
| Random Forest | O3 | 6.8866 | 8.9024 | 0.5044 | 0.7456 |
| XGBoost | AQI | 1.4024 | 1.9998 | 0.0220 | 0.9995 |
| XGBoost | PM2.5 | 6.3011 | 10.8711 | 0.2112 | 0.9554 |
| XGBoost | PM10 | 13.1732 | 21.2574 | 0.2337 | 0.9454 |
| XGBoost | NO2 | **3.4229** | **5.2722** | **0.3013** | **0.9092** |
| XGBoost | SO2 | **1.1588** | **2.1293** | **0.5023** | **0.7477** |
| XGBoost | CO | 0.1673 | 0.2250 | 0.4550 | 0.7930 |
| XGBoost | O3 | **3.0260** | **4.3556** | **0.2468** | **0.9391** |

### Per-Target Test Metrics (`+24h`)

| Model | Target | MAE | RMSE | NRMSE | R² |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Linear Regression | AQI | **28.9045** | **40.8750** | **0.4497** | **0.7978** |
| Linear Regression | PM2.5 | 21.2738 | **31.1204** | **0.6052** | **0.6338** |
| Linear Regression | PM10 | 46.5053 | **65.5921** | **0.7222** | **0.4784** |
| Linear Regression | NO2 | **7.2835** | **10.1207** | **0.5784** | **0.6654** |
| Linear Regression | SO2 | 2.1163 | 3.0639 | 0.7233 | 0.4768 |
| Linear Regression | CO | **0.2602** | **0.3767** | **0.7587** | **0.4244** |
| Linear Regression | O3 | **6.5960** | **9.2781** | **0.5293** | **0.7198** |
| Random Forest | AQI | 29.9820 | 43.4889 | 0.4784 | 0.7711 |
| Random Forest | PM2.5 | 22.9378 | 33.8602 | 0.6584 | 0.5665 |
| Random Forest | PM10 | 48.6936 | 68.3015 | 0.7520 | 0.4344 |
| Random Forest | NO2 | 10.0969 | 13.3769 | 0.7646 | 0.4155 |
| Random Forest | SO2 | 2.7158 | 3.5389 | 0.8355 | 0.3020 |
| Random Forest | CO | 0.3191 | 0.4469 | 0.9001 | 0.1898 |
| Random Forest | O3 | 9.6438 | 11.9844 | 0.6837 | 0.5325 |
| XGBoost | AQI | 31.4423 | 44.0370 | 0.4844 | 0.7653 |
| XGBoost | PM2.5 | **21.1335** | 31.5807 | 0.6141 | 0.6229 |
| XGBoost | PM10 | **46.3519** | 65.9981 | 0.7267 | 0.4719 |
| XGBoost | NO2 | 7.4448 | 10.3459 | 0.5913 | 0.6503 |
| XGBoost | SO2 | **2.0975** | **3.0215** | **0.7133** | **0.4912** |
| XGBoost | CO | 0.2747 | 0.4113 | 0.8284 | 0.3138 |
| XGBoost | O3 | 6.9860 | 9.5349 | 0.5440 | 0.7041 |

---

## 2. Best Model for Each Forecasting Horizon (on Test Data)

- **Next-Hour (`+1h`) Best Overall: `Linear Regression`** (with `XGBoost` a very close second)  
  Linear Regression achieved the highest **Mean R²** (`0.9042` vs. XGBoost `0.8985`), lowest **Mean NRMSE** (`0.2728` vs. `0.2817`), and best **AQI** performance (`MAE = 1.02`, `RMSE = 1.43`, `R² = 0.9998`), winning `AQI`, `PM2.5`, `PM10`, and `CO`, while XGBoost slightly edged ahead on `NO2`, `SO2`, and `O3`.
- **Next-24-Hour (`+24h`) Best Overall: `Linear Regression`**  
  While XGBoost slightly led on the Validation split, **Linear Regression** generalized better to the Test split across nearly every metric: highest **Mean R²** (`0.5995` vs. XGBoost `0.5742`), lowest **Mean NRMSE** (`0.6238` vs. `0.6432`), and best **AQI** accuracy (`MAE = 28.90`, `RMSE = 40.88`, `R² = 0.7978`).

---

## 3. Validation vs. Test Comparison

| Horizon | Model | Val Mean R² | Test Mean R² | Δ Mean R² | Val AQI RMSE | Test AQI RMSE | Val AQI R² | Test AQI R² |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1h** | Linear Regression | 0.8675 | 0.9042 | +0.0367 | 2.1899 | 1.4327 | 0.9994 | 0.9998 |
| **1h** | Random Forest | 0.6948 | 0.6678 | -0.0270 | 13.5118 | 7.3230 | 0.9763 | 0.9935 |
| **1h** | XGBoost | 0.8683 | 0.8985 | +0.0302 | 4.1226 | 1.9998 | 0.9978 | 0.9995 |
| **24h** | Linear Regression | 0.4152 | 0.5995 | +0.1843 | 54.7709 | 40.8750 | 0.5906 | 0.7978 |
| **24h** | Random Forest | 0.3436 | 0.4588 | +0.1152 | 55.3670 | 43.4889 | 0.5817 | 0.7711 |
| **24h** | XGBoost | 0.4254 | 0.5742 | +0.1488 | 54.0007 | 44.0370 | 0.6021 | 0.7653 |

### Why Test Scores Improved Over Validation (and Why Rankings Shifted for `+24h`)
1. **Seasonal Regime Difference:** Validation (`Jan 17 – Jun 26, 2026`) covers spring and volatile pre-monsoon dust episodes, whereas Test (`Jun 26 – Dec 7, 2026`) covers the cleaner monsoon months plus steady post-monsoon build-up, where autocorrelation from `t` to `t+24h` is smoother and more predictable.
2. **Smooth Generalization vs. Tree Splits:** In `+24h` Test, `Linear Regression` extrapolated smoothly to high late-autumn pollution episodes (`max AQI pred = 470.85`), whereas tree models (`XGBoost` max `412.15`, `Random Forest` max `444.53`) naturally stay closer to leaf averages seen during training.

---

## 4. Sanity, Range & Suspicious Prediction Checks

All predictions were inspected **without modifying any values**:

| Horizon | Model | NaN | Inf | Min AQI Pred | Max AQI Pred | AQI `< 0` | AQI `> 500` | Negative Pollutant Preds |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **1h** | Linear Regression | 0 | 0 | 34.69 | 420.00 | 0 | 0 | **`O3`: 3** (others: 0) |
| **1h** | Random Forest | 0 | 0 | 38.31 | 415.83 | 0 | 0 | None (0 across all) |
| **1h** | XGBoost | 0 | 0 | 33.73 | 415.87 | 0 | 0 | None (0 across all) |
| **24h** | Linear Regression | 0 | 0 | 35.36 | 470.85 | 0 | 0 | None (0 across all) |
| **24h** | Random Forest | 0 | 0 | 52.08 | 444.53 | 0 | 0 | None (0 across all) |
| **24h** | XGBoost | 0 | 0 | 47.62 | 412.15 | 0 | 0 | None (0 across all) |

- **AQI Range:** **0** NaNs, **0** infinities, **0** negative AQI predictions, and **0** AQI predictions above `500` across all six models.
- **3 Negative `O3` Predictions (`Linear Regression +1h`):** Unconstrained Linear Regression produced three slightly negative `+1h` `O3` predictions during nighttime low-ozone hours: `2026-10-23 02:00:00` (`-0.70`), `2026-11-25 19:00:00` (`-1.57`), and `2026-11-27 20:00:00` (`-0.30`). Predictions were kept unmodified for evaluation; in deployment, a simple `max(0, pred)` post-processing clip can enforce physical non-negativity.
- **Data & Model Integrity:** All test datasets (`dataset/splits/test_*.csv`), scalers (`models/scalers/`), and saved models (`models/1h/`, `models/24h/`) remain completely unchanged.
