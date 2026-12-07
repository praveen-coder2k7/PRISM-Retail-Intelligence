# KPI Definition

## Primary KPI
Primary target: `units_sold`, interpreted initially as observed units sold rather than guaranteed unconstrained demand.

Primary evaluation metrics:
- MAE: average absolute unit error, easy to explain in business units.
- RMSE: penalizes larger misses, useful when large misses are costly.
- WAPE: scale-normalized aggregate error for demand portfolios; define zero-denominator handling before use.
- R²: supplementary variance-explanation measure, not the business KPI alone.

No model performance target or business-impact result is invented in this discovery phase.

## Chronological baseline strategy
Use the fixed chronological design: training January 1–March 4, 2026; validation March 5–March 18, 2026; testing March 19–March 31, 2026. First establish a history-only naive comparator, such as a last-observed or product-context historical rule. It must not use future values, and it must be scored on the same split as every candidate model.

Repeated products across dates make random splitting inappropriate for future forecasting. Lag and rolling features must be generated within the time-aware workflow.

## Target and stockout policy
Before setting a numeric target, document whether stockout rows are retained, excluded, weighted, or treated as censored demand. Report observed-sales metrics separately where stockout status materially changes interpretation.

## Secondary business measures
Revenue is internally consistent with `current_price * units_sold` for all 172,800 records, but margin, costs, BOGO semantics, and promotion timing remain unverified. Impact estimates must state assumptions and wrong-call costs.

## Verification
Use a frozen chronological test set, record metric code and dataset hash, report overall and relevant slices, and retain the baseline output. Never report accuracy-only results or metrics from a leaked split. Do not use `demand_index`, `stockout_flag`, or retrospective price/promotion fields until prediction-time availability is established.
