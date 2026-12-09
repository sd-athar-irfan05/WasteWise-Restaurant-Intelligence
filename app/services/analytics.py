"""Pandas analytics. Every dashboard number is computed here from database records."""
from datetime import date, timedelta
import pandas as pd
from .. import db
from ..models import InventoryItem

AVOIDABLE = ["Overproduction", "Expired Food", "Spoilage", "Preparation Errors"]
OPPORTUNITY_RATE = 0.30  # assumption: 30% of avoidable waste cost can be eliminated (see docs/formulas.md)
GRAINS = {"D": "D", "W": "W-SUN", "M": "MS"}

_SALES_SQL = ("SELECT s.id, s.order_id, s.date, s.menu_item_id, s.quantity, s.revenue, m.name AS item, "
              "m.category, m.portion_kg FROM sales s JOIN menu_items m ON m.id = s.menu_item_id")
_WASTE_SQL = ("SELECT w.id, w.date, w.menu_item_id, w.quantity_kg, w.reason, w.cost, m.name AS item, m.category "
              "FROM food_waste w JOIN menu_items m ON m.id = w.menu_item_id")


def frames():
    s = pd.read_sql(_SALES_SQL, db.engine, parse_dates=["date"])
    w = pd.read_sql(_WASTE_SQL, db.engine, parse_dates=["date"])
    return s, w


def meta():
    s, _ = frames()
    items = s[["menu_item_id", "item", "category"]].drop_duplicates().sort_values("item")
    return {"min": str(s.date.min().date()), "max": str(s.date.max().date()),
            "categories": sorted(items.category.unique().tolist()),
            "items": [{"id": int(r.menu_item_id), "name": r.item, "category": r.category} for r in items.itertuples()]}


def make_filters(args, s=None):
    """Build a filter dict from request args; default window = last 90 days of data."""
    s = frames()[0] if s is None else s
    mx = s.date.max()
    end = pd.to_datetime(args.get("end") or mx)
    start = pd.to_datetime(args.get("start") or (end - pd.Timedelta(days=89)))
    if start > end:
        start, end = end, start
    item = args.get("item_id")
    return {"start": start, "end": end, "category": args.get("category") or None,
            "item_id": int(item) if item and str(item).isdigit() else None, "data_min": s.date.min()}


def apply(df, f):
    m = (df.date >= f["start"]) & (df.date <= f["end"])
    if f["category"]:
        m &= df.category == f["category"]
    if f["item_id"]:
        m &= df.menu_item_id == f["item_id"]
    return df[m]


def metrics(s, w):
    revenue = float(s.revenue.sum())
    orders = int(s.order_id.nunique())
    waste_kg = float(w.quantity_kg.sum())
    waste_cost = float(w.cost.sum())
    prepared = float((s.quantity * s.portion_kg).sum()) + waste_kg  # sold kg + wasted kg
    avoidable = float(w[w.reason.isin(AVOIDABLE)].cost.sum())
    return {"revenue": revenue, "orders": orders, "waste_kg": waste_kg, "waste_cost": waste_cost,
            "waste_pct": waste_kg / prepared * 100 if prepared else 0.0,
            "aov": revenue / orders if orders else 0.0, "opportunity": avoidable * OPPORTUNITY_RATE}


def pct_change(cur, prev):
    return None if not prev else round((cur - prev) / prev * 100, 1)


def inventory_value():
    return float(sum(i.stock * i.unit_cost for i in InventoryItem.query.all()))


def kpis(f, s, w):
    cs, cw = apply(s, f), apply(w, f)
    cur = metrics(cs, cw)
    length = (f["end"] - f["start"]).days + 1
    pend = f["start"] - pd.Timedelta(days=1)
    pstart = pend - pd.Timedelta(days=length - 1)
    prev = metrics(apply(s, {**f, "start": pstart, "end": pend}), apply(w, {**f, "start": pstart, "end": pend})) \
        if pstart >= f["data_min"] else None  # only compare when a full previous period exists
    out = {k: {"value": round(v, 2), "change": pct_change(v, prev[k]) if prev else None} for k, v in cur.items()}
    out["inventory_value"] = {"value": round(inventory_value(), 2), "change": None}
    return out


def series(df, col, grain="D", f=None):
    if df.empty:
        return {"labels": [], "values": []}
    r = df.set_index("date")[col].resample(GRAINS[grain]).sum()
    return {"labels": [d.strftime("%d %b %Y") if grain != "M" else d.strftime("%b %Y") for d in r.index],
            "values": [round(float(v), 2) for v in r.values]}


def grouped(df, by, col, n=None, asc=False):
    g = df.groupby(by)[col].sum().sort_values(ascending=asc)
    g = g.head(n) if n else g
    return {"labels": g.index.tolist(), "values": [round(float(v), 2) for v in g.values]}


def weekday_demand(s):
    daily = s.set_index("date").quantity.resample("D").sum()
    avg = daily.groupby(daily.index.dayofweek).mean()
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    return {"labels": names, "values": [round(float(avg.get(i, 0)), 1) for i in range(7)]}


def dashboard_payload(f):
    s, w = frames()
    cs, cw = apply(s, f), apply(w, f)
    g = grouped
    rev_m, waste_m = series(cs, "revenue", "M"), series(cw, "cost", "M")
    return {"kpis": kpis(f, s, w),
            "revenue_trend": series(cs, "revenue", "D"), "waste_trend": series(cw, "quantity_kg", "D"),
            "sales_by_category": g(cs, "category", "revenue"), "top_items": g(cs, "item", "revenue", 8),
            "wasted_items": g(cw, "item", "cost", 8), "weekday_demand": weekday_demand(cs),
            "waste_by_category": g(cw, "category", "cost"),
            "revenue_vs_waste": {"labels": rev_m["labels"], "revenue": rev_m["values"],
                                 "waste": [round(float(v), 2) for v in
                                           cw.set_index("date").cost.resample("MS").sum().reindex(
                                               cs.set_index("date").revenue.resample("MS").sum().index, fill_value=0)]}}


def item_waste_table(s, w):
    """Per-item prepared vs wasted quantities and waste rate."""
    sold = s.assign(kg=s.quantity * s.portion_kg).groupby("item").kg.sum()
    wk = w.groupby("item").agg(waste_kg=("quantity_kg", "sum"), waste_cost=("cost", "sum"))
    t = wk.join(sold.rename("sold_kg"), how="left").fillna(0)
    t["waste_pct"] = t.waste_kg / (t.sold_kg + t.waste_kg) * 100
    return t.sort_values("waste_cost", ascending=False)


def stock_status(item, today=None):
    today = today or date.today()
    if item.stock <= 0:
        return "Out of Stock"
    if item.expiry_date and (item.expiry_date - today).days <= 7:
        return "Expiring Soon"
    if item.stock <= item.min_stock:
        return "Low Stock"
    return "In Stock"
