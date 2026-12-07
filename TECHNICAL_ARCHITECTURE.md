# Technical Architecture

## Proposed stack
React + Vite, Tailwind CSS, Recharts, FastAPI, pandas, NumPy, scikit-learn, SHAP, SQLite, and Joblib are suitable for a small reproducible capstone MVP. They support separation between UI, API, data processing, model artifacts, and local persistence.

## Verified data contract
The source contains 172,800 records, 17 fields, 90 consecutive dates, 1,920 rows per date, and 640 products. All fields are non-null and there are zero exact duplicate rows. The ingestion layer must validate semantic types, numeric ranges, categorical domains, date continuity, and revenue consistency with `current_price * units_sold`.

## Boundaries
- Frontend: accessible dashboards, filters, charts, tables, explanations, and explicit caveats.
- FastAPI: validated contracts, orchestration, error responses, health/status, and inference endpoints.
- Domain/services: pricing and promotion calculations in one shared location.
- Data layer: schema validation, ingestion metadata, SQLite repositories, and transactions.
- ML layer: feature pipeline, chronological split, history-only baseline, candidate models, evaluation, and artifact metadata.
- Explainability: SHAP adapter bound to model and feature schema versions.
- Storage: SQLite for metadata/results; Joblib for versioned trusted model artifacts. Artifacts require compatibility checks.

## Feature availability and leakage gates
Product/context and date-derived features are safe only when known before the decision. Base/current price, discount, promotion, and inventory are conditional on whether they are planned or retrospective. `stockout_flag` may be post-outcome and censor observed sales. `demand_index` is excluded until its construction and timing are confirmed. `units_sold` and `revenue` are post-outcome and cannot be same-row inputs.

## Validation decisions
Use training January 1–March 4, validation March 5–March 18, and testing March 19–March 31, 2026. Repeated products require time-aware feature generation. The naive baseline must use history only and share the same split. No random split should be used for the future-forecasting claim.

## Risks and decisions
1. SQLite is appropriate for a local or low-concurrency MVP, but write contention and multi-process deployment must be tested.
2. Joblib artifacts need trusted-file handling and version metadata. Never load untrusted serialized objects.
3. Recharts needs accessible summaries and tables because charts alone are insufficient.
4. Stockouts can censor target demand; the treatment rule must be documented before evaluation.
5. Revenue and BOGO semantics need validation before financial impact calculations.
6. Causal promotion effectiveness is a methodology problem, not solved by predictive modelling alone.
7. FastAPI inputs require bounds, allowed dimensions, pagination, and clear errors.

## Reproducibility
Pin environments, record source hashes, split definitions, random seeds, feature schema, code revision, artifact version, evaluation output, and README commands. Keep paths project-relative or configuration-driven. Preserve dataset-specific evidence and AI-assistance disclosure.

## Maintainability
Separate pure feature transforms from API code. Avoid duplicated business calculations. Add unit, contract, integration, ML parity, artifact compatibility, and end-to-end tests before claiming release readiness.
