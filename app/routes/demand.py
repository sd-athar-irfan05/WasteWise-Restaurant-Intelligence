import pandas as pd
from flask import Blueprint, render_template, jsonify, request
from .common import login_required
from ..services import analytics as an, forecasting as fc

bp = Blueprint("demand", __name__)


@bp.route("/demand")
@login_required
def page():
    return render_template("demand.html", page="demand", title="Demand Analysis")


@bp.route("/api/demand")
@login_required
def api():
    s, w = an.frames()
    f = an.make_filters(request.args, s)
    d = an.apply(s, f)
    if d.empty:
        return jsonify(empty=True)
    daily = fc.daily_series(d)
    fut = fc.moving_average_forecast(daily)
    wk = daily.groupby(daily.index.dayofweek >= 5).mean()
    byq = d.groupby("item").quantity.sum().sort_values(ascending=False)
    peak = daily.sort_values(ascending=False).head(5)
    return jsonify(
        top={"labels": byq.head(8).index.tolist(), "values": [int(v) for v in byq.head(8)]},
        low={"labels": byq.tail(8).index.tolist(), "values": [int(v) for v in byq.tail(8)]},
        weekday=an.weekday_demand(d), weekend_split={"weekday": round(float(wk.get(False, 0)), 1), "weekend": round(float(wk.get(True, 0)), 1)},
        daily={"labels": [x.strftime("%d %b") for x in daily.index], "values": [int(v) for v in daily.values]},
        forecast={"labels": [x.strftime("%d %b") for x in fut], "values": [round(v, 1) for v in fut.values()],
                  "method": "Mean of the last 4 same-weekday values", "backtest_mape": fc.backtest_error(daily)},
        monthly=an.series(d, "quantity", "M"), by_category=an.grouped(d, "category", "quantity"),
        peak_days=[{"date": x.strftime("%a, %d %b %Y"), "portions": int(v)} for x, v in peak.items()])
