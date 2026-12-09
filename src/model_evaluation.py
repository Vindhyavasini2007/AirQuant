"""Final test-set model evaluation script for AirQuant (Step 11).

Loads the six already-trained models from ``models/1h/`` and ``models/24h/``
and the untouched unscaled test splits from ``dataset/splits/``. Uses the
saved ``StandardScaler`` artifacts from ``models/scalers/`` strictly via
``.transform()`` only for Linear Regression. Never retrains models, never fits
or modifies scalers, and never alters source datasets or predictions.

Saves:
- ``results/model_evaluation/test_metrics_1h.csv``
- ``results/model_evaluation/test_metrics_24h.csv``
- ``results/model_evaluation/test_summary_overall.csv``
- ``results/model_evaluation/validation_vs_test.csv``
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"
MODELS_DIR = PROJECT_ROOT / "models"
SCALERS_DIR = MODELS_DIR / "scalers"
VAL_RESULTS_DIR = PROJECT_ROOT / "results" / "model_comparison"
EVAL_RESULTS_DIR = PROJECT_ROOT / "results" / "model_evaluation"

TARGET_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]

MODEL_SPECS = [
    {"key": "linear_regression", "display_name": "Linear Regression", "use_scaler": True},
    {"key": "random_forest", "display_name": "Random Forest", "use_scaler": False},
    {"key": "xgboost", "display_name": "XGBoost", "use_scaler": False},
]


def load_test_data(horizon_hours: int) -> tuple[pd.DataFrame, pd.DataFrame, list[str], list[str]]:
    """Load untouched unscaled test dataset and separate features from targets."""
    test_df = pd.read_csv(SPLITS_DIR / f"test_{horizon_hours}h.csv")
    target_cols = [f"target_{v}_{horizon_hours}h" for v in TARGET_VARS]
    feature_cols = [c for c in test_df.columns if c not in {"hour_ending"} | set(target_cols)]
    assert len(feature_cols) == 88, f"Expected 88 input features, found {len(feature_cols)}"

    X_test = test_df[feature_cols].astype(float)
    y_test = test_df[target_cols].astype(float)
    return X_test, y_test, feature_cols, target_cols


def check_prediction_anomalies(
    y_pred: np.ndarray, horizon_hours: int, model_name: str
) -> dict:
    """Inspect predictions for NaNs, infinities, and out-of-range values without modifying them."""
    nan_count = int(np.isnan(y_pred).sum())
    inf_count = int(np.isinf(y_pred).sum())

    aqi_preds = y_pred[:, 0]  # Index 0 corresponds to target_AQI_*
    neg_aqi_count = int((aqi_preds < 0).sum())
    over_500_aqi_count = int((aqi_preds > 500).sum())
    aqi_min = float(np.nanmin(aqi_preds))
    aqi_max = float(np.nanmax(aqi_preds))

    neg_pollutant_counts = {}
    for idx, var in enumerate(TARGET_VARS[1:], start=1):
        neg_pollutant_counts[var] = int((y_pred[:, idx] < 0).sum())

    return {
        "horizon": f"{horizon_hours}h",
        "model": model_name,
        "nan_count": nan_count,
        "inf_count": inf_count,
        "aqi_min_pred": round(aqi_min, 4),
        "aqi_max_pred": round(aqi_max, 4),
        "neg_aqi_count": neg_aqi_count,
        "over_500_aqi_count": over_500_aqi_count,
        "neg_pollutant_counts": neg_pollutant_counts,
    }


def evaluate_model_on_test(
    y_true: pd.DataFrame,
    y_pred: np.ndarray,
    horizon_hours: int,
    model_name: str,
) -> tuple[list[dict], dict]:
    """Compute per-target MAE, RMSE, NRMSE, R2 and overall summary on test data."""
    per_target_rows: list[dict] = []
    r2_list: list[float] = []
    nrmse_list: list[float] = []
    aqi_metrics: dict = {}

    for idx, var in enumerate(TARGET_VARS):
        col = f"target_{var}_{horizon_hours}h"
        yt = y_true[col].to_numpy()
        yp = y_pred[:, idx]

        mae = float(mean_absolute_error(yt, yp))
        rmse = float(root_mean_squared_error(yt, yp))
        r2 = float(r2_score(yt, yp))
        target_std = float(np.std(yt, ddof=0))
        nrmse = rmse / target_std if target_std > 0 else np.nan

        per_target_rows.append(
            {
                "horizon": f"{horizon_hours}h",
                "model": model_name,
                "target": var,
                "mae": round(mae, 4),
                "rmse": round(rmse, 4),
                "nrmse": round(nrmse, 4),
                "r2": round(r2, 4),
            }
        )
        r2_list.append(r2)
        nrmse_list.append(nrmse)

        if var == "AQI":
            aqi_metrics = {
                "aqi_mae": round(mae, 4),
                "aqi_rmse": round(rmse, 4),
                "aqi_r2": round(r2, 4),
            }

    summary_row = {
        "horizon": f"{horizon_hours}h",
        "model": model_name,
        "mean_r2_all_targets": round(float(np.mean(r2_list)), 4),
        "mean_nrmse_all_targets": round(float(np.mean(nrmse_list)), 4),
        **aqi_metrics,
    }
    return per_target_rows, summary_row


def run_horizon_evaluation(horizon_hours: int) -> tuple[pd.DataFrame, pd.DataFrame, list[dict]]:
    """Evaluate all 3 saved models for one horizon on untouched unscaled test data."""
    X_test_unscaled, y_test, feature_cols, _ = load_test_data(horizon_hours)
    scaler = joblib.load(SCALERS_DIR / f"scaler_{horizon_hours}h.joblib")
    assert list(scaler.feature_names_in_) == feature_cols, "Scaler feature mismatch!"

    X_test_scaled = pd.DataFrame(
        scaler.transform(X_test_unscaled),
        columns=feature_cols,
        index=X_test_unscaled.index,
    )

    per_target_rows: list[dict] = []
    summary_rows: list[dict] = []
    anomaly_logs: list[dict] = []

    for spec in MODEL_SPECS:
        model_path = MODELS_DIR / f"{horizon_hours}h" / f"{spec['key']}_{horizon_hours}h.joblib"
        model = joblib.load(model_path)

        X_input = X_test_scaled if spec["use_scaler"] else X_test_unscaled
        y_pred = model.predict(X_input)

        anomalies = check_prediction_anomalies(y_pred, horizon_hours, spec["display_name"])
        anomaly_logs.append(anomalies)

        t_rows, s_row = evaluate_model_on_test(y_test, y_pred, horizon_hours, spec["display_name"])
        per_target_rows.extend(t_rows)
        summary_rows.append(s_row)

    return pd.DataFrame(per_target_rows), pd.DataFrame(summary_rows), anomaly_logs


def build_validation_vs_test_table(test_summary_df: pd.DataFrame) -> pd.DataFrame:
    """Merge previously recorded validation summary with test summary."""
    val_summary_df = pd.read_csv(VAL_RESULTS_DIR / "validation_summary_overall.csv")
    merged = val_summary_df.merge(
        test_summary_df,
        on=["horizon", "model"],
        suffixes=("_val", "_test"),
    )
    merged["delta_mean_r2"] = (merged["mean_r2_all_targets_test"] - merged["mean_r2_all_targets_val"]).round(4)
    merged["delta_mean_nrmse"] = (
        merged["mean_nrmse_all_targets_test"] - merged["mean_nrmse_all_targets_val"]
    ).round(4)
    merged["delta_aqi_rmse"] = (merged["aqi_rmse_test"] - merged["aqi_rmse_val"]).round(4)
    merged["delta_aqi_r2"] = (merged["aqi_r2_test"] - merged["aqi_r2_val"]).round(4)

    ordered_cols = [
        "horizon",
        "model",
        "mean_r2_all_targets_val",
        "mean_r2_all_targets_test",
        "delta_mean_r2",
        "mean_nrmse_all_targets_val",
        "mean_nrmse_all_targets_test",
        "delta_mean_nrmse",
        "aqi_mae_val",
        "aqi_mae_test",
        "aqi_rmse_val",
        "aqi_rmse_test",
        "delta_aqi_rmse",
        "aqi_r2_val",
        "aqi_r2_test",
        "delta_aqi_r2",
    ]
    return merged[ordered_cols]


def main() -> None:
    EVAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    metrics_1h, summary_1h, anomalies_1h = run_horizon_evaluation(1)
    metrics_24h, summary_24h, anomalies_24h = run_horizon_evaluation(24)

    test_summary_df = pd.concat([summary_1h, summary_24h], ignore_index=True)
    val_vs_test_df = build_validation_vs_test_table(test_summary_df)

    metrics_1h.to_csv(EVAL_RESULTS_DIR / "test_metrics_1h.csv", index=False)
    metrics_24h.to_csv(EVAL_RESULTS_DIR / "test_metrics_24h.csv", index=False)
    test_summary_df.to_csv(EVAL_RESULTS_DIR / "test_summary_overall.csv", index=False)
    val_vs_test_df.to_csv(EVAL_RESULTS_DIR / "validation_vs_test.csv", index=False)

    print("=== Test Overall Summary ===")
    print(test_summary_df.to_string(index=False))

    print("\n=== Validation vs Test Comparison ===")
    print(val_vs_test_df.to_string(index=False))

    print("\n=== Per-Target Test Metrics (+1h) ===")
    print(metrics_1h.to_string(index=False))

    print("\n=== Per-Target Test Metrics (+24h) ===")
    print(metrics_24h.to_string(index=False))

    print("\n=== Prediction Sanity & Range Checks (Unmodified Predictions) ===")
    for item in anomalies_1h + anomalies_24h:
        print(
            f"[{item['horizon']}] {item['model']:17s} | NaN={item['nan_count']} | Inf={item['inf_count']} | "
            f"AQI range=[{item['aqi_min_pred']:.2f}, {item['aqi_max_pred']:.2f}] | "
            f"AQI<0: {item['neg_aqi_count']} | AQI>500: {item['over_500_aqi_count']} | "
            f"Neg pollutants: {item['neg_pollutant_counts']}"
        )

    print(f"\nSaved all Step 11 CSV outputs to: {EVAL_RESULTS_DIR}")


if __name__ == "__main__":
    main()
