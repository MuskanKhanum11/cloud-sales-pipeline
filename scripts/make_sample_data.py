"""Creates data/sample_sales.csv: about 500 good rows plus deliberately broken ones,
so you can watch the pipeline catch them."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
regions = ["North", "South", "East", "West"]
catalog = {
    "Grocery": [("Basmati Rice 5kg", 480, 360), ("Filter Coffee 500g", 390, 270)],
    "Electronics": [("Wireless Earbuds", 2499, 1700), ("Smart Watch", 3999, 2900)],
    "Apparel": [("Cotton Kurta", 899, 480), ("Running Shoes", 2799, 1750)],
    "Home & Kitchen": [("Steel Water Bottle", 549, 300), ("LED Desk Lamp", 799, 460)],
}

rows = []
start = date(2026, 1, 1)
for i in range(500):
    category = random.choice(list(catalog))
    product, price, cost = random.choice(catalog[category])
    rows.append([f"ORD-{1000 + i}", (start + timedelta(days=random.randint(0, 150))).isoformat(),
                 random.choice(regions), category, product, random.randint(1, 4), price, cost])

# Deliberate problems
bad = [
    ["ORD-9001", "2026-02-30", "North", "Grocery", "Basmati Rice 5kg", 2, 480, 360],   # impossible date
    ["ORD-9002", "05/03/2026", "South", "Apparel", "Cotton Kurta", 1, 899, 480],       # wrong date format
    ["ORD-9003", "2026-03-05", "", "Apparel", "Cotton Kurta", 1, 899, 480],            # empty region
    ["ORD-9004", "2026-03-05", "East", "Apparel", "Cotton Kurta", 0, 899, 480],        # quantity zero
    ["ORD-9005", "2026-03-05", "East", "Apparel", "Cotton Kurta", 1.5, 899, 480],      # fractional quantity
    ["ORD-9006", "2026-03-05", "West", "Electronics", "Smart Watch", 1, "abc", 2900],  # price not a number
    ["ORD-9007", "2026-03-05", "West", "Electronics", "Smart Watch", 1, -3999, 2900],  # negative price
    ["ORD-9008", "2099-01-01", "West", "Electronics", "Smart Watch", 1, 3999, 2900],   # future date
]
rows += bad
rows.append(list(rows[10]))  # an exact duplicate of an earlier order
random.shuffle(rows)

out = Path(__file__).resolve().parent.parent / "data" / "sample_sales.csv"
out.parent.mkdir(exist_ok=True)
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["orderId", "date", "region", "category", "product", "quantity", "unitPrice", "unitCost"])
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out}")
