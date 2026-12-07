# Intelligent Pricing & Promotion Effectiveness System Development Roadmap

## Purpose

Build a professional retail-intelligence web application that helps authorized users analyze historical pricing and promotions, estimate their effectiveness, generate model-backed pricing insights, and inspect explanations. The planned stack is React + Vite + Tailwind CSS + Recharts on the frontend, FastAPI + SQLite + Joblib on the backend, and pandas, NumPy, scikit-learn, and SHAP for analytics and explainability.

This roadmap intentionally contains no fabricated data assumptions, model scores, or product promises. Each analytical capability is gated by the availability, quality, and governance status of real retail data.

## Stage 0: Business discovery and approved design

### Objectives

- Define target users, core decisions, business vocabulary, and success criteria.
- Identify data owners, permitted data fields, cadence, quality, and retention constraints.
- Decide whether the first release supports descriptive analytics, predictive recommendations, causal promotion measurement, or a clearly limited subset.
- Establish non-goals, approval boundaries, human-review requirements, and initial deployment context.

### Key decisions required

1. Product grain: SKU-store-day, SKU-region-week, basket/order line, or another approved unit.
2. Decision horizon: retrospective reporting, next-period recommendation, or both.
3. Promotion types: percent-off, fixed discount, bundles, coupons, displays, loyalty offers, and combinations.
4. Target outcomes: units, revenue, margin, conversion, stockout-adjusted demand, incremental profit, or a defined combination.
5. Data availability: prices, costs, promotions, product/store hierarchies, inventory/stockouts, calendar/holidays, competitor signals, and sales history.
6. Governance: customer data, access controls, audit needs, model approval process, and record retention.

### Deliverables

- Approved design/specification document.
- Glossary for price, base price, discount, promotion, uplift, cannibalization, margin, incrementality, and recommendation.
- Data inventory and data-quality acceptance criteria.
- Measurable release acceptance criteria.

### Exit gate

The user approves the design document. Only then create the implementation plan.

## Stage 1: Architecture, repository, and delivery plan

### Objectives

- Define separate bounded modules for frontend, backend, data/ML, tests, documentation, and operational configuration.
- Establish package/dependency policy and development/test commands.
- Define API boundaries, database schema ownership, model-artifact versioning, and configuration strategy.

### Proposed modular structure

```text
frontend/                 React + Vite application
backend/                  FastAPI application
  app/
    api/                  routers and request/response schemas
    services/             use-case orchestration
    repositories/         SQLite access and transactions
    domain/               pricing/promotion business logic
    models/               persistence models and migrations
    settings/             typed configuration
ml/                       reproducible data and ML packages
  data/                   readers, schema validation, data contracts
  features/               pure, versioned feature transforms
  training/               split strategy, tuning, evaluation
  inference/              prediction and artifact compatibility
  explainability/         SHAP adapters and explanation validation
tests/                    unit, integration, contract, e2e, and ML tests
docs/                     architecture, data dictionary, model cards, runbooks
```

### Deliverables

- Approved implementation plan with file-level responsibilities and TDD tasks.
- Dependency rationale. No package is added without a concrete use.
- Initial architecture decision records for data grain, artifact format, database access, and model-serving boundary.

### Exit gate

Approved plan, isolated workspace decision, and baseline project checks.

## Stage 2: Foundations and engineering controls

### Objectives

- Establish formatting, linting, type checking, testing, local configuration, and documentation conventions.
- Create test fixtures that are clearly labelled and used only for controlled automated tests, not reported as business evidence.
- Build a minimal application skeleton only after tests and plan tasks define it.

### Deliverables

- Python and TypeScript quality commands.
- Test runners and coverage/reporting policy.
- Environment-variable based configuration with an example file that contains no secrets.
- SQLite lifecycle and migration strategy.
- Standard error envelope and logging/audit conventions.

### Exit gate

Fresh baseline lint, type, test, and build commands have recorded output.

## Stage 3: Data contracts, ingestion, and data quality

### Objectives

- Define canonical schemas for sales, price history, promotion events, product/store dimensions, cost, inventory, and calendars based on actual sources.
- Validate data at ingestion boundaries before persistence or model use.
- Create traceable data provenance and quality reporting.

### Work items

1. Data dictionary with field meaning, type, source, granularity, nullability, and known caveats.
2. Schema validators for file/API ingestion.
3. Duplicate, missingness, range, referential-integrity, timestamp, and currency/unit consistency checks.
4. Immutable source identifiers and ingestion-run metadata.
5. Controlled error reporting that explains rejected rows without exposing protected values.
6. SQLite repository and transaction tests.

### Exit gate

A real approved sample passes documented data-quality checks, and invalid records produce tested actionable errors.

## Stage 4: Descriptive pricing and promotion analytics

### Objectives

- Deliver trustworthy descriptive metrics before predictive recommendations.
- Ensure a user can trace each reported number to its inputs and definitions.

### Initial analytics candidates

- Historical price and discount timelines.
- Sales, revenue, gross-margin, and units trends.
- Promotion coverage and realized performance by product, store, category, and period.
- Pre/post descriptive comparisons with clear caveats that they are not causal estimates.
- Inventory and stockout annotations where available.

### UI deliverables

- Dashboard information architecture and responsive navigation.
- Filter state for valid business dimensions and date ranges.
- Accessible tables, chart summaries, legends/tooltips, keyboard operation, loading/error/empty states, and non-color-only signals.
- Recharts visualizations with data-quality notices where appropriate.

### Exit gate

Metrics have documented definitions, API contract tests, backend calculation tests, UI behavior tests, and user-flow verification.

## Stage 5: Feature engineering and training dataset construction

### Objectives

- Build a leakage-resistant, versioned feature pipeline that is consistent between training and inference.
- Keep feature derivation separate from API/UI business logic.

### Work items

1. Define target variables and prediction horizon from approved business problem.
2. Build time-aware and entity-aware split strategy. Avoid random splitting when it leaks future or repeated SKU/store information.
3. Generate candidate features only from information available at decision time.
4. Track feature names, order, dtypes, defaults, transformations, and source lineage.
5. Test feature transformations for determinism, invalid values, missing-data behavior, and training-serving parity.
6. Document known confounders, missing variables, and unsupported decision contexts.

### Exit gate

Feature pipeline produces a reproducible training dataset with documented split criteria and passed leakage/parity tests.

## Stage 6: ML baseline, evaluation, and model selection

### Objectives

- Establish a transparent baseline before more complex models.
- Make model choice through recorded, real evaluation evidence.

### Work items

1. Define naive and business baselines appropriate to the use case.
2. Train scikit-learn candidates with deterministic configuration where possible.
3. Evaluate on untouched holdout data selected in Stage 5.
4. Report error distributions and relevant slices such as category, store format, season, discount band, and data completeness.
5. Measure business-aligned consequences and uncertainty where feasible. Do not infer causal promotion uplift from predictive accuracy alone.
6. Serialize selected artifacts with Joblib alongside metadata: model version, code version, feature schema/version, training data IDs, split definition, package versions, and evaluation report path.
7. Create a model card that documents purpose, data, limitations, metrics, intended use, and out-of-scope use.

### Exit gate

The model passes defined acceptance criteria against real recorded evaluation output. If it does not, the system remains descriptive rather than exposing unsupported recommendations.

## Stage 7: Promotion-effect methodology

### Objectives

- Separate descriptive promotion performance from causal or incremental-effect claims.
- Select methodology based on data design, not desired marketing conclusions.

### Decision paths

- **Randomized experimentation available:** define treatment/control, assignment checks, guardrails, and analysis plan.
- **Quasi-experimental data available:** assess assumptions for matched controls, difference-in-differences, interrupted time series, or other approved methodology.
- **Only observational history available:** present descriptive associations and confounding limitations. Do not label results incremental uplift without defensible identification.

### Deliverables

- Methodology specification with assumptions and falsification checks.
- Promotion-effect report template separating observed correlation from supported causal claims.
- Tests for cohort/filter definitions and calculation consistency.

### Exit gate

Stakeholders approve language and limitations for promotion-effect reporting.

## Stage 8: Inference, explainability, and API integration

### Objectives

- Serve validated analytics and model outputs through versioned FastAPI contracts.
- Provide SHAP explanations that correspond exactly to the prediction artifact and feature pipeline.

### Work items

1. Implement API request validation, domain authorization boundaries if applicable, error semantics, pagination/filter limits, and transactions.
2. Load model artifacts only after compatibility validation against expected feature schema and metadata.
3. Test inference for normal, boundary, missing-data, incompatible-artifact, and unavailable-model cases.
4. Implement SHAP adapters after model selection. Verify explanation feature ordering, background dataset policy, artifact version, and output alignment.
5. Present explanation content as drivers and limitations, not as causal proof.
6. Record model/artifact ID with every prediction and explanation response.

### Exit gate

End-to-end test confirms that a validated request produces traceable response data and, where enabled, a correctly aligned explanation.

## Stage 9: Decision-support frontend

### Objectives

- Convert validated API outputs into clear decision support, not opaque automation.
- Enable users to explore assumptions, evidence, and uncertainty.

### Core screens

1. Overview dashboard: trends, recent activity, data-quality status, and actionable alerts.
2. Pricing analysis: historical price/demand/margin context and segmentation filters.
3. Promotion effectiveness: period comparison, methodology label, assumptions, observed results, and limitations.
4. Recommendation detail: predicted outcome, guardrails, expected range if supported, artifact version, and explanation.
5. Data quality/import status: ingestion history, validation outcomes, and corrective guidance.
6. Audit/history view: decision, user, time, model/data version, and outcome tracking where approved.

### UX requirements

- Accessible keyboard and focus behavior.
- Minimum contrast and non-color-only charts/statuses.
- Clear loading, empty, failure, and stale-data states.
- Responsive layouts that preserve analytical readability.
- Explainability and caveat content adjacent to recommendations.

### Exit gate

Representative user flows pass end-to-end tests and accessibility review.

## Stage 10: Security, performance, operations, and release readiness

### Objectives

- Demonstrate that the system is safe enough for its intended environment and operationally understandable.

### Work items

1. Threat model covering input validation, data access, secrets, log handling, artifact loading, CSV/file ingestion, and SQLite locking/concurrency limits.
2. Dependency review and minimal dependency policy.
3. Performance budgets for key API endpoints, chart data volumes, and model/explanation generation.
4. Backup/recovery and database migration runbook.
5. Observability plan: structured logs, error reporting, run IDs, model version visibility, and health endpoints as appropriate.
6. Full repository quality audit, fresh test/build evidence, security checks, model-evaluation review, and documentation review.

### Release gate

- No unresolved critical or important review findings.
- Fresh automated test, type, lint, build, and representative end-to-end evidence.
- Real evaluation artifacts reviewed and attached to the release decision.
- Model card, data dictionary, API documentation, user guidance, and operations runbook available.
- User selects branch integration approach after review.

## Stage 11: Post-release monitoring and iteration

### Objectives

- Monitor quality without silently changing decision behavior.
- Make updates auditable and reversible.

### Work items

- Monitor data drift, schema changes, missingness, model error when outcomes become available, and promotion-methodology assumption failures.
- Track recommendation adoption and realized outcomes with clear attribution limits.
- Retrain only through documented data, evaluation, approval, artifact-version, and rollback procedures.
- Refresh architecture/domain knowledge graphs and onboarding material as the codebase matures.
- Periodically audit security, performance, technical debt, and unused complexity.

## Cross-cutting definitions of done

Every completed feature or model increment must include:

1. A clear user/business problem and non-goals.
2. Validated input/output contracts and meaningful error behavior.
3. Tests written before implementation for new behavior, with observed red-green evidence.
4. No hardcoded local paths or secret values.
5. Data and model claims grounded in real recorded evidence.
6. Reproducibility metadata for analytics/model outputs where applicable.
7. Accessibility and responsive behavior for UI changes.
8. Code review and fresh verification output before completion claims.
9. Documentation updates for changed user-facing behavior, data contracts, model behavior, or operations.

## Proposed sequence for the first approved implementation plan

1. Project foundation and quality tooling.
2. Canonical data contracts and ingestion validation.
3. SQLite persistence and tested FastAPI health/import APIs.
4. Descriptive pricing/promotion analytics API.
5. React dashboard shell, filters, tables, and initial validated charts.
6. Feature pipeline and real-data baseline evaluation.
7. Recommendation/inference endpoint and artifact governance.
8. SHAP explanation integration.
9. Promotion-effect methodology implementation only when suitable data and approved assumptions exist.
10. Security/performance/release hardening.
