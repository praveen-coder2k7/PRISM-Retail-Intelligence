# Sources and Attributions

## Project-provided sources

1. `data/retail_pricing_demand_100k.csv`
   - Role: sole dataset for the planned retail analysis.
   - Verified evidence: 172,800 records, 17 fields, 90 dates, 1,920 observations per date, 640 products, zero missing values, zero exact duplicate rows, and revenue consistent with `current_price * units_sold` for all rows.
   - Use: schema, observed-record evidence, and dataset-specific descriptive statistics.
   - Licence/provenance: not stated in the file itself and must be confirmed with the data owner before release or publication.

2. `references/capstone_evaluation.pdf`
   - Title: *Capstone Challenge Brief: Machine Learning Capstone Programme*.
   - Version: 1.2, October 2026.
   - Role: source for G1/G2/G3 milestones, 12 criteria, scoring, deductions, and plagiarism requirements.

3. `SKILL_UTILIZATION_PLAN.md` and `PROJECT_DEVELOPMENT_ROADMAP.md`
   - Role: project process and staged-delivery constraints created for this workspace.

## Dataset-specific analytical record

The Step 1 evidence was calculated directly from the complete CSV, not from a sample. Documented decisions include the January 1–March 4 training period, March 5–March 18 validation period, March 19–March 31 testing period, a history-only naive baseline, and the provisional use of `units_sold` as observed sales rather than guaranteed unconstrained demand.

## Originality and academic integrity policy

- Business framing, calculations, feature definitions, code, tests, documentation, and UI copy must be written specifically for this project.
- Do not copy implementations, notebooks, datasets, reports, or wording from Kaggle, GitHub, blogs, classmates, or other projects.
- If an external source is consulted, record its URL, title, author/organization, access date, and exactly what concept or material it informed.
- External libraries remain dependencies, not authorship. Follow their licenses and retain required notices.
- AI assistance was used for planning, evidence organization, document drafting, and consistency review in this workspace. All claims must be checked against the source files, and AI-generated material must not be represented as independent authorship. Course or mentor disclosure rules take precedence.
- Every experiment must record data version/hash, code revision, configuration, environment, split, seed, metrics, and limitations.
- Never fabricate data, results, citations, evaluation scores, or business impact.

## Pending attribution and business checks

- Confirm dataset owner and licence.
- Confirm whether the capstone brief permits public repository publication.
- Add exact references for any statistical, ML, SHAP, or pricing methodology used during implementation.
- Confirm the construction and timing of `demand_index`, price/promotion timing, stockout timing, inventory censoring, and BOGO unit semantics.
