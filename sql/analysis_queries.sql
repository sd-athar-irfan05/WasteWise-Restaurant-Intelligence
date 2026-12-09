-- WasteWise analysis queries (SQLite). Run: sqlite3 instance/wastewise.db < sql/analysis_queries.sql

-- 1. Total revenue and total orders
SELECT ROUND(SUM(revenue),2) AS total_revenue, COUNT(DISTINCT order_id) AS total_orders FROM sales;

-- 2. Monthly revenue
SELECT strftime('%Y-%m', date) AS month, ROUND(SUM(revenue),2) AS revenue FROM sales GROUP BY month ORDER BY month;

-- 3. Category-wise sales
SELECT m.category, ROUND(SUM(s.revenue),2) AS revenue, SUM(s.quantity) AS portions
FROM sales s JOIN menu_items m ON m.id = s.menu_item_id GROUP BY m.category ORDER BY revenue DESC;

-- 4. Top-selling products
SELECT m.name, ROUND(SUM(s.revenue),2) AS revenue FROM sales s JOIN menu_items m ON m.id = s.menu_item_id
GROUP BY m.id ORDER BY revenue DESC LIMIT 10;

-- 5. Most wasted products (by cost)
SELECT m.name, ROUND(SUM(w.quantity_kg),1) AS kg_wasted, ROUND(SUM(w.cost),0) AS waste_cost
FROM food_waste w JOIN menu_items m ON m.id = w.menu_item_id GROUP BY m.id ORDER BY waste_cost DESC LIMIT 10;

-- 6. Waste cost by category
SELECT m.category, ROUND(SUM(w.cost),0) AS waste_cost FROM food_waste w JOIN menu_items m ON m.id = w.menu_item_id
GROUP BY m.category ORDER BY waste_cost DESC;

-- 7. Inventory stock analysis (value by category)
SELECT category, COUNT(*) AS items, ROUND(SUM(stock * unit_cost),0) AS stock_value FROM inventory GROUP BY category ORDER BY stock_value DESC;

-- 8. Low-stock and out-of-stock items
SELECT name, stock, unit, min_stock FROM inventory WHERE stock <= min_stock ORDER BY stock - min_stock;

-- 9. Weekday vs weekend performance (strftime %w: 0 = Sunday, 6 = Saturday)
SELECT CASE WHEN strftime('%w', date) IN ('0','6') THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       ROUND(SUM(revenue) / COUNT(DISTINCT date),0) AS avg_daily_revenue
FROM sales GROUP BY day_type;

-- 10. Revenue vs waste cost per month
SELECT r.month, r.revenue, COALESCE(w.waste_cost,0) AS waste_cost, ROUND(COALESCE(w.waste_cost,0) * 100.0 / r.revenue, 2) AS waste_cost_pct
FROM (SELECT strftime('%Y-%m', date) AS month, SUM(revenue) AS revenue FROM sales GROUP BY month) r
LEFT JOIN (SELECT strftime('%Y-%m', date) AS month, SUM(cost) AS waste_cost FROM food_waste GROUP BY month) w USING (month) ORDER BY r.month;

-- 11. Monthly food waste trend (kg)
SELECT strftime('%Y-%m', date) AS month, ROUND(SUM(quantity_kg),1) AS kg_wasted FROM food_waste GROUP BY month ORDER BY month;

-- 12. Waste by reason
SELECT reason, COUNT(*) AS records, ROUND(SUM(cost),0) AS waste_cost FROM food_waste GROUP BY reason ORDER BY waste_cost DESC;
