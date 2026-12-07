# Business Problem

## Primary user
Retail pricing or merchandising analyst working with product, channel, and promotion decisions.

## Decision challenge
The user needs evidence for how price and promotions relate to observed sales, revenue, and stockout-affected sales, while distinguishing association from causal impact. The dataset contains 172,800 product-context observations over 90 consecutive dates and 640 products.

## ML solution
Build a supervised observed-sales prediction workflow only after data availability and leakage checks. Use the model to compare controlled scenarios, not to automate prices. Attach data, feature, and model versions to every result.

## Recommended target
Recommend `units_sold` as the primary target because it is directly present and operationally interpretable. It should be described as observed sales unless stockout censoring is resolved. Revenue is secondary because it is exactly `current_price * units_sold` for all records and therefore is not an independent demand target. BOGO and other promotion semantics must still be confirmed.

## Verified evidence
The full dataset has no missing values or duplicate rows. Descriptive Pearson correlations are -0.0367 for current price versus units sold, 0.2542 for discount versus units sold, and 0.5699 for demand index versus units sold. These are not causal effects. Stockout rows have higher mean observed units than non-stockout rows, but stockouts may be consequences of strong demand and may censor unconstrained demand.

## Supportability
The dataset supports descriptive price and promotion analysis and may support future observed-sales forecasting. It does not yet prove that `demand_index` is available at prediction time or that observed units represent unconstrained demand during stockouts.

## Limitations
Observational data cannot by itself prove incremental promotion lift. Confounding, promotion selection, stockouts, repeated entities, and possible post-outcome variables must be handled explicitly.

## Unresolved questions
Confirm demand-index provenance, price/promotion timing, stockout timing, inventory censoring, BOGO unit definition, and dataset provenance/licence.
