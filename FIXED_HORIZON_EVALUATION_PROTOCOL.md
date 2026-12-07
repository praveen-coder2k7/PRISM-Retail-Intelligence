# Fixed-Horizon Evaluation Protocol

**Status:** Design-only protocol for the Intelligent Pricing & Promotion Effectiveness System  
**Review scope:** Source inspection only. No model was trained, no artifact was changed, and no test target or test metric was accessed.

## Finding summary

| Area | Finding |
|---|---|
| Business definition | **PASS** |
| Forecast origin and chronological split | **PASS** |
| `full_horizon` target isolation | **PASS, with implementation warnings** |
| Baseline fixed-horizon safety | **PASS for current origin-anchored path; WARNING for legacy daily-rolling path** |
| Metrics and horizon reporting | **PASS as a protocol; implementation remains future work** |
| Test-set protection | **PASS by design and current fixed-horizon path** |
| Causal uplift claim | **PASS: explicitly not established** |
| Profit-optimization claim | **PASS: explicitly not established** |
| Existing `daily_rolling` HGB experiment as fixed-horizon evidence | **FAIL** |

## 1. Business forecasting definition

The production decision is a **fixed 14-day sales forecast**. At forecast origin **March 4, 2026**, the system receives information available on or before that date and predicts all rows for March 5 through March 18 at once.

The prediction grain is the original row-level key:

```text
date + product_id + region + channel
```

The target is observed row-level `units_sold`. This is a forecast of observed sales, not necessarily unconstrained demand. Observed sales can be limited by inventory, availability, fulfillment, or other unmeasured constraints.

A prediction for one future day must not use actual sales from any day inside the March 5–18 horizon. In particular, actual March 5 sales cannot be used to generate a March 6 prediction.

The project must remain original and project-specific. External sources and any AI assistance must be attributed according to institutional requirements.

## 2. Forecast origin and chronological split

| Partition or role | Dates | Fixed-horizon use |
|---|---|---|
| Training history | 2026-01-01 through 2026-03-04 | Available history at the validation origin and model fitting data |
| Forecast origin | 2026-03-04 | Last information date before the validation horizon |
| Validation horizon | 2026-03-05 through 2026-03-18 | One complete 14-day forecast issued at the March 4 origin |
| Reserved test period | 2026-03-19 through 2026-03-31 | One final evaluation only after the protocol is frozen |

The existing `src/fixed_horizon.py` constants agree with this design: `VALIDATION_ORIGIN` is March 4, `VALIDATION_START` is March 5, and `VALIDATION_END` is March 18. Its `_check_window` also requires exactly 14 consecutive dates.

**PASS:** The chronological boundaries and 14-day window are explicitly represented in source.  
**WARNING:** The existing HGB training path in `src/model_training.py` calls `build_historical_features(..., mode="daily_rolling")` for validation. That path is not evidence for the fixed-horizon requirement and must not be reused as the fixed-horizon validation result.

### Training examples versus validation prediction

Training examples may use actual sales from dates earlier than each training example's own forecast origin. This is legitimate supervised learning if every feature for an example is constructed only from information available at that example's origin and its forecast window is within the training period.

The inspected `build_training_windows` creates origin-specific windows and history through each origin. It uses origins from January 15 through February 18, with each 14-day target window ending no later than March 4. This is a reasonable origin-based training design. The final validation forecast is different: all validation rows must be generated from the single March 4 cutoff and must not be updated with validation actuals.

## 3. Feature-generation rules

### Validation features

The next implementation phase should:

1. Select `history = source[source.date <= 2026-03-04]`.
2. Select validation rows for March 5–18 and remove `units_sold` before feature generation.
3. Call `src.fixed_horizon._feature_frame` or an equivalent reviewed interface with `mode="full_horizon"`.
4. Keep the original prediction key and row grain unchanged.
5. Produce one feature matrix for the complete 14-day horizon before any validation target is made available to feature generation.

The inspected implementation follows this pattern in `build_validation_features`: it creates history through the validation origin, removes `units_sold` from the forecast frame, and routes through `_feature_frame`, which rejects a target-bearing predictor frame and calls `build_historical_features` with `mode="full_horizon"`.

### Actual feature behavior from source inspection

In `build_historical_features`:

- **Entity lags:** `_prior_window` and `_entity_value` read only values in the seeded `history` state. In `full_horizon`, the current forecast dates are never added to state.
- **Rolling averages:** 7-day and 14-day windows use only entity values in that same history state. Missing calendar dates are skipped, not treated as zero.
- **Entity historical mean/count:** calculated from entity values seeded from history only.
- **Product fallback mean/count:** calculated from product values seeded from history only.
- **Category fallback mean/count:** calculated from category values seeded from history only when category is present.
- **Global fallback:** `historical_sales_fallback` uses the historical state global mean, or an explicitly supplied `global_fallback` when no history exists. It is not calculated from the current forecast frame.
- **Missing history:** missing lag and rolling values remain missing. The fallback chain is entity, product, category, then global prior. No future target is silently imputed.

**PASS:** With a target-free forecast frame and a history frame ending on or before March 4, the inspected `full_horizon` implementation does not consume March 5–18 actual targets.  
**PASS:** The existing tests include target perturbation invariance for validation features and reject a forecast frame containing `units_sold`.  
**WARNING:** `build_historical_features` itself permits a target-bearing current frame in `full_horizon` only because `_check_frame` is called with `require_target=False` and extra columns are retained. The fixed-horizon wrapper prevents this by explicitly rejecting `units_sold`. Future callers must use the wrapper or enforce the same target-free contract.  
**WARNING:** `full_horizon` checks that history dates are earlier than the first prediction date, while `_feature_frame` separately permits history through the origin. The fixed-horizon wrapper's origin check is the important boundary check and must remain mandatory.

## 4. Leakage prevention rules

The following rules are mandatory:

1. The validation feature frame must not contain `units_sold`.
2. Validation history must satisfy `date <= 2026-03-04`.
3. No validation row dated March 5–18 may be passed as `history_frame`.
4. `full_horizon` must remain selected for validation feature generation.
5. State updates from current forecast rows must be disabled for the full horizon. This is what distinguishes `full_horizon` from `daily_rolling`.
6. Lags, rolling statistics, entity/product/category aggregates, and global fallback must be derived solely from the origin-available history.
7. Any missing-history policy must be deterministic and fitted or selected without validation targets.
8. The model must receive the same row-level validation keys as the baselines.
9. No test rows, test targets, or test metrics may be read during protocol development or model selection.
10. A target-invariance test must replace all validation targets with a sentinel value and confirm that every validation predictor is unchanged.

**PASS:** The inspected fixed-horizon tests already check target invariance, target-free predictor input, history boundary rejection, and exact 14-day windows.  
**FAIL:** The existing `daily_rolling` HGB validation path is unsuitable for this business decision because its implementation explicitly updates state with each completed validation date. It may use earlier validation actuals for later validation features. Its metrics must not be relabeled as fixed-horizon metrics.

## 5. Baseline strategy

All baselines must use the March 4 history only and must return predictions for exactly the same validation rows.

### Previous-day entity baseline

For validation date D, use the exact entity value at D-1 only if D-1 is on or before March 4. For D = March 6 onward, the exact D-1 value is inside the forecast horizon and unavailable. It must not be replaced with the actual validation value.

The inspected `previous_day_baseline(..., mode="full_horizon")` is safe because `_build` seeds state from `history`, does not update state for current forecast rows in `full_horizon`, and falls back when the exact lag is absent.

### Previous-week entity baseline

For D in March 5–18, D-7 ranges from February 26 through March 11. March 5–11 have D-7 dates in training history. March 12–18 have D-7 dates inside the validation horizon and therefore unavailable. The exact value must be used only when it is in March 4-or-earlier history. The current full-horizon implementation meets this requirement.

### History-only fallback

Use the historical fallback generated from the March 4 history only. Preserve the entity, product, category, and global-prior order. If no valid prior exists, return an explicit missing prediction and exclude that row consistently from every comparator, or define a pre-period prior before the experiment is frozen. Do not silently use a validation actual.

### Origin carry-forward

`origin_carry_forward` uses the latest observed entity value at or before the origin and carries that value through all 14 days. This is safe and naturally recursive-free. It is an appropriate simple fixed-horizon comparator.

### Same-weekday seasonal naive

`same_weekday_seasonal_naive` searches historical same-weekday values at 7-day increments and never permits a candidate after the origin. It is safe when history is correctly bounded. Its fallback must remain history-only.

**PASS:** The dedicated `fixed_baseline_predictions` path calls the previous-day and previous-week baselines in `full_horizon` mode and uses origin-anchored baselines with bounded history.  
**WARNING:** The older `previous_day_baseline` and `previous_week_baseline` defaults are `daily_rolling`. Any future fixed-horizon caller must pass `mode="full_horizon"` explicitly.  
**PASS:** Existing fixed-horizon tests verify baseline identifiers, row-key preservation, and finite seasonal/carry-forward predictions on the fixture.  
**WARNING:** A later implementation must define and report eligibility when exact-lag predictions are unavailable. It must not silently score different row subsets for different baselines.

## 6. Model evaluation procedure

The next coding phase should implement and document this sequence without changing the existing HGB artifact:

1. Load and validate only the source rows needed for training and validation. Do not access test targets.
2. Build origin-specific training windows using only history available at each training origin.
3. Fit the selected model using the training windows and the approved 18-feature contract.
4. Build the complete validation feature matrix once from history through March 4 and target-free March 5–18 rows.
5. Generate all 14 validation predictions without updating feature state using validation actuals.
6. Generate each baseline from the same March 4 history.
7. Join predictions and actuals by the exact prediction key.
8. Assert unique keys, identical scored rows, and no missing prediction values unless a predeclared common eligibility rule applies.
9. Score the model and every baseline on exactly the same validation rows.
10. Preserve the test partition and defer test evaluation until the protocol, model, and reporting are frozen.

A fixed-horizon run must be a new, separately identified experiment. It must not overwrite the existing `hgb_first_candidate_20261202` artifact.

## 7. Overall and horizon-wise metrics

For actual values `y` and predictions `p` over the same row-level evaluation set:

- **MAE:** `mean(abs(y - p))`. Reports average absolute sales error in units.
- **RMSE:** `sqrt(mean((y - p)^2))`. Gives additional weight to large misses.
- **WAPE:** `sum(abs(y - p)) / sum(abs(y)) * 100`. If the actual denominator is zero, report undefined rather than fabricating a value.
- **R²:** `1 - sum((y - p)^2) / sum((y - mean(y))^2)`. If actual variance is zero, report undefined.

Report each metric:

1. Overall across all 14 forecast dates and all prediction keys.
2. Days 1–7 after origin: March 5–11.
3. Days 8–14 after origin: March 12–18.
4. Each individual horizon day where sample size and row coverage are adequate.

Horizon day is defined as `date - 2026-03-04`, yielding integers 1 through 14. Every slice must use the same row-level grain and the same eligibility policy. The report should include row counts and WAPE/R² status for every slice. Comparing days 1–7 with days 8–14 reveals whether error degrades as the forecast moves farther from the origin. Individual-day metrics show where the degradation begins, but may be noisier.

**PASS:** The existing metric utilities implement MAE, RMSE, WAPE, and R² with explicit invalid-input and undefined-denominator handling.  
**WARNING:** Horizon-wise reporting is a protocol requirement, not yet implemented in the inspected model-training path.

## 8. Test-set protection

The test period remains March 19–31, 2026. Until the fixed-horizon protocol and model-selection decisions are frozen:

- Do not read test `units_sold`.
- Do not generate test metrics.
- Do not use test results to select features, baselines, hyperparameters, or models.
- Do not use test dates to tune fallback behavior.
- Do not update validation history with test data.
- Record the eventual test evaluation as a one-time final assessment only.

**PASS:** `prepare_partitions` currently selects only training and validation dates, and the fixed-horizon source path selects history through March 4 plus validation dates. Existing documentation also states that test targets and metrics remain untouched.

## 9. Known limitations and assumptions

- The target is observed sales, not unconstrained demand. No causal demand interpretation is justified.
- No causal promotion uplift can be claimed from observational comparisons alone. Promotion effects require an appropriate causal design, treatment definition, confounding controls, and supporting assumptions.
- No profit optimization can be claimed without reliable cost, margin, price, inventory, and business-objective data plus a validated decision policy.
- The current approved feature set is numeric and excludes promotion, price, inventory, and other fields until their pre-decision availability is established.
- Missing history is not equivalent to zero sales. Any imputation or fallback choice must be fixed before validation scoring.
- Training windows overlap in calendar dates. The existing code applies inverse date-multiplicity weights to equalize aggregate target-date contribution, but the eventual model-fitting implementation must demonstrate that those weights are actually used.
- The current fixed-horizon module prepares features and baselines but does not itself fit an HGB model or produce the requested horizon-wise report.
- The existing HGB artifact was evaluated with `daily_rolling` and therefore cannot be presented as a fixed 14-day forecast result.
- External sources and AI assistance must be disclosed and attributed under institutional rules.

## 10. Implementation checklist for the next coding phase

- [ ] Create a new fixed-horizon experiment identifier without overwriting existing artifacts.
- [ ] Keep `forecast_origin = 2026-03-04` and `forecast_days = 14` explicit.
- [ ] Build training windows with origin-bounded history and verify training windows end by March 4.
- [ ] Build target-free validation rows for March 5–18.
- [ ] Use `full_horizon` for the complete validation horizon.
- [ ] Assert history contains no date after March 4.
- [ ] Assert validation predictors are invariant when validation targets are replaced with a sentinel.
- [ ] Assert no `units_sold` column enters the validation feature matrix.
- [ ] Preserve the exact date + product_id + region + channel key.
- [ ] Fit only on training-window features and training targets.
- [ ] Generate model predictions once for all 14 validation days without validation-state updates.
- [ ] Generate previous-day and previous-week baselines in `full_horizon` mode.
- [ ] Generate origin carry-forward, same-weekday seasonal naive, and history-only fallback baselines.
- [ ] Define a common eligibility mask before scoring.
- [ ] Assert every scored method uses identical validation keys.
- [ ] Report overall, days 1–7, days 8–14, and individual-day MAE, RMSE, WAPE, R², and row counts.
- [ ] Preserve explicit undefined statuses for zero WAPE denominators or zero R² variance.
- [ ] Do not access test targets or calculate test metrics.
- [ ] Do not retrain the existing HGB artifact as part of this design review.
- [ ] Add source and AI-assistance attribution required by the institution.
- [ ] Review and freeze this protocol before implementation.

## Review conclusion

The inspected `full_horizon` path is safe for the required validation scenario **when called through the target-free fixed-horizon wrapper with history bounded at March 4**. The dedicated fixed-horizon baseline path is also origin-safe. The main documented failure is conceptual rather than an immediate defect in that path: the existing HGB validation experiment uses `daily_rolling`, which consumes earlier completed validation actuals and therefore does not answer the fixed 14-day business question.

No correction has been implemented in this step. This document is the complete Step 4E protocol-design deliverable.
