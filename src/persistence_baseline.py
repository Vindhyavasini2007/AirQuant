"""Persistence baseline comparison script for AirQuant (Step 14, Part 1).

Analysis-only verification comparing the already-evaluated Linear Regression
models (+1h and +24h) against a naive persistence baseline (predicting
future AQI_{t+h} = current AQI_t available at the forecast origin t).

Never modifies or retrains any model, scaler, or dataset.
Saves:
- ``results/persistence_baseline/persistence_metrics.csv``
- ``results/persistence_baseline/model_vs_baseline.csv``
"""

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"
AQI_DATASET_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_aqi.csv"
PRED_DIR = PROJECT_ROOT / "results" / "error_analysis"
OUT_DIR = PROJECT_ROOT / "results" / "persistence_baseline"


def align_timestamps(hour_ending: pd.Series) -> pd.Series:
    """Apply Step 6/7 in-memory alignment (+1m for :59 rows) without altering CSVs."""
    dt = pd.to_datetime(hour_ending, errors="raise")
    return dt.where(dt.dt.minute != 59, dt + pd.to_timedelta(1, unit="m"))


def verify_test_alignment(
    test_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    aqi_lookup: pd.Series,
    horizon_hours: int,
) -> None:
    """Verify exact timestamp and target alignment with zero future leakage."""
    assert len(test_df) == len(pred_df), f"Row count mismatch for +{horizon_hours}h!"
    assert (test_df["hour_ending"].to_numpy() == pred_df["hour_ending"].to_numpy()).all(), (
        f"Timestamp order mismatch for +{horizon_hours}h!"
    )
    assert np.allclose(test_df["AQI"], pred_df["current_AQI"], rtol=0, atol=1e-12), (
        f"Origin AQI mismatch for +{horizon_hours}h!"
    )
    target_col = f"target_AQI_{horizon_hours}h"
    assert np.allclose(test_df[target_col], pred_df["actual_AQI"], rtol=0, atol=1e-12), (
        f"Target AQI mismatch for +{horizon_hours}h!"
    )

    origin_dt = align_timestamps(pred_df["hour_ending"])
    assert origin_dt.is_monotonic_increasing, "Test timestamps must be chronological!"

    # Cross-check against source AQI table at exact origin t and exact future t + h
    expected_origin_aqi = aqi_lookup.loc[origin_dt].to_numpy()
    expected_target_aqi = aqi_lookup.loc[origin_dt + pd.to_timedelta(horizon_hours, unit="h")].to_numpy()
    assert np.allclose(pred_df["current_AQI"], expected_origin_aqi, rtol=0, atol=1e-12)
    assert np.allclose(pred_df["actual_AQI"], expected_target_aqi, rtol=0, atol=1e-12)


def compute_aqi_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2, and MAPE (safe check for non-zero AQI)."""
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    nonzero = np.abs(y_true) > 1e-9
    mape = float((np.abs(y_true[nonzero] - y_pred[nonzero]) / np.abs(y_true[nonzero])).mean() * 100.0)
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "mape_pct": round(mape, 4),
        "min_actual": round(float(y_true.min()), 2),
        "max_actual": round(float(y_true.max()), 2),
        "n_rows": int(len(y_true)),
    }


def analyze_horizon(horizon_hours: int, aqi_lookup: pd.Series) -> tuple[list[dict], dict]:
    """Compute persistence baseline and compare with Linear Regression for one horizon."""
    test_df = pd.read_csv(SPLITS_DIR / f"test_{horizon_hours}h.csv")
    pred_df = pd.read_csv(PRED_DIR / f"predictions_{horizon_hours}h.csv")

    verify_test_alignment(test_df, pred_df, aqi_lookup, horizon_hours)

    y_true = pred_df["actual_AQI"].to_numpy()
    y_persist = pred_df["current_AQI"].to_numpy()
    y_lr = pred_df["lr_pred_AQI"].to_numpy()

    m_persist = compute_aqi_metrics(y_true, y_persist)
    m_lr = compute_aqi_metrics(y_true, y_lr)

    persist_abs_err = np.abs(y_persist - y_true)
    lr_abs_err = np.abs(y_lr - y_true)
    win_rate_pct = float((lr_abs_err < persist_abs_err).mean() * 100.0)
    tie_rate_pct = float((lr_abs_err == persist_abs_err).mean() * 100.0)

    # Also inspect hourly AQI autocorrelation/stability statistics
    delta_aqi = y_true - y_persist
    within_1 = float((np.abs(delta_aqi) <= 1.0).mean() * 100.0)
    within_5 = float((np.abs(delta_aqi) <= 5.0).mean() * 100.0)
    print(
        f"[+{horizon_hours}h Alignment OK] n={len(y_true)} | "
        f"actual |AQI(t+h)-AQI(t)| mean={np.abs(delta_aqi).mean():.2f}, "
        f"<=1 pt: {within_1:.1f}%, <=5 pts: {within_5:.1f}%"
    )

    metrics_rows = [
        {"horizon": f"{horizon_hours}h", "method": "Persistence Baseline", **m_persist},
        {"horizon": f"{horizon_hours}h", "method": "Linear Regression", **m_lr},
    ]

    mae_imp = m_persist["mae"] - m_lr["mae"]
    rmse_imp = m_persist["rmse"] - m_lr["rmse"]
    mae_imp_pct = (mae_imp / m_persist["mae"]) * 100.0
    rmse_imp_pct = (rmse_imp / m_persist["rmse"]) * 100.0
    r2_gain = m_lr["r2"] - m_persist["r2"]

    comparison_row = {
        "horizon": f"{horizon_hours}h",
        "n_rows": m_lr["n_rows"],
        "persistence_mae": m_persist["mae"],
        "lr_mae": m_lr["mae"],
        "mae_improvement": round(mae_imp, 4),
        "mae_improvement_pct": round(mae_imp_pct, 2),
        "persistence_rmse": m_persist["rmse"],
        "lr_rmse": m_lr["rmse"],
        "rmse_improvement": round(rmse_imp, 4),
        "rmse_improvement_pct": round(rmse_imp_pct, 2),
        "persistence_r2": m_persist["r2"],
        "lr_r2": m_lr["r2"],
        "r2_gain": round(r2_gain, 4),
        "persistence_mape_pct": m_persist["mape_pct"],
        "lr_mape_pct": m_lr["mape_pct"],
        "lr_beats_persistence_hours_pct": round(win_rate_pct, 2),
        "tie_hours_pct": round(tie_rate_pct, 2),
    }
    return metrics_rows, comparison_row


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    aqi_df = pd.read_csv(AQI_DATASET_PATH)
    aqi_dt = align_timestamps(aqi_df["hour_ending"])
    aqi_lookup = pd.Series(aqi_df["AQI"].to_numpy(), index=aqi_dt)

    all_metrics: list[dict] = []
    comparisons: list[dict] = []

    for horizon in [1, 24]:
        m_rows, comp_row = analyze_horizon(horizon, aqi_lookup)
        all_metrics.extend(m_rows)
        comparisons.append(comp_row)

    metrics_df = pd.DataFrame(all_metrics)
    comp_df = pd.DataFrame(comparisons)

    metrics_df.to_csv(OUT_DIR / "persistence_metrics.csv", index=False)
    comp_df.to_csv(OUT_DIR / "model_vs_baseline.csv", index=False)

    print("\n=== Persistence vs. Linear Regression Metrics ===")
    print(metrics_df.to_string(index=False))

    print("\n=== Model Improvement Summary ===")
    print(comp_df.to_string(index=False))

    print("\nALL TIMESTAMP ALIGNMENT & ORIGIN-ONLY CHECKS PASSED.")
    print(f"Saved CSVs to: {OUT_DIR}")


if __name__ == "__main__":
    main()
