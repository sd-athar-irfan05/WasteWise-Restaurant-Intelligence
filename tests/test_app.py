import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..")); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from datetime import date, timedelta
import pandas as pd
import pytest
from app import create_app, db
from app.models import InventoryItem, MenuItem, Sale, FoodWaste
from app.services import analytics as an, forecasting as fc, recommendations as rec


@pytest.fixture()
def client(tmp_path):
    app = create_app({"TESTING": True, "CSRF_ENABLED": False, "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path/'t.db'}"})
    with app.app_context():
        db.create_all()
        db.session.add_all([MenuItem(id=1, name="A", category="Main", price=100, food_cost=40, portion_kg=.5),
                            MenuItem(id=2, name="B", category="Drinks", price=50, food_cost=10, portion_kg=.25)])
        d = date(2026, 1, 10)
        db.session.add_all([Sale(order_id="O1", date=d, menu_item_id=1, quantity=2, revenue=200), Sale(order_id="O1", date=d, menu_item_id=2, quantity=2, revenue=100),
                            Sale(order_id="O2", date=d, menu_item_id=1, quantity=1, revenue=100),
                            FoodWaste(date=d, menu_item_id=1, quantity_kg=.5, reason="Overproduction", cost=40)])
        db.session.add_all([InventoryItem(name="Fish", category="Meat", stock=0, unit="kg", min_stock=5, unit_cost=400, expiry_date=date.today() + timedelta(days=30)),
                            InventoryItem(name="Milk", category="Dairy", stock=50, unit="L", min_stock=5, unit_cost=60, expiry_date=date.today() + timedelta(days=2))])
        db.session.commit()
        from app.models import User
        from werkzeug.security import generate_password_hash
        db.session.add(User(name="T", email="t@x.com", password_hash=generate_password_hash("password1"))); db.session.commit()
    c = app.test_client()
    return c


def login(c):
    return c.post("/login", data={"email": "t@x.com", "password": "password1"})


def test_protected_routes_redirect(client):
    assert client.get("/").status_code == 302
    assert client.get("/api/dashboard").status_code == 401


def test_login_register_logout(client):
    assert login(client).status_code == 302
    assert client.get("/").status_code == 200
    r = client.post("/register", data={"name": "N", "email": "bad", "password": "x"}); assert b"valid email" in r.data
    client.post("/register", data={"name": "N", "email": "n@x.com", "password": "longenough"})
    assert client.post("/login", data={"email": "n@x.com", "password": "wrong"}).status_code == 200
    client.post("/logout"); assert client.get("/").status_code == 302


def test_csrf_enforced(client):
    client.application.config["CSRF_ENABLED"] = True
    assert client.post("/login", data={"email": "t@x.com", "password": "password1"}).status_code == 400


def test_kpi_math(client):
    login(client)
    d = client.get("/api/dashboard?start=2026-01-01&end=2026-01-31").get_json()["kpis"]
    assert d["revenue"]["value"] == 400 and d["orders"]["value"] == 2 and d["aov"]["value"] == 200
    assert d["waste_kg"]["value"] == .5 and d["waste_cost"]["value"] == 40
    # prepared kg = sold (2*.5+2*.25+1*.5 = 2.0) + wasted .5 -> 20%
    assert d["waste_pct"]["value"] == 20.0
    assert d["inventory_value"]["value"] == 50 * 60
    assert d["opportunity"]["value"] == 12.0   # 30% of avoidable cost 40


def test_filters(client):
    login(client)
    assert client.get("/api/sales?start=2026-01-01&end=2026-01-31&category=Drinks").get_json()["total"] == 100
    assert client.get("/api/sales?start=2026-01-01&end=2026-01-31&item_id=1").get_json()["total"] == 300
    assert client.get("/api/sales?start=2026-02-01&end=2026-02-28").get_json()["total"] == 0


def test_inventory_crud_and_status(client):
    login(client)
    client.post("/inventory/save", data={"name": "Rice", "category": "Grains", "unit": "kg", "stock": "10", "min_stock": "20", "unit_cost": "50", "expiry_date": ""})
    with client.application.app_context():
        item = InventoryItem.query.filter_by(name="Rice").one(); assert an.stock_status(item) == "Low Stock"; iid = item.id
        assert an.stock_status(InventoryItem.query.filter_by(name="Fish").one()) == "Out of Stock"
        assert an.stock_status(InventoryItem.query.filter_by(name="Milk").one()) == "Expiring Soon"
    client.post(f"/inventory/{iid}/consume", data={"quantity": "4"})
    client.post("/inventory/save", data={"id": iid, "name": "Rice", "category": "Grains", "unit": "kg", "stock": "-1", "min_stock": "1", "unit_cost": "1"})  # rejected
    with client.application.app_context():
        assert db.session.get(InventoryItem, iid).stock == 6
    client.post(f"/inventory/{iid}/delete")
    with client.application.app_context():
        assert db.session.get(InventoryItem, iid) is None


def test_csv_exports(client):
    login(client)
    for url, head in [("/waste/export.csv", "date,item"), ("/inventory/export.csv", "item,category"), ("/reports/sales.csv?start=2026-01-01&end=2026-01-31", "order_id"),
                      ("/reports/monthly.csv?start=2026-01-01&end=2026-01-31", "month")]:
        r = client.get(url); assert r.status_code == 200 and r.mimetype == "text/csv" and r.data.decode().startswith(head)


def test_all_pages_and_apis_load(client):
    login(client)
    for u in ["/", "/sales", "/waste", "/inventory", "/demand", "/recommendations", "/reports", "/api/meta", "/api/waste", "/api/demand", "/api/recommendations"]:
        assert client.get(u).status_code == 200, u


def test_recommendations_rules(client):
    with client.application.app_context():
        s, w = an.frames(); f = an.make_filters({"start": "2026-01-01", "end": "2026-01-31"}, s)
        titles = [r["title"] for r in rec.build(f, s, w)]
        assert "Out of stock: Fish" in titles and "Expiring soon: Milk" in titles


def test_forecast_moving_average():
    idx = pd.date_range("2026-01-01", periods=28)
    daily = pd.Series([10 if d.dayofweek < 5 else 30 for d in idx], index=idx)
    out = fc.moving_average_forecast(daily, horizon=7)
    for d, v in out.items():
        assert v == (10 if d.dayofweek < 5 else 30)
    assert fc.backtest_error(daily) == 0.0
