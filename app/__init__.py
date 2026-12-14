"""WasteWise application factory."""
import os, secrets
from flask import Flask, abort, request, session, render_template
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object("config.Config")
    if overrides:
        app.config.update(overrides)
    if app.config.get("SQLALCHEMY_DATABASE_URI", "").startswith("sqlite:"):
        os.makedirs(os.path.join(app.root_path, "..", "instance"), exist_ok=True)
    db.init_app(app)

    from .routes import auth, dashboard, sales, waste, inventory, demand, reports
    for mod in (auth, dashboard, sales, waste, inventory, demand, reports):
        app.register_blueprint(mod.bp)

    @app.before_request
    def csrf_protect():
        if app.config["CSRF_ENABLED"] and request.method == "POST":
            sent = request.form.get("_csrf") or request.headers.get("X-CSRF-Token")
            if not sent or sent != session.get("_csrf"):
                abort(400, "Invalid or missing CSRF token")

    @app.context_processor
    def inject_globals():
        session.setdefault("_csrf", secrets.token_hex(16))
        return {"csrf_token": session["_csrf"]}

    @app.errorhandler(404)
    def not_found(_):
        return render_template("error.html", code=404, msg="That page doesn't exist."), 404

    @app.errorhandler(400)
    def bad_request(e):
        return render_template("error.html", code=400, msg=getattr(e, "description", "Bad request")), 400

    return app
