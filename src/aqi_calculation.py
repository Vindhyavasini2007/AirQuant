"""CPCB National Air Quality Index (IND-AQI) calculation script for AirQuant.

Reads ``dataset/airquant_ghaziabad_cleaned.csv`` in read-only mode, computes
past-only rolling averages (24-hour for PM2.5, PM10, NO2, SO2; 8-hour for CO,
O3), enforces CPCB data-adequacy requirements, computes piecewise linear
pollutant sub-indices (capped at 500 per CPCB specification), assigns overall
AQI and categories, preserves original timestamps/pollutants, flags rows where
PM2.5 > PM10, and saves ``dataset/airquant_ghaziabad_aqi.csv``.
"""

from pathlib import Path
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DATA_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_cleaned.csv"
AQI_OUTPUT_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_aqi.csv"

POLLUTANTS_24H = ["PM2.5", "PM10", "NO2", "SO2"]
POLLUTANTS_8H = ["CO", "O3"]
ALL_POLLUTANTS = POLLUTANTS_24H + POLLUTANTS_8H

MIN_HOURS_24H = 16  # Official CPCB minimum: 16 of 24 hours
MIN_HOURS_8H = 6    # Minimum 6 of 8 hours (75% completeness)
MIN_POLLUTANTS_FOR_AQI = 3

# Official CPCB breakpoints mapped continuously:
# Each entry is (bp_lo, bp_hi, i_lo, i_hi).
# Units: CO in mg/m^3; PM2.5, PM10, NO2, SO2, O3 in ug/m^3.
CPCB_BREAKPOINTS: dict[str, list[tuple[float, float, float, float]]] = {
    "PM2.5": [
        (0.0, 30.0, 0.0, 50.0),
        (30.0, 60.0, 50.0, 100.0),
        (60.0, 90.0, 100.0, 200.0),
        (90.0, 120.0, 200.0, 300.0),
        (120.0, 250.0, 300.0, 400.0),
        (250.0, 380.0, 400.0, 500.0),
    ],
    "PM10": [
        (0.0, 50.0, 0.0, 50.0),
        (50.0, 100.0, 50.0, 100.0),
        (100.0, 250.0, 100.0, 200.0),
        (250.0, 350.0, 200.0, 300.0),
        (350.0, 430.0, 300.0, 400.0),
        (430.0, 510.0, 400.0, 500.0),
    ],
    "NO2": [
        (0.0, 40.0, 0.0, 50.0),
        (40.0, 80.0, 50.0, 100.0),
        (80.0, 180.0, 100.0, 200.0),
        (180.0, 280.0, 200.0, 300.0),
        (280.0, 400.0, 300.0, 400.0),
        (400.0, 520.0, 400.0, 500.0),
    ],
    "SO2": [
        (0.0, 40.0, 0.0, 50.0),
        (40.0, 80.0, 50.0, 100.0),
        (80.0, 380.0, 100.0, 200.0),
        (380.0, 800.0, 200.0, 300.0),
        (800.0, 1600.0, 300.0, 400.0),
        (1600.0, 2400.0, 400.0, 500.0),
    ],
    "CO": [
        (0.0, 1.0, 0.0, 50.0),
        (1.0, 2.0, 50.0, 100.0),
        (2.0, 10.0, 100.0, 200.0),
        (10.0, 17.0, 200.0, 300.0),
        (17.0, 34.0, 300.0, 400.0),
        (34.0, 51.0, 400.0, 500.0),
    ],
    "O3": [
        (0.0, 50.0, 0.0, 50.0),
        (50.0, 100.0, 50.0, 100.0),
        (100.0, 168.0, 100.0, 200.0),
        (168.0, 208.0, 200.0, 300.0),
        (208.0, 748.0, 300.0, 400.0),
        (748.0, 1288.0, 400.0, 500.0),
    ],
}


def compute_subindex(concentration: float, pollutant: str) -> float:
    """Compute CPCB sub-index for a single averaged concentration (capped at 500)."""
    if pd.isna(concentration) or concentration < 0:
        return np.nan

    segments = CPCB_BREAKPOINTS[pollutant]
    for bp_lo, bp_hi, i_lo, i_hi in segments:
        if concentration <= bp_hi:
            val = i_lo + ((i_hi - i_lo) / (bp_hi - bp_lo)) * (concentration - bp_lo)
            return float(val)

    return 500.0


def assign_aqi_category(aqi_value: float) -> str:
    """Map numeric AQI (0-500) to official CPCB category."""
    if pd.isna(aqi_value):
        return "Insufficient Data"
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


def compute_past_rolling_averages(df: pd.DataFrame) -> pd.DataFrame:
    """Compute past-only rolling averages using time-aware windows.

    31 rows end at 23:59:00 instead of 00:00:00 of the next day. To prevent a
    24h/8h rolling window from inadvertently capturing an extra hour at those
    boundaries, rolling windows are aligned in memory (+1 minute for :59 rows)
    while keeping all original ``hour_ending`` strings completely unchanged.
    """
    dt = pd.to_datetime(df["hour_ending"])
    aligned_dt = dt.where(dt.dt.minute != 59, dt + pd.to_timedelta(1, unit="m"))

    work = df[ALL_POLLUTANTS].copy()
    work.index = aligned_dt

    avg_df = pd.DataFrame(index=df.index)
    for col in POLLUTANTS_24H:
        rolled = work[col].rolling("24h", min_periods=MIN_HOURS_24H).mean()
        avg_df[f"{col}_24h_avg"] = rolled.to_numpy()

    for col in POLLUTANTS_8H:
        rolled = work[col].rolling("8h", min_periods=MIN_HOURS_8H).mean()
        avg_df[f"{col}_8h_avg"] = rolled.to_numpy()

    return avg_df


def calculate_cpcb_aqi(df: pd.DataFrame) -> pd.DataFrame:
    """Apply CPCB rolling averages, sub-indices, adequacy rules, and categories."""
    out = df.copy()
    out["flag_pm25_gt_pm10"] = out["PM2.5"] > out["PM10"]

    avg_df = compute_past_rolling_averages(out)
    for col in avg_df.columns:
        out[col] = avg_df[col]

    subindex_cols: list[str] = []
    for col in ALL_POLLUTANTS:
        avg_col = f"{col}_24h_avg" if col in POLLUTANTS_24H else f"{col}_8h_avg"
        sub_col = f"{col}_SubIndex"
        out[sub_col] = out[avg_col].apply(lambda x, p=col: compute_subindex(x, p))
        subindex_cols.append(sub_col)

    sub_matrix = out[subindex_cols]
    out["valid_subindex_count"] = sub_matrix.notna().sum(axis=1)
    has_pm = out["PM2.5_SubIndex"].notna() | out["PM10_SubIndex"].notna()
    out["AQI_valid"] = (out["valid_subindex_count"] >= MIN_POLLUTANTS_FOR_AQI) & has_pm

    raw_max = sub_matrix.max(axis=1, skipna=True)
    out["AQI"] = np.where(out["AQI_valid"], np.minimum(500.0, raw_max).round(0), np.nan)

    # Identify dominant pollutant only where AQI is valid
    out["Dominant_Pollutant"] = "None"
    valid_mask = out["AQI_valid"]
    if valid_mask.any():
        dom = (
            sub_matrix.loc[valid_mask]
            .idxmax(axis=1, skipna=True)
            .str.replace("_SubIndex", "", regex=False)
        )
        out.loc[valid_mask, "Dominant_Pollutant"] = dom
    out["AQI_Category"] = out["AQI"].apply(assign_aqi_category)

    return out


def print_verification_summary(aqi_df: pd.DataFrame) -> None:
    """Print summary statistics and manually inspectable verification rows."""
    print(f"Total rows: {len(aqi_df)}, Columns: {aqi_df.shape[1]}")
    print(f"23:59:00 timestamps preserved: {int(pd.to_datetime(aqi_df['hour_ending']).dt.minute.eq(59).sum())}")
    print(f"Rows flagged PM2.5 > PM10:     {int(aqi_df['flag_pm25_gt_pm10'].sum())}")
    print(f"Valid AQI rows:                {int(aqi_df['AQI_valid'].sum())}")
    print(f"Insufficient Data rows:        {int((~aqi_df['AQI_valid']).sum())}")
    print(f"Rows capped at AQI = 500:      {int((aqi_df['AQI'] == 500).sum())}")

    print("\n--- AQI Summary Statistics (Valid Rows) ---")
    print(aqi_df["AQI"].describe().round(2).to_string())

    print("\n--- AQI Category Distribution ---")
    cat_counts = aqi_df["AQI_Category"].value_counts()
    cat_pct = (cat_counts / len(aqi_df) * 100).round(2)
    print(pd.DataFrame({"count": cat_counts, "pct": cat_pct}).to_string())

    print("\n--- Dominant Pollutant Distribution (Valid Rows) ---")
    print(aqi_df.loc[aqi_df["AQI_valid"], "Dominant_Pollutant"].value_counts().to_string())

    print("\n--- Sample Rows for Manual Verification (One per Category) ---")
    sample_cats = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]
    cols_to_show = [
        "hour_ending",
        "PM2.5_24h_avg", "PM10_24h_avg", "NO2_24h_avg", "SO2_24h_avg", "CO_8h_avg", "O3_8h_avg",
        "PM2.5_SubIndex", "PM10_SubIndex", "NO2_SubIndex", "SO2_SubIndex", "CO_SubIndex", "O3_SubIndex",
        "AQI", "Dominant_Pollutant", "AQI_Category",
    ]
    for cat in sample_cats:
        subset = aqi_df[aqi_df["AQI_Category"] == cat]
        if not subset.empty:
            row = subset.iloc[len(subset) // 2][cols_to_show]
            print(f"\n[{cat}]")
            print(row.to_string())


def main() -> None:
    cleaned_df = pd.read_csv(CLEANED_DATA_PATH)
    aqi_df = calculate_cpcb_aqi(cleaned_df)
    print_verification_summary(aqi_df)
    aqi_df.to_csv(AQI_OUTPUT_PATH, index=False)
    print(f"\nSaved AQI dataset to: {AQI_OUTPUT_PATH}")


if __name__ == "__main__":
    main()
