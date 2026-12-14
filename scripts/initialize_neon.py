"""Create missing PostgreSQL tables and safely import the bundled CSV data."""
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from app import create_app, db
from app.models import FoodWaste, InventoryItem, MenuItem, Sale, User


RAW_DIR = PROJECT_ROOT / "data" / "raw"
BATCH_SIZE = 1000


def parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date() if value else None


def rows_for(model, record):
    if model is MenuItem:
        return {
            "id": int(record["id"]),
            "name": record["name"],
            "category": record["category"],
            "price": float(record["price"]),
            "food_cost": float(record["food_cost"]),
            "portion_kg": float(record["portion_kg"]),
        }
    if model is Sale:
        return {
            "id": int(record["id"]),
            "order_id": record["order_id"],
            "date": parse_date(record["date"]),
            "menu_item_id": int(record["menu_item_id"]),
            "quantity": int(record["quantity"]),
            "revenue": float(record["revenue"]),
        }
    if model is FoodWaste:
        return {
            "id": int(record["id"]),
            "date": parse_date(record["date"]),
            "menu_item_id": int(record["menu_item_id"]),
            "quantity_kg": float(record["quantity_kg"]),
            "reason": record["reason"],
            "cost": float(record["cost"]),
        }
    if model is InventoryItem:
        return {
            "id": int(record["id"]),
            "name": record["name"],
            "category": record["category"],
            "stock": float(record["stock"]),
            "unit": record["unit"],
            "min_stock": float(record["min_stock"]),
            "unit_cost": float(record["unit_cost"]),
            "expiry_date": parse_date(record["expiry_date"]),
        }
    raise ValueError("Unsupported import model")


def import_csv(connection, model, filename):
    table = model.__table__
    inserted = 0
    skipped = 0
    batch = []

    def write_batch(records):
        statement = insert(table).values(records).on_conflict_do_nothing(
            index_elements=[table.c.id]
        ).returning(table.c.id)
        inserted_count = len(connection.execute(statement).fetchall())
        return inserted_count, len(records) - inserted_count

    with (RAW_DIR / filename).open("r", newline="", encoding="utf-8-sig") as source:
        for record in csv.DictReader(source):
            batch.append(rows_for(model, record))
            if len(batch) == BATCH_SIZE:
                added, ignored = write_batch(batch)
                inserted += added
                skipped += ignored
                batch.clear()

        if batch:
            added, ignored = write_batch(batch)
            inserted += added
            skipped += ignored

    return inserted, skipped


def sync_sequence(connection, model):
    table = model.__table__
    sequence = connection.execute(
        text("SELECT pg_get_serial_sequence(:table_name, 'id')"),
        {"table_name": table.name},
    ).scalar_one()
    if sequence is None:
        raise RuntimeError("No PostgreSQL ID sequence found")

    connection.execute(
        text(
            f"SELECT setval(CAST(:sequence_name AS regclass), "
            f"COALESCE(MAX(id), 1), COUNT(*) > 0) FROM \"{table.name}\""
        ),
        {"sequence_name": sequence},
    )


def main():
    load_dotenv(PROJECT_ROOT / ".env")
    database_url = os.environ.get("DATABASE_URL")
    if not database_url:
        raise SystemExit("DATABASE_URL is required; refusing to initialize.")

    try:
        scheme = urlsplit(database_url).scheme.lower()
    except ValueError:
        raise SystemExit("DATABASE_URL is invalid; refusing to initialize.") from None
    if scheme not in {"postgres", "postgresql", "postgresql+psycopg"}:
        raise SystemExit("DATABASE_URL must use PostgreSQL; refusing to initialize.")

    app = create_app()
    ordered_imports = (
        (MenuItem, "menu_items.csv"),
        (Sale, "sales.csv"),
        (FoodWaste, "food_waste.csv"),
        (InventoryItem, "inventory.csv"),
    )

    try:
        with app.app_context():
            db.create_all()
            summaries = []
            with db.engine.begin() as connection:
                for model, filename in ordered_imports:
                    inserted, skipped = import_csv(connection, model, filename)
                    summaries.append([model.__tablename__, inserted, skipped, 0])

                for model in (User, MenuItem, Sale, FoodWaste, InventoryItem):
                    sync_sequence(connection, model)

                for summary, (model, _) in zip(summaries, ordered_imports):
                    summary[3] = connection.execute(
                        select(func.count()).select_from(model.__table__)
                    ).scalar_one()

        for table_name, inserted, skipped, final_count in summaries:
            print(
                f"{table_name}: inserted={inserted} skipped={skipped} "
                f"final_rows={final_count}"
            )
    except Exception:
        raise SystemExit(
            "Neon initialization failed; imported data transaction rolled back."
        ) from None


if __name__ == "__main__":
    main()
