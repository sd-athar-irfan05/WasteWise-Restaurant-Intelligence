# WasteWise – Restaurant Intelligence & Food Waste Analytics Platform

**Smarter Kitchens. Less Waste. Better Profits.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Pandas](https://img.shields.io/badge/Pandas-data%20analysis-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-EDA-11557C)](https://matplotlib.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-2EA44F.svg)](LICENSE)

## Project Overview

WasteWise is a Flask application for exploring restaurant sales, food waste, demand, and inventory data. Its dashboard turns operational records into revenue and waste metrics, charts, stock alerts, forecasts, and rule-based recommendations. The application and bundled datasets are intended for demonstration and learning; all included business data is synthetic.

## Problem Statement

Restaurant teams need to balance food availability with demand. Overproduction, spoilage, expiry, and preparation errors can increase waste costs, while weak inventory visibility can lead to low or excess stock. Sales and demand patterns may be difficult to compare with waste records, making it harder to decide what to prepare, review, or restock. WasteWise provides a single view of these records and their calculated trends.

## Project Objectives

- Summarize sales, orders, food waste, and inventory value.
- Make waste quantity and cost visible by item, category, and reason.
- Track stock levels, minimum thresholds, expiry dates, and recorded usage.
- Explore demand patterns and provide a transparent short-term forecast.
- Surface operational prompts through explainable rules.
- Provide reproducible dataset analysis through the EDA notebook and SQL queries.

## Key Features

- **Authentication:** account registration and login with hashed passwords, sessions, and CSRF protection.
- **Executive dashboard:** eight KPIs and eight interactive charts with date, category, and item filters.
- **Sales analytics:** revenue, orders, average order value, trends, and item/category comparisons.
- **Food waste analytics:** waste quantity, cost, and reason analysis with a sortable, searchable, paginated table.
- **Inventory management:** create, view, edit, consume, and delete inventory items; calculate stock status and inventory value.
- **Demand analysis:** weekday patterns, item/category summaries, and a seven-day same-weekday moving-average forecast.
- **Rule-based recommendations:** prompts based on recorded waste, sales, inventory, and forecast thresholds.
- **CSV data loading and exports:** the initializer loads the bundled CSV files into SQLite; the application exports sales, waste, inventory, and monthly report data. There is no in-app CSV upload form.
- **Print-friendly reports:** use the browser print dialog to print or save the report as PDF.
- **Interactive charts and filters:** Chart.js visualizations refresh from the Flask JSON endpoints.

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | HTML, CSS, JavaScript, Bootstrap 5 |
| Backend | Python, Flask, Flask-SQLAlchemy |
| Database | SQLite |
| Data analysis | Pandas, NumPy |
| Visualization | Chart.js in the application; Matplotlib in the EDA notebook |
| Testing | pytest |

## Dashboard Preview / Screenshots

### Executive Dashboard

![WasteWise executive dashboard](screenshots/dashboard.png)

### Sales Analytics

![WasteWise sales analytics](screenshots/sales-analytics.png)

### Food Waste Analytics

![WasteWise food waste analytics](screenshots/food-waste.png)

### Inventory Management

![WasteWise inventory management](screenshots/inventory.png)

## Project Architecture

1. The frontend renders Flask/Jinja templates and uses JavaScript filters and Chart.js.
2. Flask routes protect application pages, serve JSON analytics, process inventory actions, and generate CSV exports.
3. Flask-SQLAlchemy reads and writes the SQLite tables.
4. The analytics service loads sales and waste tables into Pandas, applies date/category/item filters, and calculates KPIs and chart series.
5. The dashboard and analysis pages render those API results; forecasting and recommendations are produced by transparent Python logic.
6. For offline analysis, the EDA notebook reads the four source CSV files directly and does not change them.

## Project Folder Structure

```text
WasteWise/
|-- app/
|   |-- routes/
|   |   |-- __init__.py
|   |   |-- auth.py
|   |   |-- common.py
|   |   |-- dashboard.py
|   |   |-- demand.py
|   |   |-- inventory.py
|   |   |-- reports.py
|   |   |-- sales.py
|   |   `-- waste.py
|   |-- services/
|   |   |-- __init__.py
|   |   |-- analytics.py
|   |   |-- forecasting.py
|   |   `-- recommendations.py
|   |-- static/
|   |   |-- css/app.css
|   |   |-- images/favicon.svg
|   |   |-- js/app.js
|   |   |-- logo/wastewise-logo.svg
|   |   `-- logo/wastewise-mark.svg
|   |-- templates/
|   |   |-- _filters.html, _logo.html, base.html
|   |   |-- dashboard.html, demand.html, error.html
|   |   |-- inventory.html, login.html, recommendations.html
|   |   |-- register.html, reports.html, sales.html, waste.html
|   |-- __init__.py
|   `-- models.py
|-- data/raw/
|   |-- food_waste.csv
|   |-- inventory.csv
|   |-- menu_items.csv
|   `-- sales.csv
|-- docs/
|   |-- data_dictionary.md
|   |-- formulas.md
|   |-- methodology.md
|   `-- project_overview.md
|-- instance/                    # Local SQLite database; ignored by Git
|   `-- .gitkeep
|-- notebooks/
|   `-- wastewise_eda.ipynb
|-- scripts/
|   |-- generate_dataset.py
|   `-- initialize_database.py
|-- sql/
|   |-- analysis_queries.sql
|   `-- schema.sql
|-- tests/
|   `-- test_app.py
|-- .env.example
|-- .gitignore
|-- config.py
|-- README.md
|-- requirements.txt
`-- run.py
```

## Dataset Description

All four bundled CSVs are synthetic demonstration data generated by `scripts/generate_dataset.py` (seed 42). They do not represent a real restaurant.

| File | Contents |
|---|---|
| `data/raw/sales.csv` | Order-line records: order ID, date, menu item ID, quantity, and revenue. |
| `data/raw/food_waste.csv` | Dated waste records: menu item ID, quantity in kilograms, reason, and cost. |
| `data/raw/menu_items.csv` | Menu item names/categories, price, food cost per portion, and portion weight. |
| `data/raw/inventory.csv` | Inventory item/category, stock, unit, minimum stock, unit cost, and expiry date. |

The generator creates a 365-day synthetic sales period. Inventory expiry dates are relative to the generation date, and the inventory CSV has no explicit snapshot date.

## Exploratory Data Analysis (EDA)

[`notebooks/wastewise_eda.ipynb`](notebooks/wastewise_eda.ipynb) inspects the four CSVs, reviews their columns and data types, checks missing and duplicate records, validates and cleans in-memory copies, and analyzes sales, waste, menu items, and inventory. It includes seven Matplotlib charts. The notebook does not overwrite the source CSV files.

**Results from the synthetic demonstration data (December 8, 2025–December 7, 2026):**

| Measure | Observed result |
|---|---:|
| Revenue | ₹17,039,180 |
| Distinct orders | 19,308 |
| Average order value | ₹882.49 |
| Recorded food waste | 2,369.38 kg |
| Recorded waste cost | ₹598,838.92 |
| Inventory snapshot value | ₹84,980 |
| Items at or below minimum stock | 6 of 26 |

These are calculations from generated demonstration records, not real restaurant performance.

## Key Business Insights

- Main Course accounted for **55.1%** of observed revenue; Butter Chicken was the highest-revenue item at **₹1,873,440**.
- Overproduction had the highest recorded waste cost at **₹191,457.59**.
- Fish Curry had the highest calculated waste rate among items with recorded waste (**16.26%**).
- Six inventory items were at or below their stated minimum stock in the analyzed snapshot.

These observations describe the bundled synthetic dataset only; they do not establish causes or predict future results.

## Key Metrics and Formulas

The formulas are documented in [`docs/formulas.md`](docs/formulas.md).

| Metric | Implemented calculation |
|---|---|
| Total revenue | Sum of sales revenue for the selected period and filters. |
| Total orders | Count of distinct order IDs. |
| Average order value (AOV) | Total revenue ÷ distinct orders; zero when there are no orders. |
| Food waste | Sum of recorded waste quantity in kilograms. |
| Food waste cost | Sum of recorded waste cost. |
| Waste percentage | Wasted kg ÷ (sold kg + wasted kg) × 100, using the same period and filters; sold kg is sum of quantity × menu portion kg. |
| Inventory value | Sum of stock × unit cost; a current snapshot, not date-filtered. |
| Waste-reduction opportunity | 30% × waste cost for Overproduction, Expired Food, Spoilage, and Preparation Errors. The 30% is an assumption. |
| Period comparison | Compares with the immediately preceding period of equal length only when a complete prior period exists in the data. |

The demand forecast uses the mean of the last four same-weekday daily totals to estimate each of the next seven days. See `docs/formulas.md` for the back-test and recommendation thresholds.

## Installation and Setup

Run these commands from the project directory.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace the placeholder with a long, random `SECRET_KEY` before running the app. For example, generate one with:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Set up the local database and start the application:

```powershell
python scripts/initialize_database.py
python run.py
```

Open `http://127.0.0.1:5000`. The initializer loads the bundled CSV datasets into SQLite and creates a demo user. **It drops and recreates all database tables. Use it only for a fresh local setup; never run it against a database containing important user data.**

To regenerate the synthetic CSV datasets before initialization, run `python scripts/generate_dataset.py`. This rewrites the CSV files with newly dated generated records; skip it to use the bundled datasets as provided.

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
# Edit .env and set a long, random SECRET_KEY
python scripts/initialize_database.py
python run.py
```

The app uses SQLite at `instance/wastewise.db`. The `.gitignore` excludes local environments, `.env`, and local database files.

## Demo Account

The database initializer creates a demo user for local evaluation, using a demo-only credential defined in the initializer. The credential is intentionally not repeated in this README. For normal use, register an account through the application. Do not use the demo account for a public or production deployment.

## Running Automated Tests

With the project environment activated and dependencies installed, run:

```bash
python -m pytest -v
```

The current test module contains 10 tests. The latest reported test run passed **10/10 tests**.

## SQL Analysis

- [`sql/schema.sql`](sql/schema.sql) defines the SQLite tables and indexes used by the application.
- [`sql/analysis_queries.sql`](sql/analysis_queries.sql) contains 12 standalone queries for revenue, category and item performance, waste, inventory, and monthly comparisons.

The analysis script can be run with the SQLite CLI from the project directory:

```bash
sqlite3 instance/wastewise.db < sql/analysis_queries.sql
```

## Limitations

- Datasets are synthetic; observed patterns reflect generator assumptions, not real restaurant behavior.
- Inventory is a snapshot and is not connected to menu sales through ingredient-level recipes.
- Forecasting uses a simple same-weekday moving average, not machine learning.
- The waste-reduction opportunity uses an assumed 30% reduction rate.
- There is no native PDF export; browser printing can save a report as PDF.
- Bootstrap, Chart.js, and fonts are loaded from external CDNs, so the browser needs internet access for those assets.
- The application uses Flask’s built-in development server and is not deployed as a live service.

## Future Enhancements

- Add ingredient-level recipes to connect inventory usage with menu sales and waste.
- Support controlled imports of real restaurant data.
- Add native PDF report generation and role-based access.
- Compare forecasting methods with broader back-testing.

## GitHub Repository

**Repository URL:** https://github.com/sd-athar-irfan05/WasteWise-Restaurant-Intelligence.git

## Author

- **Name:** Syed Athar Irfan
- **LinkedIn:** https://www.linkedin.com/in/sd-athar-irfan05/
- **GitHub:** https://github.com/sd-athar-irfan05