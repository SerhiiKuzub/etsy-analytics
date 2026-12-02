"""ПРИВАТНИЙ дашборд малого магазину: реальні дані, лише локально."""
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

st.set_page_config(page_title="Приватно: малий магазин", layout="wide")
st.error(f"🔒 ПРИВАТНО: реальні дані, магазин {SHOP.upper()}. Не публікувати й не комітити скріншоти.")

if use_demo():
    st.warning("Немає налаштувань Postgres у .env, показувати нічого.")
    st.stop()


@st.cache_data
def load() -> pd.DataFrame:
    df = read_df("select * from analytics.v_item_facts")
    for col in ["revenue", "etsy_fees", "cogs", "shipping_net", "profit"]:
        df[col] = df[col].astype(float)
    df["month"] = pd.to_datetime(df["month"])
    return df


df = load()
known = df[df["cost_known"]]

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Замовлень", df["order_id"].nunique())
c2.metric("Виручка (де відома собівартість)", f"${known['revenue'].sum():,.0f}")
c3.metric("Прибуток (де відома собівартість)", f"${known['profit'].sum():,.0f}")
c4.metric("Маржа", f"{known['profit'].sum() / known['revenue'].sum():.0%}")
c5.metric("Рядків без собівартості", int((~df["cost_known"]).sum()))

st.subheader("Виручка та прибуток за місяцями")
monthly = df.groupby("month")[["revenue", "profit"]].sum()
st.bar_chart(monthly)

st.subheader("Товари: прибуток і маржа")
products = (
    known.groupby(["listing_id", "title"], as_index=False)
    .agg(штук=("quantity", "sum"), виручка=("revenue", "sum"), прибуток=("profit", "sum"))
)
products["маржа"] = products["прибуток"] / products["виручка"] * 100
products = products.sort_values("прибуток", ascending=False)

st.dataframe(
    products.drop(columns="listing_id"),
    hide_index=True,
    use_container_width=True,
    column_config={
        "виручка": st.column_config.NumberColumn(format="$%.0f"),
        "прибуток": st.column_config.NumberColumn(format="$%.0f"),
        "маржа": st.column_config.NumberColumn(format="%.0f%%"),
    },
)

st.subheader("Країни: замовлення, виручка, маржа")
countries = (
    known.assign(країна=known["buyer_country"].str.strip())
    .groupby("країна", as_index=False)
    .agg(замовлень=("order_id", "nunique"), виручка=("revenue", "sum"), прибуток=("profit", "sum"))
)
countries["маржа"] = countries["прибуток"] / countries["виручка"] * 100
countries = countries.sort_values("прибуток", ascending=False)

st.dataframe(
    countries,
    hide_index=True,
    use_container_width=True,
    column_config={
        "виручка": st.column_config.NumberColumn(format="$%.0f"),
        "прибуток": st.column_config.NumberColumn(format="$%.0f"),
        "маржа": st.column_config.NumberColumn(format="%.0f%%"),
    },
)

st.caption(
    "До середини 2024 комісій PayPal у журналі немає, тож маржа за той час завищена. "
    "Пересилка це оцінка."
)