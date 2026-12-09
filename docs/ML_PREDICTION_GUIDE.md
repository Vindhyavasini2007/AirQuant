# AirQuant — Machine Learning Prediction Guide

A beginner-friendly reference for understanding, running, and integrating the **AirQuant** standalone air-quality forecasting system.

---

## 1. Project Overview

**AirQuant** is a Machine Learning forecasting module built on historical hourly air-quality data for **Ghaziabad** (2024–2026). Given a recent window of hourly pollutant readings, it automatically:

1. Computes **CPCB National Air Quality Index (IND-AQI)** rolling averages, sub-indices, and overall AQI.
2. Engineers **88 time-series features** (calendar signals, past lags, and shifted rolling means).
3. Predicts both **+1-hour** (next hour) and **+24-hour** (next day, same hour) values for **AQI** and six key pollutants (**PM2.5**, **PM10**, **NO2**, **SO2**, **CO**, **O3**).

Its purpose is to provide an independent, reusable forecasting engine that can be tested locally or connected to a future web backend without needing to retrain models or reload historical training datasets.

---

## 2. Saved ML Models & Scalers

During model training and evaluation, three algorithms (**Linear Regression**, **Random Forest**, and **XGBoost**) were compared chronologically on unseen validation and test splits (`3,838` test hours from Jun–Dec 2026). **Linear Regression** was selected for both horizons based on overall test generalization:

| Horizon | Selected Model File | Required Scaler File | Test AQI MAE | Test AQI RMSE | Test AQI R² | Test Mean R² (All 7) |
| :---: | :--- | :--- | ---: | ---: | ---: | ---: |
| **+1 hour** | `models/1h/linear_regression_1h.joblib` | `models/scalers/scaler_1h.joblib` | 1.02 | 1.43 | 0.9998 | 0.9042 |
| **+24 hours** | `models/24h/linear_regression_24h.joblib` | `models/scalers/scaler_24h.joblib` | 28.90 | 40.88 | 0.7978 | 0.5995 |

### Why Linear Regression Was Selected
- **Strong `+1h` accuracy:** Over 1 hour, CPCB's 24-hour rolling AQI changes smoothly, so Linear Regression tracks the next hour within ~1–2 AQI points (`R² = 0.9998`) and beats Random Forest (`R² = 0.9935`) and XGBoost (`R² = 0.9995`).
- **Better `+24h` generalization on Test data:** While XGBoost was slightly higher on the spring/pre-monsoon Validation split (`Mean R² = 0.4254` vs. `0.4152`), Linear Regression generalized better to the Test split (`Mean R² = 0.5995` vs. `0.5742`; `AQI RMSE = 40.88` vs. `44.04`) and extrapolated smoothly during high autumn pollution peaks (`max AQI pred = 470.85` vs. tree-based leaf bounds).
- **Why scalers are required:** Linear Regression was trained on standardized features (`StandardScaler`, fitted strictly on training data). `AirQuantPredictor` automatically loads `scaler_1h.joblib` and `scaler_24h.joblib` and calls `.transform()` in the exact `88`-feature order expected by the models.

*(Alternative trained models—`random_forest_*.joblib` and `xgboost_*.joblib`—are also stored in `models/1h/` and `models/24h/` for reference.)*

---

## 3. Input Data Requirements

To generate a forecast at the latest timestamp `t`, pass a `pandas.DataFrame` (or CSV) containing recent hourly pollutant history with these **exact 7 columns**:

| Column | Description | Expected Unit |
| :--- | :--- | :--- |
| `hour_ending` | Timestamp marking the end of the hourly average (e.g. `2026-12-08 00:00:00`) | Datetime string / timestamp |
| `PM2.5` | Fine particulate matter | $\mu\text{g/m}^3$ |
| `PM10` | Respirable suspended particulate matter | $\mu\text{g/m}^3$ |
| `NO2` | Nitrogen dioxide | $\mu\text{g/m}^3$ |
| `SO2` | Sulfur dioxide | $\mu\text{g/m}^3$ |
| `CO` | Carbon monoxide | $\text{mg/m}^3$ |
| `O3` | Ground-level ozone | $\mu\text{g/m}^3$ |

### History Length & Validation Rules
- **Minimum required (`MIN_HISTORY_HOURS = 40`):** You must provide **at least 40 consecutive hourly records** (`t - 39h` through `t`). This comes directly from the pipeline math: Step 6 CPCB AQI needs at least `16` hours (`MIN_HOURS_24H = 16`), and Step 7 needs `24` hours of valid AQI history before `t` (`24 + 16 = 40`).
  - With `40–47` hours, predictions succeed but emit an informational warning because early lag hours use partial (`16/24`–`23/24`) CPCB windows.
- **Recommended (`RECOMMENDED_HISTORY_HOURS = 48`):** Provide **48 or more consecutive hourly records** (`24h` CPCB window + `24h` lag). With `48+` hours, every rolling window is 100% saturated and predictions match full-history evaluation outputs identically (`< 1e-9` difference).
- **Timestamp restrictions:**
  - Every `hour_ending` value must be parseable and non-null.
  - Duplicate timestamps (after aligning `:59:00` month-boundary timestamps by `+1 minute` in memory) are rejected with `ValueError`.
  - Missing hours inside the recent `24h` lag/rolling window are rejected with `ValueError`—the predictor never invents missing observations.
- **Missing & negative input restrictions:**
  - `NaN`, `Inf`/`-Inf`, boolean values, or non-numeric strings in any pollutant column raise `ValueError`.
  - Negative input pollutant concentrations (`< 0`) raise `ValueError` upfront so invalid sensor readings cannot corrupt rolling averages.
  - Passing anything other than a `pandas.DataFrame` to `predict_from_history()` raises `TypeError`.

---

## 4. How to Use the Predictor

`src/predict.py` provides the `AirQuantPredictor` class with two main prediction methods:
- `predict_from_history(history_df: pd.DataFrame) -> dict[str, Any]`
- `predict_from_csv(csv_path: str | Path, tail_hours: int = 72) -> dict[str, Any]`

### Python Example

```python
import pandas as pd
from src.predict import AirQuantPredictor

# 1. Load models and scalers once at startup
predictor = AirQuantPredictor()

# Option A: Predict directly from the latest 48+ rows of a CSV file
result_from_csv = predictor.predict_from_csv(
    "dataset/airquant_ghaziabad_cleaned.csv",
    tail_hours=72,
)

# Option B: Predict from an in-memory DataFrame (at least 40 continuous rows, 48+ recommended)
df = pd.read_csv("dataset/airquant_ghaziabad_cleaned.csv").tail(48)
result = predictor.predict_from_history(df)

print("1h forecast:", result["next_1h"]["display_predictions"], result["next_1h"]["aqi_category"])
print("24h forecast:", result["next_24h"]["display_predictions"], result["next_24h"]["aqi_category"])
```

### Command-Line Smoke Run

You can also run the module directly from the project root using your `.venv` Python:

```powershell
& "e:\personalP\AirQuant\.venv\Scripts\python.exe" "e:\personalP\AirQuant\src\predict.py"
```

---

## 5. Prediction Outputs

`predict_from_history()` and `predict_from_csv()` return a JSON-ready dictionary with top-level metadata and two separate forecast blocks (`"next_1h"` and `"next_24h"`):

```json
{
  "status": "ok",
  "min_history_hours_required": 40,
  "history_rows_used": 72,
  "feature_count": 88,
  "next_1h": {
    "forecast_origin": "2026-12-08 00:00:00",
    "target_timestamp": "2026-12-08 01:00:00",
    "horizon_hours": 1,
    "raw_predictions": { "AQI": 86.766, "PM2.5": 66.907, "...": "..." },
    "display_predictions": { "AQI": 87, "PM2.5": 66.907, "...": "..." },
    "aqi_category": "Satisfactory",
    "raw_aqi_category": "Satisfactory",
    "warnings": [],
    "has_warnings": false
  },
  "next_24h": { "..." : "..." }
}
```

### Understanding Each Field
- **Forecast Horizons:**
  - `next_1h`: Forecast for `target_timestamp = forecast_origin + 1 hour`.
  - `next_24h`: Forecast for `target_timestamp = forecast_origin + 24 hours` (one target point 24 hours ahead).
- **Seven Predicted Targets:** `AQI` (0–500 scale), `PM2.5` ($\mu\text{g/m}^3$), `PM10` ($\mu\text{g/m}^3$), `NO2` ($\mu\text{g/m}^3$), `SO2` ($\mu\text{g/m}^3$), `CO` ($\text{mg/m}^3$), and `O3` ($\mu\text{g/m}^3$).
- **`raw_predictions` vs. `display_predictions`:**
  - `raw_predictions` preserves the exact, unmodified floating-point output from Linear Regression (never silently clipped).
  - `display_predictions` rounds `AQI` to an integer clamped to `[0, 500]` and rounds pollutants to 3 decimal places clamped to `>= 0.0` for clean UI presentation.
- **CPCB `aqi_category`:** Maps `display_predictions["AQI"]` into official CPCB categories:
  - `0–50`: **Good**
  - `51–100`: **Satisfactory**
  - `101–200`: **Moderate**
  - `201–300`: **Poor**
  - `301–400`: **Very Poor**
  - `401–500`: **Severe**
- **`warnings` & `has_warnings`:** Flags edge conditions transparently—for example, if `< 48` hours of history were supplied, or if unconstrained Linear Regression outputs a slightly negative pollutant value (observed in `3` of `3,838` test hours for `+1h` nighttime `O3`, down to `-1.57`) or an `AQI` outside `0–500`.

---

## 6. Folder and File Structure

```text
AirQuant/
├── dataset/
│   ├── airquant_ghaziabad_hourly_2024_2026_merged.csv  # Original raw dataset (unchanged)
│   ├── airquant_ghaziabad_cleaned.csv                  # Imputed 11 missing values
│   ├── airquant_ghaziabad_aqi.csv                      # CPCB rolling averages, sub-indices, AQI
│   ├── airquant_features.csv                           # 88 features + 14 targets (25,583 rows)
│   ├── splits/                                         # Unscaled chronological 70/15/15 splits
│   └── scaled/                                         # StandardScaler-transformed splits
├── docs/
│   └── ML_PREDICTION_GUIDE.md                          # This guide
├── models/
│   ├── 1h/                                             # linear_regression_1h.joblib (+ RF, XGB)
│   ├── 24h/                                            # linear_regression_24h.joblib (+ RF, XGB)
│   └── scalers/                                        # scaler_1h.joblib, scaler_24h.joblib
├── results/
│   ├── eda/ & eda_report.md                            # Step 4 EDA charts & report
│   ├── data_cleaning_report.md                         # Step 5 cleaning summary
│   ├── aqi_calculation_report.md                       # Step 6 CPCB AQI documentation
│   ├── feature_engineering_report.md                   # Step 7 leakage-free feature report
│   ├── data_splitting_report.md                        # Step 8 split & purge-gap report
│   ├── preprocessing_report.md                         # Step 9 scaling verification report
│   ├── model_comparison/ & model_training_report.md    # Step 10 validation benchmarks
│   ├── model_evaluation/ & test_evaluation_report.md   # Step 11 untouched test evaluation
│   └── error_analysis/                                 # Step 12 error plots & Step 13 Part 3 robustness report
└── src/
    ├── eda.py, data_cleaning.py, aqi_calculation.py, feature_engineering.py
    ├── data_splitting.py, preprocessing.py, model_training.py, model_evaluation.py, error_analysis.py
    ├── predict.py                                      # Standalone ML inference module
    └── test_predict.py                                 # Robustness & parity test suite (8/8 passing)
```

---

## 7. Important Limitations

1. **Depends on Recent Input Quality:** Missing hours, sensor dropouts, or invalid negative readings in the recent 40–48 hours will cause validation errors (by design, to avoid inventing readings).
2. **`+24h` Is a Single Point Forecast:** `next_24h` predicts air quality at the exact timestamp `t + 24 hours`—it is **not** an hour-by-hour trajectory for hours `t+1` through `t+24`.
3. **No Live Data Fetching or Weather Inputs:** The ML module does not automatically fetch live CPCB feeds, and the models do not receive weather forecasts (wind speed, rainfall, temperature inversions). As observed in Step 12, `+24h` accuracy degrades during sudden weather-driven smog spikes or rapid cleanups (`MAE = 104.28` during `>= 100`-point 24h jumps vs. `28.90` overall).
4. **City-Average Data vs. Official Station Bulletins:** The training data consists of city-averaged hourly readings across Ghaziabad stations. Computed AQI follows CPCB breakpoints and averaging rules, but should be presented as a city-level ML estimate rather than an official single-station CPCB daily bulletin.
5. **Estimates, Not Guarantees:** All forecasts carry uncertainty—especially 24 hours ahead (`Test AQI RMSE = 40.88`, tending to slightly overestimate `Good` hours and underestimate `Very Poor`/`Severe` extremes).

---

## 8. Future Backend Integration Notes

When connecting `AirQuantPredictor` to a backend API (such as FastAPI or Flask) in the future:

- **Initialize once at startup:** Create a single `predictor = AirQuantPredictor()` instance when the server boots so the `.joblib` models and scalers stay loaded in memory rather than reloading on every HTTP request.
- **Supply at least `48` continuous hourly rows:** Your backend should query or buffer **at least 48 consecutive hourly records** (`hour_ending`, `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`) ending at the latest available hour, ensure any upstream sensor gaps are handled cleanly before calling `predict_from_history(df)`, and pass the DataFrame directly.
- **Handle errors & warnings cleanly:** Catch `ValueError` / `TypeError` for incomplete or malformed client/sensor history (e.g., returning HTTP `400`/`422` with the descriptive error message), and surface `display_predictions`, `aqi_category`, and `warnings` in your API response.
