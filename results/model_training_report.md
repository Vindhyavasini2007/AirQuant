# AirQuant — Model Training & Validation Report (Step 10)

**Training Script:** `src/model_training.py`  
**Saved Models:** `models/1h/` and `models/24h/`  
**Evaluation CSVs:** `results/model_comparison/`  
**Test Data Status:** Completely untouched (used neither for training nor model comparison)

---

## 1. How Each Algorithm Works (in Simple Language)

1. **Linear Regression (trained on scaled features):**  
   Finds the best straight-line weighted combination of the `88` input features for each target. Because recent values (`AQI`, `PM2.5`, lags, rolling averages) already carry strong momentum, linear combinations can be very accurate over short horizons (`+1h`), though they cannot capture complex non-linear weather or chemical interactions on their own.
2. **Random Forest Regressor (trained on unscaled features):**  
   Builds an ensemble of `100` independent decision trees (each up to depth `15`) on random subsets of rows and features, then averages their predictions. Here, a single forest predicts all `7` targets simultaneously—meaning each tree split must compromise across targets with very different numeric scales (e.g., `CO` around `0–7.5` vs. `PM10` up to `985`).
3. **XGBoost Regressor with `MultiOutputRegressor` (trained on unscaled features):**  
   Unlike Random Forest's independent trees, **XGBoost** builds trees *sequentially* (`100` trees, depth `6`, learning rate `0.05`), where each new tree learns to correct the errors of previous trees. Because `MultiOutputRegressor` fits one dedicated XGBoost model per target (`7` specialized models per horizon), small-scale gases like `CO`, `NO2`, and `O3` are not overshadowed by `PM10` or `AQI`.

---

## 2. Training Configuration

- **Input Features:** All `88` features (no targets included; no random shuffling).
- **Targets (`7`):** `AQI`, `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3` (`+1h` and `+24h` trained separately).
- **Datasets Used:**
  - `+1h`: Train `17,907` rows (`dataset/scaled/train_1h_scaled.csv` for Linear Regression; `dataset/splits/train_1h.csv` for RF/XGBoost) → Evaluated on Validation `3,836` rows.
  - `+24h`: Train `17,884` rows → Evaluated on Validation `3,813` rows.
- **Hyperparameters:**
  - `LinearRegression()` (default)
  - `RandomForestRegressor(n_estimators=100, max_depth=15, random_state=42, n_jobs=-1)`
  - `MultiOutputRegressor(XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.05, random_state=42, n_jobs=-1))`

---

## 3. Overall Validation Comparison Summary

*(Because pollutants have different units and ranges—e.g., `CO` in `0–7.5 mg/m³` vs. `PM10` up to `985 µg/m³`—we compare overall models using scale-free **Mean R²** and **Mean NRMSE** [RMSE divided by target standard deviation] across all 7 targets, alongside unified **AQI** metrics, rather than averaging raw MAE across pollutants.)*

| Horizon | Model | Mean R² (All 7) | Mean NRMSE (All 7) | AQI MAE | AQI RMSE | AQI R² | Train Time |
| :---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| **1h** | Linear Regression | 0.8675 | **0.3208** | **1.4339** | **2.1899** | **0.9994** | 0.15s |
| **1h** | Random Forest | 0.6948 | 0.5023 | 8.9763 | 13.5118 | 0.9763 | 8.95s |
| **1h** | **XGBoost** | **0.8683** | 0.3246 | 2.2582 | 4.1226 | 0.9978 | 6.63s |
| **24h** | Linear Regression | 0.4152 | 0.7567 | 41.1269 | 54.7709 | 0.5906 | 0.07s |
| **24h** | Random Forest | 0.3436 | 0.8018 | 41.1442 | 55.3670 | 0.5817 | 9.17s |
| **24h** | **XGBoost** | **0.4254** | **0.7492** | **40.9495** | **54.0007** | **0.6021** | 6.52s |

---

## 4. Per-Target Validation Metrics

### A. Next-Hour Prediction (`+1h`)

| Model | Target | MAE | RMSE | NRMSE | R² |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Linear Regression | AQI | **1.4339** | **2.1899** | **0.0249** | **0.9994** |
| Linear Regression | PM2.5 | **9.0710** | **14.3390** | **0.2109** | **0.9555** |
| Linear Regression | PM10 | **22.4201** | **35.7062** | **0.2933** | **0.9140** |
| Linear Regression | NO2 | 5.0383 | 7.9635 | 0.3865 | 0.8506 |
| Linear Regression | SO2 | 2.3801 | **3.5792** | **0.6195** | **0.6163** |
| Linear Regression | CO | 0.1802 | 0.2650 | 0.4278 | 0.8170 |
| Linear Regression | O3 | 5.9884 | 8.3164 | 0.2826 | 0.9201 |
| Random Forest | AQI | 8.9763 | 13.5118 | 0.1539 | 0.9763 |
| Random Forest | PM2.5 | 16.4591 | 27.7313 | 0.4079 | 0.8336 |
| Random Forest | PM10 | 27.7841 | 44.4710 | 0.3653 | 0.8665 |
| Random Forest | NO2 | 9.3747 | 12.6546 | 0.6142 | 0.6227 |
| Random Forest | SO2 | 3.9525 | 5.3179 | 0.9204 | 0.1529 |
| Random Forest | CO | 0.2804 | 0.4060 | 0.6554 | 0.5704 |
| Random Forest | O3 | 8.8946 | 11.7324 | 0.3987 | 0.8411 |
| XGBoost | AQI | 2.2582 | 4.1226 | 0.0470 | 0.9978 |
| XGBoost | PM2.5 | 9.6845 | 17.6518 | 0.2596 | 0.9326 |
| XGBoost | PM10 | 22.9363 | 37.7921 | 0.3105 | 0.9036 |
| XGBoost | NO2 | **4.8224** | **7.7180** | **0.3746** | **0.8597** |
| XGBoost | SO2 | **2.3177** | 3.5919 | 0.6217 | 0.6135 |
| XGBoost | CO | **0.1670** | **0.2523** | **0.4073** | **0.8341** |
| XGBoost | O3 | **4.9509** | **7.4066** | **0.2517** | **0.9367** |

### B. Next-24-Hour Prediction (`+24h`)

| Model | Target | MAE | RMSE | NRMSE | R² |
| :--- | :--- | ---: | ---: | ---: | ---: |
| Linear Regression | AQI | 41.1269 | 54.7709 | 0.6398 | 0.5906 |
| Linear Regression | PM2.5 | 32.8099 | 45.6330 | 0.7382 | 0.4551 |
| Linear Regression | PM10 | 73.0668 | **100.4341** | **0.8497** | **0.2780** |
| Linear Regression | NO2 | 11.8094 | 16.4711 | 0.8022 | 0.3565 |
| Linear Regression | SO2 | **3.7148** | **5.1109** | **0.8829** | **0.2205** |
| Linear Regression | CO | 0.3366 | 0.5082 | 0.8264 | 0.3170 |
| Linear Regression | O3 | 11.8178 | 16.4187 | 0.5578 | 0.6889 |
| Random Forest | AQI | 41.1442 | 55.3670 | 0.6468 | 0.5817 |
| Random Forest | PM2.5 | 34.8457 | 48.9383 | 0.7917 | 0.3733 |
| Random Forest | PM10 | **72.8065** | 101.7321 | 0.8607 | 0.2592 |
| Random Forest | NO2 | 13.4497 | 17.2363 | 0.8395 | 0.2953 |
| Random Forest | SO2 | 4.2158 | 5.6037 | 0.9680 | 0.0629 |
| Random Forest | CO | 0.3629 | 0.5421 | 0.8815 | 0.2230 |
| Random Forest | O3 | 13.8818 | 18.3826 | 0.6245 | 0.6100 |
| XGBoost | AQI | **40.9495** | **54.0007** | **0.6308** | **0.6021** |
| XGBoost | PM2.5 | **31.6008** | **45.2681** | **0.7323** | **0.4637** |
| XGBoost | PM10 | 73.1619 | 101.7315 | 0.8607 | 0.2592 |
| XGBoost | NO2 | **11.5307** | **15.9793** | **0.7782** | **0.3943** |
| XGBoost | SO2 | 3.7450 | 5.1422 | 0.8883 | 0.2109 |
| XGBoost | CO | **0.3169** | **0.4982** | **0.8101** | **0.3437** |
| XGBoost | O3 | **11.5076** | **16.0181** | **0.5442** | **0.7039** |

---

## 5. Best-Performing Model per Horizon

1. **Next-Hour (`+1h`) — Very Close Tie Between Linear Regression and XGBoost:**
   - **Linear Regression** is the clear winner for **1h AQI** (`RMSE = 2.19`, `MAE = 1.43`, `R² = 0.9994`), **`PM2.5`** (`R² = 0.9555`), **`PM10`** (`R² = 0.9140`), and lowest **Mean NRMSE** (`0.3208`), because 1-hour-ahead AQI (a 24-hour rolling index) and particulate matter follow nearly linear short-term persistence.
   - **XGBoost** achieves the highest overall **Mean R²** (`0.8683` vs. `0.8675`) and outperforms Linear Regression on reactive gaseous pollutants (`NO2`, `CO`, and `O3`).
2. **Next-24-Hour (`+24h`) — XGBoost Is the Best Overall Model:**
   - **XGBoost** leads on **Mean R²** (`0.4254`), lowest **Mean NRMSE** (`0.7492`), **AQI** (`R² = 0.6021`, `RMSE = 54.00`, `MAE = 40.95`), and `5` out of `7` individual targets (`AQI`, `PM2.5`, `NO2`, `CO`, `O3`).

---

## 6. Saved Artifacts & Limitations

- **Saved Models (`models/1h/`, `models/24h/`):** `linear_regression_{1h,24h}.joblib`, `random_forest_{1h,24h}.joblib`, `xgboost_{1h,24h}.joblib` (preprocessing scalers in `models/scalers/` were preserved unchanged).
- **Training Errors:** None (`xgboost 3.4.1` installed and executed without Windows DLL blocks).
- **Key Limitations Observed:**
  1. **Multi-output Random Forest scale sensitivity:** Fitting one shared forest across targets ranging from `~1` (`CO`) to `~200+` (`PM10`) caused `Random Forest` to underperform on smaller-scale gases like `SO2` (`R² = 0.1529` at 1h, `0.0629` at 24h); wrapping Random Forest in `MultiOutputRegressor` or tuning depth/min_samples_leaf could improve it later.
  2. **24-hour predictability ceiling without weather data:** 24-hour `R²` (`0.43` mean, `0.60` for AQI) is naturally much lower than 1-hour `R²` because the dataset currently uses only pollutant history and calendar features—without meteorological variables (wind speed/direction, temperature, humidity, rainfall, boundary-layer height) that strongly drive next-day air quality changes.
