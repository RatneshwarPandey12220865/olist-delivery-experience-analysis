-- What was excluded or needs care, so the numbers can be trusted.
SELECT 'All orders' AS check_name, COUNT(*) AS n FROM orders
UNION ALL SELECT 'Not delivered (cancelled, in transit...)', COUNT(*) FROM orders WHERE order_status <> 'delivered'
UNION ALL SELECT 'Marked delivered but no delivery date', COUNT(*) FROM orders
          WHERE order_status = 'delivered' AND order_delivered_customer_date IS NULL
UNION ALL SELECT 'Delivered orders analysed', COUNT(*) FROM order_facts
UNION ALL SELECT 'Analysed orders without a review', COUNT(*) FROM order_facts WHERE review_score IS NULL
UNION ALL SELECT 'Orders with more than one review', COUNT(*) FROM
          (SELECT order_id FROM order_reviews GROUP BY order_id HAVING COUNT(*) > 1)
UNION ALL SELECT 'Analysed orders with several sellers', COUNT(*) FROM order_facts WHERE sellers > 1
UNION ALL SELECT 'Duplicate order rows in analysis table', COUNT(*) - COUNT(DISTINCT order_id) FROM order_facts;
