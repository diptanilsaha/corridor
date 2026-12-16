-- title: Corridor hub not applying changes
-- description: The hub's agent failed to apply the network, or is behind it. New access and revocations do not take effect.
-- severity: High
-- resource_type: Virtual Machine
-- runbook_url: https://github.com/frappe/corridor/blob/develop/beacon/runbooks/corridor-hub-not-applying.md
-- interval: 300
-- pending_for: 900
-- resolve_after: 600
SELECT l.resource_id AS resource_id, '' AS alert_key, l.lag AS value,
       concat(if(a.success = 0, 'the last apply failed', 'the last apply worked'), ', ', toString(l.lag), ' revisions behind') AS detail
FROM (
    SELECT resource_id, value AS lag FROM datum.latest_value(metric = 'corridor_hub_revision_lag', window = 900)
) AS l
INNER JOIN (
    SELECT resource_id, value AS success FROM datum.latest_value(metric = 'corridor_hub_apply_success', window = 900)
) AS a ON a.resource_id = l.resource_id
WHERE l.lag > 0 OR a.success = 0
