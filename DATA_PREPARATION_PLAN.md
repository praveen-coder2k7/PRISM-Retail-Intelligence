# Data Preparation Plan

## Purpose and scope

This is the design for preparing `data/retail_pricing_demand_100k.csv` for observed-sales prediction. It does not train a model or create application code.

Verified source facts: 172,800 rows, 17 columns, 90 dates from 2026-01-01 through 2026-03-31, 1,920 rows per date, 640 products, zero missing values, and zero exact duplicate rows.

## Loading and schema validation

1. Load the CSV from a project-relative path, never from a machine-specific absolute path.
2. Verify the exact 17-column schema and reject unexpected or missing columns.
3. Parse `date` as a calendar date.
4. Parse the nine numeric fields as numeric: `base_price`, `current_price`, `price_change_pct`, `discount_pct`, `units_sold`, `revenue`, `inventory_level`, `stockout_flag`, and `demand_index`.
5. Treat product, category, brand, region, channel, season, and promotion type as categorical fields.
6. Record row count, source hash, schema version, load timestamp, and validation results.

## Validation rules

| Check | Rule | Handling |
|---|---|---|
| Dates | Parse successfully; remain within the verified range; no unexpected gaps | Fail validation and investigate |
| Numeric parsing | All expected numeric fields parse successfully | Reject invalid rows for investigation; do not silently coerce |
| Prices | Non-negative; `current_price` should not exceed the verified domain without review | Investigate and quarantine only if invalid |
| Discounts | 0 to 100 percent; observed domain is 0 to 50 | Investigate values outside the business domain |
| Price change | Validate against the documented business definition; observed range is -50.03 to 0 | Do not assume the formula until confirmed |
| Units | Non-negative observed units; observed range is 0 to 69 | Negative values are invalid; high values are investigated, not automatically removed |
| Revenue | Non-negative and consistent with `current_price * units_sold` within documented tolerance | Reconcile or quarantine mismatches |
| Inventory | Non-negative; observed range is 0 to 646 | Investigate negative values |
| Stockout flag | Binary 0 or 1 | Reject other values |
| Categories | Values must be in the source domain or be explicitly approved as a new domain value | Fail closed for unexpected values |
| Duplicates | Detect exact duplicate rows and repeated product-date-context keys | Exact duplicates are rejected; legitimate repeated observations require business review |

## Invalid records and outliers

A parsing or domain violation should be logged with row identifiers and reason. It should not be silently repaired. A separate quarantine output may be designed later, but the original CSV must remain unchanged.

Statistical outliers use Tukey's 1.5 x IQR rule. Outliers are not automatically removed because high sales, revenue, inventory, or demand-index values may be real business events. Retain a record when values pass domain validation and are plausible. Investigate values that conflict with business rules, revenue arithmetic, timestamps, or source definitions. Exclude only an independently confirmed invalid record, and record the reason before any model experiment.

## Leakage and preparation policy

The target is `units_sold`, interpreted as observed sales. `revenue` is not an input because it is calculated from current price and units sold. `demand_index` is excluded until its construction and timing are confirmed. `stockout_flag` is not an ordinary feature unless it is known before the forecast interval. Price, discount, promotion, and inventory fields are usable only when they represent information available before the decision.

## Split-aware preparation

Use the fixed dates: training 2026-01-01 to 2026-03-04, validation 2026-03-05 to 2026-03-18, and testing 2026-03-19 to 2026-03-31. Fit learned preprocessing, category mappings, imputers, scalers, and historical aggregates using training information only. Validation and test rows may use genuinely available history before their dates, but never their own or future target values.

## Quality gates before modelling

The preparation design is approved only when schema, date, numeric, category, duplicate, revenue, feature-availability, and split checks pass; unresolved business questions are recorded; and the resulting dataset version is hashed. No scores or model results belong in this document until experiments occur.
