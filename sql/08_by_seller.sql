-- Sellers with 50+ orders, ranked by how many late orders they cause.
WITH s AS (
    SELECT seller_id, COUNT(*) AS orders, SUM(is_late) AS late_orders,
           100.0 * AVG(is_late) AS late_pct,
           100.0 * AVG(seller_shipped_late) AS shipped_late_pct,
           AVG(review_score) AS avg_review
    FROM order_facts GROUP BY seller_id HAVING COUNT(*) >= 50
)
SELECT RANK() OVER (ORDER BY late_orders DESC) AS rank_by_late, seller_id, orders, late_orders,
       ROUND(late_pct, 1) AS late_pct, ROUND(shipped_late_pct, 1) AS shipped_late_pct,
       ROUND(avg_review, 2) AS avg_review,
       ROUND(100.0 * SUM(late_orders) OVER (ORDER BY late_orders DESC, seller_id)
             / (SELECT SUM(is_late) FROM order_facts), 1) AS cumulative_pct_of_all_late
FROM s ORDER BY late_orders DESC, seller_id;
