-- WasteWise schema (SQLite). Mirrors app/models.py.
CREATE TABLE users (
  id INTEGER PRIMARY KEY, name VARCHAR(80) NOT NULL, email VARCHAR(120) NOT NULL UNIQUE,
  password_hash VARCHAR(256) NOT NULL, created_at DATETIME);
CREATE TABLE menu_items (
  id INTEGER PRIMARY KEY, name VARCHAR(80) NOT NULL UNIQUE, category VARCHAR(40) NOT NULL,
  price FLOAT NOT NULL, food_cost FLOAT NOT NULL, portion_kg FLOAT NOT NULL);
CREATE TABLE sales (
  id INTEGER PRIMARY KEY, order_id VARCHAR(20) NOT NULL, date DATE NOT NULL,
  menu_item_id INTEGER NOT NULL REFERENCES menu_items(id), quantity INTEGER NOT NULL, revenue FLOAT NOT NULL);
CREATE TABLE food_waste (
  id INTEGER PRIMARY KEY, date DATE NOT NULL, menu_item_id INTEGER NOT NULL REFERENCES menu_items(id),
  quantity_kg FLOAT NOT NULL, reason VARCHAR(40) NOT NULL, cost FLOAT NOT NULL);
CREATE TABLE inventory (
  id INTEGER PRIMARY KEY, name VARCHAR(80) NOT NULL, category VARCHAR(40) NOT NULL, stock FLOAT NOT NULL,
  unit VARCHAR(10) NOT NULL, min_stock FLOAT NOT NULL, unit_cost FLOAT NOT NULL, expiry_date DATE);
CREATE INDEX ix_sales_date ON sales(date);
CREATE INDEX ix_waste_date ON food_waste(date);
