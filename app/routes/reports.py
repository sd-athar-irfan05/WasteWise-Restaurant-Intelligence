from flask import Blueprint, render_template, request
from .common import login_required, csv_response
from ..services import analytics as an

bp = Blueprint("reports", __name__)


def monthly_report(f):
    import pandas as pd
    s, w = an.frames()
    cs, cw = an.apply(s, f), an.apply(w, f)
    rev = cs.groupby(cs.date.dt.to_period("M").astype(str)).agg(revenue=("revenue", "sum"), orders=("order_id", "nunique"))
    ws = cw.groupby(cw.date.dt.to_period("M").astype(str)).agg(waste_kg=("quantity_kg", "sum"), waste_cost=("cost", "sum"))
    t = rev.join(ws, how="left").fillna(0)
    t["aov"] = t.revenue / t.orders
    t["waste_cost_pct_of_revenue"] = t.waste_cost / t.revenue * 100
    t.index.name = "month"
    return t.round(2).reset_index()


@bp.route("/reports")
@login_required
def page():
    f = an.make_filters(request.args)
    return render_template("reports.html", page="reports", title="Reports", monthly=monthly_report(f).to_dict("records"),
                           start=f["start"].date(), end=f["end"].date())


@bp.route("/reports/<kind>.csv")
@login_required
def export(kind):
    s, w = an.frames()
    f = an.make_filters(request.args, s)
    if kind == "sales":
        d = an.apply(s, f)[["order_id", "date", "item", "category", "quantity", "revenue"]].copy()
        d["date"] = d["date"].dt.strftime("%Y-%m-%d")
        return csv_response(d, "sales_report.csv")
    if kind == "waste":
        d = an.apply(w, f)[["date", "item", "category", "quantity_kg", "reason", "cost"]].copy()
        d["date"] = d["date"].dt.strftime("%Y-%m-%d")
        return csv_response(d, "waste_report.csv")
    if kind == "monthly":
        return csv_response(monthly_report(f), "monthly_performance.csv")
    return ("Unknown report", 404)
