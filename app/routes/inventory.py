from datetime import datetime
import math
import pandas as pd
from flask import Blueprint, render_template, request, redirect, url_for, flash
from .common import login_required, csv_response
from .. import db
from ..models import InventoryItem
from ..services.analytics import stock_status

bp = Blueprint("inventory", __name__)
STATUS_CLASS = {"In Stock": "ok", "Low Stock": "warn", "Out of Stock": "bad", "Expiring Soon": "warn"}


def _parse(form):
    """Validate and convert form input; returns (values, error)."""
    try:
        name = form.get("name", "").strip()
        category = form.get("category", "").strip()
        unit = form.get("unit", "kg").strip() or "kg"
        if not name or not category:
            return None, "Name and category are required."
        if len(name) > 80 or len(category) > 40 or len(unit) > 10:
            return None, "Name, category, or unit is too long."
        v = {"name": name, "category": category, "unit": unit,
             "stock": float(form.get("stock", "")), "min_stock": float(form.get("min_stock", "")),
             "unit_cost": float(form.get("unit_cost", "")),
             "expiry_date": datetime.strptime(form["expiry_date"], "%Y-%m-%d").date() if form.get("expiry_date") else None}
    except (KeyError, TypeError, ValueError):
        return None, "Enter valid numbers for stock, minimum level, and unit cost, and a valid expiry date."
    if not all(math.isfinite(v[k]) for k in ("stock", "min_stock", "unit_cost")):
        return None, "Stock, minimum level, and unit cost must be finite numbers."
    if min(v["stock"], v["min_stock"], v["unit_cost"]) < 0:
        return None, "Stock, minimum level and unit cost cannot be negative."
    return v, None


@bp.route("/inventory")
@login_required
def page():
    items = InventoryItem.query.order_by(InventoryItem.name).all()
    rows = [{"i": i, "status": stock_status(i), "value": i.stock * i.unit_cost} for i in items]
    for r in rows:
        r["cls"] = STATUS_CLASS[r["status"]]
    summary = {"value": sum(r["value"] for r in rows), "count": len(rows),
               "attention": sum(r["status"] != "In Stock" for r in rows)}
    return render_template("inventory.html", page="inventory", title="Inventory", rows=rows, summary=summary)


@bp.route("/inventory/save", methods=["POST"])
@login_required
def save():
    v, err = _parse(request.form)
    if err:
        flash(err, "danger")
        return redirect(url_for("inventory.page"))
    item_id = request.form.get("id", "").strip()
    if item_id and not item_id.isdigit():
        flash("Invalid inventory item.", "danger")
        return redirect(url_for("inventory.page"))
    item = db.session.get(InventoryItem, int(item_id)) if item_id else None
    if item_id and not item:
        flash("Item not found.", "danger")
        return redirect(url_for("inventory.page"))
    duplicate = InventoryItem.query.filter(db.func.lower(InventoryItem.name) == v["name"].lower())
    if item:
        duplicate = duplicate.filter(InventoryItem.id != item.id)
    if duplicate.first():
        flash("An inventory item with this name already exists.", "danger")
        return redirect(url_for("inventory.page"))
    item = item or InventoryItem()
    for k, val in v.items():
        setattr(item, k, val)
    db.session.add(item)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        flash("The inventory item could not be saved. Please check the values and try again.", "danger")
        return redirect(url_for("inventory.page"))
    flash(f"Saved {item.name}.", "success")
    return redirect(url_for("inventory.page"))


@bp.route("/inventory/<int:item_id>/consume", methods=["POST"])
@login_required
def consume(item_id):
    item = db.get_or_404(InventoryItem, item_id)
    try:
        qty = float(request.form.get("quantity", ""))
    except ValueError:
        qty = -1
    if qty <= 0 or qty > item.stock:
        flash(f"Enter a quantity between 0 and {item.stock:g} {item.unit}.", "danger")
    else:
        item.stock -= qty
        db.session.commit()
        flash(f"Recorded consumption of {qty:g} {item.unit} of {item.name}.", "success")
    return redirect(url_for("inventory.page"))


@bp.route("/inventory/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    item = db.get_or_404(InventoryItem, item_id)
    db.session.delete(item)
    db.session.commit()
    flash(f"Deleted {item.name}.", "success")
    return redirect(url_for("inventory.page"))


@bp.route("/inventory/export.csv")
@login_required
def export():
    items = InventoryItem.query.order_by(InventoryItem.name).all()
    df = pd.DataFrame([{"item": i.name, "category": i.category, "stock": i.stock, "unit": i.unit, "min_stock": i.min_stock,
                        "unit_cost_inr": i.unit_cost, "value_inr": round(i.stock * i.unit_cost, 2), "expiry_date": i.expiry_date,
                        "status": stock_status(i)} for i in items])
    return csv_response(df, "inventory.csv")
