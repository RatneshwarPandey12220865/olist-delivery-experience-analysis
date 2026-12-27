-- One clean row per delivered order. Every later query reads from this table.
-- MATERIALIZED makes SQLite build each step once; without it this join never finishes.
DROP TABLE IF EXISTS order_facts;
CREATE TABLE order_facts AS
WITH latest_review AS MATERIALIZED (   -- some orders have several reviews: keep the latest
    SELECT order_id, review_score
    FROM (SELECT order_id, review_score,
                 ROW_NUMBER() OVER (PARTITION BY order_id
                                    ORDER BY review_answer_timestamp DESC, review_id) AS rn
          FROM order_reviews)
    WHERE rn = 1
),
main_item AS MATERIALIZED (            -- the most expensive item decides seller and category
    SELECT order_id, seller_id, product_id
    FROM (SELECT order_id, seller_id, product_id,
                 ROW_NUMBER() OVER (PARTITION BY order_id
                                    ORDER BY price DESC, order_item_id) AS rn
          FROM order_items)
    WHERE rn = 1
),
totals AS MATERIALIZED (
    SELECT order_id, SUM(price) AS item_value, SUM(freight_value) AS freight,
           COUNT(DISTINCT seller_id) AS sellers, MAX(shipping_limit_date) AS ship_by
    FROM order_items GROUP BY order_id
)
SELECT o.order_id,
       c.customer_unique_id                                   AS customer,
       c.customer_state                                       AS state,
       m.seller_id,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       o.order_purchase_timestamp                             AS purchased_at,
       totals.item_value, totals.freight, totals.sellers,
       julianday(o.order_delivered_customer_date) - julianday(o.order_purchase_timestamp) AS delivery_days,
       -- whole calendar days after the promised date (negative = early)
       CAST(julianday(date(o.order_delivered_customer_date))
          - julianday(date(o.order_estimated_delivery_date)) AS INTEGER) AS days_late,
       date(o.order_delivered_customer_date) > date(o.order_estimated_delivery_date) AS is_late,
       o.order_delivered_carrier_date > totals.ship_by        AS seller_shipped_late,
       r.review_score
FROM orders o
JOIN customers c        ON c.customer_id = o.customer_id
JOIN totals             ON totals.order_id = o.order_id
JOIN main_item m        ON m.order_id = o.order_id
LEFT JOIN products p    ON p.product_id = m.product_id
LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
LEFT JOIN latest_review r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL;
CREATE INDEX ix_facts_customer ON order_facts(customer, purchased_at);
