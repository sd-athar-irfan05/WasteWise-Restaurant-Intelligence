"""Create tables, load CSVs from data/raw/, and add the demo user.  Usage: python scripts/initialize_database.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pandas as pd
from werkzeug.security import generate_password_hash
from app import create_app, db
from app.models import User, MenuItem, Sale, FoodWaste, InventoryItem

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
DEMO = {"name": "Demo Owner", "email": "demo@wastewise.app", "password": "Demo@1234"}


def seed(app=None):
    app = app or create_app()
    if not os.path.exists(os.path.join(RAW, "sales.csv")):
        from generate_dataset import RAW as _r, build  # noqa
        os.makedirs(RAW, exist_ok=True)
        for n, df in zip(["menu_items", "sales", "food_waste", "inventory"], build()):
            df.to_csv(os.path.join(RAW, f"{n}.csv"), index=False)
    with app.app_context():
        db.drop_all(); db.create_all()
        for model, name, dates in [(MenuItem, "menu_items", []), (Sale, "sales", ["date"]),
                                   (FoodWaste, "food_waste", ["date"]), (InventoryItem, "inventory", ["expiry_date"])]:
            df = pd.read_csv(os.path.join(RAW, f"{name}.csv"))
            for c in dates:
                df[c] = pd.to_datetime(df[c]).dt.date
            db.session.bulk_insert_mappings(model, df.to_dict("records"))
            db.session.commit()
            print(f"loaded {len(df):>6} rows into {name}")
        db.session.add(User(name=DEMO["name"], email=DEMO["email"], password_hash=generate_password_hash(DEMO["password"])))
        db.session.commit()
        print("demo user:", DEMO["email"], "/", DEMO["password"])


if __name__ == "__main__":
    seed()
