"""Повторні покупці: скільки покупців робили більше одного замовлення.
Виводить лише кількості й відсотки. Магазин задає змінна SHOP."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))
from src.shop import DB_NAME, SHOP

os.environ["POSTGRES_DB"] = DB_NAME  # до імпорту data_layer
from data_layer import read_df

df = read_df("select order_id, buyer_hash from analytics.v_item_facts")
orders = df.drop_duplicates("order_id").dropna(subset=["buyer_hash"])
per_buyer = orders.groupby("buyer_hash")["order_id"].nunique()

buyers = len(per_buyer)
repeat = per_buyer[per_buyer > 1]
print(f"Магазин {SHOP.upper()}: покупців {buyers}, замовлень {len(orders)}")
print(f"Повторних покупців: {len(repeat)} ({len(repeat) / buyers:.0%})")
print(f"Частка замовлень від повторних: {repeat.sum() / len(orders):.0%}")
print("Розподіл (замовлень на покупця: покупців):")
print(per_buyer.value_counts().sort_index().to_string())