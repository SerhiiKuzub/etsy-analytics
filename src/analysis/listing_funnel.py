"""Воронка оголошень: перегляди, вподобання, продажі. Магазин задає змінна SHOP.
Результат лише для себе: у списках є назви товарів, у README йдуть лише відсотки."""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))
from src.shop import DB_NAME, RAW, SHOP

os.environ["POSTGRES_DB"] = DB_NAME  # до імпорту data_layer
import pandas as pd
from data_layer import read_df

rows = []
for state in ("active", "inactive", "sold_out", "expired"):
    d = json.loads((RAW / "listings" / f"{state}.json").read_text(encoding="utf-8"))
    for it in (d["results"] if isinstance(d, dict) else d):
        rows.append({
            "listing_id": it["listing_id"],
            "title": " ".join(it["title"].split()),
            "state": state,
            "views": it.get("views") or 0,
            "favs": it.get("num_favorers") or 0,
            "created": it.get("original_creation_timestamp"),
        })
lst = pd.DataFrame(rows)

sales = read_df("select listing_id, sum(quantity) as units from analytics.v_item_facts group by 1")
lst = lst.merge(sales, on="listing_id", how="left").fillna({"units": 0})
lst["units"] = lst["units"].astype(int)

age = (time.time() - lst["created"]) / (365.25 * 24 * 3600)
lst["age_years"] = age.clip(lower=0.25)  # щоб зовсім нові не давали величезних значень
lst["views_per_year"] = lst["views"] / lst["age_years"]

print(f"Магазин {SHOP.upper()}")
print(lst.groupby("state").agg(
    оголошень=("listing_id", "count"), перегляди=("views", "sum"), продано_штук=("units", "sum")
).to_string())

act = lst[lst["state"] == "active"].copy()
conv = 100 * act["units"].sum() / act["views"].sum()
print(f"\nАктивних оголошень: {len(act)}, без жодного продажу: {(act['units'] == 0).sum()}")
print(f"Загальна конверсія активних (штук на 100 переглядів): {conv:.2f}")

med = act["views_per_year"].median()
cols = ["title", "views", "favs", "units", "age_years"]

print("\nБагато переглядів на рік (вище медіани), але жодного продажу:")
a = act[(act["views_per_year"] >= med) & (act["units"] == 0)]
print(a.sort_values("views", ascending=False).head(8)[cols].round(1).to_string(index=False))

print("\nМало переглядів на рік (нижче медіани), але є продажі:")
b = act[(act["views_per_year"] < med) & (act["units"] >= 2)].copy()
b["units_per_100_views"] = (100 * b["units"] / b["views"]).round(1)
print(b.sort_values("units_per_100_views", ascending=False).head(8)[cols + ["units_per_100_views"]].round(1).to_string(index=False))

import re


def kind(title: str) -> str:
    t = title.lower()
    if "bookmark" in t:
        return "закладка"
    if "keychain" in t:
        return "брелок"
    if "ornament" in t:
        return "ялинкова прикраса"
    if re.search(r"\bcar\b", t):
        return "авто-аксесуар"
    return "інше"


def summary(frame: pd.DataFrame, by: str) -> pd.DataFrame:
    g = frame.groupby(by, observed=True).agg(
        оголошень=("listing_id", "count"), перегляди=("views", "sum"), штук=("units", "sum")
    )
    g["штук_на_100_переглядів"] = (100 * g["штук"] / g["перегляди"]).round(2)
    g["переглядів_на_оголошення"] = (g["перегляди"] / g["оголошень"]).round(0)
    return g


act["тип"] = act["title"].map(kind)
print("\nПо типах товару (активні):")
print(summary(act, "тип").sort_values("штук_на_100_переглядів", ascending=False).to_string())

act["вік"] = pd.cut(act["age_years"], [0, 1, 2, 3, 100], labels=["до 1 року", "1-2", "2-3", "понад 3"])
print("\nПо віку оголошення (активні):")
print(summary(act, "вік").to_string())