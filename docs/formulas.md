# Formulas and assumptions (all data is synthetic)

| Metric | Formula |
|---|---|
| Total Revenue | Σ `sales.revenue` in the selected period/filters |
| Total Orders | Count of distinct `sales.order_id` |
| Average Order Value | Total Revenue ÷ Total Orders |
| Total Food Waste | Σ `food_waste.quantity_kg` |
| Food Waste Cost | Σ `food_waste.cost` (kg wasted × item food cost per kg, where cost per kg = food_cost ÷ portion_kg) |
| Waste Percentage | Wasted kg ÷ (Sold kg + Wasted kg) × 100, where Sold kg = Σ quantity × `portion_kg`. Same period and filters for both. |
| Inventory Value | Σ (stock × unit_cost). A current snapshot; not date-filtered. |
| Waste Reduction Opportunity | 30% × waste cost of avoidable reasons (Overproduction, Expired Food, Spoilage, Preparation Errors). **The 30% is an assumption, not a measured result.** |
| Period comparison | Previous period = same number of days immediately before the start date. Shown only if a full previous period exists in the data. |

## Stock status (priority order)
Out of Stock (stock ≤ 0) → Expiring Soon (expiry within 7 days) → Low Stock (stock ≤ minimum) → In Stock.

## Forecast
Each future day = mean of the last 4 same-weekday daily totals. No machine learning. The back-test MAPE is computed over the last 14 days using only prior data.

## Recommendation rules
- Item waste % > 12% → High priority (top 3 by cost)
- Overproduction > 35% of waste cost → Medium
- Out of stock → High; Low stock → Medium; expiring within 7 days → Medium
- Top revenue category → Low; 3 lowest-revenue items (if ≥ 5 items in view) → Low
