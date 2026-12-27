-- How do review scores move as an order gets later?
SELECT CASE WHEN days_late <= -8 THEN '1. 8+ days early'
            WHEN days_late <= -1 THEN '2. 1-7 days early'
            WHEN days_late = 0   THEN '3. On the promised day'
            WHEN days_late <= 3  THEN '4. 1-3 days late'
            WHEN days_late <= 7  THEN '5. 4-7 days late'
            ELSE                      '6. 8+ days late' END AS delivery,
       COUNT(*)                                   AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_orders,
       ROUND(AVG(review_score), 2)                AS avg_review,
       ROUND(100.0 * AVG(review_score <= 2), 1)   AS pct_bad_reviews
FROM order_facts
WHERE review_score IS NOT NULL
GROUP BY delivery ORDER BY delivery;
