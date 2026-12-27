# Late deliveries and customer experience: Olist

**Problem.** Olist is a Brazilian marketplace. How much do late deliveries hurt customer experience, and where should the company act first?

**Answer.** Only 6.8% of delivered orders are late, yet they receive **32.5% of all 1-2 star reviews**. In 70% of those late cases, the customer wrote the review while still waiting.

**Dashboard:** [interactive Looker Studio (Data Studio) report](https://datastudio.google.com/reporting/2f18eb29-ee68-4526-8859-55d97bbb6968)

![Delay vs reviews](outputs/chart_delay_vs_review.png)

## Findings (96,470 delivered orders, 2016-2018)
1. **Missing the promise is what hurts.** Average review is 4.29 on time and 2.27 late. Orders 1-3 days late get 32% bad reviews; at 4-7 days it is 68%.
2. **It is not just difficult regions.** Comparing orders within the same state, category and month, late orders still score 1.95 points lower.
3. **Mostly the carrier leg.** In 72% of late orders the seller shipped on time.
4. **Rio de Janeiro is the best place to start.** It is late on 12.1% of orders and accounts for 23% of all late orders. Alagoas has the worst rate (21.4%) but only 1.3% of late orders. São Paulo has more late orders in total, but a low rate (4.5%).
5. **Problems come in spikes.** The late rate reached 12% in November 2017 and 19% in March 2018, against about 3% in mid-2017.
6. **Repeat orders: not proven.** 1.36% of customers with a late first order came back within 180 days, against 1.87% for on time. The gap could be chance (p = 0.055).
7. **Category matters little.** Late rates in the larger categories stay at or below 8.1%.

## Recommendations
| Priority | Action | How to measure it |
|---|---|---|
| 1 | Message customers *before* the promised date when an order is running late, with a new date | Bad-review rate on late orders (62% today). Run it as an A/B test |
| 2 | Review carrier performance on Rio de Janeiro routes | RJ late rate (12.1% today) |
| 3 | Add carrier capacity before peaks such as November | Late rate in peak months |
| 4 | Warn sellers who often ship late, e.g. sellers with 50+ orders and the highest `shipped_late_pct` | Share of late orders caused by sellers (28% today) |

## Method
CSV files are loaded into SQLite and analysed with 11 SQL files using joins, CTEs and window functions (`ROW_NUMBER`, `RANK`, `LAG`, running totals). I recalculated the headline numbers separately in pandas and they matched.

- **Late** means delivered on a calendar day after the promised date.
- If an order has several reviews, the latest one counts.
- Seller and category come from the most expensive item (1,275 orders have several sellers).
- Repeat-order figures only include customers with a full 180 days of follow-up.

## Limits
This is historical data, so it shows a strong link rather than proof that lateness causes bad reviews. Recommendation 1 should be tested before a full rollout.

## Files
| File | What it is |
|---|---|
| `sql/` | One query per question, in reading order |
| `outputs/delivery_analysis.xlsx` | Excel workbook with pivot tables, results and all order rows |
| `outputs/*.csv`, `*.png` | Query results and charts |
| `run_analysis.py` | Runs everything (about 30 seconds) |
| `spark/delivery_spark.py` | PySpark version of the order table and four queries, checked against the SQL results |
| `add_pivots.ps1` | Adds the pivot tables (needs Excel) |

## Run it
Download the CSV files from [Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) into `data/`, then:
```
pip install -r requirements.txt
python run_analysis.py
powershell -ExecutionPolicy Bypass -File add_pivots.ps1
```

## PySpark version
`spark/delivery_spark.py` rebuilds the order table with DataFrames and window functions, then reruns queries 03, 06, 10 and 11 and compares every value with the SQL output. All four match.

It needs Java 17 or later. After `python run_analysis.py`:
```
pip install pyspark==4.3.0
python spark/delivery_spark.py
```
This runs on one machine. The data is small enough for SQLite, so the point is to show the same logic in Spark, not to gain speed.

## Data source
[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), published by Olist on Kaggle. The raw files are not stored in this repository.
