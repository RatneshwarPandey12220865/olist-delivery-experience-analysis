-- Does a late FIRST order stop customers coming back within 180 days of delivery?
-- Only customers whose 180 days fit inside the data are counted, so recent
-- customers do not look like they "never came back".
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY customer ORDER BY purchased_at, order_id) AS nth,
           julianday(purchased_at) + delivery_days AS delivered_jd
    FROM order_facts
),
all_orders AS MATERIALIZED (
    SELECT c.customer_unique_id AS customer, o.order_id, julianday(o.order_purchase_timestamp) AS jd
    FROM orders o JOIN customers c ON c.customer_id = o.customer_id
),
first_orders AS MATERIALIZED (
    SELECT * FROM ranked
    WHERE nth = 1 AND delivered_jd + 180 <= (SELECT MAX(julianday(purchased_at)) FROM order_facts)
),
outcome AS (
    SELECT f.customer, f.is_late, MAX(a.order_id IS NOT NULL) AS came_back
    FROM first_orders f
    LEFT JOIN all_orders a ON a.customer = f.customer AND a.order_id <> f.order_id
                          AND a.jd > f.delivered_jd AND a.jd <= f.delivered_jd + 180
    GROUP BY f.customer, f.is_late
)
SELECT CASE is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS first_order,
       COUNT(*) AS customers, SUM(came_back) AS returned,
       ROUND(100.0 * AVG(came_back), 2) AS repeat_rate_pct
FROM outcome GROUP BY is_late;
