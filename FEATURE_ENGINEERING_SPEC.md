# Feature Engineering Specification

## Locked forecasting task

The approved task is **Task B: product-region-channel daily sales forecasting**. Each original CSV row is one prediction observation at the grain `date + product_id + region + channel`, with target `units_sold`. The data contains 172,800 original rows and no duplicate keys at this grain.

Product-day aggregation was rejected. Every product-date has three contextual observations, and product-date aggregation would sum sales across regions/channels while discarding channel, region, price, promotion, and inventory context. The implementation preserves every original row and does not sum targets across contexts.

The evaluation concerns known products and known product-region-channel entities repeated over time. It is not an unseen-product benchmark.

## Availability and leakage rules

A feature for date D may use only information known before D. Same-day `units_sold`, `revenue`, `demand_index`, and post-period `stockout_flag` are excluded from prediction features. Price, discount, promotion, inventory, season, and price-change fields remain source/context fields and are conditional until their business timing is confirmed. They are not automatically included as model features.

Category and brand are checked for consistency within each product-region-channel entity. Inconsistency is an error requiring investigation, not an arbitrary choice.

## Implemented feature contract

| Feature | Grain and formula | Source | Availability, leakage, and missing history |
|---|---|---|---|
| `day_of_week` | `date.dayofweek` | `date` | Known from the calendar; no target leakage |
| `day_of_month` | Calendar day number | `date` | Known from the calendar |
| `month` | Calendar month | `date` | Known from the calendar |
| `is_weekend` | 1 for Saturday/Sunday, else 0 | `date` | No invented holidays or events |
| `dow_sin`, `dow_cos` | `sin(2*pi*dow/7)`, `cos(2*pi*dow/7)` | `date` | Known from the calendar |
| `entity_lag_1_units` | Entity target at exact D-1 | `units_sold`, `product_id`, `region`, `channel`, `date` | Missing if exact date is absent; never a physical row shift |
| `entity_lag_7_units` | Entity target at exact D-7 | Same | Missing if exact date is absent |
| `entity_lag_14_units` | Entity target at exact D-14 | Same | Missing if exact date is absent |
| `entity_roll_mean_7` | Mean of entity values on D-7 through D-1 that actually exist | Same | Current date excluded; missing dates are not filled |
| `entity_roll_mean_14` | Mean of entity values on D-14 through D-1 that actually exist | Same | Current date excluded; missing dates are not filled |
| `entity_historical_mean_units` | Mean of all entity observations strictly before D | Same | NaN with no prior entity history |
| `entity_historical_count` | Count of entity observations strictly before D | Same | Zero for cold start |
| `product_prior_mean_units` | Mean of product observations strictly before D | `product_id`, `units_sold`, `date` | Product fallback; no same-day/future target |
| `product_prior_count` | Count of prior product observations | Same | Zero when unavailable |
| `category_prior_mean_units` | Mean of category observations strictly before D | `category`, `units_sold`, `date` | Category fallback; no same-day/future target |
| `category_prior_count` | Count of prior category observations | Same | Zero when unavailable |
| `historical_sales_fallback` | First available value in entity mean, product mean, category mean, then date-safe global prior | Historical targets only | Uses only prior information; can remain missing if no prior and no caller prior |

The exact entity key for all lag, rolling, and entity statistics is `(product_id, region, channel)`. Aggregation, where needed internally for duplicate inputs, is only within that exact key and date. Original rows are then retained.

## Incremental partition behavior

Approved partitions are training 2026-01-01 to 2026-03-04, validation 2026-03-05 to 2026-03-18, and test 2026-03-19 to 2026-03-31. The builder accepts earlier observed history and processes current dates in chronological order.

In `daily_rolling` mode, training rows use earlier training rows. The first validation date can use training history; later validation dates can use earlier validation actuals after those dates have completed. The first test date can use training and validation history; later test dates can use earlier test actuals under the same daily-availability assumption. A date is added to history only after its features are calculated.

In `full_horizon` mode, only the caller-supplied earlier history is used. Current validation/test targets are not added while producing the partition, so this mode represents a forecast where intermediate actual targets are unavailable.

`history_frame` must contain only dates before the current prediction frame. The `global_fallback` argument is an optional pre-period prior supplied by the caller. It is never computed from the current frame or from a complete future training partition. Incremental state computes global history from dates already observed, preventing future training targets from affecting earlier training rows.

## Excluded and conditional fields

- `units_sold`: target, never a prediction feature.
- `revenue`: directly calculated from current price and target, therefore leakage.
- `demand_index`: excluded until construction and prediction-time timing are verified.
- `stockout_flag`: excluded when known only after the sales interval; observed sales may be stockout-censored.
- `current_price`, `discount_pct`, `price_change_pct`, `promotion_type`, `inventory_level`, `base_price`, and `season`: retained as contextual source fields, conditional on documented pre-decision availability.
- Future lags, centered windows, full-dataset target aggregates, and target encodings using validation/test targets are excluded.

## Limitations and unresolved questions

The CSV does not prove whether price and promotion fields were planned before the prediction decision, or whether inventory and stockout fields were recorded before or after the sales interval. `units_sold` is observed sales, not necessarily unconstrained demand. The project must resolve these timing questions before approving conditional fields. No holidays or external promotional events are invented.

## Reproducibility and attribution

Feature definitions are project-specific and implemented without copying a student repository or complete online project. The implementation uses pandas and NumPy operations already selected in the project architecture. External methods and AI assistance remain disclosed in `SOURCES_AND_ATTRIBUTIONS.md` according to institutional policy.
