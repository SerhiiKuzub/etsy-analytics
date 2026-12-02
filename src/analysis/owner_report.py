"""Звіт-дашборд для власниці магазину: один HTML-файл, зручний на телефоні.

Без зовнішніх бібліотек і скриптів: графіки це вбудований SVG, тож файл відкривається
без інтернету. Реальні дані: лише локально, папка reports/ у .gitignore.
Запуск: SHOP=b SHOP_TITLE="Etsy Shop" python src/analysis/owner_report.py
"""
import html
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))
from src.shop import DB_NAME, SHOP

os.environ["POSTGRES_DB"] = DB_NAME  # має бути до імпорту data_layer

import pandas as pd
from data_layer import read_df, use_demo

if use_demo():
    sys.exit("Немає налаштувань Postgres у .env: звіт не створено.")

TITLE = os.getenv("SHOP_TITLE") or f"Магазин {SHOP.upper()}"
MONTHS = ["січень", "лютий", "березень", "квітень", "травень", "червень",
          "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"]

df = read_df("select * from analytics.v_item_facts")
for col in ["revenue", "etsy_fees", "profit"]:
    df[col] = df[col].astype(float)
df["order_date"] = pd.to_datetime(df["order_date"])
df["year"] = df["order_date"].dt.year
df["title"] = df["title"].str.split().str.join(" ")  # зливає дублі з подвійними пробілами
known = df[df["cost_known"]]  # рядки з відомою собівартістю: лише для прибутку й маржі
has_costs = len(known) > 0
orders = df.drop_duplicates("order_id")  # один рядок на замовлення
today = date.today()

# останній повний місяць: порівнюємо однакові періоди, а не 11 місяців із 12
end_y, end_m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
cut = pd.Timestamp(end_y, end_m, 1) + pd.offsets.MonthEnd(0)


def table(d: pd.DataFrame, fmt: dict | None = None) -> str:
    fmt = fmt or {}
    head = "".join(f"<th>{html.escape(str(c))}</th>" for c in d.columns)
    body = ""
    for _, r in d.iterrows():
        cells = ""
        for c in d.columns:
            v = r[c]
            if pd.isna(v):
                s = "–"
            elif c in fmt:
                s = fmt[c](v)
            else:
                s = html.escape(str(v))
            cells += f"<td>{s}</td>"
        body += f"<tr>{cells}</tr>"
    return f'<div class="scroll"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def bar_svg(labels, values, label_every=1, width=640, height=190) -> str:
    n, top = len(values), (max(values) or 1)
    bottom, pad = 28, 18
    slot = (width - 16) / n
    bw = slot * 0.7
    out = [f'<svg viewBox="0 0 {width} {height}" role="img" style="width:100%;height:auto">']
    for i, (lab, v) in enumerate(zip(labels, values)):
        h = (height - bottom - pad) * v / top
        x = 8 + i * slot + (slot - bw) / 2
        y = height - bottom - h
        cx = x + bw / 2
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="2" fill="var(--bar)"/>')
        if n <= 12:
            out.append(f'<text x="{cx:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-size="12" fill="var(--fg)">{v}</text>')
        if (n - 1 - i) % label_every == 0:
            out.append(f'<text x="{cx:.1f}" y="{height - 8}" text-anchor="middle" font-size="12" fill="var(--muted)">{lab}</text>')
    out.append("</svg>")
    return "".join(out)


def card(value: str, label: str) -> str:
    return f'<div class="card"><b>{value}</b><span>{label}</span></div>'


money = lambda v: f"${v:,.0f}"
pct = lambda v: f"{v:.0f}%"
whole = lambda v: f"{int(v)}"

# --- 1. Картки ---
revenue = df["revenue"].sum()
fees_pct = abs(df["etsy_fees"].sum()) / revenue * 100 if revenue else 0
cards = (card(str(len(orders)), "замовлень за весь час")
         + card(money(revenue), "виручка після знижок")
         + card(pct(fees_pct), "комісії Etsy з продажів, % виручки"))
if has_costs:
    margin = known["profit"].sum() / known["revenue"].sum() * 100
    cards += card(pct(margin), f"маржа до оплати праці (прибуток {money(known['profit'].sum())})")
else:
    cards += card("–", "прибуток поки не рахується: не внесено собівартість")

# --- 2. Графіки ---
yr = orders.groupby(orders["order_date"].dt.year).size()
year_chart = bar_svg([f"{y}*" if y == today.year else str(y) for y in yr.index], [int(v) for v in yr.values])

done = orders[orders["order_date"] <= cut]
mo = done.groupby(done["order_date"].dt.to_period("M")).size()
mo = mo.reindex(pd.period_range(end=pd.Period(cut, "M"), periods=24, freq="M"), fill_value=0)
month_chart = bar_svg([f"{p.month:02d}.{str(p.year)[2:]}" for p in mo.index], [int(v) for v in mo.values], label_every=3)

# --- 3. Той самий період: цей рік проти минулого ---
cur = df[(df["year"] == end_y) & (df["order_date"].dt.month <= end_m)]
prev = df[(df["year"] == end_y - 1) & (df["order_date"].dt.month <= end_m)]
n_cur, n_prev = cur["order_id"].nunique(), prev["order_id"].nunique()
cmp_html = ""
if n_prev:
    cmp_html = (f"<p>Замовлень за січень–{MONTHS[end_m - 1]}: <b>{n_cur}</b> у {end_y} році "
                f"проти <b>{n_prev}</b> у {end_y - 1} (зміна {(n_cur - n_prev) / n_prev * 100:+.0f}%).</p>")
    if n_prev < 60:
        cmp_html += "<p class='muted'>Чисел небагато, тому відсоток орієнтовний: одне-два замовлення можуть змінити картину.</p>"

qt = pd.crosstab(orders["order_date"].dt.year.rename("рік"), orders["order_date"].dt.quarter.rename("кв"))
qt = qt[qt.index >= end_y - 2].reindex(columns=[1, 2, 3, 4], fill_value=0)
qt.columns = ["I кв.", "II кв.", "III кв.", "IV кв."]
qt = qt.reset_index()

# --- 4. Що зросло й що просіло (штуки за той самий період) ---
by = pd.concat([prev.groupby("title")["quantity"].sum().rename("було"),
                cur.groupby("title")["quantity"].sum().rename("стало")], axis=1).fillna(0).astype(int)
by["зміна"] = by["стало"] - by["було"]
shift_fmt = {"зміна": lambda v: f"{int(v):+d}"}
falls = by[by["зміна"] < 0].sort_values("зміна").head(5).reset_index().rename(columns={"title": "товар"})
rises = by[by["зміна"] > 0].sort_values("зміна", ascending=False).head(5).reset_index().rename(columns={"title": "товар"})

# --- 5. Товари, країни, покупці ---
g = df.groupby("title").agg(штук=("quantity", "sum"), виручка=("revenue", "sum"))
prod_fmt = {"штук": whole, "виручка": money}
if has_costs:
    kk = known.groupby("title").agg(_p=("profit", "sum"), _r=("revenue", "sum"))
    g["прибуток"] = kk["_p"]
    g["маржа"] = kk["_p"] / kk["_r"] * 100
    prod_fmt.update({"прибуток": money, "маржа": pct})
top = g.sort_values("штук", ascending=False).head(10).reset_index().rename(columns={"title": "товар"})

cn = orders["buyer_country"].str.strip().value_counts()
countries = (cn / cn.sum() * 100).head(5).rename("частка замовлень").reset_index()
countries.columns = ["країна", "частка замовлень"]

pb = orders.dropna(subset=["buyer_hash"]).groupby("buyer_hash")["order_id"].nunique()
repeat_html = (f"<p>Купували більше одного разу: <b>{int((pb > 1).sum())}</b> із {len(pb)} покупців "
               f"({(pb > 1).mean() * 100:.0f}%). Переважно магазин тримається на нових покупцях.</p>")

cost_note = ("Прибуток і маржа рахуються лише для продажів, де відома собівартість, і до оплати вашої праці."
             if has_costs else "Собівартість ще не внесена, тому прибуток не показано.")

CSS = """
:root{--bg:#fff;--fg:#1f2933;--muted:#6b7785;--card:#f4f6f8;--line:#e2e6ea;--bar:#3b82a0}
@media (prefers-color-scheme:dark){:root{--bg:#14181c;--fg:#e6e9ec;--muted:#9aa5b1;--card:#1e242a;--line:#2d353d;--bar:#5fb0cf}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:720px;margin:0 auto;padding:16px 14px 40px}
h1{font-size:22px;margin:8px 0 2px}
h2{font-size:18px;margin:28px 0 6px}
p{margin:6px 0}
.muted{color:var(--muted);font-size:14px}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:14px 0}
.card{background:var(--card);border-radius:12px;padding:12px}
.card b{display:block;font-size:22px;line-height:1.2}
.card span{color:var(--muted);font-size:13px}
.scroll{overflow-x:auto;-webkit-overflow-scrolling:touch}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--muted);font-weight:600;white-space:nowrap}
@media print{main{max-width:none}}
"""

page = f"""<!doctype html><html lang="uk"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(TITLE)}: звіт</title><style>{CSS}</style></head><body><main>
<h1>{html.escape(TITLE)}</h1>
<p class="muted">Дані з {orders['order_date'].min():%d.%m.%Y} по {orders['order_date'].max():%d.%m.%Y}. Звіт створено {today:%d.%m.%Y}.</p>
<div class="cards">{cards}</div>

<h2>Замовлень за роками</h2>
{year_chart}
<p class="muted">* рік ще не закінчився.</p>

<h2>Замовлень за місяцями (останні 24 повні місяці)</h2>
{month_chart}

<h2>Цей рік проти минулого</h2>
{cmp_html or "<p>Недостатньо даних для порівняння.</p>"}
{table(qt)}
<p class="muted">Поточний квартал ще не закінчився.</p>

<h2>Що зросло</h2>
<p class="muted">Продано штук за той самий період: було у {end_y - 1}, стало у {end_y}.</p>
{table(rises, shift_fmt) if len(rises) else "<p>Помітного зростання немає.</p>"}

<h2>Що просіло</h2>
{table(falls, shift_fmt) if len(falls) else "<p>Помітних падінь немає.</p>"}

<h2>Найпопулярніші товари (за весь час)</h2>
{table(top, prod_fmt)}

<h2>Країни покупців</h2>
{table(countries, {"частка замовлень": pct})}

<h2>Покупці</h2>
{repeat_html}

<h2>Як читати</h2>
<p class="muted">{cost_note} У журналі Etsy для частини старих замовлень немає комісій оплати (наприклад, PayPal), тож витрати там трохи занижені. Комісії тут це лише ті, що прив’язані до замовлень: плата за оновлення оголошень і реклама не враховані. Вартість пересилки в розрахунку це оцінка.</p>
</main></body></html>"""

out = ROOT / "reports"
out.mkdir(exist_ok=True)
path = out / f"owner_report_{SHOP}_{today.isoformat()}.html"
path.write_text(page, encoding="utf-8")
print("Готово:", path)