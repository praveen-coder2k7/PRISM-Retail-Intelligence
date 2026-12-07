# Intelligent Pricing & Promotion Effectiveness System

A retail analytics application for examining pricing and promotion patterns, exploring products and categories, and reviewing machine-learning demand forecasts. It combines descriptive business intelligence with a fixed-horizon `units_sold` validation experiment so retail decisions can be assessed with explicit evidence and limitations.

> **Scope note:** This is an academic project. Pricing and promotion outputs are descriptive, and forecast outputs are historical validation predictions rather than live future forecasts.

## Project Overview

Retail pricing and merchandising teams need a clear view of how price changes, discounts, promotions, products, channels, and categories relate to observed sales. This project provides a local dashboard and API that organize those signals into three connected capabilities:

1. **Intelligent Pricing Analysis**: summarizes base price, current price, price-change, discount, revenue, and sales observations.
2. **Promotion Effectiveness Analysis**: compares observed outcomes across promotion types, categories, and channels while retaining the distinction between association and causation.
3. **Machine Learning-Based Demand Forecasting**: evaluates a `HistGradientBoostingRegressor` against history-only baselines on a fixed 14-day historical validation horizon.

The system is intended to support data-driven retail review, not to automate price setting, establish promotion uplift, or claim profit optimization.

## Key Features

- **Pricing analytics**: descriptive summary of base price, current price, discount percentage, price-change percentage, units sold, and revenue for the dashboard's validation-period data.
- **Promotion analytics**: promotion-type summaries with observation counts, units sold, revenue, average discount, and average current price.
- **Product and category exploration**: product-table results with category, brand, region, and channel filters.
- **Demand forecasting**: access to saved, row-level predictions for the March 5 through March 18, 2026 validation horizon.
- **Model comparison**: compares the HGB model with previous-day, previous-week, history-fallback, origin carry-forward, and same-weekday seasonal-naive baselines.
- **Interactive dashboard and filters**: React dashboard views for pricing, promotions, forecast performance, methodology, and product exploration, with API-backed forecast and product filters.
- **Historical validation insights**: actual-versus-predicted visualizations and fixed-horizon evaluation metrics, with the forecast origin and validation-only status displayed in the API responses.

## 📸 Project Screenshots

### 1. PRISM Landing View

![PRISM Landing View](docs/screenshots/01-prism-landing.png)

*PRISM hero landing view displaying top navigation, retail category showcase media, and the fixed March 4, 2026 forecast origin indicator.*

### 2. Dashboard Signal Overview

![Dashboard Signal Overview](docs/screenshots/02-dashboard-overview.png)

*Descriptive pricing and promotion signal cards, promotion intensity heatmap, movement sparklines, and observed price-change summary.*

### 3. Channel, Promotion & Category Breakdown

![Channel, Promotion, and Category Breakdown](docs/screenshots/03-product-explorer.png)

*Descriptive validation-period breakdowns across sales channels (`web`, `mobile`, `app`), promotion types, and all eight product categories.*

### 4. 14-Day Fixed-Horizon Demand Forecast

![14-Day Fixed-Horizon Demand Forecast](docs/screenshots/04-demand-forecast.png)

*Actual sales versus `HistGradientBoostingRegressor` predictions across the March 5–18, 2026 validation horizon with interactive date, product, region, and channel filters.*

### 5. Model Evaluation & Product Explorer

![Model Evaluation and Product Explorer](docs/screenshots/05-model-evaluation.png)

*Validation KPIs (`MAE 8.48`, `RMSE 10.56`, `WAPE 63.0%`, `R² -0.76`), six-method forecast error comparison, and filterable Product Explorer catalog.*

### 6. Product Records & Methodology Caveats

![Product Records and Methodology Caveats](docs/screenshots/06-promotion-intelligence.png)

*Filterable dataset product rows paired with the Methodology section detailing the fixed March 4, 2026 origin, row-level grain, and descriptive-only interpretation.*

### 7. FastAPI Interactive API Documentation

![FastAPI Interactive API Documentation](docs/screenshots/07-api-documentation.png)

*Interactive FastAPI Swagger UI (`/docs`) response for `GET /api/products?limit=100` returning HTTP `200` JSON with available categories and product rows.*

### 8. System Architecture Diagram

![PRISM System Architecture Diagram](docs/screenshots/08-system-architecture.png)

*End-to-end PRISM architecture illustrating CSV ingestion, leakage-safe fixed-horizon HGB training, saved artifacts, FastAPI endpoints, and the React + Vite dashboard.*

## Technology Stack

| Area | Implemented technologies |
|---|---|
| Frontend | React, React DOM, Vite, JavaScript, CSS |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Machine learning | scikit-learn `HistGradientBoostingRegressor` |
| Data processing | pandas, NumPy |
| Visualization | Custom SVG chart components and CSS in the React frontend |
| Development and testing | npm, Python `unittest` test suite, Vite development server |

The development server proxies `/api` requests to the FastAPI backend at `http://localhost:8000`.

## Dataset Description

The original dataset path used by the project is `data/retail_pricing_demand_100k.csv`.

### Dataset Availability and Licensing

> **Important:** `data/retail_pricing_demand_100k.csv` is **intentionally excluded** from this public repository.

- Its redistribution license and ownership permission have not yet been confirmed.
- You must independently obtain authorized access to the original dataset.
- Once obtained, place the file locally at:

```text
data/retail_pricing_demand_100k.csv
```

Without this local CSV file, the saved fixed-horizon model artifacts (`experiments/hgb_fixed_horizon_20261203/`) remain usable for `/api/health`, `/api/metrics`, and `/api/forecast`, while the dataset-backed `/api/products` and `/api/business-intelligence` endpoints require the CSV.

| Property | Value |
|---|---:|
| Records | 172,800 |
| Columns | 17 |
| Products | 640 |
| Categories | 8 |
| Dates | 90 |
| Date range | January 1, 2026 to March 31, 2026 |

### Schema

| Column | Description |
|---|---|
| `date` | Observation date. |
| `product_id` | Product identifier. |
| `category` | Product category. |
| `brand` | Product brand. |
| `region` | Sales region. |
| `channel` | Sales channel. |
| `season` | Seasonal category recorded for the observation. |
| `promotion_type` | Promotion category, including the recorded `None` category. |
| `base_price` | Reference price before the current price or discount. |
| `current_price` | Price recorded for the observation. |
| `price_change_pct` | Percentage change from base price. |
| `discount_pct` | Discount percentage. |
| `units_sold` | Observed units sold. This is the forecasting target. |
| `revenue` | Recorded revenue, consistent with `current_price × units_sold` in the dataset analysis. It is not profit. |
| `inventory_level` | Recorded inventory level. |
| `stockout_flag` | Binary stockout indicator. Its timing and possible effect on observed sales require caution. |
| `demand_index` | Recorded demand index. Its construction and prediction-time availability remain to be confirmed. |

The data documentation reports no missing values and no exact duplicate rows. Product-context sales are repeated through time, so the forecasting workflow uses chronological rather than random validation.

## System Architecture

The frontend requests local API data through Vite's `/api` proxy. FastAPI loads the saved model, validation predictions, and metrics from the fixed-horizon experiment artifact directory. It also reads the CSV dataset for descriptive business-intelligence and product-exploration responses.

```mermaid
flowchart LR
    UI[React + Vite dashboard] -->|/api via development proxy| API[FastAPI application]
    API --> MS[Model service]
    MS --> ART[Saved artifacts\nmodel.pkl\nmetrics.json\nvalidation_predictions.csv]
    API --> DATA[Retail CSV dataset]
    DATA --> BI[Descriptive pricing, promotion,\ncategory, channel, and product summaries]
    ART --> FC[Historical validation forecasts\nand model metrics]
    BI --> UI
    FC --> UI
```

### Stored artifacts

The active service reads artifacts from `experiments/hgb_fixed_horizon_20261203/`:

- `model.pkl`: serialized HGB model artifact.
- `metrics.json`: validation metrics, audit information, and training metadata.
- `validation_predictions.csv`: saved row-level validation predictions and baseline values.

Only trusted serialized model artifacts should be loaded.

## Machine Learning Methodology

- **Prediction target**: `units_sold`, interpreted as observed sales. It may not represent unconstrained demand where stockouts or unmeasured operational constraints affect sales.
- **Model**: scikit-learn `HistGradientBoostingRegressor`.
- **Feature engineering**: calendar features (`day_of_week`, day of month, month, weekend flag, and cyclic day-of-week values) plus history-only entity lags, 7- and 14-day rolling means, entity historical aggregates, product/category prior aggregates, and a historical-sales fallback.
- **Leakage controls**: the model feature contract excludes same-row `units_sold`, `revenue`, `demand_index`, and `stockout_flag`. Validation features are created without validation targets.
- **Time-based validation**: training information ends on March 4, 2026. The validation horizon is March 5 through March 18, 2026. March 19 through March 31 is reserved as a test period and is not represented as final test performance here.
- **Fixed 14-day forecast protocol**: a single forecast origin of March 4, 2026 produces all 14 validation days without updating history from actual values within the horizon.
- **Baseline comparison**: HGB is evaluated on the same validation rows as previous-day, previous-week, history fallback, origin carry-forward, and same-weekday seasonal-naive baselines.

## Model Evaluation

The following are the saved overall results for the fixed 14-day validation horizon, issued from the March 4, 2026 forecast origin and scored on 26,880 rows.

| Model | MAE | RMSE | WAPE | R² |
|---|---:|---:|---:|---:|
| HGB | 8.4767 | 10.5640 | 62.9892% | -0.7556 |
| Previous Day | 8.8118 | 10.9556 | 65.4793% | -0.8882 |
| Previous Week | 8.8574 | 11.0439 | 65.8182% | -0.9187 |
| History Fallback | 8.8077 | 10.9465 | 65.4488% | -0.8851 |
| Origin Carry-forward | 8.9682 | 11.2988 | 66.6415% | -1.0083 |
| Same-weekday Seasonal | 9.0694 | 11.4792 | 67.3935% | -1.0730 |

HGB performs slightly better than every listed baseline on these aggregate fixed-horizon metrics. However, the negative R² and high WAPE indicate **weak fixed-horizon forecasting performance**. These results should be treated as a transparent baseline for further work, not evidence that the system is ready for live forecasting or automated decisions.

## Installation and Setup

### Prerequisites

- Python (tested with Python 3.14; uses Python 3.10+ type union syntax)
- Node.js and npm
- Python packages listed in `requirements.txt`

From the cloned project root, create a virtual environment and install backend dependencies:

```powershell
cd "path-to-your-cloned-project"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

*(On macOS/Linux, activate the virtual environment with `source .venv/bin/activate`.)*

*(Optional for dataset-backed endpoints)* If you have authorized access to the original dataset, place it at `data/retail_pricing_demand_100k.csv` before starting the backend.

### Start the backend

Run the backend from the project root in one terminal:

```powershell
cd "path-to-your-cloned-project"
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Backend API: `http://127.0.0.1:8000`  
Interactive API documentation: `http://127.0.0.1:8000/docs`

### Start the frontend

Run the frontend from the project root in a second terminal:

```powershell
cd "path-to-your-cloned-project"
npm install
npm run dev
```

Frontend development URL: `http://localhost:5173`

## API Documentation

The FastAPI application implements the following endpoints. The frontend calls these routes through its `/api` proxy.

- **Artifact-backed endpoints (`/api/health`, `/api/metrics`, `/api/forecast`):** Serve data from the saved experiment artifacts included in `experiments/hgb_fixed_horizon_20261203/`.
- **Dataset-backed endpoints (`/api/products`, `/api/business-intelligence`):** Read `data/retail_pricing_demand_100k.csv` directly and will not work until you supply the authorized dataset locally at that path.

| Endpoint | Method | Purpose | Query parameters | Data source |
|---|---|---|---|---|
| `/api/health` | `GET` | Reports service status, model load state, model label, and forecast origin. | None | Saved artifacts (`experiments/hgb_fixed_horizon_20261203/`) |
| `/api/metrics` | `GET` | Returns saved fixed-horizon metrics and key-audit data. Returns `503` if model artifacts are unavailable. | None | Saved artifacts (`metrics.json`) |
| `/api/forecast` | `GET` | Returns saved historical validation forecast rows and baseline values. The response explicitly labels them as non-live predictions. | Optional `date` (`YYYY-MM-DD`), `product_id`, `region`, `channel` | Saved artifacts (`validation_predictions.csv`) |
| `/api/business-intelligence` | `GET` | Returns descriptive validation-period pricing, promotion-type, category, and channel summaries. | None | Local CSV (`data/retail_pricing_demand_100k.csv`, user-supplied) |
| `/api/products` | `GET` | Returns filtered product rows and available categories. | Optional `category`, `brand`, `region`, `channel`, and `limit` (1–500; default 100) | Local CSV (`data/retail_pricing_demand_100k.csv`, user-supplied) |

## Project Structure

```text
.
├── app/
│   ├── main.py                         # FastAPI route definitions
│   ├── schemas.py                      # Pydantic response schemas
│   └── services/
│       └── model_service.py            # Artifact loading and data-backed API logic
├── data/
│   └── retail_pricing_demand_100k.csv  # Original retail dataset (excluded from Git; place locally)
├── experiments/
│   ├── hgb_first_candidate_20261202/   # Earlier candidate experiment artifact
│   └── hgb_fixed_horizon_20261203/     # Active fixed-horizon model, metrics, predictions
├── public/
│   └── media/                          # Dashboard poster and reference video assets
├── src/
│   ├── main.jsx                        # React dashboard
│   ├── styles.css                      # Dashboard styling
│   ├── fixed_horizon.py                # Fixed-horizon feature and baseline workflow
│   ├── historical_features.py          # History-only feature engineering
│   ├── model_training.py               # HGB training and evaluation functions
│   ├── baseline_models.py              # Baseline forecasting methods
│   ├── data_ingestion.py               # Dataset loading and checks
│   ├── preprocessing.py                # Preprocessing helpers
│   └── evaluation.py                   # Metric calculations
├── tests/                              # API, ingestion, feature, baseline, and model tests
├── run_fixed_horizon_experiment.py     # Fixed-horizon experiment runner
├── train_first_model.py                # Earlier candidate training runner
├── requirements.txt                    # Python dependencies
├── package.json                        # Frontend scripts and dependencies
└── vite.config.js                      # Vite and API-proxy configuration
```

## Limitations

- **Forecasts are historical validation predictions, not live predictions.** The API serves saved results for the March 5–18, 2026 validation horizon.
- **Fixed-horizon forecast performance is weak.** HGB is only modestly better than the included baselines, while its R² is negative and WAPE is high.
- **Revenue is not profit.** The dataset has no cost or margin fields, so neither the API nor this project should call revenue profit.
- **Promotion comparisons are descriptive, not causal uplift.** The observational data can be confounded by product, time, channel, pricing selection, and other unmeasured factors.
- **No proven optimal-price recommendation is implemented.** The project does not optimize price or establish that a proposed price will improve outcomes.
- **Observed sales may be constrained.** Inventory availability and stockouts may affect `units_sold`, so it may not equal unconstrained demand.
- **Feature availability requires governance.** The timing and construction of `demand_index`, price/promotion fields, and stockout data must be confirmed before use in a production prediction workflow.

## Future Improvements

Potential next steps include:

1. Improve fixed-horizon accuracy through additional leakage-reviewed features, model-selection experiments, and segmented error analysis.
2. Perform the reserved March 19–31, 2026 test evaluation only after the validation protocol and model choice are frozen.
3. Establish data governance for prediction-time availability of price, promotion, inventory, stockout, and demand-index fields.
4. Add properly designed causal methods or experiments before estimating promotion uplift.
5. Add cost and margin data before assessing profitability or price optimization.
6. Introduce reproducible environment pinning, model-artifact compatibility metadata, and a documented data license/provenance record.
7. Add production safeguards such as authentication, monitoring, pagination, validation for categorical filter values, and trusted-artifact controls if deploying beyond local use.

## Academic Project Information

This repository presents an academic retail analytics and machine-learning project. It is organized to make the data scope, validation protocol, baseline comparisons, and limitations reviewable by developers, evaluators, and project reviewers.

Institution, supervisor, author, and contributor information has not been specified in this repository.

## License

A license has not yet been specified for this project. Confirm the intended license and dataset-use permissions before redistribution or reuse.
