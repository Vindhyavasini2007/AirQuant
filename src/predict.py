"""Standalone ML prediction module for AirQuant (Step 13, Part 2).

Loads the already-trained Linear Regression models and StandardScalers for
+1h and +24h horizons, reuses Step 6 CPCB AQI and Step 7 feature-engineering
logic on recent hourly pollutant history, enforces the exact 88-feature order
expected by each model, and returns structured +1h and +24h forecasts.

Raw predictions are preserved unclipped. Any out-of-range predictions (e.g.,
negative pollutant concentrations or AQI outside [0, 500]) generate explicit
warnings alongside separately bounded display values.
"""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any
import joblib
import numpy as np
import pandas as pd

# Allow importing sibling modules from src/ whether invoked as `src.predict` or `python src/predict.py`
_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from aqi_calculation import MIN_HOURS_24H, assign_aqi_category, calculate_cpcb_aqi
from feature_engineering import (
    LAG_HOURS,
    ROLLING_WINDOWS,
    add_time_features,
    align_timestamps,
    build_grid_features_and_targets,
)


PROJECT_ROOT = _SRC_DIR.parent
MODELS_DIR = PROJECT_ROOT / "models"
SCALERS_DIR = MODELS_DIR / "scalers"

REQUIRED_INPUT_COLUMNS = ["hour_ending", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
POLLUTANT_COLUMNS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]
TARGET_VARS = ["AQI", "PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]

# Exact minimum consecutive hourly observations derived from Step 6 + Step 7:
# - Step 6 CPCB AQI requires MIN_HOURS_24H (16) hours to produce the first valid AQI.
# - Step 7 requires max(LAG_HOURS)=24 and max(ROLLING_WINDOWS)=24 past hours of valid AQI
#   before the forecast origin t (strictly [t-24h .. t-1h]).
# - Earliest hour needed: t - (24 + 16 - 1)h = t - 39h -> 40 hourly rows total.
MIN_HISTORY_HOURS = max(max(LAG_HOURS), max(ROLLING_WINDOWS)) + MIN_HOURS_24H  # 24 + 16 = 40
RECOMMENDED_HISTORY_HOURS = 48


class AirQuantPredictor:
    """Reusable standalone predictor for AirQuant +1h and +24h AQI/pollutant forecasts."""

    def __init__(
        self,
        model_1h_path: Path | None = None,
        model_24h_path: Path | None = None,
        scaler_1h_path: Path | None = None,
        scaler_24h_path: Path | None = None,
    ) -> None:
        self.model_1h_path = model_1h_path or (MODELS_DIR / "1h" / "linear_regression_1h.joblib")
        self.model_24h_path = model_24h_path or (MODELS_DIR / "24h" / "linear_regression_24h.joblib")
        self.scaler_1h_path = scaler_1h_path or (SCALERS_DIR / "scaler_1h.joblib")
        self.scaler_24h_path = scaler_24h_path or (SCALERS_DIR / "scaler_24h.joblib")

        self.model_1h = joblib.load(self.model_1h_path)
        self.model_24h = joblib.load(self.model_24h_path)
        self.scaler_1h = joblib.load(self.scaler_1h_path)
        self.scaler_24h = joblib.load(self.scaler_24h_path)

        self.feature_order_1h = list(self.model_1h.feature_names_in_)
        self.feature_order_24h = list(self.model_24h.feature_names_in_)

        if list(self.scaler_1h.feature_names_in_) != self.feature_order_1h:
            raise ValueError("Feature order mismatch between scaler_1h and linear_regression_1h.")
        if list(self.scaler_24h.feature_names_in_) != self.feature_order_24h:
            raise ValueError("Feature order mismatch between scaler_24h and linear_regression_24h.")

    def _validate_and_prepare_history(self, history_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
        """Validate input columns, timestamps, and pollutant values without inventing data."""
        if not isinstance(history_df, pd.DataFrame):
            raise TypeError(
                f"Expected a pandas.DataFrame of recent hourly observations, got {type(history_df).__name__}."
            )

        missing_cols = [c for c in REQUIRED_INPUT_COLUMNS if c not in history_df.columns]
        if missing_cols:
            raise ValueError(f"Missing required input columns: {missing_cols}")

        work = history_df[REQUIRED_INPUT_COLUMNS].copy()
        if len(work) < MIN_HISTORY_HOURS:
            raise ValueError(
                f"At least {MIN_HISTORY_HOURS} hourly observations are required "
                f"(received {len(work)}; {RECOMMENDED_HISTORY_HOURS}+ recommended for full 24h CPCB windows)."
            )

        if work["hour_ending"].isna().any():
            raise ValueError("Input history contains missing 'hour_ending' timestamps.")

        # Validate pollutant types, NaNs, infinities, and physical non-negativity
        for col in POLLUTANT_COLUMNS:
            if pd.api.types.is_bool_dtype(work[col]):
                raise ValueError(f"Column '{col}' has boolean dtype; expected numeric pollutant values.")
            work[col] = pd.to_numeric(work[col], errors="raise")
            if not np.isfinite(work[col].to_numpy()).all():
                raise ValueError(
                    f"Column '{col}' contains missing (NaN) or infinite values. "
                    "Provide complete past observations without inventing future data."
                )
            min_val = float(work[col].min())
            if min_val < 0:
                raise ValueError(
                    f"Column '{col}' contains negative concentration(s) (min={min_val:.4f}). "
                    "Pollutant input concentrations must be >= 0."
                )

        # Align :59 timestamps in memory and sort strictly chronologically
        dt = pd.to_datetime(work["hour_ending"], errors="raise")
        aligned_dt = dt.where(dt.dt.minute != 59, dt + pd.to_timedelta(1, unit="m"))
        work = work.assign(_aligned_dt=aligned_dt).sort_values("_aligned_dt").reset_index(drop=True)
        aligned_dt = work.pop("_aligned_dt")

        if not aligned_dt.is_unique:
            raise ValueError("Duplicate timestamps detected in input history after alignment.")

        # Validate using Step 7 helper (checks uniqueness & monotonic chronological order)
        aligned_dt = align_timestamps(work["hour_ending"])
        return work, aligned_dt

    def build_latest_feature_row(
        self, history_df: pd.DataFrame
    ) -> tuple[pd.DataFrame, str, pd.Timestamp, list[str]]:
        """Compute CPCB AQI and all 88 features for the latest forecast origin timestamp."""
        clean_hist, aligned_dt = self._validate_and_prepare_history(history_df)

        input_warnings: list[str] = []
        if len(clean_hist) < RECOMMENDED_HISTORY_HOURS:
            input_warnings.append(
                f"History contains {len(clean_hist)} hours (< {RECOMMENDED_HISTORY_HOURS} recommended): "
                "CPCB 24h rolling averages at early lag hours use partial (>=16h) windows."
            )

        # Step 6: Compute CPCB rolling averages, sub-indices, AQI, and PM2.5 > PM10 flag
        aqi_df = calculate_cpcb_aqi(clean_hist)

        # Step 7: Add calendar features + exact timestamp-grid lags and shifted rolling means
        with_time = add_time_features(aqi_df, aligned_dt)
        grid_features_df, _, _ = build_grid_features_and_targets(aqi_df, aligned_dt)
        full_features = pd.concat([with_time, grid_features_df], axis=1)

        latest_row = full_features.iloc[[-1]].copy()
        origin_raw_ts = str(latest_row["hour_ending"].iloc[0])
        origin_aligned_ts = pd.Timestamp(aligned_dt.iloc[-1])

        # Verify all 88 required features exist and contain zero NaNs at the forecast origin
        missing_feat_cols = [c for c in self.feature_order_1h if c not in latest_row.columns]
        if missing_feat_cols:
            raise ValueError(f"Missing engineered feature columns: {missing_feat_cols}")

        X_latest = latest_row[self.feature_order_1h].astype(float)
        nan_features = [c for c in self.feature_order_1h if pd.isna(X_latest[c].iloc[0])]
        if nan_features:
            raise ValueError(
                f"Insufficient continuous hourly history before '{origin_raw_ts}' to compute "
                f"{len(nan_features)} required feature(s) (first few: {nan_features[:5]}). "
                f"Ensure at least {MIN_HISTORY_HOURS} consecutive hourly observations without gaps."
            )

        return X_latest, origin_raw_ts, origin_aligned_ts, input_warnings

    @staticmethod
    def _format_horizon_output(
        raw_vector: np.ndarray,
        origin_raw_ts: str,
        origin_aligned_ts: pd.Timestamp,
        horizon_hours: int,
        input_warnings: list[str],
    ) -> dict[str, Any]:
        """Package raw and bounded display predictions with explicit sanity warnings."""
        if raw_vector.shape != (7,) or not np.isfinite(raw_vector).all():
            raise ValueError(f"Invalid model output for +{horizon_hours}h: {raw_vector}")

        warnings = list(input_warnings)
        raw_preds: dict[str, float] = {}
        display_preds: dict[str, float] = {}

        for idx, var in enumerate(TARGET_VARS):
            val = float(raw_vector[idx])
            raw_preds[var] = val

            if var == "AQI":
                if val < 0:
                    warnings.append(f"Raw +{horizon_hours}h AQI prediction is negative ({val:.4f}).")
                elif val > 500:
                    warnings.append(f"Raw +{horizon_hours}h AQI prediction exceeds CPCB cap 500 ({val:.4f}).")
                bounded_aqi = float(np.clip(val, 0.0, 500.0))
                display_preds[var] = round(bounded_aqi)
            else:
                if val < 0:
                    warnings.append(
                        f"Raw +{horizon_hours}h {var} prediction is negative ({val:.4f}); "
                        "preserved in raw_predictions and clipped to 0.0 in display_predictions."
                    )
                display_preds[var] = round(max(0.0, val), 3)

        target_ts = str(origin_aligned_ts + pd.to_timedelta(horizon_hours, unit="h"))
        raw_aqi_val = raw_preds["AQI"]
        raw_cat = (
            "Out of Bounds (< 0)"
            if raw_aqi_val < 0
            else ("Out of Bounds (> 500)" if raw_aqi_val > 500 else assign_aqi_category(round(raw_aqi_val)))
        )

        return {
            "forecast_origin": origin_raw_ts,
            "target_timestamp": target_ts,
            "horizon_hours": horizon_hours,
            "raw_predictions": raw_preds,
            "display_predictions": display_preds,
            "aqi_category": assign_aqi_category(display_preds["AQI"]),
            "raw_aqi_category": raw_cat,
            "warnings": warnings,
            "has_warnings": len(warnings) > 0,
        }

    def predict_from_history(self, history_df: pd.DataFrame) -> dict[str, Any]:
        """Generate +1h and +24h predictions from recent hourly pollutant history."""
        X_raw, origin_raw_ts, origin_aligned_ts, input_warnings = self.build_latest_feature_row(history_df)

        # Transform separately using each horizon's saved training scaler (.transform() only)
        X_1h = pd.DataFrame(
            self.scaler_1h.transform(X_raw[self.feature_order_1h]),
            columns=self.feature_order_1h,
            index=X_raw.index,
        )
        X_24h = pd.DataFrame(
            self.scaler_24h.transform(X_raw[self.feature_order_24h]),
            columns=self.feature_order_24h,
            index=X_raw.index,
        )

        pred_1h = self.model_1h.predict(X_1h)[0]
        pred_24h = self.model_24h.predict(X_24h)[0]

        return {
            "status": "ok",
            "min_history_hours_required": MIN_HISTORY_HOURS,
            "history_rows_used": len(history_df),
            "feature_count": len(self.feature_order_1h),
            "next_1h": self._format_horizon_output(pred_1h, origin_raw_ts, origin_aligned_ts, 1, input_warnings),
            "next_24h": self._format_horizon_output(pred_24h, origin_raw_ts, origin_aligned_ts, 24, input_warnings),
        }

    def predict_from_csv(self, csv_path: str | Path, tail_hours: int = 72) -> dict[str, Any]:
        """Load recent rows from a CSV file and generate +1h and +24h predictions."""
        df = pd.read_csv(csv_path)
        if tail_hours and len(df) > tail_hours:
            df = df.tail(tail_hours).reset_index(drop=True)
        return self.predict_from_history(df)


if __name__ == "__main__":
    import json

    cleaned_csv = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_cleaned.csv"
    predictor = AirQuantPredictor()
    result = predictor.predict_from_csv(cleaned_csv, tail_hours=72)
    print(json.dumps(result, indent=2))
