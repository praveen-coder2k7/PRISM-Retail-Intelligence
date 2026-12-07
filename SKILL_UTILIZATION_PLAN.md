# Skill Utilization Plan

## 1. Scope and inspection record

This document is an inspection-and-planning artifact only. The target folder was empty at inspection time, so no application architecture, source code, model, dependency, or test setup has been created or modified.

The installed-skill inventory contains 40 skills. Their `SKILL.md` instructions were reviewed before this plan was written. The strategy below activates skills only when their stated trigger applies.

## 2. Installed skills inventory and assessed capability

| Skill | Actual capability, workflow, and limitation | Project relevance |
|---|---|---|
| `banner-design` | Creates multi-format banners through requirements, art direction, HTML/CSS composition, crop/contrast/safe-zone checks, and optional image export. It is not a full product UI workflow. | Optional, only for marketing hero or campaign assets. |
| `brainstorming` | Process gate for new work. Requires understanding intent, considering implementation approaches, a design document, approval, then `writing-plans` before product work. | Mandatory before product implementation planning. |
| `brand` | Defines brand voice and visual guidelines, validates assets, and can sync approved brand guidance to token artifacts. Its scripts may write project assets. | Optional after a brand direction is approved. |
| `design` | Router over brand, tokens, UI styling, visual assets, slides, icons, and corporate identity tools. It delegates specialized tasks rather than replacing them. | Optional umbrella entry point, but direct specialist skills are preferred. |
| `design-system` | Defines primitive, semantic, and component design tokens, component states, Tailwind integration, and token validation. Depends on `brand` and `ui-styling` for its intended integrated workflow. | Strongly relevant for a consistent dashboard UI. |
| `diagnosing-superpowers` | Evidence-based diagnosis of an agent session. Requires transcript citations and uses parallel analysts only when investigating a process failure. | Not for product development. Use only if the skill workflow itself needs investigation. |
| `dispatching-parallel-agents` | Splits three or more independent investigation or fix domains into isolated concurrent assignments, then integrates and verifies them. It is inappropriate for coupled tasks. | Relevant during independent test failures or separated implementation investigations. |
| `executing-plans` | Executes an approved implementation plan inline with a ledger, TDD cycle, commits, and one final independent review. | Relevant only after implementation approval if inline execution is selected. |
| `finishing-a-development-branch` | Requires green full tests, detects repository/worktree state, then presents merge, PR, or preserve options. It never chooses integration unilaterally. | Required when a development branch is ready to hand off. |
| `graphify` | Generates a persistent knowledge graph, audit trail, HTML visualization, JSON, and report for code, documents, and other media. It writes `graphify-out/`; use queries when a graph already exists. | Useful for large or mixed documentation/code bases, but not first choice for an empty project and not during this planning-only phase. |
| `gta6-clipper` | Discovers, transcribes, selects, and renders game-video shorts. It is domain-specific and has no retail intelligence use. | Not relevant. |
| `ponytail` | Enforces the smallest complete change, reuse over dependencies, trust-boundary validation, concise reporting, and explicit shortcut markers. Levels range from lite to ultra. | Relevant as a scope-control policy for all coding work. |
| `ponytail-audit` | Read-only whole-repository audit for concrete bugs, security, scalability, missing tests, performance, duplication, and unnecessary code. | Relevant at milestones and before release readiness. |
| `ponytail-debt` | Read-only ledger of `shortcut:` or legacy `ponytail:` comments and their upgrade triggers. | Relevant after development begins, if deliberate temporary constraints exist. |
| `ponytail-gain` | Displays published benchmark results for Ponytail. It does not measure this project. | Informational only. Do not use as project evidence. |
| `ponytail-help` | Displays the Ponytail command and level reference. | Informational only. |
| `ponytail-review` | Reviews a diff plus connected code for proven bugs, safety, load behavior, test gaps, speed, and needless complexity. Findings need concrete scenarios. | Strongly relevant for change and pull-request review. |
| `receiving-code-review` | Requires technical verification of feedback before action, clarification for ambiguous review, and reasoned pushback when feedback conflicts with codebase reality. | Relevant after external or teammate review feedback. |
| `requesting-code-review` | Dispatches an isolated reviewer after major work or before merge, using explicit requirement and commit context. | Strongly relevant after major tasks and before merge. |
| `reverse-engineer-anything` | Analyzes shipped binaries, packages, runtime behavior, or artifacts through REA. It explicitly excludes ordinary source-repository analysis. | Not relevant unless an external retail/pricing artifact must be analyzed legally and with approval. |
| `slides` | Produces strategic HTML slide decks with data visualizations and copywriting/layout guidance. | Optional for stakeholder demonstrations, not application development. |
| `subagent-driven-development` | Executes an approved plan with a fresh implementer and task reviewer per independent task, a ledger, and a final review. | Preferred implementation method for this multi-surface project when tasks are independent. |
| `systematic-debugging` | Requires root-cause evidence, pattern comparison, hypotheses, and verification before any fix. Applies to tests, builds, performance, and integrations. | Mandatory for defects and failing tests. |
| `test-driven-development` | Requires red-green-refactor. Production code follows a failing behavior test, minimal passing implementation, and regression checks. | Mandatory for backend, frontend, data-processing, and ML-pipeline behavior. |
| `ui-styling` | Implements accessible responsive UI with React, Tailwind, and optionally shadcn/Radix. Covers component patterns, themes, tables, forms, and dashboards. | Strongly relevant for React dashboard implementation. |
| `ui-ux-pro-max` | Searches local guidance for design systems, product styles, palettes, typography, accessibility, interaction, responsiveness, and chart choice. Requires targeted queries and prioritizes accessibility first. | Strongly relevant for UX, charts, data-dense retail workflows, and UI review. |
| `understand` | Builds a project knowledge graph in `.ua/` or legacy storage, with progress reporting, validation, optional update-on-commit, and optional LLM review. | Relevant once the repository has meaningful source structure. |
| `understand-chat` | Answers repository questions from the knowledge graph, checks graph freshness, and follows relevant node relationships. | Relevant after `understand` generates a current graph. |
| `understand-dashboard` | Launches the interactive knowledge graph dashboard and needs an existing knowledge graph plus installed dashboard runtime. | Optional for architecture review/onboarding. |
| `understand-diff` | Maps changed files through a current knowledge graph to identify affected components and architectural layers. | Relevant for pull-request impact analysis after graph creation. |
| `understand-domain` | Extracts business domains, flows, and process steps from source or an existing knowledge graph, then builds an interactive domain flow. | Strongly relevant after domain logic exists, especially for pricing/promotion workflows. |
| `understand-explain` | Produces a source-grounded explanation of one file, function, or module using a fresh graph plus source review. | Relevant for complex modules and maintenance. |
| `understand-figma` | Fetches a Figma file through its API using `FIGMA_TOKEN`, then builds a design knowledge graph. It requires Node 22+, pnpm 10+, outbound access, and must not persist the token. | Optional if a Figma design is supplied. |
| `understand-knowledge` | Builds a knowledge graph from a Karpathy-pattern LLM wiki. It is not a generic documentation tool. | Not relevant unless project documentation intentionally adopts that wiki pattern. |
| `understand-onboard` | Produces an onboarding guide from a current code knowledge graph. | Relevant once a stable multi-module project exists. |
| `using-git-worktrees` | Detects existing isolation, requests consent if needed, uses native worktree support first, then guarded Git fallback. | Relevant before approved implementation, not for this documentation-only change. |
| `using-superpowers` | Mandatory process router. Requires invoking an applicable skill before actions and invokes brainstorming before planning. | Active across the project lifecycle. |
| `verification-before-completion` | Requires fresh command evidence before claiming success, tests passing, build success, task completion, or merge readiness. | Mandatory quality gate for every completion claim. |
| `writing-plans` | Converts an approved design/specification into an implementation plan with file ownership, granular TDD tasks, checks, and commits. | Mandatory after the project design is approved. |
| `writing-skills` | Creates or modifies skills using a documentation-specific TDD process. It requires understanding TDD first. | Not relevant unless new reusable skills are intentionally authored. |

## 3. Skills selected for this project

### Core lifecycle

1. `using-superpowers` routes every task to the proper specialized workflow.
2. `brainstorming` establishes product intent, user roles, assumptions, non-goals, approaches, and design approval before implementation.
3. `writing-plans` translates the approved design into independently testable delivery tasks.
4. `using-git-worktrees` protects the current branch before feature work, subject to user consent and current workspace state.
5. `subagent-driven-development` is preferred for independent implementation units. `executing-plans` is the lower-overhead alternative for an explicitly chosen inline flow.
6. `test-driven-development`, `systematic-debugging`, and `verification-before-completion` are non-negotiable quality gates.
7. `requesting-code-review`, `ponytail-review`, `understand-diff`, and finally `finishing-a-development-branch` support integration.

### Design and frontend

- `ui-ux-pro-max` first for information architecture, accessibility requirements, chart selection, responsive behavior, data-entry ergonomics, and visual quality review.
- `design-system` for durable tokens and component states.
- `ui-styling` for React/Vite/Tailwind implementation consistent with those decisions.
- `brand` only after brand direction exists. It becomes the source of approved visual primitives before token generation.
- `understand-figma` only if a maintained Figma file is provided and prerequisites are satisfied.

### Architecture, domain, data, ML, and backend

No installed skill is specialized for Python, FastAPI, pandas, scikit-learn, SHAP, experiment tracking, retail-price elasticity, causal promotion measurement, or statistical validation. The project will therefore use explicit architecture and engineering deliverables, TDD, code review, and verification skills to govern these areas. `understand`, `understand-domain`, `understand-chat`, and `understand-explain` become valuable after enough code and domain rules exist.

## 4. Activation plan by phase

| Development phase | Activate | Purpose and handoff |
|---|---|---|
| 0. Product discovery | `using-superpowers`, `brainstorming` | Clarify business decisions, audience, data availability, explanation needs, approval thresholds, and privacy constraints. Produce an approved design document. |
| 1. Architecture and delivery plan | `writing-plans` | Define bounded modules, contracts, schemas, tests, dependency policy, acceptance criteria, and commit sequence. |
| 2. Workspace protection | `using-git-worktrees` | Create or confirm isolated worktree before code changes. |
| 3. UI foundations | `ui-ux-pro-max` → `design-system` → `ui-styling` | UX requirements drive token design, then React/Tailwind implementation. Avoid parallel ownership of the same token/component files. |
| 4. Backend, data, and ML increments | `test-driven-development`; `ponytail` for scope discipline | Implement one behavioral slice at a time: ingestion, validation, feature creation, modelling, inference, persistence, then APIs. |
| 5. Defect investigation | `systematic-debugging` | Establish reproducible root cause before edits. Use `dispatching-parallel-agents` only for genuinely independent failures. |
| 6. Knowledge and domain maintenance | `understand` then `understand-domain`, `understand-chat`, `understand-explain` | Produce architecture/domain maps once source has enough structure. Keep graph freshness checked. |
| 7. Per-task and milestone review | `requesting-code-review`, `ponytail-review`, `understand-diff` | Validate requirement compliance, regression risk, connected callers, safety, scale, and code size. |
| 8. Release candidate | `ponytail-audit`, `verification-before-completion` | Run targeted full-repository risk audit and fresh test/build/evaluation evidence. |
| 9. Integration | `finishing-a-development-branch` | Present merge/PR/keep options only after green verification. |
| 10. Team growth | `understand-onboard` | Generate onboarding material from the current graph. |

## 5. Role-to-skill strategy

| Project responsibility | Primary practices and skills |
|---|---|
| Repository understanding | `understand` after code exists, `understand-chat` for queries, `understand-explain` for detailed modules, `graphify` only if a persistent mixed-media graph is explicitly desired. |
| Software architecture | `brainstorming` for approaches and approval, `writing-plans` for module and interface decisions, `understand-domain` for verifying implemented business-flow boundaries. |
| Python and FastAPI | TDD for routers/services/repositories, Ponytail for dependency and scope discipline, systematic debugging for failures, code review at milestones. |
| EDA and data science | Explicit notebooks/scripts under version control, data dictionary, schema tests, descriptive statistics from real data only, reproducible seeds and run metadata. No installed specialist skill replaces these controls. |
| Feature engineering | Versioned feature definitions, leakage checks, training-serving consistency tests, schema validation, and documented feature provenance. |
| ML modelling | Train/validation/test split that respects time and store/product grouping, baseline models, parameter/config recording, serialized Joblib artifacts with compatible metadata. |
| ML evaluation and validation | Holdout evaluation with reported uncertainty where feasible, business-aligned metrics, calibration/error slices, no fabricated values, and a clear comparison baseline. |
| Explainable AI | SHAP only after model and feature pipeline are frozen enough to interpret. Test that explanation feature order, expected values, and artifact versions match the inference model. |
| Backend API | Pydantic request/response contracts, input validation, error mapping, SQLite migrations/transaction boundaries, integration tests, OpenAPI review. |
| React frontend | `ui-ux-pro-max`, `design-system`, `ui-styling`, component behavior tests, accessible chart/table alternatives, responsive and keyboard-flow checks. |
| UI/UX design | `ui-ux-pro-max` leads rationale and quality checks. `design-system` preserves decisions. `brand` activates only for an approved brand system. |
| Testing and debugging | TDD before production code, systematic debugging before any fix, verification-before-completion for evidence. |
| Security and performance | Ponytail audit/review for input, secrets, injection, transactions, load risks, and excess dependencies. Add explicit threat-model and performance test artifacts because no installed security/performance specialist exists. |
| Documentation | Architecture and domain documents, API contracts, data dictionary, model card, evaluation report, operational runbook. `understand-onboard` can generate onboarding material after graph generation. |
| Git and version control | Worktree skill before implementation, small commits identified in the plan, review before integration, finishing-branch skill for the final user-owned choice. |

## 6. Skill collaboration and precedence

1. Process skills lead: `using-superpowers` decides if another skill applies. `brainstorming` precedes design/planning. `writing-plans` precedes implementation.
2. Quality skills surround implementation: TDD governs new behavior. Systematic debugging governs broken behavior. Verification governs success claims.
3. Design flow is directional: brand guidance, if approved, informs design tokens. Design tokens inform component styling. UI/UX review checks the resulting experience. Do not allow `ui-styling` to independently redefine tokens.
4. Knowledge graphs are generated artifacts, not source-of-truth requirements. Source, tests, schemas, and approved specifications outrank `understand`/`graphify` outputs. Refresh them before analysis when source changes.
5. `subagent-driven-development` and `executing-plans` are alternatives. Do not run both against the same plan simultaneously.
6. `requesting-code-review` creates isolated review. `receiving-code-review` governs interpretation of feedback. `ponytail-review` complements them with minimality, load, and concrete-scenario scrutiny.
7. `graphify` and `understand` overlap. Prefer `understand` for codebase architecture and its companion tools. Use `graphify` only for persistent heterogeneous corpora or when its audit-trail/GraphRAG outputs are a stated need.

## 7. Potential conflicts and controls

| Conflict | Control |
|---|---|
| `brainstorming` requires user approval before implementation, while execution skills encourage continuous action. | Brainstorming gate wins until an approved design exists. |
| `subagent-driven-development` versus `executing-plans`. | Select exactly one execution mode per plan. Prefer subagents for independent work. |
| `graphify` and `understand` both create knowledge artifacts. | Use `understand` as the default code graph. Avoid duplicate graph pipelines unless their outputs serve distinct, documented purposes. |
| `design`, `brand`, `design-system`, `ui-styling`, and `ui-ux-pro-max` overlap. | Use `ui-ux-pro-max` for UX decisions, `design-system` for tokens, and `ui-styling` for code. Treat `design` as a router. Use `brand` only if branding is approved. |
| Ponytail minimalism versus ML rigor. | Never reduce validation, reproducibility, explainability integrity, security, or testing. Apply minimalism to abstractions and dependencies, not evidence. |
| Graph-generating skills write artifacts during worktree use. | Follow each skill's worktree redirect behavior and decide whether generated graphs are committed artifacts before invoking them. |

## 8. Missing capabilities and whether to add skills

The existing skills are process, design, and repository-analysis oriented. Gaps remain in:

- ML experiment tracking and model registry governance.
- Statistical causal inference and promotion-effect measurement.
- Time-series demand forecasting and price-elasticity modeling.
- Data quality testing and schema-contract tooling.
- Python/FastAPI-specific implementation conventions.
- API security threat modelling and dependency vulnerability scanning.
- Performance/load testing.
- Deployment, observability, backups, and operational incident response.

No new skill should be installed during the current planning-only phase. Before implementation, assess whether project standards and ordinary engineering documentation cover these needs. If not, genuinely useful additions would be an experiment-tracking/ML lifecycle skill, a data-quality/testing skill, an API security skill, and a performance/load-testing skill. Do not install a skill merely because its name sounds relevant.

## 9. Code-quality workflow

1. Define acceptance criteria, non-goals, inputs, outputs, and error behavior before every task.
2. Keep modules separated: frontend presentation, API contracts/services, data access, feature pipelines, model training/evaluation, inference/explanations, and operational configuration.
3. Use typed Python and TypeScript interfaces at boundaries. Validate API inputs and tabular schemas at trust boundaries.
4. Apply TDD: write behavior test, observe expected failure, write minimal implementation, observe passing test, refactor while green.
5. Use parameterized configuration and relative/project-root paths. Never hardcode local machine paths.
6. Keep ML runs reproducible through source data version identifiers, split strategy, random seeds, feature/model configuration, package versions, and artifact metadata.
7. Enforce one definition of each business calculation. Avoid duplicate discount, uplift, elasticity, or profitability logic between frontend, backend, and training code.
8. Review each meaningful change for correctness, input safety, transaction integrity, data leakage, performance, accessibility, and unnecessary dependencies.
9. Record consciously deferred constraints only with `shortcut: <limit>, <upgrade trigger>` comments, then inspect them using `ponytail-debt`.

## 10. Testing and verification workflow

### Test pyramid

- Unit tests: feature transforms, pricing calculations, promotion rules, model adapters, serializers, validators, React utility/components.
- Contract tests: FastAPI request/response schemas, status/error responses, API client integration.
- Integration tests: SQLite repository behavior, migrations, artifact loading, training-to-inference parity, SHAP explanation compatibility.
- End-to-end tests: real user flows through analysis, recommendation, explanation, and reporting screens with controlled test fixtures.
- Data/ML validation: schema checks, leakage tests, temporal split checks, baseline comparison, slice analysis, reproducibility reruns, artifact/model-version compatibility.
- Non-functional tests: authorization if introduced, input-boundary validation, performance budgets for key endpoints/pages, accessibility keyboard and screen-reader checks.

### Evidence gates

1. A test failure triggers `systematic-debugging`; do not patch symptoms first.
2. A task can be marked complete only with fresh relevant command output, reviewed results, and requirements checklist evidence under `verification-before-completion`.
3. Model claims must cite actual recorded evaluation output. Never fabricate data, uplift, accuracy, error, or SHAP findings.
4. A branch is eligible for integration only after full test/build/evaluation evidence and a review pass. The user chooses merge, PR, or preservation through `finishing-a-development-branch`.
