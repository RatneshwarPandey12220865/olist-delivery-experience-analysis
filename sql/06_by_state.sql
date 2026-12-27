-- Which regions suffer most?
SELECT state, COUNT(*) AS orders, SUM(is_late) AS late_orders,
       ROUND(100.0 * AVG(is_late), 1) AS late_pct,
       ROUND(100.0 * SUM(is_late) / SUM(SUM(is_late)) OVER (), 1) AS share_of_all_late,
       ROUND(AVG(delivery_days), 1) AS avg_delivery_days,
       ROUND(AVG(review_score), 2) AS avg_review
FROM order_facts GROUP BY state HAVING COUNT(*) >= 300
ORDER BY late_pct DESC;
