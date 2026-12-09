"""Data cleaning and preparation script for the AirQuant Ghaziabad dataset.

Reads the original merged CSV in read-only mode, converts ``hour_ending`` to
datetime, investigates timestamp irregularities and unusual pollutant readings
without deleting rows or altering valid extreme values, imputes the 11 missing
pollutant values using time-based interpolation (plus trailing forward-fill),
and saves ``dataset/airquant_ghaziabad_cleaned.csv``.
"""

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_hourly_2024_2026_merged.csv"
CLEANED_DATA_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_cleaned.csv"
POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]


def load_and_parse(path: Path) -> pd.DataFrame:
    """Load raw CSV read-only and parse hour_ending to datetime."""
    df = pd.read_csv(path)
    df["hour_ending"] = pd.to_datetime(df["hour_ending"], errors="raise")
    return df


def investigate_timestamps(df: pd.DataFrame) -> dict:
    """Inspect chronological order, 23:59:00 labels, and missing hourly slots."""
    dt = df["hour_ending"]
    is_sorted = bool(dt.is_monotonic_increasing)
    dup_timestamps = int(dt.duplicated().sum())

    mask_2359 = dt.dt.minute == 59
    count_2359 = int(mask_2359.sum())
    one_min = pd.to_timedelta(1, unit="m")
    plus_one_min = dt.loc[mask_2359] + one_min
    conflicts_if_shifted = int(plus_one_min.isin(dt).sum())

    # Normalize 23:59:00 temporarily in memory only to identify genuine hour gaps
    normalized_dt = dt.where(~mask_2359, dt + one_min)
    full_hourly_grid = pd.date_range(normalized_dt.min(), normalized_dt.max(), freq="1h")
    missing_hours = full_hourly_grid.difference(normalized_dt)

    return {
        "is_sorted": is_sorted,
        "dup_timestamps": dup_timestamps,
        "count_2359": count_2359,
        "conflicts_if_shifted": conflicts_if_shifted,
        "missing_hours_count": len(missing_hours),
        "missing_hours": [str(ts) for ts in missing_hours],
    }


def investigate_pollutant_anomalies(df: pd.DataFrame) -> dict:
    """Check for negatives, infinities, CO zeros, and PM2.5 > PM10 rows."""
    negatives = {col: int((df[col] < 0).sum()) for col in POLLUTANTS}
    infinities = {col: int(np.isinf(df[col]).sum()) for col in POLLUTANTS}
    co_zeros = int((df["CO"] == 0).sum())

    pm_mask = df["PM2.5"].notna() & df["PM10"].notna() & (df["PM2.5"] > df["PM10"])
    pm_gt_count = int(pm_mask.sum())
    pm_diff = (df.loc[pm_mask, "PM2.5"] - df.loc[pm_mask, "PM10"]).describe()

    return {
        "negatives": negatives,
        "infinities": infinities,
        "co_zeros": co_zeros,
        "pm_gt_count": pm_gt_count,
        "pm_diff_min": float(pm_diff["min"]),
        "pm_diff_median": float(pm_diff["50%"]),
        "pm_diff_max": float(pm_diff["max"]),
    }


def impute_missing_pollutants(df: pd.DataFrame) -> tuple[pd.DataFrame, list[dict]]:
    """Fill missing pollutant values via time interpolation + edge forward-fill.

    Time-based linear interpolation uses actual timestamp intervals to estimate
    short interior gaps while preserving local diurnal trends. Any missing
    value at the trailing boundary (where no future observation exists) is
    filled with a 1-step forward-fill from the preceding hour.
    """
    cleaned = df.copy()
    cleaned = cleaned.set_index("hour_ending")

    imputation_log: list[dict] = []
    for col in POLLUTANTS:
        missing_idx = cleaned.index[cleaned[col].isna()]
        if len(missing_idx) == 0:
            continue

        # 1. Time-based linear interpolation for interior gaps
        interpolated = cleaned[col].interpolate(method="time", limit_area="inside")
        # 2. Forward-fill / back-fill only for any remaining boundary NaNs
        filled = interpolated.ffill().bfill()

        for ts in missing_idx:
            used_method = (
                "time_interpolation"
                if pd.notna(interpolated.loc[ts])
                else "forward_fill_boundary"
            )
            imputation_log.append(
                {
                    "hour_ending": str(ts),
                    "column": col,
                    "imputed_value": round(float(filled.loc[ts]), 6),
                    "method": used_method,
                }
            )
        cleaned[col] = filled

    cleaned = cleaned.reset_index()
    return cleaned, imputation_log


def main() -> None:
    raw_df = load_and_parse(RAW_DATA_PATH)
    print(f"Loaded raw dataset: {raw_df.shape[0]} rows x {raw_df.shape[1]} columns")
    print("Missing values before cleaning:")
    print(raw_df.isna().sum().to_string())

    ts_info = investigate_timestamps(raw_df)
    print("\n--- Timestamp Investigation ---")
    print(f"Chronologically sorted: {ts_info['is_sorted']}")
    print(f"Duplicate timestamps:   {ts_info['dup_timestamps']}")
    print(f"23:59:00 timestamps:    {ts_info['count_2359']} (collisions if +1m: {ts_info['conflicts_if_shifted']})")
    print(f"Missing hourly slots:   {ts_info['missing_hours_count']}")

    anom_info = investigate_pollutant_anomalies(raw_df)
    print("\n--- Pollutant Anomaly Investigation (Preserved Unchanged) ---")
    print(f"Negative values per column: {anom_info['negatives']}")
    print(f"Infinite values per column: {anom_info['infinities']}")
    print(f"CO == 0.0 rows:             {anom_info['co_zeros']}")
    print(
        f"PM2.5 > PM10 rows:          {anom_info['pm_gt_count']} "
        f"(diff min={anom_info['pm_diff_min']:.2f}, "
        f"median={anom_info['pm_diff_median']:.2f}, "
        f"max={anom_info['pm_diff_max']:.2f})"
    )

    cleaned_df, imputation_log = impute_missing_pollutants(raw_df)
    print("\n--- Imputation Log (11 Values Filled) ---")
    for entry in imputation_log:
        print(
            f"{entry['hour_ending']} | {entry['column']:5s} -> "
            f"{entry['imputed_value']:.4f} ({entry['method']})"
        )

    print("\nMissing values after cleaning:")
    print(cleaned_df.isna().sum().to_string())
    print(f"Cleaned dataset shape: {cleaned_df.shape[0]} rows x {cleaned_df.shape[1]} columns")

    cleaned_df.to_csv(CLEANED_DATA_PATH, index=False)
    print(f"\nSaved cleaned dataset to: {CLEANED_DATA_PATH}")


if __name__ == "__main__":
    main()
