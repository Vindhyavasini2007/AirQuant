# AirQuant — Prediction System Robustness Report (Step 13, Part 3)

**Prediction Module:** `src/predict.py`  
**Test Suite:** `src/test_predict.py`  
**Integrity Guarantee:** Models (`models/1h/`, `models/24h/`), scalers (`models/scalers/`), and all datasets (`dataset/`) were never retrained or modified. Missing values are never silently invented, and raw predictions are never clipped.

---

## 1. Tests Performed & Final Results (`8 Passed, 0 Failed`)

| # | Test Case | What Was Tested | Final Result |
| :---: | :--- | :--- | :---: |
| 1 | **Normal History (`40`, `48`, `72` hrs)** | All 7 targets (`AQI`, `PM2.5`, `PM10`, `NO2`, `SO2`, `CO`, `O3`) returned for `+1h` & `+24h`; finite outputs; CPCB categories; `< 1e-9` parity with Step 12 test outputs at `48h` & `72h`. | **PASS** |
| 2 | **Determinism & Row Ordering** | Repeated calls with identical inputs return identical outputs; shuffled input rows sort cleanly and produce identical predictions. | **PASS** |
| 3 | **Insufficient History (`39` hrs & `0` rows)** | Passing `39` rows or an empty DataFrame raises `ValueError` referencing the `40`-hour minimum. | **PASS** |
| 4 | **Missing / Infinite Pollutant Values** | Injecting `NaN` in `PM2.5` or `np.inf` in `CO` raises `ValueError` without inventing readings. | **PASS** |
| 5 | **Missing & Duplicate Timestamps** | Dropping a timestamp inside the `24h` lag window, adding duplicate timestamps, or passing `NaN` `hour_ending` all raise clear `ValueError`s. | **PASS** |
| 6 | **Invalid Formats & Non-Numeric Inputs** | Passing `None`, `dict`, `list`, missing required columns (`O3`), non-numeric pollutant strings (`"invalid_number"`), or unparseable timestamps (`"not-a-timestamp"`) fails cleanly with `TypeError`/`ValueError`. | **PASS** |
| 7 | **Negative Pollutant Concentrations** | Passing either a single negative input (`PM2.5 = -15.0`) or all negative readings raises a clear `ValueError` instead of corrupting rolling averages. | **PASS** |
| 8 | **Unclipped Raw Outputs & Warnings** | Valid history ending `2026-11-25 19:00:00` preserves raw negative `O3` (`-1.5672`) unclipped in `raw_predictions`, emits an explicit warning, and provides `0.0` separately in `display_predictions`. | **PASS** |

---

## 2. Errors & Edge Cases Discovered During Testing (and Fixed)

Before hardening `src/predict.py`, the initial robustness run (`5 passed, 3 failed`) uncovered three real issues:

1. **Non-DataFrame Input Raised `AttributeError`:**  
   Passing `None`, a `dict`, or a `list` to `predict_from_history()` failed on `.columns` with `AttributeError: 'NoneType' object has no attribute 'columns'`.  
   - **Fix:** Added an explicit `isinstance(history_df, pd.DataFrame)` guard raising a clear `TypeError`.
2. **Negative Input Pollutant Readings Were Not Rejected Upfront:**  
   A single negative reading (`PM2.5 = -15.0`) previously emitted only a warning and entered the rolling averages, while all-negative inputs surfaced a confusing `"Insufficient continuous hourly history"` error.  
   - **Fix:** Added explicit non-negativity validation in `_validate_and_prepare_history()` (rejecting boolean columns as well), so invalid negative sensor inputs fail immediately with a clear `ValueError`. *(Note: Raw model **outputs** like `-1.5672 O3` remain preserved unclipped with warnings.)*
3. **`40`-Hour Minimum vs. `48`-Hour Full-Window Parity:**  
   Testing `40` vs. `48` vs. `72` continuous hours on `2026-11-10 12:00:00` revealed:
   - At **`40` hours** (`MIN_HISTORY_HOURS`), all `88` features are valid because `t - 24h` meets CPCB's `16/24`-hour adequacy threshold—producing a valid forecast (`+1h AQI = 296.77`, `+24h AQI = 310.65`) that differs slightly from full-history predictions (`296.54`, `303.67`) because early lag hours use `16/24`..`23/24` partial CPCB averages.
   - At **`48` and `72` hours** (`24h` CPCB window + `24h` lag), all CPCB rolling averages are 100% saturated and match Step 12 full-history test predictions to **`< 1e-9`** (`0.000000000` difference).
   - **Fix:** Added an explicit informational warning whenever `40 <= len(history) < 48` explaining that early lag hours use partial (`>= 16h`) CPCB windows, while keeping `48+` hours warning-free.

---

## 3. Files Created or Updated

- Updated validation & partial-window warning handling: `src/predict.py`
- Updated comprehensive robustness suite: `src/test_predict.py`
- Created robustness report: `results/error_analysis/prediction_robustness_report.md`
