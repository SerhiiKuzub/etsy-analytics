"""Порівняння того самого періоду (січень до останнього повного місяця) за роками.
Лише кількості. Магазин задає змінна SHOP."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))
from src.shop import DB_NAME, SHOP

os.environ["POSTGRES_DB"] = DB_NAME  # до імпорту data_layer
import pandas as pd
from data_layer import read_df
from scipy.stats import beta

LAST_MONTH = 11  # останній повний місяць (листопад)

df = read_df("select order_id, order_date from analytics.v_item_facts")
df["order_date"] = pd.to_datetime(df["order_date"])
df["year"] = df["order_date"].dt.year
df["month"] = df["order_date"].dt.month
part = df[df["month"] <= LAST_MONTH]
orders = part.groupby("year")["order_id"].nunique()


def ratio_ci(n0, n1, a=0.05):
    """Точний інтервал відношення двох лічильників Пуассона (через біноміальний)."""
    lo = beta.ppf(a / 2, n1, n0 + 1)
    hi = beta.ppf(1 - a / 2, n1 + 1, n0)
    return lo / (1 - lo), hi / (1 - hi)


print(f"Магазин {SHOP.upper()}, замовлень за січень-місяць №{LAST_MONTH}:")
print(orders.to_string())
for y0, y1 in [(2024, 2025), (2025, 2026)]:
    n0, n1 = int(orders[y0]), int(orders[y1])
    lo, hi = ratio_ci(n0, n1)
    print(f"{y1} проти {y0}: {n0} -> {n1}, відношення {n1 / n0:.2f}, 95% інтервал {lo:.2f}-{hi:.2f}")

print("\nЗамовлень за місяцями:")
monthly = part.groupby(["month", "year"])["order_id"].nunique().unstack("year").fillna(0).astype(int)
print(monthly[[2024, 2025, 2026]].to_string())