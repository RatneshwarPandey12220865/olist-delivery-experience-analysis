-- For late orders: did the seller miss the ship-by date, or was it the carrier leg?
SELECT CASE seller_shipped_late WHEN 1 THEN 'Seller handed over after ship-by date'
                                WHEN 0 THEN 'Seller on time, delay after handover'
                                ELSE 'Unknown' END AS cause,
       COUNT(*) AS late_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_late,
       ROUND(AVG(days_late), 1) AS avg_days_late, ROUND(AVG(review_score), 2) AS avg_review
FROM order_facts WHERE is_late = 1 GROUP BY cause ORDER BY late_orders DESC;
