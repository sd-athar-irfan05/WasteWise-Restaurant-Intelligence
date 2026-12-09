from flask import Blueprint, render_template, jsonify, request
from .common import login_required, csv_response
from ..services import analytics as an

bp = Blueprint("waste", __name__)
COLS = {"date": "date", "item": "item", "category": "category", "quantity": "quantity_kg", "reason": "reason", "cost": "cost"}


def _table(args):
    s, w = an.frames()
    f = an.make_filters(args, s)
    d = an.apply(w, f)
    if args.get("reason"):
        d = d[d.reason == args["reason"]]
    q = (args.get("q") or "").strip().lower()
    if q:
        d = d[d.item.str.lower().str.contains(q, regex=False) | d.category.str.lower().str.contains(q, regex=False)
              | d.reason.str.lower().str.contains(q, regex=False)]
    col = COLS.get(args.get("sort"), "date")
    d = d.sort_values(col, ascending=args.get("dir") == "asc")
    return s, f, d


def _rows(d):
    return d.assign(unit="kg").rename(columns={"quantity_kg": "quantity"})[
        ["date", "item", "category", "quantity", "unit", "reason", "cost"]]


@bp.route("/waste")
@login_required
def page():
    return render_template("waste.html", page="waste", title="Food Waste Analytics")


@bp.route("/api/waste")
@login_required
def api():
    s, f, d = _table(request.args)
    page = max(1, int(request.args.get("page", 1) if str(request.args.get("page", 1)).isdigit() else 1))
    size = 15
    rows = _rows(d.iloc[(page - 1) * size: page * size]).copy()
    rows["date"] = rows["date"].dt.strftime("%Y-%m-%d")
    m = an.metrics(an.apply(s, f), d)
    return jsonify(kpis={"waste_kg": round(m["waste_kg"], 2), "waste_cost": round(m["waste_cost"], 2), "waste_pct": round(m["waste_pct"], 2)},
                   rows=rows.to_dict("records"), total=len(d), page=page, pages=max(1, -(-len(d) // size)),
                   by_reason=an.grouped(d, "reason", "cost"), by_category=an.grouped(d, "category", "cost"),
                   items=an.grouped(d, "item", "cost", 10), trend=an.series(d, "quantity_kg", request.args.get("grain", "D") if request.args.get("grain") in an.GRAINS else "D"))


@bp.route("/waste/export.csv")
@login_required
def export():
    _, _, d = _table(request.args)
    out = _rows(d).copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")
    return csv_response(out, "food_waste.csv")
