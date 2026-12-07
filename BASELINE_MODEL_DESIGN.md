# Baseline Model Design

## Status

This document defines the Step 4A experiment design only. No model has been trained and no performance result is reported.

## Forecasting task

- Prediction grain: `date + product_id + region + channel`
- Target: original row-level `units_sold`
- Entity history key: `product_id + region + channel`
- Forecast type: future observed-sales forecasting for known entities
- Training: 2026-01-01 through 2026-03-04
- Validation: 2026-03-05 through 2026-03-18
- Test: 2026-03-19 through 2026-03-31

Every original row remains one prediction observation. Sales must not be summed across regions or channels.

## Baseline A: previous-day entity sales

For entity e and prediction date D:

```text
prediction = units_sold(e, D - 1 calendar day)
```

The lookup must use an exact date key. A missing calendar date is not replaced by the previous physical row. The current target is never available when the prediction is made.

If the exact previous date is unavailable, use the approved cold-start hierarchy described below. This is the primary naive comparator because it is simple, operationally understandable, and directly represents a last-observation forecast.

## Baseline B: previous-week same-weekday entity sales

For entity e and date D:

```text
prediction = units_sold(e, D - 7 calendar days)
```

This retains the same weekday and is useful for weekly retail patterns. It requires an exact observation seven calendar days earlier. It must not silently use a row seven positions earlier.

## Baseline C: cold-start fallback

When Baseline A or B has no required history, apply this history-only hierarchy:

1. Entity historical mean before D.
2. Product historical mean before D.
3. Category historical mean before D.
4. Incremental global historical mean before D.
5. A predeclared external prior only when explicitly supplied and documented.

For early training rows with no prior history and no caller-supplied prior, the prediction remains missing and the row is reported. It must not be filled with a full-training mean that contains future training targets.

The existing `historical_sales_fallback` feature follows the same hierarchy. The implementation mode must be recorded:

- `daily_rolling`: completed earlier dates in the current partition may become history.
- `full_horizon`: only explicitly supplied earlier history is used.

## Initial ML model design

Two candidate model families are considered:

### Random Forest

Strengths:

- Handles nonlinear relationships.
- Easy to explain using feature importance and tree reasoning.
- Does not require feature scaling.

Risks:

- Many one-hot product and context columns can increase memory usage.
- A large forest can be slower and larger to persist.
- It may be less efficient for repeated experiment iterations.

### HistGradientBoostingRegressor

Strengths:

- Often efficient on medium-sized tabular data.
- Captures nonlinear relationships and interactions.
- Works naturally with the numerical lag, rolling, calendar, and historical-statistic features.
- Usually smaller and faster to iterate than a large forest.

Risks:

- Categorical values require an explicit training-fitted encoding.
- Encoded identifiers should not be interpreted as ordered quantities.
- Feature importance needs a separate explainability method.

### Initial selection

The first ML candidate will be **HistGradientBoostingRegressor**. The dataset has 172,800 rows, and the initial feature set is dominated by numeric historical and calendar features. A boosting model offers a practical balance of runtime, nonlinear modeling ability, reproducibility, and a manageable serialized artifact.

This is a design choice, not a claim that it will outperform either naive baseline. Random Forest remains a planned comparison candidate if time and memory allow. The final choice must be based on validation results, never on the test set.

## Initial model feature contract

The first model should use only features whose availability has been approved:

- `day_of_week`
- `day_of_month`
- `month`
- `is_weekend`
- `dow_sin`
- `dow_cos`
- `entity_lag_1_units`
- `entity_lag_7_units`
- `entity_lag_14_units`
- `entity_roll_mean_7`
- `entity_roll_mean_14`
- `entity_historical_mean_units`
- `entity_historical_count`
- `product_prior_mean_units`
- `product_prior_count`
- `category_prior_mean_units`
- `category_prior_count`
- `historical_sales_fallback`

The fields below remain excluded:

- `units_sold`, the target
- `revenue`, which contains the target through its calculation
- `demand_index`, until construction and timing are verified
- `stockout_flag`, if it is known only after the sales interval
- Price, promotion, and inventory fields unless their pre-decision availability is confirmed

Identifiers and contextual categories may be retained for grouping and segment reporting, but they are not automatically model features. Any addition must be recorded as a separate experiment decision.

## Target handling and missing history

- Keep the original row-level `units_sold` as the target.
- Do not aggregate the target by product-day.
- Do not use the current target to generate its own predictors.
- Historical missing values remain distinguishable from a genuine zero sale.
- Numeric historical features may use an approved training-fitted imputation strategy if the selected estimator requires complete input. Add missing-history indicator columns or preserve the existing count fields so missing history is not confused with zero sales.
- The imputation rule must be fitted on training data only and applied unchanged to validation and test.

## Categorical encoding

Any categorical model feature must use a transformer fitted on training rows only. Unseen validation/test categories map to an explicit `__UNKNOWN__` level. No category levels may be learned from validation or test targets.

Product, region, and channel are primarily entity identifiers in this design. Their inclusion requires a documented encoding choice because arbitrary numeric ordering would be misleading. The first model experiment should prioritize the approved numeric historical features and calendar features, with identifiers retained for grouping and audit unless a separate encoding decision is approved.

## Reproducibility

Record for every run:

- Source path and cryptographic dataset hash
- Exact split dates
- Feature list and feature schema hash
- History mode and fallback policy
- Preprocessing and encoder configuration
- Model class and hyperparameters
- Fixed random seed where the estimator uses randomness
- Python, pandas, NumPy, and scikit-learn versions
- Code revision and experiment identifier
- Model artifact checksum
- Training row count and validation row count

No result may overwrite an earlier experiment record.

## Limitations

The target is observed sales, not guaranteed unconstrained demand. Stockouts may censor demand. No cost, margin, or inventory opportunity-cost fields are available, so the model cannot directly optimize profit. Promotion fields are observational and cannot support causal lift claims without an appropriate design. These limitations must be stated with every baseline or model result.
