# Etsy Shop Analytics
 
[Українська версія](README.uk.md)
 
**Live demo:** https://etsy-shop-analytics.streamlit.app/ (synthetic data)
 
Profitability analytics for an Etsy shop: SQL models on PostgreSQL, a Streamlit dashboard and a Power BI report built on the same data. The repository contains only made-up data. I analyse the real shops of people I know separately: their data is not here, and the findings are anonymised.
 
**The real case in brief**
 
- Sales of the small shop for the same period fell by about half (30 → 14 orders). A few products account for almost all of the loss, the rest of the range shows no change.
- After mid-2024 the largest Etsy fee is payment processing (about 11% of item revenue), not the transaction fee (6.5%).
- Products barely differ in margin: materials cost about 5% of revenue, and what separates the products is sales volume.
- Why sales dropped cannot be seen from this data.
- The second, larger shop has a similar fee structure (about 27% of revenue in both), and about 3% of buyers are repeat buyers in both: both shops live on new customers.
- In the larger shop, orders for January-November are about the same as last year (ratio 0.91, interval 0.72-1.15), unlike the small one. But in January-October they fell by about a quarter, and November made up for it, mostly through one product.
## Why
 
People I know run handmade shops on Etsy. Etsy Stats shows how much was sold, but not what is left after fees, shipping and materials. I wanted to answer two questions: which products are actually worth making, and what is happening with sales.
 
I first built the model on a made-up shop so I would have something to show publicly, then connected the Etsy API and ran the same model on real data.
 
## Real shops (anonymised)
 
I take data from the Etsy API v3: listings, orders and the financial ledger (fees, payouts). Raw files and tokens live only on my computer, so these findings cannot be reproduced from the repository.
 
### Shop A (small)
 
There are fewer than two hundred orders over several years, so the conclusions are cautious. I use exact Poisson intervals and an exact binomial test.
 
#### Where the money goes
 
After mid-2024 all orders are paid by card through Etsy, and the costs are fully visible. The percentages below are of item revenue after discounts, excluding shipping and taxes. Etsy sales fees take about 27% (fees are also charged on shipping and tax, so they look larger relative to the items alone), listing renewals and Etsy ads about 5% more, materials and packaging about 5%. About 70% is left before labour.
 
The largest item is payment processing: about 11% of item revenue, or roughly 7% of the order total. That is more than the 3% + $0.25 Etsy states for US sellers, and the rate itself depends on the country of the bank.
 
Before mid-2024 some buyers paid through PayPal. Its fees are missing from the Etsy financial ledger (for 59 of the 92 orders in that period), so the margin there is overstated: before overheads at most ~80%, after at most ~74%, and the true figure is lower.
 
Shipping nets out close to zero, but that is an estimate: purchases of postal labels are not in the Etsy ledger, so I took postal rates from the owner. If shipping costs 20% more or less, the margin shifts by about 7 points.
 
#### What is happening with sales
 
For 1 January - 23 November there were 30 orders in 2025 and 14 in 2026. Eight products, chosen by sales in the two earlier years (before the drop), sold 25 units in 2025 and 8 in 2026: a ratio of about 0.3, 95% interval 0.1-0.7. The rest of the range: 6 units and 8, no change detected. The interval there is wide (0.4-4.7), so neither a noticeable rise nor a noticeable fall can be ruled out.
 
Of the 22 lost units, 15 come from three products. One product that once took off sold nothing in 2025-2026, so it adds nothing to this drop.
 
I noticed the drop on a chart and only then tested it, so the p-value (≈ 0.005 for the hits) is descriptive: it does not confirm a hypothesis set in advance.
 
Since 2024 the shop has had no Etsy ads and almost no new listings, and the shipping price for US buyers rose noticeably. These are coincidences in time, not proof of cause. At ~1 order a month, such a test over half a year would notice a doubling of sales in only about 25% of cases (my simulation), so a quick experiment will prove nothing. New listings are cheap and worth adding, but quick confirmation should not be expected.
 
#### What can be said about products
 
Of 33 sold products, 11 were bought only once, and 12 account for 80% of units sold. The margin of products with five or more sales lies between 69% and 84%: materials cost almost nothing, so a product's profit almost entirely follows its sales volume. Ranking products by profitability on such data is too bold. So the question "which products are worth making" is answered by sales, not margin.
 
#### What I do not know
 
Why sales dropped, what PayPal actually cost, what shipping to the UK and Switzerland costs (a far-country rate is set there temporarily), and whether the processing rate changed.
 
#### Small things that broke the numbers
 
- Etsy returns prices in order items before discount, and discounts were in more than half of the orders. Without a correction profit was overstated.
- The listing field `created_timestamp` is the date of the last renewal. After switching to `original_creation_timestamp`, "31 new listings" for the year became one.
- The first and last months of data are incomplete and drew false dips on the chart.
- The first version of the generator gave 59% repeat buyers, which is unrealistic for Etsy. A test now catches this.
### Shop B (main)
 
A larger and older shop on a separate Etsy account. The same pipeline as for shop A: the `SHOP=b` switch selects separate keys, tokens, data folder and database. Data: 783 orders, 757 buyers.
 
#### Where the money goes
 
Etsy fees are about 27% of item revenue after discounts: about 23% are tied to orders, and about 4% more are overheads (listing renewals, ads, other). Comparison with shop A over the whole period, as a percentage of revenue:
 
| | Shop A | Shop B |
|---|---|---|
| Payment processing | 6.2% | 7.9% |
| Transaction fee | 6.5% | 6.5% |
| Shipping fee through Etsy | 2.5% | 2.5% |
| Ads (Etsy Ads and Offsite Ads) | 3.3% | 2.6% |
| Listing and renewal fees | 3.9% | 2.0% |
| VAT on fees | 4.2% | 4.1% |
| Other | 0.9% | 1.0% |
| **Total** | **27.5%** | **26.6%** |
 
Two caveats. First, these are percentages for the whole period, so for shop A they differ from the numbers above, which refer to the time after mid-2024. Second, processing is understated in both: for A because PayPal fees are missing, for B because the ledger has no processing fee for 208 of 783 orders (I did not check why). Shop A has few records (for example, 8 Offsite Ads records), so its percentages fluctuate more.
 
#### Buyers
 
| | Buyers | Repeat | 95% interval |
|---|---|---|---|
| Shop B | 757 | 23 (3.0%) | 1.9-4.5% |
| Shop A | 153 | 4 (2.6%) | 0.7-6.6% |
 
The intervals are exact (binomial) and overlap, so no difference between the shops is visible. More than 96% of buyers place a single order, and repeat buyers give about 5-6% of orders. So the drop in sales is not explained by losing regular customers: there are almost none. This may be typical of gift products, but this data does not show the reasons.
 
#### What is happening with sales
 
Orders for 1 January - 30 November: 166 in 2024, 158 in 2025 and 144 in 2026. The 2026 to 2025 ratio is 0.91, 95% interval 0.72-1.15, so the change cannot be told apart from noise (in shop A the same ratio is 0.47, interval 0.23-0.91).
 
Inside this period the picture is mixed. For January-October there were 132 orders in 2025 and 98 in 2026 (ratio 0.74, interval 0.57-0.97), while in November there were 26 and 46 (ratio 1.77, interval 1.07-2.98). The November growth came mostly from one product: 10 units in 2025 against 25 in 2026. Orders are spread evenly over the days of November, with no single peak (a promotion or sale).
 
The January-October drop is spread over many products: 27 products fell by 85 units in total, and the five largest account for 56% of the drop (in shop A three products accounted for 68%). Of the listings checked among the largest drops, only one is inactive now (it accounts for 14 of the 85 units), the rest are still active, so the decline is mostly not just products disappearing from the shop window.
 
I made this cut (without November, and by product) after looking at the table, so it is a descriptive pattern, not a tested hypothesis.
 
#### What I do not know
 
The cost of goods for shop B is not entered yet, so profit and margin are not calculated for it: the dashboard shows only revenue, fees and orders. I also do not know why sales fell in January-October, what exactly drove the November growth, or when that inactive listing was switched off.
 
### What follows from this (hypotheses, not conclusions)
 
The catalogue of the main shop has hardly been refreshed since 2024: only 6 listings were created in 2024, none in 2025 and one in 2026. At the same time 88% of 2026 sales (146 of 166 units) come from listings created in 2021-2022. There were 29 and 26 orders in the first and second quarters of 2026 against 40 and 47 last year, 31 in each year in the third, and 60 so far in the fourth (up to 2 December) against 76 for the whole of last year's quarter. The cause cannot be seen from this data, and the shop did not pause. What I would test, from cheapest to most costly for an owner who works alone:
 
1. **Refresh existing listings as a controlled experiment.** From a group of similar listings pick some at random and change one element at a time (photos first, then title and tags), leaving the rest as a control. Target metric: views per listing per week, guardrail metric: conversion. Sales should not be measured: a listing has only 2-14 units over its whole life, so over a few months this is noise. Another trap: listings that now look best by conversion have few sales, and their rate will almost certainly fall on its own (regression to the mean), so the comparison must be with the control, not with the earlier value. The `views` field in the API is cumulative, so weekly snapshots of views are needed.
2. **Add a few new listings in the category that brings the most sales** (about two thirds of units). This takes time, so only as a complement to point 1. To check: compare sales of the new listings over their first three months with the 2024 listings, though the sample will be small.
3. **Pilot a digital product** (for example, crochet patterns for the best-selling items). The idea fits when time is short: the work is done once, with no materials or postage. But there is no data on demand: both digital listings in shop A and two of the three in shop B were symbolic purchases in 2022, not products, so this data says nothing about digital patterns. Risks: the fixed part of the fees ($0.20 per listing, $0.25 for processing) takes a noticeable share of a cheap product, and a pattern may take buyers away from finished items. The success criterion (for example, the number of sales in 90 days) should be set before launch.
4. **A small Etsy Ads budget for two or three of the best listings.** In the main shop ads take 0.4% of revenue (in shop A 2.3% over the whole period, and it did not prevent the drop). So this is a cheap test, but not much should be expected from it.
## Dashboards
 
Both dashboards read the same SQL view `analytics.v_item_facts` (one row per order item, with fees, cost and profit), so their numbers match.
 
| Streamlit: overview | Streamlit: products |
|---|---|
| ![Streamlit overview](docs/streamlit_overview_1.png) | ![Streamlit products](docs/streamlit_products_1.png) |
 
More screenshots: [overview, part 2](docs/streamlit_overview_2.png), [products, part 2](docs/streamlit_products_2.png), [customers](docs/streamlit_customers.png).
 
The Power BI report is in `dashboard/powerbi/etsy_demo.pbix` (synthetic data only):
 
| Overview | Products | Customers |
|---|---|---|
| ![Power BI overview](docs/powerbi_overview.png) | ![Power BI products](docs/powerbi_products.png) | ![Power BI customers](docs/powerbi_customers.png) |
 
Locally the dashboard reads Postgres. In the demo (and for anyone without Docker) DuckDB builds the same tables from CSV and runs the same SQL files from `sql/models`.
 
The demo data generator deliberately adds seasonality and three loss-making products, and a test checks that they have not disappeared. So on the demo the analysis "finds" what I put there myself: it is a check of the model, not a discovery. The real findings are above.
 
## How profit is calculated
 
```
profit = revenue (after discounts) - Etsy fees - cost of goods + shipping paid by buyer - postage
```
 
For real data the fees come from the Etsy financial ledger, which I checked for continuity (the balance adds up entry by entry). I split an order's fees between its items in proportion to revenue, and costs not tied to a sale (renewals, ads) are shown separately.
 
In the demo the fees are calculated by the generator using the rates Etsy publishes for US sellers (checked on 23 Nov 2026): $0.20 per listing, 6.5% per transaction (including shipping), 3% + $0.25 for payment processing and 15% for Offsite Ads (12% for shops above $10k revenue a year).
 
Not included: labour, taxes, advertising outside Etsy. In the demo, postage as well.
 
## Running
 
Python 3.12+ is required. The simplest way is without Docker, in demo mode on DuckDB:
 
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
 
If port 5432 is taken, set `POSTGRES_PORT=5433` in `.env` (that is what I had).
 
`pytest -q` runs 10 data quality checks (unique keys, referential integrity, positive amounts, "order total = items + shipping", a realistic share of repeat buyers). GitHub Actions does the same after every push.
 
Real data needs your own Etsy API keys, and the data stays local. The `SHOP` variable selects the shop (`a` by default), and the keys of the second shop have a `_B` suffix in `.env`:
 
```bash
SHOP=b python -m src.extract.extract_receipts
SHOP=b python -m src.load.load_real_data
```
 
## Privacy
 
Raw data and tokens live only locally: git ignores `data/raw` and `secrets/`. Buyers in the database are salted hashes, without names or addresses. A pre-commit hook (gitleaks) checks every commit, and before publishing I separately checked the whole history.
 
## What next
 
- Shop B: enter the cost of goods (then profit and margin will appear).
- Daily automatic refresh and weekly snapshots of listing views (the `views` field in the API is cumulative), to measure experiments.
## Tech
 
Python, pandas, SQLAlchemy, PostgreSQL, DuckDB, SQL (CTEs, window functions), Streamlit, Plotly, Power BI (DAX), pytest, GitHub Actions, Docker.
 
## Author
 
Serhii Kuzub · [LinkedIn](https://www.linkedin.com/in/serhii-kuzub/) · [Telegram](https://t.me/serhiikuzub)
 