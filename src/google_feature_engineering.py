"""Google Air Quality API feature engineering for experimental +1h and +24h NAQI forecasting."""

from pathlib import Path
from typing import Any
import pandas as pd
from pymongo import MongoClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = PROJECT_ROOT / "dataset"

POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
NAQI_LAGS = [1, 2, 3, 6, 12, 24]
POLLUTANT_LAGS = [1, 3, 6, 24]
NAQI_ROLLS = [3, 6, 12, 24]
POLLUTANT_ROLLS = [3, 6, 24]


def get_feature_columns() -> list[str]:
    """Return the exact ordered list of 62 input feature columns."""
    cols = ["hour", "day_of_week", "is_weekend", "naqi_in", *POLLUTANTS]
    cols.extend(f"naqi_in_lag_{h}h" for h in NAQI_LAGS)
    for p in POLLUTANTS:
        cols.extend(f"{p}_lag_{h}h" for h in POLLUTANT_LAGS)
    cols.extend(f"naqi_in_roll_mean_{w}h" for w in NAQI_ROLLS)
    for p in POLLUTANTS:
        cols.extend(f"{p}_roll_mean_{w}h" for w in POLLUTANT_ROLLS)
    return cols


def load_google_history_df(
    mongo_uri: str = "mongodb://localhost:27017",
    db_name: str = "airquant_db",
    collection_name: str = "google_air_quality_history",
) -> pd.DataFrame:
    """Load complete Google Air Quality history records from MongoDB into a clean DataFrame."""
    client = MongoClient(mongo_uri, serverSelectionTimeoutMS=3000)
    col = client[db_name][collection_name]
    docs = list(col.find({"location_id": "Ghaziabad", "is_complete": True}, sort=[("timestamp", 1)]))

    rows = []
    for d in docs:
        pols = d.get("pollutants") or {}
        row: dict[str, Any] = {
            "timestamp": pd.Timestamp(d["timestamp"]).tz_localize("UTC")
            if pd.Timestamp(d["timestamp"]).tzinfo is None
            else pd.Timestamp(d["timestamp"]).tz_convert("UTC"),
            "naqi_in": float(d["naqi_in"]),
            "universal_aqi": float(d["universal_aqi"]) if d.get("universal_aqi") is not None else None,
            "dominant_pollutant": d.get("dominant_pollutant"),
        }
        for p in POLLUTANTS:
            row[p] = float(pols[p]["value"])
        rows.append(row)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["timestamp"]).sort_values("timestamp").reset_index(drop=True)
    return df


def build_google_features(cleaned_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Build leakage-free +1h and +24h feature DataFrames using exact hourly timestamp offsets.
    """
    if cleaned_df.empty:
        return pd.DataFrame(), pd.DataFrame()

    df = cleaned_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.drop_duplicates(subset=["timestamp"]).sort_values("timestamp").set_index("timestamp")

    # Reindex to a strict 1-hour grid so lags/rolling/targets never cross missing-hour gaps
    full_idx = pd.date_range(df.index.min(), df.index.max(), freq="1h", tz="UTC")
    grid = df.reindex(full_idx)
    grid.index.name = "timestamp"

    feat = pd.DataFrame(index=grid.index)
    feat["hour"] = grid.index.hour
    feat["day_of_week"] = grid.index.dayofweek
    feat["is_weekend"] = (grid.index.dayofweek >= 5).astype(int)
    feat["naqi_in"] = grid["naqi_in"]
    for p in POLLUTANTS:
        feat[p] = grid[p]

    for h in NAQI_LAGS:
        feat[f"naqi_in_lag_{h}h"] = grid["naqi_in"].shift(h)
    for p in POLLUTANTS:
        for h in POLLUTANT_LAGS:
            feat[f"{p}_lag_{h}h"] = grid[p].shift(h)

    for w in NAQI_ROLLS:
        feat[f"naqi_in_roll_mean_{w}h"] = grid["naqi_in"].rolling(window=w, min_periods=w).mean()
    for p in POLLUTANTS:
        for w in POLLUTANT_ROLLS:
            feat[f"{p}_roll_mean_{w}h"] = grid[p].rolling(window=w, min_periods=w).mean()

    feature_cols = get_feature_columns()

    df_1h = feat[feature_cols].copy()
    df_1h["target_naqi_1h"] = grid["naqi_in"].shift(-1)
    df_1h = df_1h.dropna().reset_index()

    df_24h = feat[feature_cols].copy()
    df_24h["target_naqi_24h"] = grid["naqi_in"].shift(-24)
    df_24h = df_24h.dropna().reset_index()

    return df_1h, df_24h


def main() -> None:
    cleaned_df = load_google_history_df()
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    cleaned_path = DATASET_DIR / "google_air_quality_cleaned.csv"
    cleaned_df.to_csv(cleaned_path, index=False)

    df_1h, df_24h = build_google_features(cleaned_df)
    path_1h = DATASET_DIR / "google_features_1h.csv"
    path_24h = DATASET_DIR / "google_features_24h.csv"
    df_1h.to_csv(path_1h, index=False)
    df_24h.to_csv(path_24h, index=False)

    print(f"Cleaned rows: {len(cleaned_df)} -> {cleaned_path}")
    print(f"1h features:  {df_1h.shape} -> {path_1h}")
    print(f"24h features: {df_24h.shape} -> {path_24h}")


if __name__ == "__main__":
    main()
