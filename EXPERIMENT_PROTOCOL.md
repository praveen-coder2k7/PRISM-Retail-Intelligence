# Experiment Protocol

## Purpose

This document defines how future experiments will compare a history-only baseline and ML models for forecasting future observed sales of known products. It records a protocol, not results. No model has been trained and no score is claimed.

## Fixed data design

Use the verified chronological split:

- Training: 2026-01-01 to 2026-03-04
- Validation: 2026-03-05 to 2026-03-18
- Testing: 2026-03-19 to 2026-03-31

Random splitting is inappropriate because it allows later observations of repeated products to influence earlier periods and does not represent the proposed future-use case. The evaluation is forecasting for known products, not unseen-product generalization. A separate cold-start experiment would require a separate design and must not be mixed into this result.

The test period must remain untouched while choices are made. Use training for fitting and initial development, validation for model and feature decisions, and test once for final reporting after the protocol is locked.

## History-only feature generation

Sort observations by product and date. A lag uses only the latest earlier observation. A rolling average uses a backward-looking window that ends before the prediction row. For a validation date, earlier training observations and earlier validation observations may be used if they would genuinely have existed at that time. For a test date, earlier training and validation history may be used, but no current or later test target may influence a feature.

The first observation of a product has no product history. Use a missing-history indicator and a predeclared fallback: a product-group historical mean based only on available earlier information. If no earlier group history exists, use a training-period prior or global training mean. Never use future rows to fill that gap.

## Naive baseline

The baseline should be implemented and scored before ML models:

1. Primary baseline: previous-period product sales when available.
2. Secondary baseline: recent product rolling mean, such as the previous three or seven observations.
3. Fallback: product-group historical mean, using category or another approved context group.
4. Initial-history fallback: a predeclared training prior or global training mean when no product or group history exists.

Every fallback must be selected from information available before the prediction date. The same rows, target definition, exclusions, and metrics must be used for the baseline and ML models.

## Metrics

- **MAE**: average absolute error in units. It is easy to explain as the typical size of the miss.
- **RMSE**: similar to MAE but penalizes large errors more strongly. It highlights costly large misses.
- **WAPE**: total absolute error divided by total actual units, expressed as a percentage. It gives a portfolio-scale error view, but zero or near-zero total demand requires an explicit policy.
- **R²**: proportion of target variation explained relative to a constant baseline. It is supplementary and must not replace business-unit error measures.

Report all four metrics for training diagnostics where appropriate, validation, and the final test set. Do not treat training metrics as evidence of generalization. Model selection must use validation results and the final test result must be reported once after the test set is frozen.

## Segment evaluation

Report validation and test metrics overall and, where sample size permits, by product, category, region, channel, and promotion type. Include segment record counts. Interpret small segments cautiously. Compare baseline and model errors within the same segment; do not claim a segment improvement from a different population or split.

Stockout status should be reported as a limitation or separate slice according to the approved stockout policy. `units_sold` remains observed sales, not guaranteed unconstrained demand.

## Leakage controls

Exclude `revenue` because it contains `units_sold`. Exclude `demand_index` until construction and timing are verified. Exclude same-period or post-period `stockout_flag` unless it is known before prediction. Use current price, price change, discount, promotion, and inventory only when their decision-time availability is documented. Reject future lags, centered windows, full-dataset target aggregates, and encodings fitted using validation or test targets.

## Reproducibility and versioning

Record:

- Source file path and cryptographic data hash.
- Exact split dates and timezone/date interpretation.
- Feature definitions, feature list, availability decisions, and missing-history rules.
- Preprocessing version and category-encoding policy.
- Model name, hyperparameters, random seed, and library versions.
- Code revision and experiment identifier.
- Baseline definition and fallback hierarchy.
- Stockout treatment and exclusions.
- Metric formulas, aggregation, zero-denominator policy for WAPE, and segment rules.
- Validation and test outputs, with no overwritten historical results.
- Limitations, unresolved business assumptions, and reviewer decisions.

Use fixed random seeds for algorithms with stochastic behavior. The naive baseline itself should be deterministic. Each experiment should be rerunnable from a clean environment using project-relative paths, a documented environment specification, and clear execution instructions. This phase intentionally does not create those scripts or train the models.

## Decision rules

Choose a model only after confirming no leakage, acceptable train/inference parity, sensible error slices, and a meaningful comparison against the naive baseline. Do not set a performance target or claim improvement until the baseline and model results have actually been measured. Preserve the untouched test set for the final locked comparison.

## Academic integrity

Design decisions are specific to this dataset and its verified limitations. External statistical or ML methods, libraries, and references must be attributed in `SOURCES_AND_ATTRIBUTIONS.md`. AI assistance must be disclosed according to institutional policy, and the student must understand and be able to explain every experiment and decision.
