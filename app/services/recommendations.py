"""Rule-based recommendations. Each rule reads computed analytics; thresholds are documented in docs/formulas.md."""
from datetime import date
from ..models import InventoryItem
from . import analytics as an

HIGH_WASTE_PCT = 12.0      # item waste rate above this triggers a rule
OVERPROD_SHARE = 35.0      # % of waste cost from overproduction


def build(f, s, w):
    cs, cw = an.apply(s, f), an.apply(w, f)
    recs = []
    if not cw.empty:
        t = an.item_waste_table(cs, cw)
        for name, r in t[t.waste_pct > HIGH_WASTE_PCT].head(3).iterrows():
            recs.append({"title": f"High wastage detected: {name}", "priority": "High",
                         "explanation": f"{name} is wasted at {r.waste_pct:.1f}% of prepared quantity, above the {HIGH_WASTE_PCT:.0f}% threshold.",
                         "data": f"{r.waste_kg:.1f} kg wasted, cost ₹{r.waste_cost:,.0f} in the selected period",
                         "action": f"Cut the daily prep batch for {name} by 10-15% and prepare in smaller, staggered batches."})
        share = cw[cw.reason == "Overproduction"].cost.sum() / cw.cost.sum() * 100
        if share > OVERPROD_SHARE:
            recs.append({"title": "Overproduction is a major waste driver", "priority": "Medium",
                         "explanation": f"{share:.0f}% of waste cost comes from overproduction (threshold {OVERPROD_SHARE:.0f}%).",
                         "data": f"₹{cw[cw.reason == 'Overproduction'].cost.sum():,.0f} lost to overproduction",
                         "action": "Use the weekday forecast on the Demand page to set prep quantities."})
    inv = InventoryItem.query.all()
    for i in inv:
        status = an.stock_status(i)
        if status == "Out of Stock":
            recs.append({"title": f"Out of stock: {i.name}", "priority": "High",
                         "explanation": f"{i.name} has no stock; dishes using it may be unavailable.",
                         "data": f"Stock 0 {i.unit}, minimum {i.min_stock:g} {i.unit}", "action": "Place a purchase order immediately."})
        elif status == "Low Stock":
            recs.append({"title": f"Low stock: {i.name}", "priority": "Medium",
                         "explanation": f"{i.name} is at or below its minimum level.",
                         "data": f"Stock {i.stock:g} {i.unit}, minimum {i.min_stock:g} {i.unit}", "action": "Reorder and increase monitoring frequency."})
        elif status == "Expiring Soon":
            days = (i.expiry_date - date.today()).days
            recs.append({"title": f"Expiring soon: {i.name}", "priority": "Medium",
                         "explanation": f"{i.name} expires in {days} day(s) with {i.stock:g} {i.unit} on hand.",
                         "data": f"Value at risk ₹{i.stock * i.unit_cost:,.0f}",
                         "action": "Use it in today's specials and review purchase quantities."})
    if not cs.empty:
        cat = cs.groupby("category").revenue.sum().sort_values(ascending=False)
        recs.append({"title": f"Focus on {cat.index[0]}", "priority": "Low",
                     "explanation": f"{cat.index[0]} generates {cat.iloc[0] / cat.sum() * 100:.0f}% of revenue.",
                     "data": f"₹{cat.iloc[0]:,.0f} of ₹{cat.sum():,.0f}", "action": "Protect availability and promote high-margin items in this category."})
        items = cs.groupby("item").revenue.sum().sort_values()
        if len(items) >= 5:
            low = items.head(3)
            recs.append({"title": "Investigate low-performing items", "priority": "Low",
                         "explanation": "These items earn the least revenue in the selected period.",
                         "data": "; ".join(f"{n} (₹{v:,.0f})" for n, v in low.items()),
                         "action": "Review pricing, placement or consider replacing them."})
    order = {"High": 0, "Medium": 1, "Low": 2}
    return sorted(recs, key=lambda r: order[r["priority"]])
