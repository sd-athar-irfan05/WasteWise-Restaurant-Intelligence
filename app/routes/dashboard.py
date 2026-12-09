from flask import Blueprint, render_template, jsonify, request
from .common import login_required
from ..services import analytics as an, recommendations as rec

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("dashboard.html", page="dashboard", title="Executive Dashboard")


@bp.route("/api/meta")
@login_required
def api_meta():
    return jsonify(an.meta())


@bp.route("/api/dashboard")
@login_required
def api_dashboard():
    return jsonify(an.dashboard_payload(an.make_filters(request.args)))


@bp.route("/api/recommendations")
@login_required
def api_recommendations():
    s, w = an.frames()
    return jsonify(rec.build(an.make_filters(request.args, s), s, w))


@bp.route("/recommendations")
@login_required
def recommendations_page():
    return render_template("recommendations.html", page="recommendations", title="Smart Recommendations")
