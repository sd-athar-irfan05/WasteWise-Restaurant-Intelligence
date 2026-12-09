# Methodology
1. A seeded generator produces 365 days of orders with weekday/weekend and seasonal variation; waste per item/day is proportional to sold quantity with item-specific rates and random noise.
2. CSVs in `data/raw/` are loaded into SQLite by `scripts/initialize_database.py`.
3. `app/services/analytics.py` reads tables into Pandas, applies filters and computes metrics; routes return JSON that Chart.js renders.
4. Recommendations and forecasts are transparent rules (see formulas.md).
