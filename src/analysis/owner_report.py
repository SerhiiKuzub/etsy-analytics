"""Звіт-дашборд для власниці магазину: один HTML-файл, зручний на телефоні.

Без зовнішніх бібліотек: графіки це вбудований SVG, а невеликий скрипт для вибору місяця
й років працює офлайн. Без скрипта лишаються звичайні таблиці. Реальні дані: лише локально,
папка reports/ у .gitignore.
Запуск: SHOP=b SHOP_TITLE="Etsy Shop Name" python src/analysis/owner_report.py
"""
import html
import json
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
MON_SHORT = ["січ", "лют", "бер", "кві", "тра", "чер", "лип", "сер", "вер", "жов", "лис", "гру"]
WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Нд"]

# ---------- Дані ----------
df = read_df("select * from analytics.v_item_facts")
for col in ["revenue", "etsy_fees", "profit"]:
    df[col] = df[col].astype(float)
df["order_date"] = pd.to_datetime(df["order_date"])
df["year"] = df["order_date"].dt.year
df["title"] = df["title"].str.split().str.join(" ")  # зливає дублі з подвійними пробілами
known = df[df["cost_known"]]  # рядки з відомою собівартістю: лише для прибутку й маржі
has_costs = len(known) > 0
orders = df.drop_duplicates("order_id")  # один рядок на замовлення
rich = len(orders) >= 400  # для великого магазину вмикаємо інтерактив і дні тижня
today = date.today()

lst = read_df("select listing_id, title, created_at, views, favorites, state from core.listings")
lst["title"] = lst["title"].str.split().str.join(" ")
lst["created_at"] = pd.to_datetime(lst["created_at"])
ord_core = read_df("select order_id, discount_amount from core.orders")
ord_core["discount_amount"] = ord_core["discount_amount"].astype(float).fillna(0)

# останній повний місяць: порівнюємо однакові періоди, а не 11 місяців із 12
end_y, end_m = (today.year - 1, 12) if today.month == 1 else (today.year, today.month - 1)
cut = pd.Timestamp(end_y, end_m, 1) + pd.offsets.MonthEnd(0)

money = lambda v: f"${v:,.0f}"
pct = lambda v: f"{v:.0f}%"
whole = lambda v: f"{int(v)}"


# ---------- Допоміжне ----------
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
        if n <= 36:  # підписуємо кількість над стовпцем; для 24 стовпців шрифт менший
            fs = 12 if n <= 12 else 10
            out.append(f'<text x="{cx:.1f}" y="{y - 4:.1f}" text-anchor="middle" font-size="{fs}" fill="var(--fg)">{v}</text>')
        if (n - 1 - i) % label_every == 0:
            out.append(f'<text x="{cx:.1f}" y="{height - 8}" text-anchor="middle" font-size="12" fill="var(--muted)">{lab}</text>')
    out.append("</svg>")
    return "".join(out)


def card(value: str, label: str) -> str:
    return f'<div class="card"><b>{value}</b><span>{label}</span></div>'


# ---------- 1. Картки ----------
revenue = df["revenue"].sum()
fees_pct = abs(df["etsy_fees"].sum()) / revenue * 100 if revenue else 0
cards = (card(str(len(orders)), "замовлень за весь час")
         + card(money(revenue), "виручка після знижок")
         + card(pct(fees_pct), "комісії Etsy з продажів, % виручки"))
if has_costs:
    margin = known["profit"].sum() / known["revenue"].sum() * 100
    cards += card(pct(margin), f"маржа (прибуток {money(known['profit'].sum())})")
else:
    cards += card("–", "прибуток поки не рахується: не внесено собівартість")

# ---------- 2. Роки й місяці ----------
yr = orders.groupby(orders["order_date"].dt.year).size()
year_chart = bar_svg([f"{y}*" if y == today.year else str(y) for y in yr.index], [int(v) for v in yr.values])

done = orders[orders["order_date"] <= cut]
mo = done.groupby(done["order_date"].dt.to_period("M")).size()
periods = pd.period_range(end=pd.Period(cut, "M"), periods=24, freq="M")
mo24 = mo.reindex(periods, fill_value=0)
month_chart = bar_svg([f"{p.month:02d}.{str(p.year)[2:]}" for p in mo24.index],
                      [int(v) for v in mo24.values], label_every=2)

mo_orders = orders.groupby(orders["order_date"].dt.to_period("M")).size()
mg = df.groupby(df["order_date"].dt.to_period("M")).agg(units=("quantity", "sum"), revenue=("revenue", "sum"))
rows = [[f"{p.month:02d}.{p.year}", int(mo_orders.get(p, 0)), int(mg["units"].get(p, 0)),
         float(mg["revenue"].get(p, 0))] for p in periods][::-1]  # найновіші зверху
month_tbl = pd.DataFrame(rows, columns=["Місяць", "Замовлень", "Штук", "Виручка"])
month_table = table(month_tbl, {"Замовлень": whole, "Штук": whole, "Виручка": money})
pv_df = pd.DataFrame({"рік": [p.year for p in mo24.index], "міс": [p.month for p in mo24.index], "n": mo24.values})
pv_tbl = pv_df.pivot(index="рік", columns="міс", values="n").reindex(columns=range(1, 13))
pv_tbl.columns = MON_SHORT
pv_tbl = pv_tbl.sort_index(ascending=False).reset_index().rename(columns={"рік": "Рік"})
month_pivot = table(pv_tbl, {"Рік": whole, **{c: whole for c in MON_SHORT}})

# ---------- 3. Той самий період: цей рік проти минулого ----------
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

# ---------- 4. Що зросло й що просіло ----------
by = pd.concat([prev.groupby("title")["quantity"].sum().rename("було"),
                cur.groupby("title")["quantity"].sum().rename("стало")], axis=1).fillna(0).astype(int)
by["зміна"] = by["стало"] - by["було"]
shift_fmt = {"зміна": lambda v: f"{int(v):+d}"}
falls = by[by["зміна"] < 0].sort_values("зміна").head(5).reset_index().rename(columns={"title": "товар"})
rises = by[by["зміна"] > 0].sort_values("зміна", ascending=False).head(5).reset_index().rename(columns={"title": "товар"})

# ---------- 5. Коли купують ----------
first_y = orders["order_date"].dt.year.min()
full_years = [y for y in sorted(orders["order_date"].dt.year.unique()) if first_y < y < today.year]
season_html = ""
if full_years:
    s = orders[orders["order_date"].dt.year.isin(full_years)]
    sm = s.groupby(s["order_date"].dt.month).size().reindex(range(1, 13), fill_value=0)
    season_html = (bar_svg(MON_SHORT, [int(v) for v in sm.values])
                   + f"<p class='muted'>Сума замовлень за повні роки ({full_years[0]}–{full_years[-1]}). "
                     f"Найбільше замовлень за ці роки у місяці: {MONTHS[int(sm.idxmax()) - 1]}.</p>")
weekday_html = ""
if rich:
    wd = orders.groupby(orders["order_date"].dt.day_of_week).size().reindex(range(7), fill_value=0)
    weekday_html = ("<h2>Дні тижня</h2>" + bar_svg(WEEKDAYS, [int(v) for v in wd.values])
                    + "<p class='muted'>Замовлень за весь час за днями тижня.</p>")

# ---------- 6. Товари: за весь час (запасний варіант без скрипта) ----------
g = df.groupby("title").agg(штук=("quantity", "sum"), виручка=("revenue", "sum"))
prod_fmt = {"штук": whole, "виручка": money}
if has_costs:
    kk = known.groupby("title").agg(_p=("profit", "sum"), _r=("revenue", "sum"))
    g["прибуток"] = kk["_p"]
    g["маржа"] = kk["_p"] / kk["_r"] * 100
    prod_fmt.update({"прибуток": money, "маржа": pct})
top = g.sort_values("штук", ascending=False).head(10).reset_index().rename(columns={"title": "товар"})

# ---------- 7. Країни й покупці ----------
cn = orders["buyer_country"].str.strip().value_counts()
countries = (cn / cn.sum() * 100).head(5).rename("частка замовлень").reset_index()
countries.columns = ["країна", "частка замовлень"]

pb = orders.dropna(subset=["buyer_hash"]).groupby("buyer_hash")["order_id"].nunique()
repeat_html = (f"<p>Купували більше одного разу: <b>{int((pb > 1).sum())}</b> із {len(pb)} покупців "
               f"({(pb > 1).mean() * 100:.0f}%). Переважно магазин тримається на нових покупцях.</p>")

# ---------- 8. Середній чек і набори; знижки ----------
o = df.groupby("order_id").agg(rev=("revenue", "sum"), units=("quantity", "sum")).join(
    ord_core.set_index("order_id"), how="left")
o["discount_amount"] = o["discount_amount"].fillna(0)
basket_html = (f"<p>Середній чек: <b>{money(o['rev'].mean())}</b>, типовий (медіана): "
               f"<b>{money(o['rev'].median())}</b>. Чек це товари після знижок, без доставки.</p>")
o["набір"] = pd.cut(o["units"], [0, 1, 2, 10**6], labels=["1 штука", "2 штуки", "3 і більше"])
bk = o.groupby("набір", observed=True).agg(n=("rev", "size"), avg=("rev", "mean")).reset_index()
bk["share"] = bk["n"] / bk["n"].sum() * 100
bk.columns = ["У замовленні", "Замовлень", "Середній чек", "Частка"]
basket_table = table(bk[["У замовленні", "Замовлень", "Частка", "Середній чек"]],
                     {"Замовлень": whole, "Частка": pct, "Середній чек": money})

o["disc"] = o["discount_amount"] > 0
dc = o.groupby("disc").agg(n=("rev", "size"), avg=("rev", "mean")).reset_index()
dc["disc"] = dc["disc"].map({True: "зі знижкою", False: "без знижки"})
dc["share"] = dc["n"] / dc["n"].sum() * 100
dc.columns = ["Замовлення", "Замовлень", "Середній чек", "Частка"]
disc_table = table(dc[["Замовлення", "Замовлень", "Частка", "Середній чек"]],
                   {"Замовлень": whole, "Частка": pct, "Середній чек": money})

# ---------- 9. Вітрина: нові й старі оголошення ----------
start12 = cut - pd.DateOffset(months=12)
f12 = df[(df["order_date"] > start12) & (df["order_date"] <= cut)].merge(
    lst[["listing_id", "created_at"]], on="listing_id", how="left")
age_at_sale = (f12["order_date"] - f12["created_at"]).dt.days / 365.25
bucket = pd.cut(age_at_sale, [-100, 1, 2, 1000], labels=["до 1 року", "1–2 роки", "понад 2 роки"]).astype(object)
bucket = bucket.where(f12["created_at"].notna(), "оголошення вже видалене")
ag = f12.groupby(bucket)["quantity"].sum()
ag = (ag.reindex(["до 1 року", "1–2 роки", "понад 2 роки", "оголошення вже видалене"]).dropna())
age_tbl = pd.DataFrame({"Вік оголошення на момент продажу": ag.index, "Штук": ag.values,
                        "Частка": ag.values / ag.sum() * 100 if ag.sum() else 0})
age_table = table(age_tbl, {"Штук": whole, "Частка": pct})

yrs = lst.groupby(lst["created_at"].dt.year).agg(всього=("listing_id", "count"),
                                                 активних=("state", lambda s: int((s == "active").sum())))
yrs = yrs.reset_index().rename(columns={"created_at": "Рік створення", "всього": "Оголошень у каталозі",
                                        "активних": "з них активних"})
yrs["Рік створення"] = yrs["Рік створення"].astype(int)
year_listings_table = table(yrs, {"Оголошень у каталозі": whole, "з них активних": whole})

# ---------- 10. Багато вподобань, мало продажів ----------
act = lst[lst["state"] == "active"].copy()
sold = df.groupby("listing_id")["quantity"].sum()
act["units"] = act["listing_id"].map(sold).fillna(0).astype(int)
act["age"] = (pd.Timestamp(today) - act["created_at"]).dt.days / 365.25
cand = act[(act["favorites"] >= act["favorites"].median()) & (act["units"] <= act["units"].median())]
cand = cand.sort_values(["units", "favorites"], ascending=[True, False]).head(8)
if len(cand):
    fav_tbl = cand[["title", "favorites", "views", "units", "age"]].rename(columns={
        "title": "Товар", "favorites": "Вподобань", "views": "Переглядів", "units": "Продано штук", "age": "Вік, років"})
    fav_html = table(fav_tbl, {"Вподобань": whole, "Переглядів": whole, "Продано штук": whole,
                               "Вік, років": lambda v: f"{v:.1f}"})
else:
    fav_html = "<p>Таких оголошень не знайшлося.</p>"

cost_note = ("Прибуток і маржа рахуються лише для продажів, де відома собівартість, і до оплати вашої праці."
             if has_costs else "Собівартість ще не внесена, тому прибуток не показано.")

# ---------- Інтерактив (лише для великого магазину) ----------
data_json, interactive_month, interactive_top = "", "", ""
if rich:
    months = {str(p): [int(mo_orders.get(p, 0)), int(mg.loc[p, "units"]), round(float(mg.loc[p, "revenue"]))]
              for p in mg.index}
    prod: dict = {}
    pg = df.groupby(["title", "year"]).agg(u=("quantity", "sum"), r=("revenue", "sum"))
    for (t, y), row in pg.iterrows():
        d = prod.setdefault(t, {"all": [0, 0]})
        d[str(y)] = [int(row["u"]), round(float(row["r"]))]
        d["all"][0] += int(row["u"])
        d["all"][1] += round(float(row["r"]))
    payload = {"cur": f"{today.year}-{today.month:02d}", "curYear": str(today.year),
               "years": [str(y) for y in sorted(df["year"].unique())], "months": months, "prod": prod}
    data_json = ('<script type="application/json" id="data">'
                 + json.dumps(payload, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    interactive_month = ('<div id="mp" hidden><p>Оберіть місяць: нижче його цифри та порівняння '
                         'з попереднім місяцем і з тим самим місяцем торік.</p>'
                         '<select id="msel"></select><div id="mout"></div></div>')
    interactive_top = ('<div id="topdyn" hidden><p>Період: <select id="y1"></select></p>'
                       '<p>Порівняти з: <select id="y2"></select></p><div id="pout"></div></div>')

JS = r"""
(function () {
  var node = document.getElementById("data");
  if (!node) return;
  var D = JSON.parse(node.textContent);
  var money = function (v) { return "$" + Math.round(v).toLocaleString("uk-UA"); };
  var num = function (v) { return Math.round(v).toLocaleString("uk-UA"); };
  var el = function (tag, text) {
    var e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    return e;
  };
  var table = function (head, rows) {
    var wrap = el("div"); wrap.className = "scroll";
    var t = el("table"), thead = el("thead"), hr = el("tr");
    head.forEach(function (h) { hr.appendChild(el("th", h)); });
    thead.appendChild(hr); t.appendChild(thead);
    var tb = el("tbody");
    rows.forEach(function (r) {
      var tr = el("tr");
      r.forEach(function (c) { tr.appendChild(el("td", c)); });
      tb.appendChild(tr);
    });
    t.appendChild(tb); wrap.appendChild(t);
    return wrap;
  };
  var label = function (key) {
    var p = key.split("-");
    return p[1] + "." + p[0] + (key === D.cur ? " (місяць ще не закінчився)" : "");
  };

  var mp = document.getElementById("mp");
  if (mp) {
    var MN = ["січень", "лютий", "березень", "квітень", "травень", "червень",
              "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"];
    var shift = function (key, d) {
      var p = key.split("-"), t = parseInt(p[0], 10) * 12 + parseInt(p[1], 10) - 1 + d;
      var y = Math.floor(t / 12), m = (t % 12) + 1;
      return y + "-" + (m < 10 ? "0" : "") + m;
    };
    var mname = function (key) {
      var p = key.split("-");
      return MN[parseInt(p[1], 10) - 1] + " " + p[0];
    };
    var keys = Object.keys(D.months).sort();
    var first = keys[0];
    var last = keys[keys.length - 1] > D.cur ? keys[keys.length - 1] : D.cur;
    var get = function (key) {
      if (key < first) return null;
      return D.months[key] || [0, 0, 0];
    };
    var signed = function (v, f) { return (v > 0 ? "+" : v < 0 ? "\u2212" : "") + f(Math.abs(v)); };
    var chip = function (cur, base, f) {
      var s = el("span"), d = cur - base;
      s.className = "chip " + (d > 0 ? "up" : d < 0 ? "down" : "flat");
      var arrow = d > 0 ? "\u25B2 " : d < 0 ? "\u25BC " : "\u2022 ";
      var t = arrow + signed(d, f);
      if (base > 0 && d !== 0) t += " (" + (d > 0 ? "+" : "\u2212") + Math.round(Math.abs(d) / base * 100) + "%)";
      s.textContent = t;
      return s;
    };
    var sel = document.getElementById("msel"), out = document.getElementById("mout");
    for (var k = last; k >= first; k = shift(k, -1)) {
      var o = el("option", mname(k) + (k === D.cur ? " (ще не закінчився)" : ""));
      o.value = k; sel.appendChild(o);
    }
    var metrics = [["Замовлень", 0, num], ["Штук", 1, num], ["Виручка", 2, money]];
    var showMonth = function () {
      var key = sel.value, a = get(key);
      out.textContent = "";
      var h = el("h3", mname(key)); out.appendChild(h);
      if (key === D.cur) {
        var w = el("p", "Місяць ще не закінчився, тому порівняння з повними місяцями поки нечесне.");
        w.className = "muted"; out.appendChild(w);
      }
      var refs = [["з попереднім місяцем", shift(key, -1)], ["з тим самим місяцем торік", shift(key, -12)]];
      metrics.forEach(function (m) {
        var box = el("div"); box.className = "mm";
        var main = el("div"); main.className = "mv";
        main.appendChild(el("b", m[2](a[m[1]])));
        main.appendChild(el("span", m[0]));
        box.appendChild(main);
        var cmp = el("div"); cmp.className = "mc";
        refs.forEach(function (r) {
          var b = get(r[1]), row = el("div");
          row.appendChild(el("span", r[0] + " (" + mname(r[1]) + ")" + (b ? ": " + m[2](b[m[1]]) : "")));
          if (b) { row.appendChild(chip(a[m[1]], b[m[1]], m[2])); }
          else { var n = el("span", "немає даних"); n.className = "chip flat"; row.appendChild(n); }
          cmp.appendChild(row);
        });
        box.appendChild(cmp);
        out.appendChild(box);
      });
      var nt = el("p", "Малі числа: різниця в 1–2 замовлення ще не тенденція."); nt.className = "muted"; out.appendChild(nt);
    };
    sel.addEventListener("change", showMonth);
    showMonth();
    mp.hidden = false;
  }

  var tp = document.getElementById("topdyn");
  if (tp) {
    var s1 = document.getElementById("y1"), s2 = document.getElementById("y2"), po = document.getElementById("pout");
    var o0 = el("option", "Усі роки"); o0.value = "all"; s1.appendChild(o0);
    var c0 = el("option", "Без порівняння"); c0.value = ""; s2.appendChild(c0);
    D.years.slice().reverse().forEach(function (y) {
      var t = y + (y === D.curYear ? " (рік ще не закінчився)" : "");
      var a = el("option", t); a.value = y; s1.appendChild(a);
      var b = el("option", t); b.value = y; s2.appendChild(b);
    });
    var render = function () {
      var y1 = s1.value, y2 = s2.value, list = [];
      Object.keys(D.prod).forEach(function (t) {
        var v = D.prod[t][y1];
        if (v && v[0] > 0) list.push([t, v[0], v[1]]);
      });
      list.sort(function (a, b) { return b[1] - a[1]; });
      list = list.slice(0, 10);
      var n1 = y1 === "all" ? "весь час" : y1;
      var head = ["Товар", "Штук (" + n1 + ")", "Виручка"], rows;
      if (y2) {
        head = ["Товар", "Штук (" + n1 + ")", "Виручка", "Штук (" + y2 + ")", "Зміна"];
        rows = list.map(function (r) {
          var w = D.prod[r[0]][y2], u2 = w ? w[0] : 0, d = r[1] - u2;
          return [r[0], num(r[1]), money(r[2]), num(u2), (d > 0 ? "+" : "") + d];
        });
      } else {
        rows = list.map(function (r) { return [r[0], num(r[1]), money(r[2])]; });
      }
      po.textContent = "";
      po.appendChild(table(head, rows));
    };
    s1.addEventListener("change", render);
    s2.addEventListener("change", render);
    render();
    tp.hidden = false;
    var st = document.getElementById("topstatic");
    if (st) st.hidden = true;
  }
})();
"""

CSS = """
:root{--bg:#fff;--fg:#1f2933;--muted:#6b7785;--card:#f4f6f8;--line:#e2e6ea;--bar:#3b82a0;--up:#1a7f4b;--down:#c0392b}
@media (prefers-color-scheme:dark){:root{--bg:#14181c;--fg:#e6e9ec;--muted:#9aa5b1;--card:#1e242a;--line:#2d353d;--bar:#5fb0cf;--up:#4cc38a;--down:#ff7b72}}
*{box-sizing:border-box}
[hidden]{display:none!important}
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
details{margin:10px 0}summary{cursor:pointer;padding:6px 0;font-weight:600};h3{font-size:17px;margin:14px 0 4px}
.mm{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;background:var(--card);border-radius:12px;padding:12px;margin:8px 0}
.mv{min-width:104px}.mv b{display:block;font-size:24px;line-height:1.1}.mv span{color:var(--muted);font-size:13px}
.mc{flex:1;min-width:230px;font-size:14px}
.mc div{display:flex;justify-content:space-between;align-items:baseline;gap:8px;padding:3px 0}
.chip{font-weight:600;white-space:nowrap}.up{color:var(--up)}.down{color:var(--down)}.flat{color:var(--muted)};select{font:inherit;padding:6px 8px;max-width:100%;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg)}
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
{month_pivot}
{interactive_month}
<details><summary>Усі місяці: замовлення, штуки, виручка</summary>{month_table}</details>

<h2>Цей рік проти минулого</h2>
{cmp_html or "<p>Недостатньо даних для порівняння.</p>"}
{table(qt)}
<p class="muted">Поточний квартал ще не закінчився.</p>

<h2>Що зросло</h2>
<p class="muted">Продано штук за той самий період: було у {end_y - 1}, стало у {end_y}.</p>
{table(rises, shift_fmt) if len(rises) else "<p>Помітного зростання немає.</p>"}

<h2>Що просіло</h2>
{table(falls, shift_fmt) if len(falls) else "<p>Помітних падінь немає.</p>"}

<h2>Коли купують</h2>
{season_html or "<p>Недостатньо повних років для порівняння місяців.</p>"}
{weekday_html}

<h2>Найпопулярніші товари</h2>
{interactive_top}
<div id="topstatic"><p class="muted">За весь час.</p>{table(top, prod_fmt)}</div>

<h2>Країни покупців</h2>
{table(countries, {"частка замовлень": pct})}

<h2>Покупці</h2>
{repeat_html}

<h2>Середній чек і набори</h2>
{basket_html}
{basket_table}
<p class="muted">Це лише те, що видно в даних. Чи варто пропонувати набори, ці цифри самі не скажуть.</p>

<h2>Знижки</h2>
{disc_table}
<p class="muted">Це лише те, що видно в даних: чи знижки привели додаткових покупців, звідси не визначити. Знижки відразу враховані в чеку.</p>

<h2>Вітрина: нові й старі оголошення</h2>
<p class="muted">Звідки взялися продані штуки за останні 12 повних місяців, за віком оголошення на момент продажу.</p>
{age_table}
<p class="muted">Оголошення за роком створення (видалені в каталозі відсутні, тому цифри трохи занижені).</p>
{year_listings_table}

<h2>Багато вподобань, мало продажів</h2>
<p class="muted">Активні оголошення, які люблять сильніше за типове, а купують рідше за типове. Це кандидати на нові фото, назву чи ціну, а не доказ проблеми.</p>
{fav_html}

<h2>Як читати</h2>
<p class="muted">{cost_note} У журналі Etsy для частини старих замовлень немає комісій оплати (наприклад, PayPal), тож витрати там трохи занижені. Комісії тут це лише ті, що прив’язані до замовлень: плата за оновлення оголошень і реклама не враховані. Вартість пересилки в розрахунку це оцінка.</p>
</main>{data_json}<script>{JS}</script></body></html>"""

out = ROOT / "reports"
out.mkdir(exist_ok=True)
path = out / f"owner_report_{SHOP}_{today.isoformat()}.html"
path.write_text(page, encoding="utf-8")
print("Готово:", path)