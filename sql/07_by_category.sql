SELECT category, COUNT(*) AS orders, SUM(is_late) AS late_orders,
       ROUND(100.0 * AVG(is_late), 1) AS late_pct,
       ROUND(AVG(review_score), 2) AS avg_review,
       ROUND(AVG(CASE WHEN is_late = 0 THEN review_score END), 2) AS avg_review_when_on_time
FROM order_facts GROUP BY category HAVING COUNT(*) >= 500
ORDER BY late_pct DESC;
