# Model Evaluation Plan

## Status and purpose

This is a design-only evaluation plan for the Intelligent Pricing & Promotion Effectiveness System. No models have been trained and no metrics have been calculated. The plan prevents premature test-set use and makes every comparison reproducible.

## Fixed evaluation design

| Partition | Dates | Use |
|---|---|---|
| Training | 2026-01-01 to 2026-03-04 | Build history, fit preprocessing, fit candidate models |
| Validation | 2026-03-05 to 2026-03-18 | Compare baselines and models, select settings |
| Test | 2026-03-19 to 2026-03-31 | One final evaluation after the design is frozen |

The prediction key is `date + product_id + region + channel`, and the target is the original row-level `units_sold`. Random row splitting is prohibited because the same entities repeat over time and random mixing would allow future-like observations into training.

## Processing protocol

1. Load and validate the source using the existing ingestion layer.
2. Preserve the original row-level records and prediction keys.
3. Split chronologically using the approved date boundaries.
4. Generate historical features with the approved entity key and exact calendar-date rules.
5. For training, use only earlier training observations for each row.
6. For validation, use training history and, in `daily_rolling` mode, earlier completed validation dates.
7. For test, use earlier eligible training and validation history and, in `daily_rolling` mode, earlier completed test dates.
8. Fit category encoders, imputers, and other learned transformations on training data only.
9. Apply the frozen transformations to validation and test without refitting.
10. Select model settings using validation only.
11. Freeze the experiment and evaluate test exactly once for final reporting.

A separate `full_horizon` run may be reported when intermediate actual targets are unavailable. It must not consume current validation or test targets while generating predictions. The saved first-model experiment used `daily_rolling`, so its validation metrics assume earlier completed validation-day actuals are available for later validation dates. They do not represent a fixed multi-day forecast issued before the validation window. These forecasting metrics do not establish causal promotion uplift or profit optimization.

## Comparators

Every candidate uses the same rows, target, split definitions, feature-availability decisions, and metric formulas.

| Comparator | Prediction rule | Required fallback |
|---|---|---|
| Previous-day entity | Exact entity target at D-1 | History-only fallback |
| Previous-week entity | Exact entity target at D-7 | History-only fallback |
| Cold-start rule | Entity, product, category, incremental global prior | Explicit pre-period prior only if documented |
| Initial ML candidate | HistGradientBoostingRegressor using approved numeric features | Training-fitted preprocessing |
| Optional comparison | RandomForestRegressor with an explicitly documented encoding | Training-fitted preprocessing |

No test result may be used to choose between models or feature sets.

## Feature and target policy

Initial approved ML columns are:

```text
day_of_week
day_of_month
month
is_weekend
dow_sin
dow_cos
entity_lag_1_units
entity_lag_7_units
entity_lag_14_units
entity_roll_mean_7
entity_roll_mean_14
entity_historical_mean_units
entity_historical_count
product_prior_mean_units
product_prior_count
category_prior_mean_units
category_prior_count
historical_sales_fallback
```

Excluded predictors:

- `units_sold`: target
- `revenue`: calculated using the target
- `demand_index`: timing and construction unresolved
- `stockout_flag`: potentially post-outcome
- Price, discount, price change, promotion, inventory, and season until pre-decision availability is confirmed

The target remains the original row-level `units_sold`. No product-day target aggregation is allowed.

## Missing-history policy

Missing lag or rolling values mean that the exact required history was unavailable. They must not be replaced with zero, because zero sales and no history are different conditions.

The planned handling is:

- Preserve missing values where the selected estimator supports them, or
- Fit a numeric imputation rule on training rows only, and
- Preserve count features and an explicit missing-history indicator where needed.

The imputation configuration must be recorded and applied unchanged to validation and test.

## Categorical policy

The initial model should use the approved numeric feature contract. If categorical identifiers or contexts are added, use an encoder fitted only on training rows. Unseen validation/test levels map to `__UNKNOWN__` rather than changing the fitted representation.

Avoid treating product IDs as naturally ordered numeric measurements. Any product, region, or channel encoding must be justified and recorded as an experiment decision.

## Metrics

For actual values `y` and predictions `p` over the same evaluation rows:

### MAE

```text
mean(abs(y - p))
```

This is the average absolute error in units sold.

### RMSE

```text
sqrt(mean((y - p)^2))
```

This gives extra weight to large misses.

### WAPE

```text
sum(abs(y - p)) / sum(abs(y)) * 100
```

If the denominator is zero, report WAPE as undefined rather than inventing a value. The implementation must document its zero-denominator policy.

### R²

```text
1 - sum((y - p)^2) / sum((y - mean(y))^2)
```

R² is supplementary. It must not replace unit-based business metrics.

Metrics must be computed on the same prediction rows for each comparator. Training metrics are diagnostics only. Validation metrics support selection. Test metrics are final holdout evidence.

## Segment evaluation

For validation and final test, report the same four metrics overall and, when sample size permits, by:

- Product
- Category
- Region
- Channel
- Promotion type
- Stockout flag as a limitation slice, not automatically as a predictor

Each segment report must include the number of rows and actual total units. Small segments must be labeled unstable. Segment comparisons must use the same population and split.

## Baseline comparison table

The results table should contain:

| Field | Description |
|---|---|
| Experiment ID | Stable run identifier |
| Method | Previous-day, previous-week, fallback, HGB, or RF |
| Feature schema | Exact ordered feature list/hash |
| History mode | `daily_rolling` or `full_horizon` |
| Partition | Training diagnostic, validation, or final test |
| Rows scored | Number of scored prediction rows |
| Missing predictions | Count and handling rule |
| MAE | Measured value |
| RMSE | Measured value |
| WAPE | Measured percentage or undefined policy |
| R² | Measured value |
| Stockout slice | Separate interpretation or metrics |
| Notes | Limitations, warnings, or exclusions |

Do not enter placeholders as if they were measurements.

## Leakage checklist

Before accepting any result, verify:

- No current or future target enters a predictor.
- Exact date lags do not use physical row positions.
- No validation/test labels fit an encoder, imputer, scaler, or aggregate.
- No random row split is used.
- Test is not used for model selection.
- Revenue, demand index, and post-period stockout flag are excluded.
- Price and promotion fields have an approved timing decision before inclusion.
- The target remains separate from the feature matrix.
- The row key remains unique and unchanged.

## Reproducibility records

Each experiment must retain:

- Dataset path and SHA-256 hash
- Source schema and feature-schema hash
- Split configuration and date interpretation
- History mode and fallback configuration
- Exact model and hyperparameters
- Preprocessing and category-level policy
- Random seed where applicable
- Python and library versions
- Code revision
- Training, validation, and test row counts
- Metric implementation version
- Artifact path and checksum
- Warnings and unresolved assumptions

Results must be stored as new immutable experiment records rather than overwriting earlier outputs.

## Responsible interpretation

Observed units sold may be censored by stockouts. No margin, cost, or profit data exists, so error metrics cannot be converted into a verified profit improvement. Promotions are observational, so differences between promotion groups are not causal lift estimates. Any scenario analysis must state these limitations.

This plan is specific to the supplied retail dataset and does not copy a complete external implementation. External library methods and AI assistance must remain disclosed in `SOURCES_AND_ATTRIBUTIONS.md` under the project's academic-integrity policy.
