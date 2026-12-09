"""Generate the SYNTHETIC restaurant dataset (12 months) into data/raw/.
All values are randomly generated (seed=42) - this is not real restaurant data."""
import os
from datetime import date, timedelta
import numpy as np
import pandas as pd

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")
rng = np.random.default_rng(42)

# name, category, price, food_cost, portion_kg, popularity, base waste rate
MENU = [
    ("Paneer Tikka", "Starters", 280, 95, .20, 1.0, .08), ("Veg Spring Rolls", "Starters", 180, 55, .15, .9, .06),
    ("Chicken 65", "Starters", 260, 90, .20, .8, .07), ("Tomato Soup", "Starters", 120, 30, .25, .7, .10),
    ("Butter Chicken", "Main Course", 360, 130, .35, 1.3, .07), ("Paneer Butter Masala", "Main Course", 320, 105, .30, 1.2, .09),
    ("Dal Makhani", "Main Course", 240, 60, .30, 1.0, .12), ("Veg Biryani", "Main Course", 260, 70, .40, 1.1, .14),
    ("Chicken Biryani", "Main Course", 340, 115, .45, 1.4, .10), ("Mutton Rogan Josh", "Main Course", 480, 210, .35, .5, .13),
    ("Mixed Veg Curry", "Main Course", 220, 55, .30, .6, .15), ("Fish Curry", "Main Course", 420, 170, .35, .4, .16),
    ("Butter Naan", "Breads & Rice", 60, 14, .08, 2.0, .05), ("Tandoori Roti", "Breads & Rice", 30, 7, .06, 1.6, .05),
    ("Jeera Rice", "Breads & Rice", 140, 28, .25, .8, .11), ("Garlic Naan", "Breads & Rice", 75, 17, .08, 1.2, .05),
    ("Gulab Jamun", "Desserts", 110, 28, .12, .9, .06), ("Rasmalai", "Desserts", 140, 42, .15, .6, .12),
    ("Brownie with Ice Cream", "Desserts", 190, 60, .20, .7, .07), ("Masala Chai", "Beverages", 50, 10, .15, 1.8, .04),
    ("Fresh Lime Soda", "Beverages", 80, 16, .30, 1.3, .04), ("Mango Lassi", "Beverages", 130, 36, .30, 1.0, .06),
    ("Cold Coffee", "Beverages", 150, 38, .30, .9, .05), ("Buttermilk", "Beverages", 60, 12, .25, .6, .08),
]
REASONS = ["Overproduction", "Expired Food", "Spoilage", "Preparation Errors", "Customer Leftovers"]

# name, category, stock, unit, min_stock, unit_cost, expiry offset (days from today)
INVENTORY = [
    ("Tomatoes", "Produce", 14, "kg", 10, 40, 4), ("Onions", "Produce", 60, "kg", 40, 32, 20), ("Spinach", "Produce", 3, "kg", 6, 50, 2),
    ("Capsicum", "Produce", 9, "kg", 8, 70, 5), ("Green Chilli", "Produce", 2, "kg", 3, 90, 6), ("Coriander", "Produce", 1.5, "kg", 2, 120, 3),
    ("Lemons", "Produce", 8, "kg", 10, 110, 9), ("Paneer", "Dairy", 18, "kg", 12, 320, 6), ("Milk", "Dairy", 40, "L", 30, 58, 4),
    ("Curd", "Dairy", 22, "kg", 15, 80, 5), ("Butter", "Dairy", 12, "kg", 8, 480, 60), ("Cream", "Dairy", 6, "L", 5, 220, 5),
    ("Chicken", "Meat & Seafood", 35, "kg", 25, 210, 3), ("Mutton", "Meat & Seafood", 12, "kg", 8, 720, 3), ("Fish", "Meat & Seafood", 0, "kg", 6, 480, 2),
    ("Basmati Rice", "Grains & Staples", 120, "kg", 80, 110, 240), ("Wheat Flour", "Grains & Staples", 90, "kg", 60, 42, 150),
    ("Urad Dal", "Grains & Staples", 30, "kg", 20, 125, 300), ("Sugar", "Grains & Staples", 40, "kg", 25, 44, 400), ("Cooking Oil", "Grains & Staples", 70, "L", 50, 135, 200),
    ("Garam Masala", "Spices", 4, "kg", 3, 600, 180), ("Turmeric Powder", "Spices", 5, "kg", 3, 220, 250), ("Red Chilli Powder", "Spices", 2, "kg", 3, 340, 200),
    ("Tea Leaves", "Beverages", 10, "kg", 6, 480, 300), ("Coffee Powder", "Beverages", 4, "kg", 3, 950, 250), ("Mango Pulp", "Beverages", 15, "kg", 10, 190, 90),
]


def build(end=None):
    end = end or date.today() - timedelta(days=1)
    days = [end - timedelta(days=i) for i in range(364, -1, -1)]
    menu = pd.DataFrame([(i + 1, *m[:5]) for i, m in enumerate(MENU)],
                        columns=["id", "name", "category", "price", "food_cost", "portion_kg"])
    pop = np.array([m[5] for m in MENU]); pop = pop / pop.sum()
    dow_mult = {0: .85, 1: .85, 2: .95, 3: 1.0, 4: 1.25, 5: 1.5, 6: 1.4}
    sales, oid = [], 0
    for d in days:
        season = 1 + .12 * np.sin((d.timetuple().tm_yday - 60) / 365 * 2 * np.pi)
        for _ in range(max(10, int(rng.normal(48 * dow_mult[d.weekday()] * season, 5)))):
            oid += 1
            picks = rng.choice(len(MENU), size=rng.integers(1, 5), replace=False, p=pop)
            for p in picks:
                q = int(rng.integers(1, 4))
                sales.append((f"ORD-{oid:06d}", d, p + 1, q, float(q * MENU[p][2])))
    sales = pd.DataFrame(sales, columns=["order_id", "date", "menu_item_id", "quantity", "revenue"])
    sales.insert(0, "id", range(1, len(sales) + 1))

    daily = sales.groupby(["date", "menu_item_id"]).quantity.sum()
    waste = []
    for (d, mid), qty in daily.items():
        m = MENU[mid - 1]
        kg = qty * m[4] * m[6] * rng.lognormal(0, .45) * (1.25 if d.weekday() >= 4 else 1.0)
        kg = round(float(kg), 2)
        if kg < .05:
            continue
        if m[1] == "Beverages":
            w = [.1, .1, .1, .35, .35]
        elif m[6] >= .10:
            w = [.35, .2, .25, .1, .1]
        else:
            w = [.3, .1, .1, .25, .25]
        waste.append((d, mid, kg, str(rng.choice(REASONS, p=w)), round(kg * m[3] / m[4], 2)))
    waste = pd.DataFrame(waste, columns=["date", "menu_item_id", "quantity_kg", "reason", "cost"])
    waste.insert(0, "id", range(1, len(waste) + 1))

    inv = pd.DataFrame([(i + 1, *r[:6], date.today() + timedelta(days=r[6])) for i, r in enumerate(INVENTORY)],
                       columns=["id", "name", "category", "stock", "unit", "min_stock", "unit_cost", "expiry_date"])
    return menu, sales, waste, inv


if __name__ == "__main__":
    os.makedirs(RAW, exist_ok=True)
    for name, df in zip(["menu_items", "sales", "food_waste", "inventory"], build()):
        df.to_csv(os.path.join(RAW, f"{name}.csv"), index=False)
        print(f"{name}.csv: {len(df)} rows")
