-- How much of the bad-review problem comes from late orders?
-- "Before delivery" = the customer answered the survey while still waiting.
SELECT CASE f.is_late WHEN 1 THEN 'Late' ELSE 'On time' END AS delivery,
       COUNT(*) AS reviewed_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_orders,
       SUM(f.review_score <= 2) AS bad_reviews,
       ROUND(100.0 * SUM(f.review_score <= 2) / SUM(SUM(f.review_score <= 2)) OVER (), 1) AS pct_of_bad_reviews,
       ROUND(100.0 * AVG(r.answered < o.order_delivered_customer_date), 1) AS pct_answered_before_delivery
FROM order_facts f
JOIN orders o ON o.order_id = f.order_id
JOIN (SELECT order_id, MAX(review_answer_timestamp) AS answered FROM order_reviews GROUP BY order_id) r
     ON r.order_id = f.order_id
WHERE f.review_score IS NOT NULL
GROUP BY f.is_late;
