# Capstone Requirements Mapping

Source: `references/capstone_evaluation.pdf`, Capstone Challenge Brief v1.2, October 2026.

## Milestones
- G1, Week 2, 10 marks: charter naming user and decision, KPI with current baseline and numeric target, agreed metrics, data access, roles, sprint plan.
- G2, Week 4, 30 marks: EDA and data-quality report, reproducible pipeline, justified validation strategy, naive and ML baselines scored.
- G3, Weeks 6-7, 60 marks: holdout results against baseline, working MVP, impact estimate, documentation, live demo, pitch, and individual questions.

The discovery evidence now establishes 172,800 records, zero missing values, zero exact duplicates, 90 dates, 1,920 observations per date, 640 products, exact numeric summaries, Tukey outlier counts, promotion distribution, revenue consistency, and descriptive relationships. These findings do not constitute model performance results.

## Twelve criteria

| # | Requirement | Evidence | Phase | Verification |
|---|---|---|---|---|
| 1 | Business problem and KPI, 8 marks, G1 | Named user/decision, `units_sold` target, history-only baseline, later numeric target agreed with mentor, scope | Charter/KPI | Mentor sign-off and reproducible baseline |
| 2 | Data sourcing, quality, EDA, 10 marks, G2 | Dataset path and licence status, full quality table, missingness, duplicates, outliers, promotion and relationship analysis | Data discovery | Profiling report and source attribution |
| 3 | Feature engineering, 8 marks, G2 | Domain features inside training-only pipeline; availability review for price, promotion, inventory, stockout, and demand index | Feature pipeline | Leakage and train/inference parity tests |
| 4 | Modelling and baseline, 12 marks, G2 | Naive first, at least two models, identical chronological split, justified choice | Modelling | Reproducible scored comparison |
| 5 | Evaluation rigour, 12 marks, G3 | Business metrics MAE/RMSE/WAPE/R², fixed chronological split, untouched test, stockout treatment, no leakage | Evaluation | Holdout lock, split audit, metric report |
| 6 | Explainability/responsible AI, 6 marks, G3 | Global/local explanations, observed-sales limitations, fairness/privacy/causal caveats | Explainability | Explanation alignment and responsible-use review |
| 7 | Engineering quality, 10 marks, G3 | Modular code, pinned environment, commits, reproducible README, data/schema validation | Engineering | Clean checkout rebuild and review |
| 8 | Deployment/MVP, 10 marks, G3 | API/dashboard loads saved model and scores new inputs reliably | MVP | Smoke, contract, and end-to-end tests |
| 9 | Business impact, 8 marks, G3 | Money/time/service impact, assumptions, error costs, no fabricated result | Impact | Independent calculation review |
| 10 | Documentation, 5 marks, G3 | README, report, model card consistent with code and measured results | Documentation | Documentation-code checklist |
| 11 | Presentation/demo, 6 marks, G3 | Clear timed story and working live demo backed by evidence | Pitch | Rehearsal and live demo checklist |
| 12 | Teamwork/agile, 5 marks, G1/G3 | Task board, milestones, balanced Git contribution, change log | Delivery | Board history and commit review |

## Deductions to prevent
Data leakage -10, no baseline -8, accuracy-only reporting on imbalanced data -5, unreproducible README -5, lateness up to -10, inability to explain own code up to -15, and plagiarism/uncredited reuse causing affected criteria to score zero and referral for review.

## Verification status
No model has been trained and no application has been developed in this phase. Remaining gates include baseline measurement, model comparison, untouched test evaluation, explainability, MVP, and impact calculation.
