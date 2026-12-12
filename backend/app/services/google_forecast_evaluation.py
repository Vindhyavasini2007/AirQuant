"""Prospective accuracy evaluation for Google NAQI (+1h) forecasts."""

from datetime import datetime, timedelta, timezone
import math
from typing import Any
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error

from app.services.google_history_ingestion import get_google_history_collection
from app.services.google_ml_service import (
    _naqi_category,
    get_google_forecast_logs_collection,
)


MAX_MATCHED_RECORDS = 720


def _to_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def evaluate_google_forecasts(
    days: int = 7,
    logs_col=None,
    history_col=None,
    now_utc: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate stored Google +1h forecasts against exact-timestamp Google NAQI observations."""
    current_utc = now_utc or datetime.now(timezone.utc)
    since_utc = current_utc - timedelta(days=days)

    f_col = logs_col if logs_col is not None else get_google_forecast_logs_collection()
    h_col = history_col if history_col is not None else get_google_history_collection()

    forecast_docs = list(
        f_col.find(
            {"location_id": "ghaziabad", "target_timestamp": {"$gte": since_utc}},
            {
                "_id": 0,
                "target_timestamp": 1,
                "input_timestamp": 1,
                "predicted_naqi": 1,
                "predicted_naqi_raw": 1,
                "model_name": 1,
            },
        )
    )

    pending_count = 0
    past_forecasts: list[tuple[datetime, datetime | None, int | None, float, str]] = []
    model_name = "Google NAQI Linear Regression (+1h Experimental)"

    for doc in forecast_docs:
        doc_model = doc.get("model_name") or model_name
        model_name = doc_model
        ts = doc.get("target_timestamp")
        pred_raw = doc.get("predicted_naqi_raw")
        if not isinstance(ts, datetime):
            continue
        ts_utc = _to_utc(ts)
        if ts_utc > current_utc:
            pending_count += 1
            continue
        if pred_raw is None or not math.isfinite(float(pred_raw)):
            continue
        in_ts = doc.get("input_timestamp")
        in_utc = _to_utc(in_ts) if isinstance(in_ts, datetime) else None
        pred_disp = doc.get("predicted_naqi")
        past_forecasts.append((ts_utc, in_utc, pred_disp, float(pred_raw), doc_model))

    past_forecasts.sort(key=lambda item: item[0])
    target_timestamps = [item[0] for item in past_forecasts]
    obs_map: dict[datetime, float] = {}
    if target_timestamps:
        obs_docs = list(
            h_col.find(
                {"location_id": "Ghaziabad", "timestamp": {"$in": target_timestamps}},
                {"_id": 0, "timestamp": 1, "naqi_in": 1},
            )
        )
        for o in obs_docs:
            ots = o.get("timestamp")
            val = o.get("naqi_in")
            if isinstance(ots, datetime) and val is not None and math.isfinite(float(val)):
                obs_map[_to_utc(ots)] = float(val)

    y_true: list[float] = []
    y_pred: list[float] = []
    matched_ts: list[datetime] = []
    matched_records: list[dict[str, Any]] = []
    missing_obs_count = 0

    for ts_utc, in_utc, pred_disp, pred_val, doc_model in past_forecasts:
        if ts_utc in obs_map:
            actual_val = obs_map[ts_utc]
            y_true.append(actual_val)
            y_pred.append(pred_val)
            matched_ts.append(ts_utc)
            if len(matched_records) < MAX_MATCHED_RECORDS:
                err = round(pred_val - actual_val, 4)
                matched_records.append(
                    {
                        "target_timestamp": ts_utc.isoformat(),
                        "input_timestamp": in_utc.isoformat() if in_utc else None,
                        "predicted_naqi": pred_disp if pred_disp is not None else int(round(pred_val)),
                        "predicted_naqi_raw": round(pred_val, 4),
                        "actual_naqi": actual_val,
                        "prediction_error": err,
                        "absolute_error": round(abs(err), 4),
                        "actual_category": _naqi_category(actual_val),
                        "model_name": doc_model,
                    }
                )
        else:
            missing_obs_count += 1

    matched_count = len(y_true)
    if matched_count > 0:
        mae = round(float(mean_absolute_error(y_true, y_pred)), 4)
        rmse = round(float(root_mean_squared_error(y_true, y_pred)), 4)
        bias = round(sum(p - a for a, p in zip(y_true, y_pred)) / matched_count, 4)
        has_variance = len(set(y_true)) > 1
        r2 = round(float(r2_score(y_true, y_pred)), 4) if (matched_count >= 2 and has_variance) else None
        r2_note = None if r2 is not None else "Insufficient matched samples or zero actual variance for R²."
        eval_range = {
            "start": min(matched_ts).isoformat(),
            "end": max(matched_ts).isoformat(),
        }
    else:
        mae = rmse = bias = r2 = None
        r2_note = "No matched forecasts available yet."
        eval_range = None

    # Category breakdown
    cat_groups: dict[str, tuple[list[float], list[float]]] = {}
    for actual, pred in zip(y_true, y_pred):
        cat = _naqi_category(actual)
        if cat not in cat_groups:
            cat_groups[cat] = ([], [])
        cat_groups[cat][0].append(actual)
        cat_groups[cat][1].append(pred)

    category_performance = [
        {
            "category": cat,
            "count": len(vals[0]),
            "mae": round(float(mean_absolute_error(vals[0], vals[1])), 4),
            "rmse": round(float(root_mean_squared_error(vals[0], vals[1])), 4),
        }
        for cat, vals in cat_groups.items()
    ]

    return {
        "source": "Google Air Quality API – NAQI (IN)",
        "model_name": model_name,
        "evaluation_type": "prospective",
        "period_days": days,
        "metrics": {
            "mae": mae,
            "rmse": rmse,
            "r2": r2,
            "bias": bias,
            "r2_note": r2_note,
        },
        "counts": {
            "total_stored_forecasts": len(forecast_docs),
            "matched_forecasts": matched_count,
            "pending_forecasts": pending_count,
            "missing_observations": missing_obs_count,
        },
        "evaluation_date_range": eval_range,
        "category_performance": category_performance,
        "matched_records_count": len(matched_records),
        "matched_records": matched_records,
        "data_quality": (
            "Prospective evaluation of forecasts logged after deployment; "
            "exact timestamp matching only (forecast_logs.target_timestamp == history.timestamp)."
        ),
        "evaluated_at": current_utc.isoformat(),
    }
