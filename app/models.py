"""SQLAlchemy models. Table names match sql/schema.sql."""
from datetime import datetime
from . import db


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class MenuItem(db.Model):
    __tablename__ = "menu_items"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    category = db.Column(db.String(40), nullable=False, index=True)
    price = db.Column(db.Float, nullable=False)          # INR per portion
    food_cost = db.Column(db.Float, nullable=False)      # INR ingredient cost per portion
    portion_kg = db.Column(db.Float, nullable=False)     # kg of food per portion


class Sale(db.Model):
    __tablename__ = "sales"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(20), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False, index=True)
    quantity = db.Column(db.Integer, nullable=False)
    revenue = db.Column(db.Float, nullable=False)
    item = db.relationship("MenuItem", backref="sales")


class FoodWaste(db.Model):
    __tablename__ = "food_waste"
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, index=True)
    menu_item_id = db.Column(db.Integer, db.ForeignKey("menu_items.id"), nullable=False, index=True)
    quantity_kg = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(40), nullable=False)
    cost = db.Column(db.Float, nullable=False)           # INR
    item = db.relationship("MenuItem", backref="waste_records")


class InventoryItem(db.Model):
    __tablename__ = "inventory"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    stock = db.Column(db.Float, nullable=False, default=0)
    unit = db.Column(db.String(10), nullable=False, default="kg")
    min_stock = db.Column(db.Float, nullable=False, default=0)
    unit_cost = db.Column(db.Float, nullable=False, default=0)   # INR per unit
    expiry_date = db.Column(db.Date, nullable=True)
