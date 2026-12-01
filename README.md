# Etsy Shop Analytics

[Українська версія](README.uk.md)

**Live demo:** https://etsy-shop-analytics.streamlit.app/ (synthetic data)

Profit analytics for an Etsy shop: SQL models on PostgreSQL, a Streamlit dashboard and a Power BI report built on the same data. The repository contains only made-up data. I analyse real shops of people I know separately: their data isn't here, and the findings below are anonymized.

**The real case in short**

- Over the same calendar period, the small shop's sales dropped by about half (30 → 14 orders). A handful of products account for almost all of the loss; no change was detected in the rest of the catalogue.
- After mid-2024 the biggest Etsy fee is payment processing (about 11% of item revenue), not the transaction fee (6.5%).
- Products barely differ by margin: materials cost about 5% of revenue, so sales volume is what separates one product from another.
- Why sales dropped can't be seen in this data.

## Why

Some people I know run handmade shops on Etsy. Etsy Stats shows how much was sold, but not what is left after fees, shipping and materials. I wanted to answer two questions: which products are really worth making, and what is happening to sales.

I first built and tuned the model on a made-up shop so I'd have something to show publicly, then connected the Etsy API and ran the same model on real data.

## Real shops (anonymized)

The data comes from Etsy API v3: listings, orders and the financial ledger (fees, payouts). Raw files and tokens stay on my computer only, so these findings can't be reproduced from the repository.

### Shop A (small)

Fewer than two hundred orders over a few years, so I'm careful with conclusions. I use exact Poisson intervals and an exact binomial test.

#### Where the money goes

After mid-2024 every order is paid by card through Etsy, so costs are fully visible. The percentages below are of item revenue after discounts, excluding shipping and taxes. Etsy's sales fees take about 27% (they are also charged on shipping and tax, so they look larger relative to the items alone), listing renewals and Etsy Ads take about another 5%, and materials and packaging about 5%. That leaves roughly 70% before paying for labour.

The biggest single item is payment processing: about 11% of item revenue, or roughly 7% of the order total. That is more than the 3% + $0.25 Etsy lists for US sellers, and the rate depends on the country of the seller's bank.

Until mid-2024 some buyers paid through PayPal. Its fees aren't in Etsy's financial ledger (59 of the 92 orders in that period), so the margin there is overstated: no more than ~80% before overhead and ~74% after, and the true figure is lower.

Shipping nets out close to zero in total, but that's an estimate: postage labels aren't in the Etsy ledger, so I took the postal rates from the owner. If postage is 20% more or less expensive, the margin moves by about 7 points.

#### What is happening to sales

Between 1 January and 23 November the shop had 30 orders in 2025 and 14 in 2026. Eight products, picked by their sales in the two previous years (before the drop), sold 25 units in 2025 and 8 in 2026: a ratio of about 0.3, 95% interval 0.1-0.7. The rest of the catalogue went from 6 units to 8, so no change was detected. That interval is wide (0.4-4.7), so I can't rule out either a big rise or a big fall there.

Of the 22 units lost, 15 come from three products. One product that once spiked sold nothing in 2025-2026, so it adds nothing to this drop.

I noticed the drop on a chart and only then tested it, so the p-value (≈ 0.005 for the top products) is descriptive, not a test of a hypothesis set in advance.

Since 2024 the shop has run no Etsy Ads and added almost no new listings, and the shipping price for US buyers went up noticeably. Those are coincidences in time, not proof of a cause. At ~1 order a month, a test like this would notice a doubling of sales within six months only about 25% of the time (my simulation), so a quick experiment would prove nothing. New listings are cheap and worth adding, but don't expect fast confirmation.

#### What can be said about products

Of the 33 products that sold, 11 were bought only once and 12 account for 80% of the units. Products with five or more sales have margins between 69% and 84%: materials cost almost nothing, so a product's profit almost entirely follows its sales volume. Ranking products by profitability on data like this would be overreaching. So the answer to "which products are worth making" comes from sales, not from margin.

#### What I don't know

Why sales dropped, what PayPal really cost, how much postage to the UK and Switzerland costs (a placeholder rate for distant countries is used there), and whether the payment processing rate changed over time.

#### Small things that broke the numbers

- Etsy returns line-item prices before discounts, and more than half of the orders had a discount. Without a correction, profit was overstated.
- A listing's `created_timestamp` is the date of its last renewal. After switching to `original_creation_timestamp`, "31 new listings" in a year became one.
- The first and last months of data are incomplete and drew fake dips on the chart.
- The first version of my generator produced 59% repeat buyers, which is unrealistic for Etsy. A test now catches this.

## Dashboards

Both dashboards read the same SQL view, `analytics.v_item_facts` (one row per order item, with fees, costs and profit), so their numbers match.

| Streamlit: overview | Streamlit: products |
|---|---|
| ![Streamlit overview](docs/streamlit_overview_1.png) | ![Streamlit products](docs/streamlit_products_1.png) |

More screenshots: [overview, part 2](docs/streamlit_overview_2.png), [products, part 2](docs/streamlit_products_2.png), [customers](docs/streamlit_customers.png).

The Power BI report is in `dashboard/powerbi/etsy_demo.pbix` (synthetic data only):

| Overview | Products | Customers |
|---|---|---|
| ![Power BI overview](docs/powerbi_overview.png) | ![Power BI products](docs/powerbi_products.png) | ![Power BI customers](docs/powerbi_customers.png) |

Locally the dashboard reads Postgres. In the demo (and for anyone without Docker), DuckDB builds the same tables from CSV files and runs the same SQL files from `sql/models`.

The demo data generator deliberately adds seasonality and three loss-making products, and a test checks that they are still there. So on the demo the analysis "finds" what I put there myself: that checks the model, it isn't a discovery. The real findings are above.

## How profit is calculated

```
profit = revenue (after discounts) - Etsy fees - cost of goods + shipping paid by the buyer - postage
```

For real data, fees come from Etsy's financial ledger, which I checked for continuity (the balance adds up entry by entry). I split an order's fees between its items in proportion to revenue, and show costs that aren't tied to a sale (renewals, ads) separately.

In the demo, the generator calculates fees using the rates Etsy publishes for US sellers (checked on 23 Nov 2026): $0.20 per listing, 6.5% transaction fee (shipping included), 3% + $0.25 payment processing, and 15% for Offsite Ads (12% for shops above $10k revenue a year).

Not included: labour, taxes, advertising outside Etsy. In the demo, postage as well.

## Running it

You need Python 3.12+. The simplest way, without Docker, is demo mode on DuckDB:

```bash
git clone https://github.com/SerhiiKuzub/etsy-analytics.git
cd etsy-analytics
python -m venv .venv
source .venv/bin/activate
pip install -r dashboard/requirements.txt
DEMO_MODE=1 streamlit run dashboard/app.py
```

The full version with PostgreSQL:

```bash
cp .env.example .env        # then set a password in .env
pip install -r requirements.txt
docker compose up -d
python -m src.synthetic.generate
python -m src.load.load_to_postgres
./scripts/apply_models.sh
streamlit run dashboard/app.py
```

If port 5432 is busy on your machine, set `POSTGRES_PORT=5433` in `.env` (that's what happened to me).

`pytest -q` runs 10 data quality checks (unique keys, valid foreign keys, positive amounts, "order total = items + shipping", a realistic repeat-buyer rate). GitHub Actions runs the same checks after every push.

## Privacy

Raw data and tokens stay local: `data/raw` and `secrets/` are git-ignored. Buyers are stored as salted hashes, never as names or addresses. A pre-commit hook (gitleaks) scans every commit, and before publishing I also scanned the whole history.

## What's next

- Connect a second, larger and older shop and compare it with the first: it has enough data to analyse buyers.
- A scheduled daily refresh.

## Tech

Python, pandas, SQLAlchemy, PostgreSQL, DuckDB, SQL (CTEs, window functions), Streamlit, Plotly, Power BI (DAX), pytest, GitHub Actions, Docker.

## Author

Serhii Kuzub · [LinkedIn](https://www.linkedin.com/in/serhii-kuzub/) · [Telegram](https://t.me/serhiikuzub)