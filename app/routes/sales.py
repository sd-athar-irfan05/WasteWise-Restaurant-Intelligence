from flask import Blueprint, render_template, jsonify, request
from .common import login_required
from ..services import analytics as an

bp = Blueprint("sales", __name__)


@bp.route("/sales")
@login_required
def page():
    return render_template("sales.html", page="sales", title="Sales Analytics")


@bp.route("/api/sales")
@login_required
def api():
    s, _ = an.frames()
    f = an.make_filters(request.args, s)
    d = an.apply(s, f)
    grain = request.args.get("grain", "D")
    grain = grain if grain in an.GRAINS else "D"
    rev = float(d.revenue.sum()); orders = int(d.order_id.nunique())
    by_item = d.groupby("item").revenue.sum().sort_values()
    return jsonify(total=round(rev, 2), orders=orders, aov=round(rev / orders, 2) if orders else 0,
                   trend=an.series(d, "revenue", grain), by_category=an.grouped(d, "category", "revenue"),
                   top=an.grouped(d, "item", "revenue", 10),
                   low={"labels": by_item.head(10).index.tolist(), "values": [round(float(v), 2) for v in by_item.head(10)]})
