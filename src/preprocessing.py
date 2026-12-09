"""Feature scaling and preprocessing script for AirQuant (Step 9).

Reads the chronological splits from ``dataset/splits/`` without modifying them,
validates data types / missingness / infinities, fits ``StandardScaler``
strictly on each training set (separately for 1-hour and 24-hour tasks),
transforms train, validation, and test splits using only that training scaler,
preserves ``hour_ending`` and all target columns in original units, saves
fitted scalers to ``models/scalers/``, and saves scaled datasets to
``dataset/scaled/``.
"""

from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


PROJECT_ROOT = Path(__file__).resolve().parent.parent
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"
SCALED_DIR = PROJECT_ROOT / "dataset" / "scaled"
SCALERS_DIR = PROJECT_ROOT / "models" / "scalers"

FORECAST_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]


def identify_columns(df: pd.DataFrame, horizon_hours: int) -> tuple[list[str], list[str]]:
    """Identify the 88 input features and 7 target columns for a given horizon."""
    target_cols = [f"target_{v}_{horizon_hours}h" for v in FORECAST_VARS]
    missing_targets = [c for c in target_cols if c not in df.columns]
    if missing_targets:
        raise ValueError(f"Missing target columns for +{horizon_hours}h: {missing_targets}")

    excluded = {"hour_ending"} | set(target_cols)
    feature_cols = [c for c in df.columns if c not in excluded]
    if len(feature_cols) != 88:
        raise ValueError(f"Expected 88 input features, found {len(feature_cols)}")
    return feature_cols, target_cols


def validate_split_integrity(
    df: pd.DataFrame, split_name: str, feature_cols: list[str], target_cols: list[str]
) -> None:
    """Verify no missing, infinite, or unexpected non-numeric columns."""
    if df["hour_ending"].isna().any():
        raise ValueError(f"{split_name}: missing hour_ending timestamps found")

    numeric_cols = feature_cols + target_cols
    missing_count = int(df[numeric_cols].isna().sum().sum())
    if missing_count != 0:
        raise ValueError(f"{split_name}: found {missing_count} missing values")

    # Ensure all feature and target columns are numeric or boolean
    for col in numeric_cols:
        dtype = df[col].dtype
        if not (pd.api.types.is_numeric_dtype(dtype) or pd.api.types.is_bool_dtype(dtype)):
            raise TypeError(f"{split_name}: unexpected non-numeric dtype {dtype} in {col}")

    arr = df[numeric_cols].astype(float).to_numpy()
    if not np.isfinite(arr).all():
        raise ValueError(f"{split_name}: non-finite (Inf/-Inf) values found")


def process_horizon(horizon_hours: int) -> dict:
    """Fit StandardScaler on train only and transform train/validation/test."""
    split_files = {
        "train": SPLITS_DIR / f"train_{horizon_hours}h.csv",
        "validation": SPLITS_DIR / f"validation_{horizon_hours}h.csv",
        "test": SPLITS_DIR / f"test_{horizon_hours}h.csv",
    }
    raw_splits = {name: pd.read_csv(path) for name, path in split_files.items()}

    feature_cols, target_cols = identify_columns(raw_splits["train"], horizon_hours)

    for name, df in raw_splits.items():
        cols_in_split, targets_in_split = identify_columns(df, horizon_hours)
        assert cols_in_split == feature_cols, f"Feature mismatch in {name}_{horizon_hours}h"
        assert targets_in_split == target_cols, f"Target mismatch in {name}_{horizon_hours}h"
        validate_split_integrity(df, f"{name}_{horizon_hours}h", feature_cols, target_cols)

    # Convert boolean flags (e.g., flag_pm25_gt_pm10) to float64 alongside numerical features
    train_X = raw_splits["train"][feature_cols].astype(float)
    val_X = raw_splits["validation"][feature_cols].astype(float)
    test_X = raw_splits["test"][feature_cols].astype(float)

    # Fit StandardScaler ONLY on training input features
    scaler = StandardScaler()
    scaler.fit(train_X)

    # Verify scaler was fitted solely on training sample count and mean/scale
    assert int(np.min(scaler.n_samples_seen_)) == len(train_X)
    assert np.allclose(scaler.mean_, train_X.mean(axis=0).to_numpy(), rtol=0, atol=1e-12)
    assert np.allclose(scaler.scale_, train_X.std(axis=0, ddof=0).to_numpy(), rtol=0, atol=1e-12)

    transformed = {
        "train": pd.DataFrame(scaler.transform(train_X), columns=feature_cols, index=raw_splits["train"].index),
        "validation": pd.DataFrame(scaler.transform(val_X), columns=feature_cols, index=raw_splits["validation"].index),
        "test": pd.DataFrame(scaler.transform(test_X), columns=feature_cols, index=raw_splits["test"].index),
    }

    scaler_path = SCALERS_DIR / f"scaler_{horizon_hours}h.joblib"
    joblib.dump(scaler, scaler_path)

    output_summary: dict = {"horizon_hours": horizon_hours, "scaler_path": str(scaler_path), "splits": {}}
    for name in ["train", "validation", "test"]:
        raw_df = raw_splits[name]
        scaled_df = pd.concat(
            [raw_df[["hour_ending"]], transformed[name], raw_df[target_cols]],
            axis=1,
        )

        # Validation assertions: timestamps, row counts, and target units preserved
        assert len(scaled_df) == len(raw_df)
        assert (scaled_df["hour_ending"].to_numpy() == raw_df["hour_ending"].to_numpy()).all()
        assert np.allclose(
            scaled_df[target_cols].to_numpy(), raw_df[target_cols].to_numpy(), rtol=0, atol=1e-12
        )
        assert int(scaled_df.isna().sum().sum()) == 0

        out_path = SCALED_DIR / f"{name}_{horizon_hours}h_scaled.csv"
        scaled_df.to_csv(out_path, index=False)

        feat_means = transformed[name].mean(axis=0)
        feat_stds = transformed[name].std(axis=0, ddof=0)
        output_summary["splits"][name] = {
            "rows": len(scaled_df),
            "cols": scaled_df.shape[1],
            "mean_min": float(feat_means.min()),
            "mean_max": float(feat_means.max()),
            "std_min": float(feat_stds.min()),
            "std_max": float(feat_stds.max()),
            "out_path": str(out_path),
        }

    # Strict check: scaled train features must have mean ~ 0 and std ~ 1
    tr_s = output_summary["splits"]["train"]
    assert abs(tr_s["mean_min"]) < 1e-12 and abs(tr_s["mean_max"]) < 1e-12
    assert abs(tr_s["std_min"] - 1.0) < 1e-12 and abs(tr_s["std_max"] - 1.0) < 1e-12

    return output_summary


def main() -> None:
    SCALED_DIR.mkdir(parents=True, exist_ok=True)
    SCALERS_DIR.mkdir(parents=True, exist_ok=True)

    for horizon in [1, 24]:
        summary = process_horizon(horizon)
        print(f"\n=== Horizon +{horizon}h Preprocessing ===")
        print(f"Saved scaler: {summary['scaler_path']}")
        for name in ["train", "validation", "test"]:
            s = summary["splits"][name]
            print(
                f"{name:10s}: {s['rows']:5d} rows x {s['cols']} cols | "
                f"scaled feature means in [{s['mean_min']:+.6f}, {s['mean_max']:+.6f}] | "
                f"stds in [{s['std_min']:.6f}, {s['std_max']:.6f}]"
            )

    print("\nALL PREPROCESSING & ZERO-LEAKAGE SCALING ASSERTIONS PASSED.")


if __name__ == "__main__":
    main()
