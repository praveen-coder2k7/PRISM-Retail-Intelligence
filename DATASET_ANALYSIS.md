# Dataset Analysis

## Direct full-dataset evidence

Source: `data/retail_pricing_demand_100k.csv`. The complete file contains **172,800 records and 17 fields**. Dates cover **2026-01-01 through 2026-03-31**, with **90 distinct dates and exactly 1,920 observations per date**. There are **640 products** and **zero exact duplicate rows**.

The CSV parser reads fields as text. Semantic types are: `date` as date; `product_id`, `category`, `brand`, `region`, `channel`, `season`, and `promotion_type` as categorical; and the remaining nine fields as numeric.

## Verified schema and quality

There are **0 missing values in every column (0.00%)**. `promotion_type = None` is a recorded category, not a missing value.

| Field | Semantic type | Min | Max | Mean | Median | Std. dev. |
|---|---|---:|---:|---:|---:|---:|
| base_price | numeric | 8.55 | 449.74 | 221.3707 | 217.3250 | 125.6599 |
| current_price | numeric | 4.28 | 449.74 | 197.8284 | 188.9600 | 118.2937 |
| price_change_pct | numeric | -50.03 | 0.00 | -10.6580 | 0.0000 | 14.5595 |
| discount_pct | numeric | 0.00 | 50.00 | 10.6580 | 0.0000 | 14.5595 |
| units_sold | numeric | 0.00 | 69.00 | 14.1207 | 13.0000 | 8.3446 |
| revenue | numeric | 0.00 | 18,431.97 | 2,757.2957 | 2,023.8900 | 2,410.5205 |
| inventory_level | numeric | 0.00 | 646.00 | 265.2783 | 265.0000 | 85.3150 |
| stockout_flag | numeric/binary | 0.00 | 1.00 | 0.001325 | 0.00 | 0.0364 |
| demand_index | numeric | 0.00 | 365.08 | 117.4435 | 113.6400 | 33.5905 |

Standard deviations are sample standard deviations. Using Tukey's 1.5 x IQR rule, statistical outlier counts are: `base_price` 0, `current_price` 0, `price_change_pct` 211, `discount_pct` 0, `units_sold` 1,058, `revenue` 4,192, `inventory_level` 1,229, `stockout_flag` 229, and `demand_index` 4,180. These are statistical flags, not automatic data errors. The binary stockout count reflects the minority class.

## Cardinalities and promotion distribution

There are 8 categories, 33 brands, 6 regions, 3 channels, 2 seasons, 6 promotion types, and 640 products. Promotion counts are:

| Promotion type | Records | Percentage |
|---|---:|---:|
| None | 100,155 | 57.96% |
| Percentage Discount | 30,974 | 17.93% |
| Flash Sale | 13,911 | 8.05% |
| Clearance | 10,379 | 6.01% |
| Member Offer | 8,762 | 5.07% |
| Buy One Get One | 8,619 | 4.99% |

## Relationships and limitations

Pearson correlations over all records are descriptive, not causal: `current_price` vs `units_sold` **-0.0367**, `discount_pct` vs `units_sold` **0.2542**, and `demand_index` vs `units_sold` **0.5699**. Promotion-group mean units sold are: Clearance 18.2575, Buy One Get One 17.7429, Flash Sale 16.9027, Percentage Discount 15.5406, Member Offer 14.0548, and None 12.5606. These groups are confounded by product, time, channel, and pricing selection.

Stockout flag 0 has 172,571 rows, mean units 14.1156, median 13; flag 1 has 229 rows, mean units 17.9651, median 18. A stockout may follow strong demand and can censor observed sales, so these figures do not measure causal stockout impact or unconstrained demand.

Revenue is exactly consistent for all rows with `current_price * units_sold` using a 0.011 tolerance: **0 mismatches**. Additional correlations are revenue with current price 0.6426 and revenue with units sold 0.6373, which are expected from the formula.

## Prediction-time governance

Safe candidates are product/context fields and date-derived features known before the decision. Price, discount, promotion, and inventory fields are conditional on whether they are planned or observed before prediction. `stockout_flag` is potentially post-outcome. `demand_index` is potentially leakage until its definition and calculation timing are confirmed. `units_sold` and `revenue` are post-outcome fields.

## Chronological validation

The proposed split is: training **January 1–March 4, 2026**; validation **March 5–March 18, 2026**; testing **March 19–March 31, 2026**. Repeated products occur across time, so random splitting is unsuitable for future forecasting. A history-only naive baseline, such as a prior observation or product-context historical average, must be defined without future values and scored on the same split. No model has been trained.

## Unresolved questions

Confirm the construction and timing of `demand_index`; whether prices and promotions are planned or retrospective; stockout timing and censoring; BOGO unit semantics; and the dataset owner/licence. The dataset supports descriptive analysis and may support observed-sales forecasting, but it does not by itself prove unconstrained demand or causal promotion effectiveness.
