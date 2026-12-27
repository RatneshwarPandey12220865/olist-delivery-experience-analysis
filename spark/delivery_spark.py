"""PySpark version of the main delivery queries, checked against the SQL results.

Run:  python run_analysis.py          (once, writes the SQL results to outputs/)
      python spark/delivery_spark.py
Needs Java 17 or later and PySpark (see README).
"""
import csv
import os
import sys
from pathlib import Path

from pyspark.sql import SparkSession, Window
from pyspark.sql import functions as F

ROOT = Path(__file__).resolve().parent.parent
DATA, OUT = ROOT / "data", ROOT / "outputs"


def read(spark, name):
    # Review comments contain quotes and line breaks, hence multiLine and escape.
    return spark.read.csv(str(DATA / name), header=True, multiLine=True, escape='"')


def order_facts(spark):
    """One row per delivered order (same rules as sql/01_order_facts.sql)."""
    orders = read(spark, "olist_orders_dataset.csv")
    customers = read(spark, "olist_customers_dataset.csv")
    items = read(spark, "olist_order_items_dataset.csv")
    products = read(spark, "olist_products_dataset.csv")
    names = read(spark, "product_category_name_translation.csv")
    reviews = read(spark, "olist_order_reviews_dataset.csv")

    # Some orders have several reviews: keep the latest.
    newest = Window.partitionBy("order_id").orderBy(F.desc("review_answer_timestamp"), "review_id")
    review = (reviews.withColumn("rn", F.row_number().over(newest))
              .where("rn = 1")
              .select("order_id",
                      F.col("review_score").cast("int").alias("review_score"),
                      F.col("review_answer_timestamp").alias("answered_at")))

    # The most expensive item decides the category.
    priciest = Window.partitionBy("order_id").orderBy(
        F.col("price").cast("double").desc(), F.col("order_item_id").cast("int"))
    main_item = (items.withColumn("rn", F.row_number().over(priciest))
                 .where("rn = 1")
                 .select("order_id", "product_id"))

    delivered = orders.where(
        "order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL")

    return (delivered
            .join(customers, "customer_id")
            .join(main_item, "order_id")
            .join(products, "product_id", "left")
            .join(F.broadcast(names), "product_category_name", "left")
            .join(review, "order_id", "left")
            .select(
                "order_id",
                F.col("customer_state").alias("state"),
                F.coalesce("product_category_name_english", "product_category_name",
                           F.lit("unknown")).alias("category"),
                F.col("order_purchase_timestamp").alias("purchased_at"),
                F.col("order_delivered_customer_date").alias("delivered_at"),
                ((F.unix_timestamp("order_delivered_customer_date")
                  - F.unix_timestamp("order_purchase_timestamp")) / 86400).alias("delivery_days"),
                F.datediff(F.to_date("order_delivered_customer_date"),
                           F.to_date("order_estimated_delivery_date")).alias("days_late"),
                "review_score",
                "answered_at")
            .withColumn("is_late", (F.col("days_late") > 0).cast("int")))


def pct(condition_or_flag):
    return F.round(100 * F.avg(condition_or_flag), 1)


def delay_vs_review(facts):
    bucket = (F.when(F.col("days_late") <= -8, "1. 8+ days early")
              .when(F.col("days_late") <= -1, "2. 1-7 days early")
              .when(F.col("days_late") == 0, "3. On the promised day")
              .when(F.col("days_late") <= 3, "4. 1-3 days late")
              .when(F.col("days_late") <= 7, "5. 4-7 days late")
              .otherwise("6. 8+ days late"))
    everything = Window.partitionBy()
    return (facts.where(F.col("review_score").isNotNull())
            .groupBy(bucket.alias("delivery"))
            .agg(F.count("*").alias("orders"),
                 F.round(F.avg("review_score"), 2).alias("avg_review"),
                 pct((F.col("review_score") <= 2).cast("int")).alias("pct_bad_reviews"))
            .withColumn("pct_of_orders",
                        F.round(100 * F.col("orders") / F.sum("orders").over(everything), 1))
            .orderBy("delivery"))


def by_state(facts):
    everything = Window.partitionBy()
    return (facts.groupBy("state")
            .agg(F.count("*").alias("orders"),
                 F.sum("is_late").alias("late_orders"),
                 pct("is_late").alias("late_pct"),
                 F.round(F.avg("delivery_days"), 1).alias("avg_delivery_days"),
                 F.round(F.avg("review_score"), 2).alias("avg_review"))
            # The share is taken after dropping small states, as in the SQL.
            .where("orders >= 300")
            .withColumn("share_of_all_late",
                        F.round(100 * F.col("late_orders") / F.sum("late_orders").over(everything), 1))
            .orderBy(F.desc("late_pct")))


def monthly_trend(facts):
    in_order = Window.partitionBy().orderBy("month")
    return (facts.where("purchased_at >= '2017-01-01'")
            .groupBy(F.substring("purchased_at", 1, 7).alias("month"))
            .agg(F.count("*").alias("orders"),
                 F.avg("is_late").alias("late"),
                 F.round(F.avg("review_score"), 2).alias("avg_review"))
            .withColumn("change_vs_prev_month_pp",
                        F.round(100 * (F.col("late") - F.lag("late").over(in_order)), 1))
            .withColumn("late_pct", F.round(100 * F.col("late"), 1))
            .drop("late")
            .orderBy("month"))


def share_of_bad_reviews(facts):
    everything = Window.partitionBy()
    before = (F.col("answered_at") < F.col("delivered_at")).cast("int")
    # answered_at is the latest answer for the order, the same as MAX() in the SQL.
    return (facts.where(F.col("review_score").isNotNull())
            .groupBy(F.when(F.col("is_late") == 1, "Late").otherwise("On time").alias("delivery"))
            .agg(F.count("*").alias("reviewed_orders"),
                 F.sum((F.col("review_score") <= 2).cast("int")).alias("bad_reviews"),
                 pct(before).alias("pct_answered_before_delivery"))
            .withColumn("pct_of_orders",
                        F.round(100 * F.col("reviewed_orders")
                                / F.sum("reviewed_orders").over(everything), 1))
            .withColumn("pct_of_bad_reviews",
                        F.round(100 * F.col("bad_reviews") / F.sum("bad_reviews").over(everything), 1)))


def same(a, b):
    """Compare a Spark value with the text in the SQL result file."""
    if b == "":
        return a is None
    if isinstance(a, str):
        return a == b
    # Both sides are already rounded; allow float noise only.
    return a is not None and abs(float(a) - float(b)) < 1e-6


def check(name, key, frame):
    rows = {r[key]: r.asDict() for r in frame.collect()}
    with open(OUT / f"{name}.csv", newline="", encoding="utf-8") as f:
        expected = {r[key]: r for r in csv.DictReader(f)}
    wrong = [f"{k}.{col}: spark={rows[k][col]} sql={value}"
             for k, row in expected.items() if k in rows
             for col, value in row.items() if not same(rows[k][col], value)]
    wrong += [f"{k}: only in one result" for k in rows.keys() ^ expected.keys()]
    print(f"{name}: {len(expected)} rows, " + ("matches SQL" if not wrong else f"{len(wrong)} differences"))
    for line in wrong[:10]:
        print("   ", line)
    return not wrong


def main():
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    spark = (SparkSession.builder.master("local[*]").appName("olist-delivery")
             .config("spark.sql.shuffle.partitions", "8")
             .config("spark.sql.session.timeZone", "UTC")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")

    facts = order_facts(spark).cache()  # reused by every query below
    print(f"Delivered orders: {facts.count():,}")
    results = [
        check("03_delay_vs_review", "delivery", delay_vs_review(facts)),
        check("06_by_state", "state", by_state(facts)),
        check("10_monthly_trend", "month", monthly_trend(facts)),
        check("11_share_of_bad_reviews", "delivery", share_of_bad_reviews(facts)),
    ]
    spark.stop()
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
