"""Chronological Train / Validation / Test splitting script for AirQuant (Step 8).

Reads ``dataset/airquant_features.csv`` in read-only mode, sorts chronologically
using Step 6/7's in-memory timestamp alignment (``23:59:00`` -> ``+1 minute``)
without altering original ``hour_ending`` strings, performs a strict 70/15/15
chronological split (no random shuffling, no scaling), purges samples whose
future target timestamp crosses into the next split, verifies consistent
input features and boundary integrity, and saves horizon-specific splits under
``dataset/splits/``.
"""

from pathlib import Path
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FEATURES_PATH = PROJECT_ROOT / "dataset" / "airquant_features.csv"
SPLITS_DIR = PROJECT_ROOT / "dataset" / "splits"

FORECAST_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
METADATA_DROP_COLS = ["valid_subindex_count", "AQI_valid", "Dominant_Pollutant", "AQI_Category"]
TRAIN_FRAC = 0.70
VAL_FRAC = 0.15


def align_timestamps(hour_ending: pd.Series) -> pd.Series:
    """Parse hour_ending and apply +1m alignment in memory for :59 rows."""
    dt = pd.to_datetime(hour_ending, errors="raise")
    return dt.where(dt.dt.minute != 59, dt + pd.to_timedelta(1, unit="m"))


def get_feature_and_target_columns(df: pd.DataFrame) -> tuple[list[str], list[str], list[str]]:
    """Separate input feature columns from 1h and 24h target columns."""
    targets_1h = [f"target_{v}_1h" for v in FORECAST_VARS]
    targets_24h = [f"target_{v}_24h" for v in FORECAST_VARS]
    excluded = set(["hour_ending"] + METADATA_DROP_COLS + targets_1h + targets_24h)
    input_features = [c for c in df.columns if c not in excluded]

    assert not any(c.startswith("target_") for c in input_features), "Target column found in features!"
    return input_features, targets_1h, targets_24h


def split_and_purge_horizon(
    df: pd.DataFrame,
    aligned_dt: pd.Series,
    input_features: list[str],
    target_cols: list[str],
    horizon_hours: int,
) -> tuple[dict[str, pd.DataFrame], dict]:
    """Perform chronological 70/15/15 split and purge boundary-crossing targets."""
    n_total = len(df)
    train_end_idx = int(n_total * TRAIN_FRAC)
    val_end_idx = int(n_total * (TRAIN_FRAC + VAL_FRAC))

    val_start_dt = aligned_dt.iloc[train_end_idx]
    test_start_dt = aligned_dt.iloc[val_end_idx]
    target_dt = aligned_dt + pd.to_timedelta(horizon_hours, unit="h")

    raw_train = df.iloc[:train_end_idx].copy()
    raw_val = df.iloc[train_end_idx:val_end_idx].copy()
    raw_test = df.iloc[val_end_idx:].copy()

    train_keep = target_dt.iloc[:train_end_idx] < val_start_dt
    val_keep = target_dt.iloc[train_end_idx:val_end_idx] < test_start_dt

    train_df = raw_train.loc[train_keep].reset_index(drop=True)
    val_df = raw_val.loc[val_keep].reset_index(drop=True)
    test_df = raw_test.reset_index(drop=True)

    output_cols = ["hour_ending"] + input_features + target_cols
    splits = {
        "train": train_df[output_cols],
        "validation": val_df[output_cols],
        "test": test_df[output_cols],
    }

    # Validate chronological order & zero target boundary leakage
    tr_dt = align_timestamps(splits["train"]["hour_ending"])
    va_dt = align_timestamps(splits["validation"]["hour_ending"])
    te_dt = align_timestamps(splits["test"]["hour_ending"])

    assert tr_dt.is_monotonic_increasing and va_dt.is_monotonic_increasing and te_dt.is_monotonic_increasing
    assert tr_dt.max() < va_dt.min() and va_dt.max() < te_dt.min()

    tr_max_target = (tr_dt + pd.to_timedelta(horizon_hours, unit="h")).max()
    va_max_target = (va_dt + pd.to_timedelta(horizon_hours, unit="h")).max()
    assert tr_max_target < va_dt.min(), f"Train target leaked into validation for {horizon_hours}h!"
    assert va_max_target < te_dt.min(), f"Validation target leaked into test for {horizon_hours}h!"

    stats = {
        "horizon_hours": horizon_hours,
        "total_source_rows": n_total,
        "raw_counts": {"train": len(raw_train), "validation": len(raw_val), "test": len(raw_test)},
        "purged_counts": {
            "train": len(raw_train) - len(train_df),
            "validation": len(raw_val) - len(val_df),
            "test": 0,
        },
        "final_counts": {"train": len(train_df), "validation": len(val_df), "test": len(test_df)},
        "date_ranges": {
            "train": (splits["train"]["hour_ending"].iloc[0], splits["train"]["hour_ending"].iloc[-1]),
            "validation": (splits["validation"]["hour_ending"].iloc[0], splits["validation"]["hour_ending"].iloc[-1]),
            "test": (splits["test"]["hour_ending"].iloc[0], splits["test"]["hour_ending"].iloc[-1]),
        },
        "max_target_dt": {"train": str(tr_max_target), "validation": str(va_max_target)},
        "next_split_start": {"val_start": str(val_start_dt), "test_start": str(test_start_dt)},
    }
    return splits, stats


def print_split_summary(stats: dict) -> None:
    """Print detailed split counts, percentages, date ranges, and purge stats."""
    h = stats["horizon_hours"]
    n_total = stats["total_source_rows"]
    print(f"\n=== Horizon +{h}h Splits ===")
    print(f"Boundaries: val_start={stats['next_split_start']['val_start']}, test_start={stats['next_split_start']['test_start']}")
    for name in ["train", "validation", "test"]:
        cnt = stats["final_counts"][name]
        purged = stats["purged_counts"][name]
        pct_src = (cnt / n_total) * 100
        start_s, end_s = stats["date_ranges"][name]
        extra = f" | max_target={stats['max_target_dt'][name]}" if name in stats["max_target_dt"] else ""
        print(f"{name:10s}: {cnt:5d} rows ({pct_src:5.2f}% of {n_total}) | purged={purged:2d} | {start_s} .. {end_s}{extra}")


def main() -> None:
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(FEATURES_PATH)
    aligned_dt = align_timestamps(df["hour_ending"])

    # Sort strictly chronologically using aligned_dt
    df = df.assign(_aligned_dt=aligned_dt).sort_values("_aligned_dt").reset_index(drop=True)
    aligned_dt = df.pop("_aligned_dt")

    input_features, targets_1h, targets_24h = get_feature_and_target_columns(df)
    print(f"Loaded features dataset: {len(df)} rows")
    print(f"Input features count: {len(input_features)} (target columns excluded)")

    splits_1h, stats_1h = split_and_purge_horizon(df, aligned_dt, input_features, targets_1h, horizon_hours=1)
    splits_24h, stats_24h = split_and_purge_horizon(df, aligned_dt, input_features, targets_24h, horizon_hours=24)

    # Confirm identical input feature columns across all 6 split files
    for s_name, s_df in splits_1h.items():
        assert [c for c in s_df.columns if c not in ["hour_ending"] + targets_1h] == input_features
        s_df.to_csv(SPLITS_DIR / f"{s_name}_1h.csv", index=False)

    for s_name, s_df in splits_24h.items():
        assert [c for c in s_df.columns if c not in ["hour_ending"] + targets_24h] == input_features
        s_df.to_csv(SPLITS_DIR / f"{s_name}_24h.csv", index=False)

    print_split_summary(stats_1h)
    print_split_summary(stats_24h)
    print(f"\nALL BOUNDARY & NO-SHUFFLE ASSERTIONS PASSED. Saved 6 files to: {SPLITS_DIR}")


if __name__ == "__main__":
    main()
