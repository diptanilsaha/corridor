-- title: Corridor hub stopped sending metrics
-- description: The Corridor hub sends no VPN health, so no other Corridor alert can fire.
-- severity: High
-- resource_type: Virtual Machine
-- runbook_url: https://github.com/frappe/corridor/blob/develop/beacon/runbooks/corridor-silent.md
-- charts: corridor-peers
-- interval: 300
-- pending_for: 300
-- resolve_after: 600
SELECT resource_id, '' AS alert_key, value,
       concat('no Corridor metrics for ', toString(round(value / 60)), ' min (limit 10 min)') AS detail
FROM (
    SELECT resource_id, toFloat64(dateDiff('second', max(ts), now())) AS value
    FROM datum.samples_recent
    WHERE metric = 'corridor_peers' AND ts > now() - INTERVAL 2 DAY AND ts <= now() + INTERVAL 1 MINUTE
      AND resource_id IN (
          SELECT resource_id FROM datum.samples_recent
          WHERE metric = 'pilot_info' AND ts > now() - INTERVAL 15 MINUTE AND ts <= now() + INTERVAL 1 MINUTE
      )
    GROUP BY resource_id
)
WHERE value >= 600
