-- Is lateness itself the problem, or do late orders just come from harder
-- regions and categories? Compare late vs on-time INSIDE each state + category
-- + month, then average the gaps, weighted by the number of late orders.
WITH cell AS (
    SELECT state, category, strftime('%Y-%m', purchased_at) AS month,
           SUM(is_late) AS late_n, SUM(1 - is_late) AS ontime_n,
           AVG(CASE WHEN is_late = 1 THEN review_score END) AS late_score,
           AVG(CASE WHEN is_late = 0 THEN review_score END) AS ontime_score
    FROM order_facts WHERE review_score IS NOT NULL
    GROUP BY state, category, month
)
SELECT (SELECT ROUND(AVG(CASE WHEN is_late = 1 THEN review_score END)
                   - AVG(CASE WHEN is_late = 0 THEN review_score END), 2) FROM order_facts) AS raw_gap,
       ROUND(SUM(late_n * (late_score - ontime_score)) / SUM(late_n), 2) AS like_for_like_gap,
       SUM(late_n) AS late_orders_compared
FROM cell WHERE late_n > 0 AND ontime_n > 0;
