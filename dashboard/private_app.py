"""ПРИВАТНИЙ дашборд: реальні дані, лише локально. Магазин задає змінна SHOP (за замовчуванням a)."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # корінь проєкту, щоб бачити src.shop
from src.shop import DB_NAME, SHOP

# Має бути ДО імпорту data_layer: примусово беремо реальну базу активного магазину
os.environ["POSTGRES_DB"] = DB_NAME

import pandas as pd
import streamlit as st
from data_layer import read_df, use_demo

st.set_page_config(page_title=f"Приватно: магазин {SHOP.upper()}", layout="wide")
st.error(f"🔒 ПРИВАТНО: реальні дані, магазин {SHOP.upper()}. Не публікувати й не комітити скріншоти.")

if use_demo():
    st.warning("Немає налаштувань Postgres у .env, показувати нічого.")
    st.stop()


@st.cache_data
def load(db: str) -> pd.DataFrame:  # db у параметрі, щоб кеш не змішував магазини
    df = read_df("select * from analytics.v_item_facts")
    for col in ["revenue", "etsy_fees", "cogs", "shipping_net", "profit"]:
        df[col] = df[col].astype(float)
    df["month"] = pd.to_datetime(df["month"])
    df["title"] = df["title"].str.split().str.join(" ")  # прибирає подвійні пробіли
    return df


def show(tbl: pd.DataFrame) -> None:
    cfg = {}
    for col in ("виручка", "прибуток"):
        if col in tbl.columns:
            cfg[col] = st.column_config.NumberColumn(format="$%.0f")
    if "маржа" in tbl.columns:
        cfg["маржа"] = st.column_config.NumberColumn(format="%.0f%%")
    st.dataframe(tbl, hide_index=True, use_container_width=True, column_config=cfg)


df = load(DB_NAME)
known = df[df["cost_known"]]
has_costs = len(known) > 0

if has_costs:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Замовлень", df["order_id"].nunique())
    c2.metric("Виручка (де відома собівартість)", f"${known['revenue'].sum():,.0f}")
    c3.metric("Прибуток (де відома собівартість)", f"${known['profit'].sum():,.0f}")
    c4.metric("Маржа", f"{known['profit'].sum() / known['revenue'].sum():.0%}")
    c5.metric("Рядків без собівартості", int((~df["cost_known"]).sum()))
else:
    st.info("Собівартість ще не заведена: прибуток і маржа не рахуються, лише виручка, комісії й замовлення.")
    c1, c2, c3 = st.columns(3)
    c1.metric("Замовлень", df["order_id"].nunique())
    c2.metric("Виручка", f"${df['revenue'].sum():,.0f}")
    c3.metric("Комісії Etsy, % виручки", f"{abs(df['etsy_fees'].sum()) / df['revenue'].sum():.0%}")

st.subheader("Виручка" + (" та прибуток" if has_costs else "") + " за місяцями")
st.bar_chart(df.groupby("month")[["revenue", "profit"] if has_costs else ["revenue"]].sum())

st.subheader("Товари")
src = known if has_costs else df
agg = {"штук": ("quantity", "sum"), "виручка": ("revenue", "sum")}
if has_costs:
    agg["прибуток"] = ("profit", "sum")
products = src.groupby("title", as_index=False).agg(**agg)
if has_costs:
    products["маржа"] = products["прибуток"] / products["виручка"] * 100
show(products.sort_values("прибуток" if has_costs else "виручка", ascending=False))

st.subheader("Країни")
agg = {"замовлень": ("order_id", "nunique"), "виручка": ("revenue", "sum")}
if has_costs:
    agg["прибуток"] = ("profit", "sum")
countries = src.assign(країна=src["buyer_country"].str.strip()).groupby("країна", as_index=False).agg(**agg)
if has_costs:
    countries["маржа"] = countries["прибуток"] / countries["виручка"] * 100
show(countries.sort_values("прибуток" if has_costs else "виручка", ascending=False))

st.caption(
    "До середини 2024 комісій PayPal у журналі немає, тож маржа за той час завищена. "
    "Пересилка це оцінка."
)