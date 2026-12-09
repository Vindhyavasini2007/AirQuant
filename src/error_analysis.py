"""Prediction sanity checks and error analysis script for AirQuant (Step 12).

Loads the already-trained Linear Regression (selected models) and XGBoost
(comparison models) from ``models/1h/`` and ``models/24h/``, along with the
saved scalers and untouched test splits. Never retrains models, never modifies
scalers or datasets, and never clips negative predictions.

Generates:
- ``results/error_analysis/predictions_1h.csv``
- ``results/error_analysis/predictions_24h.csv``
- Diagnostic plots inside ``results/error_analysis/``
"""

from pathlib import Path
import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"
MODELS_DIR = PROJECT_ROOT / "models"
SCALERS_DIR = MODELS_DIR / "scalers"
OUT_DIR = PROJECT_ROOT / "results" / "error_analysis"

TARGET_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
CATEGORY_ORDER = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]


def assign_aqi_category(aqi_value: float) -> str:
    """Map numeric AQI (0-500) to official CPCB category."""
    if aqi_value <= 50:
        return "Good"
    if aqi_value <= 100:
        return "Satisfactory"
    if aqi_value <= 200:
        return "Moderate"
    if aqi_value <= 300:
        return "Poor"
    if aqi_value <= 400:
        return "Very Poor"
    return "Severe"


def load_models_and_predict(horizon_hours: int) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Load untouched test set and generate unmodified LR and XGBoost predictions."""
    test_df = pd.read_csv(SPLITS_DIR / f"test_{horizon_hours}h.csv")
    target_cols = [f"target_{v}_{horizon_hours}h" for v in TARGET_VARS]
    feature_cols = [c for c in test_df.columns if c not in {"hour_ending"} | set(target_cols)]

    X_unscaled = test_df[feature_cols].astype(float)
    scaler = joblib.load(SCALERS_DIR / f"scaler_{horizon_hours}h.joblib")
    X_scaled = pd.DataFrame(scaler.transform(X_unscaled), columns=feature_cols, index=X_unscaled.index)

    lr_model = joblib.load(MODELS_DIR / f"{horizon_hours}h" / f"linear_regression_{horizon_hours}h.joblib")
    xgb_model = joblib.load(MODELS_DIR / f"{horizon_hours}h" / f"xgboost_{horizon_hours}h.joblib")

    lr_preds = lr_model.predict(X_scaled)
    xgb_preds = xgb_model.predict(X_unscaled)

    pred_df = pd.DataFrame({"hour_ending": test_df["hour_ending"]})
    pred_df["current_AQI"] = test_df["AQI"].astype(float)

    for idx, var in enumerate(TARGET_VARS):
        pred_df[f"actual_{var}"] = test_df[f"target_{var}_{horizon_hours}h"].astype(float)
        pred_df[f"lr_pred_{var}"] = lr_preds[:, idx]
        pred_df[f"xgb_pred_{var}"] = xgb_preds[:, idx]

    pred_df["actual_AQI_Category"] = pred_df["actual_AQI"].apply(assign_aqi_category)
    pred_df["lr_AQI_error"] = pred_df["lr_pred_AQI"] - pred_df["actual_AQI"]
    pred_df["lr_AQI_abs_error"] = pred_df["lr_AQI_error"].abs()
    pred_df["xgb_AQI_error"] = pred_df["xgb_pred_AQI"] - pred_df["actual_AQI"]
    pred_df["xgb_AQI_abs_error"] = pred_df["xgb_AQI_error"].abs()
    pred_df["actual_AQI_jump"] = pred_df["actual_AQI"] - pred_df["current_AQI"]

    return pred_df, test_df, feature_cols


def compute_error_metrics(pred_df: pd.DataFrame, horizon_hours: int) -> pd.DataFrame:
    """Calculate MAE, RMSE, Max Abs Error, Bias, and safe MAPE for LR and XGBoost."""
    rows: list[dict] = []
    for prefix, model_label in [("lr", "Linear Regression"), ("xgb", "XGBoost")]:
        for var in TARGET_VARS:
            yt = pred_df[f"actual_{var}"].to_numpy()
            yp = pred_df[f"{prefix}_pred_{var}"].to_numpy()
            err = yp - yt
            abs_err = np.abs(err)

            mae = float(mean_absolute_error(yt, yp))
            rmse = float(root_mean_squared_error(yt, yp))
            max_ae = float(abs_err.max())
            bias = float(err.mean())
            r2 = float(r2_score(yt, yp))

            # Safe MAPE only on strictly non-zero actual values; flag near-zero risk
            nonzero_mask = np.abs(yt) > 1e-9
            zero_count = int((~nonzero_mask).sum())
            near_zero_count = int((np.abs(yt) < 1.0).sum())
            mape = float((abs_err[nonzero_mask] / np.abs(yt[nonzero_mask])).mean() * 100.0)

            rows.append(
                {
                    "horizon": f"{horizon_hours}h",
                    "model": model_label,
                    "target": var,
                    "mae": round(mae, 4),
                    "rmse": round(rmse, 4),
                    "max_abs_error": round(max_ae, 4),
                    "mean_bias": round(bias, 4),
                    "r2": round(r2, 4),
                    "mape_pct_nonzero": round(mape, 2),
                    "zero_actual_count": zero_count,
                    "actual_lt_1_count": near_zero_count,
                }
            )
    return pd.DataFrame(rows)


def print_detailed_diagnostics(pred_df: pd.DataFrame, metrics_df: pd.DataFrame, horizon_hours: int) -> None:
    """Print metrics, bias, monthly/category breakdown, worst hours, and sanity checks."""
    print(f"\n==================== HORIZON +{horizon_hours}h ANALYSIS ====================")
    print("\n--- 1. Error Metrics (Selected LR + XGBoost Comparison) ---")
    print(metrics_df.to_string(index=False))

    # Prediction reasonableness checks
    print("\n--- 2. Prediction Reasonableness Checks (Unmodified) ---")
    for prefix, label in [("lr", "Linear Regression"), ("xgb", "XGBoost")]:
        all_preds = pred_df[[f"{prefix}_pred_{v}" for v in TARGET_VARS]].to_numpy()
        nans = int(np.isnan(all_preds).sum())
        infs = int(np.isinf(all_preds).sum())
        aqi_p = pred_df[f"{prefix}_pred_AQI"]
        aqi_neg = int((aqi_p < 0).sum())
        aqi_gt500 = int((aqi_p > 500).sum())
        print(
            f"{label:17s} | NaN={nans} | Inf={infs} | "
            f"AQI range=[{aqi_p.min():.2f}, {aqi_p.max():.2f}] | "
            f"AQI<0: {aqi_neg} | AQI>500: {aqi_gt500}"
        )
        for v in TARGET_VARS:
            act = pred_df[f"actual_{v}"]
            pr = pred_df[f"{prefix}_pred_{v}"]
            neg_cnt = int((pr < 0).sum())
            print(
                f"   {v:5s} | actual=[{act.min():.2f}, {act.max():.2f}] (mean={act.mean():.2f}) | "
                f"pred=[{pr.min():.2f}, {pr.max():.2f}] (mean={pr.mean():.2f}) | neg_preds={neg_cnt}"
            )

    # Under vs overestimation
    print("\n--- 3. AQI Bias (Underestimate vs Overestimate) ---")
    for prefix, label in [("lr", "Linear Regression"), ("xgb", "XGBoost")]:
        err = pred_df[f"{prefix}_AQI_error"]
        over_pct = float((err > 0).mean() * 100)
        under_pct = float((err < 0).mean() * 100)
        print(
            f"{label:17s} | mean_bias={err.mean():+.3f} | median_err={err.median():+.3f} | "
            f"overestimated={over_pct:.1f}% | underestimated={under_pct:.1f}%"
        )

    # Performance by month (best and worst periods)
    dt = pd.to_datetime(pred_df["hour_ending"])
    pred_df = pred_df.copy()
    pred_df["year_month"] = dt.dt.to_period("M").astype(str)
    print("\n--- 4. Monthly AQI Performance (Best & Worst Periods) ---")
    monthly = (
        pred_df.groupby("year_month")
        .agg(
            rows=("actual_AQI", "count"),
            actual_aqi_mean=("actual_AQI", "mean"),
            lr_mae=("lr_AQI_abs_error", "mean"),
            lr_rmse=("lr_AQI_error", lambda s: np.sqrt(np.mean(s**2))),
            lr_bias=("lr_AQI_error", "mean"),
            xgb_mae=("xgb_AQI_abs_error", "mean"),
            xgb_rmse=("xgb_AQI_error", lambda s: np.sqrt(np.mean(s**2))),
        )
        .round(2)
    )
    print(monthly.to_string())

    # Performance across AQI categories
    print("\n--- 5. Performance Across Actual AQI Categories ---")
    cat_stats = (
        pred_df.groupby("actual_AQI_Category")
        .agg(
            count=("actual_AQI", "count"),
            lr_mae=("lr_AQI_abs_error", "mean"),
            lr_rmse=("lr_AQI_error", lambda s: np.sqrt(np.mean(s**2))),
            lr_bias=("lr_AQI_error", "mean"),
            xgb_mae=("xgb_AQI_abs_error", "mean"),
            xgb_rmse=("xgb_AQI_error", lambda s: np.sqrt(np.mean(s**2))),
            xgb_bias=("xgb_AQI_error", "mean"),
        )
        .reindex([c for c in CATEGORY_ORDER if c in pred_df["actual_AQI_Category"].unique()])
        .round(2)
    )
    print(cat_stats.to_string())

    # Largest AQI errors & sudden jumps
    print("\n--- 6. Top 8 Largest Linear Regression AQI Errors ---")
    top_err = pred_df.nlargest(8, "lr_AQI_abs_error")[
        ["hour_ending", "current_AQI", "actual_AQI", "lr_pred_AQI", "lr_AQI_error", "xgb_pred_AQI", "actual_AQI_jump"]
    ].round(2)
    print(top_err.to_string(index=False))

    print("\n--- 7. Sudden AQI Jump Diagnostics ---")
    big_jumps = pred_df[pred_df["actual_AQI_jump"].abs() >= (20 if horizon_hours == 1 else 100)]
    print(
        f"Sudden jump hours (|delta AQI| >= {20 if horizon_hours == 1 else 100}): {len(big_jumps)} | "
        f"LR MAE on sudden jumps={big_jumps['lr_AQI_abs_error'].mean():.2f} vs "
        f"LR MAE overall={pred_df['lr_AQI_abs_error'].mean():.2f}"
    )


def plot_aqi_line_chart(pred_df: pd.DataFrame, horizon_hours: int, out_path: Path) -> None:
    """Save 2-panel Actual vs Predicted AQI line plot (full test + zoomed window)."""
    dt = pd.to_datetime(pred_df["hour_ending"])
    # Pick a dynamic high-pollution zoomed window (Oct 25 - Nov 15, 2026)
    zoom_mask = (dt >= "2026-10-25") & (dt <= "2026-11-15")

    fig, axes = plt.subplots(2, 1, figsize=(14, 8.5))

    # Top: Full test period
    axes[0].plot(dt, pred_df["actual_AQI"], color="black", linewidth=1.2, label="Actual AQI")
    axes[0].plot(dt, pred_df["lr_pred_AQI"], color="#1f78b4", linewidth=1.0, alpha=0.85, label="Linear Regression")
    axes[0].plot(dt, pred_df["xgb_pred_AQI"], color="#e31a1c", linewidth=0.9, alpha=0.75, linestyle="--", label="XGBoost")
    axes[0].set_title(f"Actual vs. Predicted AQI (+{horizon_hours}h) — Full Test Period (Jun–Dec 2026)", fontsize=12, fontweight="bold")
    axes[0].set_ylabel("AQI")
    axes[0].legend(loc="upper left", fontsize=9)
    axes[0].grid(True, linestyle="--", alpha=0.35)
    axes[0].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))

    # Bottom: Zoomed 3-week autumn episode
    axes[1].plot(dt[zoom_mask], pred_df.loc[zoom_mask, "actual_AQI"], color="black", linewidth=1.5, label="Actual AQI")
    axes[1].plot(dt[zoom_mask], pred_df.loc[zoom_mask, "lr_pred_AQI"], color="#1f78b4", linewidth=1.3, alpha=0.9, label="Linear Regression")
    axes[1].plot(dt[zoom_mask], pred_df.loc[zoom_mask, "xgb_pred_AQI"], color="#e31a1c", linewidth=1.1, alpha=0.8, linestyle="--", label="XGBoost")
    axes[1].set_title(f"Zoomed View (Oct 25 – Nov 15, 2026): +{horizon_hours}h Episode Tracking", fontsize=11, fontweight="bold")
    axes[1].set_xlabel("Timestamp (hour_ending)")
    axes[1].set_ylabel("AQI")
    axes[1].legend(loc="upper left", fontsize=9)
    axes[1].grid(True, linestyle="--", alpha=0.35)
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))

    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_aqi_scatter(pred_1h: pd.DataFrame, pred_24h: pd.DataFrame, out_path: Path) -> None:
    """Save 2x2 Actual vs Predicted AQI scatter plots for +1h and +24h."""
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    panels = [
        (axes[0, 0], pred_1h, "lr", "Linear Regression (+1h)"),
        (axes[0, 1], pred_1h, "xgb", "XGBoost (+1h)"),
        (axes[1, 0], pred_24h, "lr", "Linear Regression (+24h)"),
        (axes[1, 1], pred_24h, "xgb", "XGBoost (+24h)"),
    ]
    for ax, df, prefix, title in panels:
        yt = df["actual_AQI"]
        yp = df[f"{prefix}_pred_AQI"]
        r2 = r2_score(yt, yp)
        rmse = root_mean_squared_error(yt, yp)
        color = "#1f78b4" if prefix == "lr" else "#d95f02"

        ax.scatter(yt, yp, s=8, alpha=0.35, color=color, edgecolors="none")
        ax.plot([0, 500], [0, 500], color="black", linestyle="--", linewidth=1.2, label="Perfect (y = x)")
        ax.set_xlim(0, 510)
        ax.set_ylim(0, 510)
        ax.set_title(f"{title}\nR² = {r2:.4f} | RMSE = {rmse:.2f}", fontsize=11, fontweight="bold")
        ax.set_xlabel("Actual AQI")
        ax.set_ylabel("Predicted AQI")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.35)

    fig.suptitle("Actual vs. Predicted AQI Scatter Plots (Test Set)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_aqi_error_distribution(pred_1h: pd.DataFrame, pred_24h: pd.DataFrame, out_path: Path) -> None:
    """Save AQI prediction error (Predicted - Actual) distribution histograms."""
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, df, h_label in [(axes[0], pred_1h, "+1h"), (axes[1], pred_24h, "+24h")]:
        lr_err = df["lr_AQI_error"]
        xgb_err = df["xgb_AQI_error"]
        ax.hist(lr_err, bins=60, alpha=0.6, color="#1f78b4", label=f"LR (mean={lr_err.mean():+.2f}, std={lr_err.std():.2f})")
        ax.hist(xgb_err, bins=60, alpha=0.45, color="#e31a1c", label=f"XGB (mean={xgb_err.mean():+.2f}, std={xgb_err.std():.2f})")
        ax.axvline(0, color="black", linestyle="--", linewidth=1.2, label="Zero Error")
        ax.set_title(f"AQI Prediction Error Distribution ({h_label})", fontsize=12, fontweight="bold")
        ax.set_xlabel("Prediction Error (Predicted - Actual AQI)")
        ax.set_ylabel("Number of Test Hours")
        ax.legend(fontsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle("AQI Error Distribution: Overestimation (>0) vs. Underestimation (<0)", fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_pollutants_actual_vs_pred(pred_df: pd.DataFrame, horizon_hours: int, out_path: Path) -> None:
    """Save 2x3 scatter grid comparing Actual vs Predicted for all 6 pollutants."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()

    for ax, pol in zip(axes, POLLUTANTS):
        yt = pred_df[f"actual_{pol}"]
        yp_lr = pred_df[f"lr_pred_{pol}"]
        yp_xgb = pred_df[f"xgb_pred_{pol}"]
        r2_lr = r2_score(yt, yp_lr)
        r2_xgb = r2_score(yt, yp_xgb)

        lim_max = max(float(yt.max()), float(yp_lr.max()), float(yp_xgb.max())) * 1.05
        lim_min = min(0.0, float(yp_lr.min()), float(yp_xgb.min()))

        ax.scatter(yt, yp_lr, s=7, alpha=0.35, color="#1f78b4", label=f"LR (R²={r2_lr:.3f})")
        ax.scatter(yt, yp_xgb, s=7, alpha=0.25, color="#e31a1c", label=f"XGB (R²={r2_xgb:.3f})")
        ax.plot([0, lim_max], [0, lim_max], color="black", linestyle="--", linewidth=1.0)
        ax.set_xlim(lim_min, lim_max)
        ax.set_ylim(lim_min, lim_max)
        ax.set_title(f"{pol} (+{horizon_hours}h)", fontsize=11, fontweight="bold")
        ax.set_xlabel(f"Actual {pol}")
        ax.set_ylabel(f"Predicted {pol}")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.3)

    fig.suptitle(f"Actual vs. Predicted Pollutant Concentrations (+{horizon_hours}h Test Set)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def plot_error_by_category(pred_1h: pd.DataFrame, pred_24h: pd.DataFrame, out_path: Path) -> None:
    """Save MAE and Mean Bias across AQI categories for +1h and +24h."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))

    for col_idx, (df, h_label) in enumerate([(pred_1h, "+1h"), (pred_24h, "+24h")]):
        cats = [c for c in CATEGORY_ORDER if c in df["actual_AQI_Category"].unique()]
        grouped = df.groupby("actual_AQI_Category").agg(
            lr_mae=("lr_AQI_abs_error", "mean"),
            xgb_mae=("xgb_AQI_abs_error", "mean"),
            lr_bias=("lr_AQI_error", "mean"),
            xgb_bias=("xgb_AQI_error", "mean"),
        ).reindex(cats)

        x = np.arange(len(cats))
        w = 0.36

        # Top row: MAE by category
        ax_mae = axes[0, col_idx]
        ax_mae.bar(x - w / 2, grouped["lr_mae"], width=w, color="#1f78b4", label="Linear Regression")
        ax_mae.bar(x + w / 2, grouped["xgb_mae"], width=w, color="#e31a1c", alpha=0.85, label="XGBoost")
        ax_mae.set_title(f"AQI MAE by Category ({h_label})", fontsize=11, fontweight="bold")
        ax_mae.set_xticks(x)
        ax_mae.set_xticklabels(cats, rotation=20, fontsize=9)
        ax_mae.set_ylabel("MAE (AQI points)")
        ax_mae.legend(fontsize=8)
        ax_mae.grid(axis="y", linestyle="--", alpha=0.35)

        # Bottom row: Signed Bias by category
        ax_bias = axes[1, col_idx]
        ax_bias.bar(x - w / 2, grouped["lr_bias"], width=w, color="#1f78b4", label="Linear Regression")
        ax_bias.bar(x + w / 2, grouped["xgb_bias"], width=w, color="#e31a1c", alpha=0.85, label="XGBoost")
        ax_bias.axhline(0, color="black", linestyle="--", linewidth=1.0)
        ax_bias.set_title(f"AQI Mean Bias (Pred - Actual) by Category ({h_label})", fontsize=11, fontweight="bold")
        ax_bias.set_xticks(x)
        ax_bias.set_xticklabels(cats, rotation=20, fontsize=9)
        ax_bias.set_ylabel("Mean Error (AQI points)")
        ax_bias.legend(fontsize=8)
        ax_bias.grid(axis="y", linestyle="--", alpha=0.35)

    fig.suptitle("Error Comparison Across Official CPCB AQI Categories (Test Set)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    pred_1h, _, _ = load_models_and_predict(1)
    pred_24h, _, _ = load_models_and_predict(24)

    metrics_1h = compute_error_metrics(pred_1h, 1)
    metrics_24h = compute_error_metrics(pred_24h, 24)

    print_detailed_diagnostics(pred_1h, metrics_1h, 1)
    print_detailed_diagnostics(pred_24h, metrics_24h, 24)

    # Save unmodified actual + predicted CSV files (actual and predicted columns kept separate)
    pred_1h.to_csv(OUT_DIR / "predictions_1h.csv", index=False)
    pred_24h.to_csv(OUT_DIR / "predictions_24h.csv", index=False)

    # Save all required visualizations
    plot_aqi_line_chart(pred_1h, 1, OUT_DIR / "actual_vs_predicted_aqi_1h.png")
    plot_aqi_line_chart(pred_24h, 24, OUT_DIR / "actual_vs_predicted_aqi_24h.png")
    plot_aqi_scatter(pred_1h, pred_24h, OUT_DIR / "actual_vs_predicted_scatter.png")
    plot_aqi_error_distribution(pred_1h, pred_24h, OUT_DIR / "aqi_error_distribution.png")
    plot_pollutants_actual_vs_pred(pred_1h, 1, OUT_DIR / "pollutants_actual_vs_predicted_1h.png")
    plot_pollutants_actual_vs_pred(pred_24h, 24, OUT_DIR / "pollutants_actual_vs_predicted_24h.png")
    plot_error_by_category(pred_1h, pred_24h, OUT_DIR / "error_by_aqi_category.png")

    print(f"\nSaved predictions and all 7 analysis graphs to: {OUT_DIR}")


if __name__ == "__main__":
    main()
