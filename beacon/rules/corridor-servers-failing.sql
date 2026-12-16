-- title: Corridor servers failing
-- description: Some servers' agents fail, stopped reporting, or never reported after enrollment.
-- severity: Medium
-- resource_type: Virtual Machine
-- runbook_url: https://github.com/frappe/corridor/blob/develop/beacon/runbooks/corridor-servers-failing.md
-- charts: corridor-servers
-- interval: 300
-- pending_for: 900
-- resolve_after: 900
SELECT resource_id, status AS alert_key, value,
       concat(toString(value), if(value = 1, ' server', ' servers'), ' with status ', initcap(replaceAll(status, '_', ' '))) AS detail
FROM (
    SELECT resource_id, labels['status'] AS status, value
    FROM datum.latest_value(metric = 'corridor_servers', window = 900)
)
WHERE status IN ('failed', 'stale', 'never_reported') AND value > 0
