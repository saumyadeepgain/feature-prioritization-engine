-- BigQuery Standard SQL. Replace project_id.analytics_123456789 and both dates.
-- Use completed daily tables and preview bytes billed before running.
-- One row per first-view device. The funnel spans the entire selected window.
-- A user is one pseudonymous browser or app instance. Tied timestamps are excluded
-- from progression. No requirement that a later step concerns the same item.
WITH events AS (
  SELECT user_pseudo_id AS uid, event_timestamp AS ts, event_name AS action,
    CASE device.category WHEN 'mobile' THEN 'Mobile' WHEN 'desktop' THEN 'Desktop'
      WHEN 'tablet' THEN 'Tablet' ELSE 'Other' END AS device
  FROM `project_id.analytics_123456789.events_*`
  WHERE _TABLE_SUFFIX BETWEEN '20260101' AND '20260131'
    AND user_pseudo_id IS NOT NULL AND user_pseudo_id != ''
    AND event_name IN ('view_item','add_to_cart','begin_checkout','purchase')
), visitors AS (
  SELECT uid, ts, device FROM events WHERE action='view_item'
  QUALIFY ROW_NUMBER() OVER(PARTITION BY uid ORDER BY ts, device)=1
), carts AS (
  SELECT v.uid, MIN(e.ts) AS ts FROM visitors v JOIN events e USING(uid)
  WHERE e.action='add_to_cart' AND e.ts>v.ts GROUP BY v.uid
), checkouts AS (
  SELECT c.uid, MIN(e.ts) AS ts FROM carts c JOIN events e USING(uid)
  WHERE e.action='begin_checkout' AND e.ts>c.ts GROUP BY c.uid
), buyers AS (
  SELECT DISTINCT c.uid FROM checkouts c JOIN events e USING(uid)
  WHERE e.action='purchase' AND e.ts>c.ts
)
SELECT v.device AS device, COUNT(*) AS visitors, COUNT(c.uid) AS carts,
  COUNT(h.uid) AS checkouts, COUNT(b.uid) AS purchases
FROM visitors v LEFT JOIN carts c USING(uid)
LEFT JOIN checkouts h USING(uid) LEFT JOIN buyers b USING(uid)
GROUP BY v.device ORDER BY visitors DESC;
