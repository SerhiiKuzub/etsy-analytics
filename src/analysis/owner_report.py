"""Звіт для власниці малого магазину (HTML). Реальні дані: лише локально, reports/ у .gitignore."""
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # щоб бачити src.shop
sys.path.insert(0, str(ROOT / "dashboard"))
from src.shop import DB_NAME, SHOP

os.environ["POSTGRES_DB"] = DB_NAME  # має бути до імпорту data_layer

import pandas as pd
from data_layer import read_df, use_demo

if use_demo():
    sys.exit("Немає налаштувань Postgres у .env: звіт не створено.")

df = read_df("select * from analytics.v_item_facts")
for col in ["revenue", "profit"]:
    df[col] = df[col].astype(float)
df["order_date"] = pd.to_datetime(df["order_date"])
df["year"] = df["order_date"].dt.year
df["title"] = df["title"].str.split().str.join(" ")  # прибирає подвійні пробіли
known = df[df["cost_known"]]  # лише рядки з відомою собівартістю: для прибутку й маржі

today = date.today()
MONTHS = ["січень", "лютий", "березень", "квітень", "травень", "червень",
          "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"]

def html_table(d: pd.DataFrame) -> str:
    return d.to_html(index=False, border=0, na_rep="–", float_format=lambda x: f"{x:,.0f}")


# 1. Підсумок
n_orders = df["order_id"].nunique()
first, last = df["order_date"].min().date(), df["order_date"].max().date()
margin = known["profit"].sum() / known["revenue"].sum() * 100

# 2. По роках
yearly = df.groupby("year").agg(**{
    "замовлень": ("order_id", "nunique"),
    "штук": ("quantity", "sum"),
    "виручка, $": ("revenue", "sum"),
})
ky = known.groupby("year")[["revenue", "profit"]].sum()
yearly["маржа, %"] = ky["profit"] / ky["revenue"] * 100
yearly = yearly.reset_index().rename(columns={"year": "рік"})

# 3. Товари
top = known.groupby("title").agg(**{
    "штук": ("quantity", "sum"),
    "виручка, $": ("revenue", "sum"),
    "прибуток, $": ("profit", "sum"),
}).sort_values("прибуток, $", ascending=False)
top["маржа, %"] = top["прибуток, $"] / top["виручка, $"] * 100
share_top3 = top["прибуток, $"].head(3).sum() / top["прибуток, $"].sum() * 100
top10 = top.head(10).reset_index().rename(columns={"title": "товар"})

# 4. Країни (частка замовлень)
c = df.assign(країна=df["buyer_country"].str.strip()).groupby("країна")["order_id"].nunique()
c = c.sort_values(ascending=False)
countries = (c / c.sum() * 100).head(5).reset_index()
countries.columns = ["країна", "частка замовлень, %"]

# 5. Падіння продажів: той самий період (повні місяці), цей рік проти минулого
decline_html = ""
m_end = today.month - 1
if m_end >= 1:
    def period(year):
        return df[(df["year"] == year) & (df["order_date"].dt.month <= m_end)]

    prev, cur = period(today.year - 1), period(today.year)
    by = pd.concat([
        prev.groupby("title")["quantity"].sum().rename("було, шт"),
        cur.groupby("title")["quantity"].sum().rename("стало, шт"),
    ], axis=1).fillna(0).astype(int)
    by["зміна, шт"] = by["стало, шт"] - by["було, шт"]
    total_prev, total_cur = by["було, шт"].sum(), by["стало, шт"].sum()
    drops = by[by["зміна, шт"] < 0].sort_values("зміна, шт")
    if total_prev > 0 and len(drops) > 0:
        pct = (total_cur - total_prev) / total_prev * 100
        share5 = drops["зміна, шт"].head(5).sum() / drops["зміна, шт"].sum() * 100
        decline_html = (
            f"<p>Січень–{MONTHS[m_end - 1]}: {today.year - 1} рік — {total_prev} шт., "
            f"{today.year} рік — {total_cur} шт. (зміна {pct:+.0f}%).</p>"
            f"<p>П'ять товарів, що просіли найбільше, дають {share5:.0f}% усього зниження.</p>"
            f"<p class='note'>Чисел небагато, тому точний відсоток орієнтовний.</p>"
            + html_table(drops.head(5).reset_index().rename(columns={"title": "товар"}))
        )

CSS = (
    "body{font-family:Arial,sans-serif;max-width:900px;margin:30px auto;padding:0 16px;color:#222}"
    "h1{font-size:24px}h2{margin-top:32px;font-size:18px;border-bottom:1px solid #ddd}"
    "table{border-collapse:collapse;width:100%}th,td{padding:6px 10px;text-align:left;"
    "border-bottom:1px solid #eee}th{background:#f6f6f6}.note{color:#666;font-size:13px}"
)

html = f"""<!doctype html><html lang="uk"><head><meta charset="utf-8">
<title>Звіт по магазину</title><style>{CSS}</style></head><body>
<h1>Звіт по магазину</h1>
<p class="note">Дані з {first} по {last}. Створено {today}.</p>

<h2>Коротко</h2>
<p>Замовлень усього: {n_orders}. Маржа по товарах із відомою собівартістю: {margin:.0f}%
(до оплати праці). Три найприбутковіші товари дають {share_top3:.0f}% прибутку.</p>

<h2>По роках</h2>
{html_table(yearly)}

<h2>Найприбутковіші товари</h2>
{html_table(top10)}

<h2>Падіння продажів</h2>
{decline_html or "<p>Недостатньо даних для порівняння.</p>"}

<h2>Країни покупців</h2>
{html_table(countries)}

<h2>Як читати</h2>
<p class="note">Маржа — до оплати праці. До середини 2024 комісій PayPal у журналі Etsy немає,
тому маржа за той час трохи завищена. Вартість пересилки — оцінка. У товарах, прибутку й марже
враховано лише продажі з відомою собівартістю; у таблиці по роках виручка — по всіх продажах.</p>
</body></html>"""

out = ROOT / "reports"
out.mkdir(exist_ok=True)
path = out / f"owner_report_{SHOP}_{today.isoformat()}.html"
path.write_text(html, encoding="utf-8")
print("Готово:", path)