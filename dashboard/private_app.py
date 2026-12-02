"""ПРИВАТНИЙ дашборд малого магазину: реальні дані, лише локально."""
import os

# Має бути ДО імпорту data_layer: примусово беремо реальну базу
os.environ["POSTGRES_DB"] = "etsy_real"

import pandas as pd
import streamlit as st
from data_layer import read_df, use_demo

st.set_page_config(page_title="Приватно: малий магазин", layout="wide")
st.error("🔒 ПРИВАТНО: реальні дані магазину. Не публікувати й не комітити скріншоти.")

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

st.caption(
    "До середини 2024 комісій PayPal у журналі немає, тож маржа за той час завищена. "
    "Пересилка це оцінка."
)