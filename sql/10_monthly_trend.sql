SELECT strftime('%Y-%m', purchased_at) AS month, COUNT(*) AS orders,
       ROUND(100.0 * AVG(is_late), 1) AS late_pct,
       ROUND(AVG(review_score), 2) AS avg_review,
       ROUND(100.0 * AVG(is_late) - LAG(100.0 * AVG(is_late)) OVER (ORDER BY strftime('%Y-%m', purchased_at)), 1) AS change_vs_prev_month_pp
FROM order_facts WHERE purchased_at >= '2017-01-01'
GROUP BY month ORDER BY month;
