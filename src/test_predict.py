"""Comprehensive robustness test suite for the standalone AirQuant predictor (Step 13, Part 3)."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd

_SRC_DIR = Path(__file__).resolve().parent
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from predict import AirQuantPredictor, MIN_HISTORY_HOURS, PROJECT_ROOT, TARGET_VARS


VALID_CATEGORIES = {"Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"}


def _load_cleaned_slice(end_timestamp: str, length: int) -> pd.DataFrame:
    cleaned = pd.read_csv(PROJECT_ROOT / "dataset" / "airquant_ghaziabad_cleaned.csv")
    end_idx = cleaned.index[cleaned["hour_ending"] == end_timestamp][0]
    return cleaned.iloc[end_idx - length + 1 : end_idx + 1].copy().reset_index(drop=True)


def test_normal_40_48_72_hours(predictor: AirQuantPredictor) -> None:
    """Test normal historical inputs with 40, 48, and 72 continuous hourly records."""
    preds_1h_ref = pd.read_csv(PROJECT_ROOT / "results" / "error_analysis" / "predictions_1h.csv")
    preds_24h_ref = pd.read_csv(PROJECT_ROOT / "results" / "error_analysis" / "predictions_24h.csv")
    target_origin = "2026-11-10 12:00:00"
    ref_1h = preds_1h_ref[preds_1h_ref["hour_ending"] == target_origin].iloc[0]
    ref_24h = preds_24h_ref[preds_24h_ref["hour_ending"] == target_origin].iloc[0]

    for length in [40, 48, 72]:
        history = _load_cleaned_slice(target_origin, length)
        res = predictor.predict_from_history(history)
        assert res["status"] == "ok"
        assert res["feature_count"] == 88
        assert res["history_rows_used"] == length
        for horizon_key, ref_row in [("next_1h", ref_1h), ("next_24h", ref_24h)]:
            block = res[horizon_key]
            assert set(block["raw_predictions"].keys()) == set(TARGET_VARS)
            assert set(block["display_predictions"].keys()) == set(TARGET_VARS)
            assert block["aqi_category"] in VALID_CATEGORIES
            for var in TARGET_VARS:
                val = block["raw_predictions"][var]
                assert np.isfinite(val), f"Non-finite {horizon_key} {var}"
                ref_val = float(ref_row[f"lr_pred_{var}"])
                if length >= 48:
                    assert abs(val - ref_val) < 1e-9, (
                        f"Mismatch at len={length}, {horizon_key} {var}: {val} vs {ref_val}"
                    )
                    assert block["has_warnings"] is False
                else:
                    # At exact minimum 40h, t-24h uses a valid 16/24 CPCB window rather than 24/24
                    assert block["has_warnings"] is True
                    assert any("< 48 recommended" in w for w in block["warnings"])
                    assert 0 <= block["display_predictions"]["AQI"] <= 500


def test_determinism_and_row_order(predictor: AirQuantPredictor) -> None:
    """Verify repeated identical calls and unsorted valid rows yield identical outputs."""
    history = _load_cleaned_slice("2026-11-10 12:00:00", 48)
    res_a = predictor.predict_from_history(history)
    res_b = predictor.predict_from_history(history)
    assert res_a == res_b, "Repeated identical calls did not return identical outputs."

    shuffled = history.sample(frac=1.0, random_state=42).reset_index(drop=True)
    res_shuffled = predictor.predict_from_history(shuffled)
    assert res_a["next_1h"]["raw_predictions"] == res_shuffled["next_1h"]["raw_predictions"]
    assert res_a["next_24h"]["raw_predictions"] == res_shuffled["next_24h"]["raw_predictions"]


def test_insufficient_history(predictor: AirQuantPredictor) -> None:
    """Confirm 39 records and empty DataFrames fail with clear ValueErrors."""
    history_39 = _load_cleaned_slice("2026-11-10 12:00:00", 39)
    try:
        predictor.predict_from_history(history_39)
        raise AssertionError("Expected ValueError for 39 rows.")
    except ValueError as exc:
        assert str(MIN_HISTORY_HOURS) in str(exc)

    empty_df = history_39.iloc[0:0].copy()
    try:
        predictor.predict_from_history(empty_df)
        raise AssertionError("Expected ValueError for empty DataFrame.")
    except ValueError as exc:
        assert str(MIN_HISTORY_HOURS) in str(exc)


def test_missing_pollutant_values(predictor: AirQuantPredictor) -> None:
    """Confirm NaN and Inf pollutant readings raise clear ValueErrors."""
    base = _load_cleaned_slice("2026-11-10 12:00:00", 48)

    with_nan = base.copy()
    with_nan.loc[40, "PM2.5"] = np.nan
    try:
        predictor.predict_from_history(with_nan)
        raise AssertionError("Expected ValueError for NaN pollutant value.")
    except ValueError as exc:
        assert "PM2.5" in str(exc)

    with_inf = base.copy()
    with_inf.loc[42, "CO"] = np.inf
    try:
        predictor.predict_from_history(with_inf)
        raise AssertionError("Expected ValueError for Inf pollutant value.")
    except ValueError as exc:
        assert "CO" in str(exc)


def test_missing_and_duplicate_timestamps(predictor: AirQuantPredictor) -> None:
    """Confirm timestamp gaps, missing timestamps, and duplicate timestamps raise ValueErrors."""
    base = _load_cleaned_slice("2026-11-10 12:00:00", 48)

    # Gap inside 24h lag window (keeps >= 40 rows overall)
    with_gap = base.drop(index=44).reset_index(drop=True)
    try:
        predictor.predict_from_history(with_gap)
        raise AssertionError("Expected ValueError for missing timestamp gap.")
    except ValueError as exc:
        assert "Insufficient continuous hourly history" in str(exc)

    # Duplicate timestamp
    with_dup = pd.concat([base, base.iloc[[20]]], ignore_index=True)
    try:
        predictor.predict_from_history(with_dup)
        raise AssertionError("Expected ValueError for duplicate timestamp.")
    except ValueError as exc:
        assert "Duplicate" in str(exc)

    # Missing hour_ending value
    with_na_ts = base.copy()
    with_na_ts.loc[10, "hour_ending"] = np.nan
    try:
        predictor.predict_from_history(with_na_ts)
        raise AssertionError("Expected ValueError for NaN hour_ending.")
    except ValueError as exc:
        assert "hour_ending" in str(exc)


def test_invalid_formats_and_non_numeric(predictor: AirQuantPredictor) -> None:
    """Confirm non-DataFrame inputs, missing columns, bad timestamps, and non-numeric strings fail cleanly."""
    base = _load_cleaned_slice("2026-11-10 12:00:00", 48)

    # Non-DataFrame input
    for bad_input in [None, {"PM2.5": 50.0}, [1, 2, 3]]:
        try:
            predictor.predict_from_history(bad_input)  # type: ignore[arg-type]
            raise AssertionError(f"Expected TypeError/ValueError for {type(bad_input).__name__}")
        except (TypeError, ValueError):
            pass

    # Missing column
    missing_col = base.drop(columns=["O3"])
    try:
        predictor.predict_from_history(missing_col)
        raise AssertionError("Expected ValueError for missing column O3.")
    except ValueError as exc:
        assert "O3" in str(exc)

    # Non-numeric pollutant string
    bad_num = base.copy()
    bad_num["NO2"] = bad_num["NO2"].astype(object)
    bad_num.loc[30, "NO2"] = "invalid_number"
    try:
        predictor.predict_from_history(bad_num)
        raise AssertionError("Expected ValueError for non-numeric NO2 value.")
    except ValueError:
        pass

    # Invalid timestamp string
    bad_ts = base.copy()
    bad_ts.loc[15, "hour_ending"] = "not-a-timestamp"
    try:
        predictor.predict_from_history(bad_ts)
        raise AssertionError("Expected ValueError for unparseable timestamp.")
    except ValueError:
        pass


def test_negative_pollutant_concentrations(predictor: AirQuantPredictor) -> None:
    """Confirm negative pollutant input concentrations are rejected with clear errors."""
    base = _load_cleaned_slice("2026-11-10 12:00:00", 48)

    # Single negative pollutant reading
    one_neg = base.copy()
    one_neg.loc[45, "PM2.5"] = -15.0
    try:
        predictor.predict_from_history(one_neg)
        raise AssertionError("Expected ValueError for negative PM2.5 input concentration.")
    except ValueError as exc:
        assert "negative" in str(exc).lower()

    # All negative readings in a pollutant
    all_neg = base.copy()
    all_neg["PM2.5"] = -5.0
    try:
        predictor.predict_from_history(all_neg)
        raise AssertionError("Expected ValueError for negative PM2.5 input concentrations.")
    except ValueError as exc:
        assert "negative" in str(exc).lower()


def test_raw_negative_output_unclipped_with_warning(predictor: AirQuantPredictor) -> None:
    """Verify raw negative O3 prediction is preserved unclipped alongside a warning."""
    history = _load_cleaned_slice("2026-11-25 19:00:00", 60)
    res = predictor.predict_from_history(history)
    raw_o3 = res["next_1h"]["raw_predictions"]["O3"]
    disp_o3 = res["next_1h"]["display_predictions"]["O3"]
    assert raw_o3 < 0, f"Expected raw negative O3, got {raw_o3}"
    assert disp_o3 == 0.0
    assert res["next_1h"]["has_warnings"] is True


def main() -> None:
    predictor = AirQuantPredictor()
    tests = [
        ("Normal inputs (40, 48, 72 hours) & exact accuracy", test_normal_40_48_72_hours),
        ("Determinism & chronological row sorting", test_determinism_and_row_order),
        ("Insufficient history (39 rows & empty)", test_insufficient_history),
        ("Missing & infinite pollutant values", test_missing_pollutant_values),
        ("Missing & duplicate timestamps", test_missing_and_duplicate_timestamps),
        ("Invalid input formats & non-numeric values", test_invalid_formats_and_non_numeric),
        ("Negative pollutant input concentrations", test_negative_pollutant_concentrations),
        ("Unclipped raw output & warning reporting", test_raw_negative_output_unclipped_with_warning),
    ]

    passed = 0
    failed = 0
    for label, fn in tests:
        try:
            fn(predictor)
            print(f"[PASS] {label}")
            passed += 1
        except Exception as exc:
            print(f"[FAIL] {label} -> {type(exc).__name__}: {exc}")
            failed += 1

    print(f"\nSummary: {passed} passed, {failed} failed out of {len(tests)} tests.")
    if failed > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
