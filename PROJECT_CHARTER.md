# Project Charter

## Evidence basis
- Dataset: `data/retail_pricing_demand_100k.csv`, fully audited with 172,800 records, 17 fields, 90 dates from 2026-01-01 through 2026-03-31, 1,920 rows per date, 640 products, zero missing values, and zero exact duplicate rows.
- Capstone brief: `references/capstone_evaluation.pdf`, one readable page, Version 1.2, October 2026.
- Prior constraints: discovery and planning remain separate from model training and application development.

## User and decision
Primary user: a retail pricing or merchandising analyst. The decision is which price or promotion scenario deserves review for a product and selling context, using historical evidence and clearly stated limitations.

## Problem
Retail teams need to understand how price and promotion relate to observed sales and revenue. Observed units sold are not automatically unconstrained demand because stockouts may censor sales. The data shows descriptive associations, not causal promotion lift.

## Proposed solution
A reproducible decision-support product that first validates data and prediction-time availability, then supports observed-sales prediction and scenario analysis only after leakage, stockout, and holdout checks pass. `units_sold` remains the proposed primary target. Explanations must be tied to the exact model artifact and feature schema.

## Scope
- Full data quality and profiling evidence.
- Price, discount, promotion, observed-sales, revenue, and stockout analysis.
- Demand/observed-sales prediction using the approved chronological split.
- Price/promotion scenario analysis with explicit availability and causal limitations.
- Model and local/global explanation views after model approval.
- Evidence-backed KPI and impact reporting.

## Out of scope
- Autonomous price changes.
- Causal promotion claims without experimental or defensible quasi-experimental identification.
- Customer-level personalization without separately governed data.
- Fabricated performance, impact, or financial savings.

## Validation decision
Training: January 1–March 4, 2026. Validation: March 5–March 18, 2026. Testing: March 19–March 31, 2026. A history-only naive baseline must be scored on the same chronological design before any ML comparison. Random splitting is not appropriate for the intended future-use case because products repeat across dates.

## Gates and integrity
G1 requires a signed charter, baseline and numeric target agreed with the mentor, metrics, roles, data access, and sprint plan. G2 requires EDA, quality report, reproducible pipeline, validation strategy, and scored baselines. G3 requires holdout results, working MVP, impact estimate, documentation, demo, and pitch.

All implementation and prose must be project-specific. External methods, documentation, and code patterns require attribution. AI assistance must be disclosed. No copied Kaggle, GitHub, or AI-generated implementation may be presented as original.

## Unresolved business assumptions
Confirm the construction and timing of `demand_index`; whether price, discount, and promotion fields are known before the prediction decision; stockout timing and censoring; BOGO unit semantics; and dataset ownership/licence.
