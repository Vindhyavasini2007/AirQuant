"""Time-series feature engineering script for AirQuant (Step 7).

Reads ``dataset/airquant_ghaziabad_aqi.csv`` in read-only mode, applies the
in-memory timestamp alignment from Step 6 (``23:59:00`` -> ``+1 minute``) to a
continuous 1-hour lookup grid without altering original ``hour_ending`` strings,
builds calendar features, past-only lag features, shifted past-only rolling
means, and exact +1h / +24h prediction targets, runs programmatic leakage and
offset checks, drops rows with unavailable features/targets without inventing
data, and saves ``dataset/airquant_features.csv``.
"""

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
AQI_DATA_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_aqi.csv"
FEATURES_OUTPUT_PATH = PROJECT_ROOT / "dataset" / "airquant_features.csv"

FORECAST_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
LAG_HOURS = [1, 3, 6, 12, 24]
ROLLING_WINDOWS = [3, 6, 12, 24]
TARGET_HORIZONS = [1, 24]


def align_timestamps(hour_ending: pd.Series) -> pd.Series:
    """Parse hour_ending and apply Step 6 in-memory +1m alignment for :59 rows."""
    dt = pd.to_datetime(hour_ending, errors="raise")
    aligned = dt.where(dt.dt.minute != 59, dt + pd.to_timedelta(1, unit="m"))
    if not aligned.is_unique:
        raise ValueError("Aligned timestamps must be unique.")
    if not aligned.is_monotonic_increasing:
        raise ValueError("Aligned timestamps must be strictly chronological.")
    return aligned


def add_time_features(df: pd.DataFrame, aligned_dt: pd.Series) -> pd.DataFrame:
    """Add calendar/time features extracted from the aligned forecast origin."""
    out = df.copy()
    out["hour"] = aligned_dt.dt.hour
    out["day"] = aligned_dt.dt.day
    out["day_of_week"] = aligned_dt.dt.dayofweek  # 0=Monday, 6=Sunday
    out["month"] = aligned_dt.dt.month
    out["is_weekend"] = (aligned_dt.dt.dayofweek >= 5).astype(int)
    return out


def build_grid_features_and_targets(
    df: pd.DataFrame, aligned_dt: pd.Series
) -> tuple[pd.DataFrame, list[str], list[str]]:
    """Compute exact timestamp-offset lags, shifted rolling means, and targets."""
    full_grid = pd.date_range(aligned_dt.min(), aligned_dt.max(), freq="1h")
    grid_df = df.set_index(aligned_dt)[FORECAST_VARS].reindex(full_grid)

    feature_cols: list[str] = []
    target_cols: list[str] = []
    computed = pd.DataFrame(index=full_grid)

    for var in FORECAST_VARS:
        series = grid_df[var]
        for lag in LAG_HOURS:
            col_name = f"{var}_lag_{lag}h"
            computed[col_name] = series.shift(lag)
            feature_cols.append(col_name)

        # Shift by 1 hour BEFORE rolling so window [t-w, ..., t-1] is strictly < t
        past_series = series.shift(1)
        for window in ROLLING_WINDOWS:
            col_name = f"{var}_roll_mean_{window}h"
            computed[col_name] = past_series.rolling(window, min_periods=window).mean()
            feature_cols.append(col_name)

    for var in FORECAST_VARS:
        series = grid_df[var]
        for horizon in TARGET_HORIZONS:
            col_name = f"target_{var}_{horizon}h"
            computed[col_name] = series.shift(-horizon)
            target_cols.append(col_name)

    aligned_rows = computed.loc[aligned_dt].reset_index(drop=True)
    return aligned_rows, feature_cols, target_cols


def validate_no_leakage_and_exact_offsets(
    source_df: pd.DataFrame,
    source_aligned_dt: pd.Series,
    final_df: pd.DataFrame,
    final_aligned_dt: pd.Series,
    feature_cols: list[str],
    target_cols: list[str],
) -> None:
    """Programmatically verify exact past offsets, rolling shifts, and targets."""
    # 1. Zero NaNs in engineered features or targets
    assert int(final_df[feature_cols].isna().sum().sum()) == 0, "NaNs found in features!"
    assert int(final_df[target_cols].isna().sum().sum()) == 0, "NaNs found in targets!"

    # 2. Verify original timestamps & pollutant columns remain unaltered
    source_lookup = source_df.set_index(source_aligned_dt)
    matched_source = source_lookup.loc[final_aligned_dt]
    assert (final_df["hour_ending"].to_numpy() == matched_source["hour_ending"].to_numpy()).all()
    for var in FORECAST_VARS:
        assert np.allclose(final_df[var], matched_source[var], rtol=0, atol=1e-12)

    # 3. Verify exact timestamp offsets on full grid (lags, shifted rolling, targets)
    full_grid = pd.date_range(source_aligned_dt.min(), source_aligned_dt.max(), freq="1h")
    grid_src = source_lookup[FORECAST_VARS].reindex(full_grid)

    for var in FORECAST_VARS:
        for lag in LAG_HOURS:
            expected = grid_src.loc[final_aligned_dt - pd.to_timedelta(lag, unit="h"), var].to_numpy()
            actual = final_df[f"{var}_lag_{lag}h"].to_numpy()
            assert np.allclose(actual, expected, rtol=0, atol=1e-12), f"Lag mismatch: {var} {lag}h"

        for horizon in TARGET_HORIZONS:
            expected = grid_src.loc[final_aligned_dt + pd.to_timedelta(horizon, unit="h"), var].to_numpy()
            actual = final_df[f"target_{var}_{horizon}h"].to_numpy()
            assert np.allclose(actual, expected, rtol=0, atol=1e-12), f"Target mismatch: {var} +{horizon}h"

    # 4. Spot-check shifted rolling means across all retained rows (strictly [t-w, ..., t-1])
    for var in FORECAST_VARS:
        for window in ROLLING_WINDOWS:
            past_cols = [
                grid_src.loc[final_aligned_dt - pd.to_timedelta(k, unit="h"), var].to_numpy()
                for k in range(1, window + 1)
            ]
            expected_mean = np.mean(np.vstack(past_cols), axis=0)
            actual_mean = final_df[f"{var}_roll_mean_{window}h"].to_numpy()
            assert np.allclose(actual_mean, expected_mean, rtol=0, atol=1e-12), (
                f"Rolling mismatch: {var} {window}h"
            )


def main() -> None:
    source_df = pd.read_csv(AQI_DATA_PATH)
    aligned_dt = align_timestamps(source_df["hour_ending"])
    print(f"Loaded AQI dataset: {source_df.shape[0]} rows x {source_df.shape[1]} columns")

    with_time = add_time_features(source_df, aligned_dt)
    time_cols = ["hour", "day", "day_of_week", "month", "is_weekend"]

    grid_cols_df, feature_cols, target_cols = build_grid_features_and_targets(source_df, aligned_dt)
    combined = pd.concat([with_time, grid_cols_df], axis=1)

    all_input_features = time_cols + feature_cols
    feat_ok = combined[all_input_features].notna().all(axis=1)
    t1_aqi_ok = combined["target_AQI_1h"].notna()
    t24_aqi_ok = combined["target_AQI_24h"].notna()
    t1_pol_ok = combined[[f"target_{p}_1h" for p in POLLUTANTS]].notna().all(axis=1)
    t24_pol_ok = combined[[f"target_{p}_24h" for p in POLLUTANTS]].notna().all(axis=1)
    all_targets_ok = combined[target_cols].notna().all(axis=1)

    print("\n--- Per-Task Usable Row Counts ---")
    print(f"Total source rows:                  {len(combined)}")
    print(f"Rows with all past features valid:  {int(feat_ok.sum())} (removed for missing history: {int((~feat_ok).sum())})")
    print(f"Usable for next-hour AQI (1h):      {int((feat_ok & t1_aqi_ok).sum())}")
    print(f"Usable for next-24h AQI (24h):      {int((feat_ok & t24_aqi_ok).sum())}")
    print(f"Usable for next-hour pollutants:    {int((feat_ok & t1_pol_ok).sum())}")
    print(f"Usable for next-24h pollutants:     {int((feat_ok & t24_pol_ok).sum())}")
    print(f"Usable for ALL tasks simultaneously: {int((feat_ok & all_targets_ok).sum())}")
    print(f"Additional rows removed for targets: {int((feat_ok & ~all_targets_ok).sum())}")

    keep_mask = feat_ok & all_targets_ok
    final_df = combined.loc[keep_mask].reset_index(drop=True)
    final_aligned_dt = aligned_dt.loc[keep_mask].reset_index(drop=True)

    # Inspect removed rows breakdown
    removed_feat = combined.loc[~feat_ok, ["hour_ending", "AQI"]].copy()
    removed_tgt = combined.loc[feat_ok & ~all_targets_ok, ["hour_ending", "target_AQI_1h", "target_AQI_24h"]].copy()
    print("\n--- Removed Rows Summary ---")
    print(f"Missing features date spans: {removed_feat['hour_ending'].iloc[0]} .. {removed_feat['hour_ending'].iloc[-1]} ({len(removed_feat)} rows)")
    print(f"Missing targets count: {len(removed_tgt)} rows")
    print(f"Preserved 23:59:00 rows in final dataset: {int(pd.to_datetime(final_df['hour_ending']).dt.minute.eq(59).sum())}")

    validate_no_leakage_and_exact_offsets(
        source_df=source_df,
        source_aligned_dt=aligned_dt,
        final_df=final_df,
        final_aligned_dt=final_aligned_dt,
        feature_cols=all_input_features,
        target_cols=target_cols,
    )
    print("\nALL LEAKAGE & EXACT-OFFSET ASSERTIONS PASSED.")

    print(f"Final feature dataset shape: {final_df.shape[0]} rows x {final_df.shape[1]} columns")
    print(f"Time features (5): {time_cols}")
    print(f"Lag + Rolling features ({len(feature_cols)}): {len(LAG_HOURS)} lags + {len(ROLLING_WINDOWS)} rolling means x {len(FORECAST_VARS)} variables")
    print(f"Target columns ({len(target_cols)}): 1h + 24h x {len(FORECAST_VARS)} variables")

    final_df.to_csv(FEATURES_OUTPUT_PATH, index=False)
    print(f"\nSaved engineered dataset to: {FEATURES_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
