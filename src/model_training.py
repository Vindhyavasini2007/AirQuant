"""Model training and validation comparison script for AirQuant (Step 10).

Trains three regression algorithms (Linear Regression on scaled features,
Random Forest Regressor on unscaled features, and MultiOutput XGBoost
Regressor on unscaled features) separately for +1h and +24h forecasting.

Evaluates all models strictly on validation splits (never touching test data),
saves trained models under ``models/1h/`` and ``models/24h/``, and saves
per-target and overall comparison metrics under ``results/model_comparison/``.
"""

from pathlib import Path
import time
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.multioutput import MultiOutputRegressor
from xgboost import XGBRegressor


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"
SCALED_DIR = PROJECT_ROOT / "dataset" / "scaled"
MODELS_DIR = PROJECT_ROOT / "models"
RESULTS_DIR = PROJECT_ROOT / "results" / "model_comparison"

TARGET_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]


def load_horizon_datasets(horizon_hours: int) -> dict:
    """Load unscaled and scaled train/validation splits (test is never loaded)."""
    unscaled_train = pd.read_csv(SPLITS_DIR / f"train_{horizon_hours}h.csv")
    unscaled_val = pd.read_csv(SPLITS_DIR / f"validation_{horizon_hours}h.csv")
    scaled_train = pd.read_csv(SCALED_DIR / f"train_{horizon_hours}h_scaled.csv")
    scaled_val = pd.read_csv(SCALED_DIR / f"validation_{horizon_hours}h_scaled.csv")

    target_cols = [f"target_{v}_{horizon_hours}h" for v in TARGET_VARS]
    feature_cols = [c for c in unscaled_train.columns if c not in {"hour_ending"} | set(target_cols)]
    assert len(feature_cols) == 88, f"Expected 88 features, got {len(feature_cols)}"
    assert [c for c in scaled_train.columns if c not in {"hour_ending"} | set(target_cols)] == feature_cols

    return {
        "feature_cols": feature_cols,
        "target_cols": target_cols,
        "X_train_unscaled": unscaled_train[feature_cols].astype(float),
        "X_val_unscaled": unscaled_val[feature_cols].astype(float),
        "X_train_scaled": scaled_train[feature_cols].astype(float),
        "X_val_scaled": scaled_val[feature_cols].astype(float),
        "y_train": unscaled_train[target_cols].astype(float),
        "y_val": unscaled_val[target_cols].astype(float),
    }


def build_model_specs() -> list[dict]:
    """Define the three beginner-friendly model configurations."""
    return [
        {
            "key": "linear_regression",
            "display_name": "Linear Regression",
            "use_scaled": True,
            "estimator_fn": lambda: LinearRegression(),
        },
        {
            "key": "random_forest",
            "display_name": "Random Forest",
            "use_scaled": False,
            "estimator_fn": lambda: RandomForestRegressor(
                n_estimators=100,
                max_depth=15,
                random_state=42,
                n_jobs=-1,
            ),
        },
        {
            "key": "xgboost",
            "display_name": "XGBoost",
            "use_scaled": False,
            "estimator_fn": lambda: MultiOutputRegressor(
                XGBRegressor(
                    n_estimators=100,
                    max_depth=6,
                    learning_rate=0.05,
                    random_state=42,
                    n_jobs=-1,
                )
            ),
        },
    ]


def evaluate_predictions(
    y_true: pd.DataFrame, y_pred: np.ndarray, horizon_hours: int, model_name: str, train_sec: float
) -> tuple[list[dict], dict]:
    """Compute per-target MAE, RMSE, NRMSE, R2 and scale-free overall summary."""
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

        row = {
            "horizon": f"{horizon_hours}h",
            "model": model_name,
            "target": var,
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "nrmse": round(nrmse, 4),
            "r2": round(r2, 4),
        }
        per_target_rows.append(row)
        r2_list.append(r2)
        nrmse_list.append(nrmse)

        if var == "AQI":
            aqi_metrics = {"aqi_mae": round(mae, 4), "aqi_rmse": round(rmse, 4), "aqi_r2": round(r2, 4)}

    summary_row = {
        "horizon": f"{horizon_hours}h",
        "model": model_name,
        "mean_r2_all_targets": round(float(np.mean(r2_list)), 4),
        "mean_nrmse_all_targets": round(float(np.mean(nrmse_list)), 4),
        **aqi_metrics,
        "train_time_sec": round(train_sec, 2),
    }
    return per_target_rows, summary_row


def train_and_evaluate_horizon(horizon_hours: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train all 3 models for a single forecast horizon and evaluate on validation."""
    data = load_horizon_datasets(horizon_hours)
    model_dir = MODELS_DIR / f"{horizon_hours}h"
    model_dir.mkdir(parents=True, exist_ok=True)

    all_target_rows: list[dict] = []
    summary_rows: list[dict] = []

    for spec in build_model_specs():
        X_train = data["X_train_scaled"] if spec["use_scaled"] else data["X_train_unscaled"]
        X_val = data["X_val_scaled"] if spec["use_scaled"] else data["X_val_unscaled"]
        y_train = data["y_train"]
        y_val = data["y_val"]

        estimator = spec["estimator_fn"]()
        t0 = time.perf_counter()
        estimator.fit(X_train, y_train)
        train_sec = time.perf_counter() - t0

        y_pred = estimator.predict(X_val)

        model_path = model_dir / f"{spec['key']}_{horizon_hours}h.joblib"
        joblib.dump(estimator, model_path)

        target_rows, summary_row = evaluate_predictions(
            y_true=y_val,
            y_pred=y_pred,
            horizon_hours=horizon_hours,
            model_name=spec["display_name"],
            train_sec=train_sec,
        )
        all_target_rows.extend(target_rows)
        summary_rows.append(summary_row)
        print(
            f"[{horizon_hours}h] {spec['display_name']:17s} | "
            f"Mean R2={summary_row['mean_r2_all_targets']:.4f} | "
            f"Mean NRMSE={summary_row['mean_nrmse_all_targets']:.4f} | "
            f"AQI RMSE={summary_row['aqi_rmse']:.2f} | "
            f"time={summary_row['train_time_sec']:.2f}s"
        )

    return pd.DataFrame(all_target_rows), pd.DataFrame(summary_rows)


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    target_frames: list[pd.DataFrame] = []
    summary_frames: list[pd.DataFrame] = []

    for horizon in [1, 24]:
        print(f"\n=== Training & Validating +{horizon}h Models ===")
        t_df, s_df = train_and_evaluate_horizon(horizon)
        t_df.to_csv(RESULTS_DIR / f"validation_metrics_{horizon}h.csv", index=False)
        target_frames.append(t_df)
        summary_frames.append(s_df)

    all_targets_df = pd.concat(target_frames, ignore_index=True)
    overall_summary_df = pd.concat(summary_frames, ignore_index=True)

    all_targets_df.to_csv(RESULTS_DIR / "validation_metrics_all_targets.csv", index=False)
    overall_summary_df.to_csv(RESULTS_DIR / "validation_summary_overall.csv", index=False)

    print("\n=== Overall Validation Comparison Summary ===")
    print(overall_summary_df.to_string(index=False))
    print("\n=== Per-Target Validation Metrics (+1h) ===")
    print(target_frames[0].to_string(index=False))
    print("\n=== Per-Target Validation Metrics (+24h) ===")
    print(target_frames[1].to_string(index=False))
    print(f"\nSaved models to: {MODELS_DIR / '1h'} and {MODELS_DIR / '24h'}")
    print(f"Saved comparison CSVs to: {RESULTS_DIR}")


if __name__ == "__main__":
    main()
