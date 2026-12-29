-- The feature set is frozen at confirmation. Final status and delivery date
-- define the retrospective cohort and label only. One row per order.
WITH baskets AS (
 SELECT i.order_id, COUNT(*) items, COUNT(DISTINCT i.seller_id) merchants,
        ROUND(SUM(i.price),2) amount, ROUND(SUM(i.freight_value),2) freight,
        MIN(s.seller_state) origin, MAX(s.seller_state) last_origin
 FROM order_items i JOIN sellers s USING(seller_id)
 GROUP BY i.order_id
)
SELECT o.order_id, o.order_purchase_timestamp AS purchased,
       DATE(o.order_delivered_customer_date) AS received,
       CAST(DATE(o.order_delivered_customer_date)>DATE(o.order_estimated_delivery_date) AS INTEGER) late,
       CAST(julianday(DATE(o.order_estimated_delivery_date))-julianday(DATE(o.order_purchase_timestamp)) AS INTEGER) AS days,
       c.customer_state AS destination, b.origin, b.items, b.merchants, b.amount, b.freight,
       (b.origin=c.customer_state AND b.last_origin=c.customer_state) AS local
FROM orders o JOIN customers c USING(customer_id) JOIN baskets b USING(order_id)
WHERE o.order_status='delivered' AND o.order_delivered_customer_date IS NOT NULL
 AND DATE(o.order_estimated_delivery_date)>DATE(o.order_purchase_timestamp)
 AND o.order_delivered_customer_date >= o.order_purchase_timestamp
ORDER BY purchased, o.order_id;
