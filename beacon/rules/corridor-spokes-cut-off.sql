-- title: Corridor servers cannot reach the hub
-- description: Some servers cannot ping the hub through the tunnel. Engineers cannot reach them over the VPN.
-- severity: High
-- resource_type: Virtual Machine
-- runbook_url: https://github.com/frappe/corridor/blob/develop/beacon/runbooks/corridor-spokes-cut-off.md
-- charts: corridor-peers
-- interval: 300
-- pending_for: 600
-- resolve_after: 600
SELECT resource_id, '' AS alert_key, value,
       concat(toString(value), if(value = 1, ' server', ' servers'), ' cannot ping the hub through the tunnel') AS detail
FROM datum.latest_value(metric = 'corridor_servers_hub_unreachable', window = 900)
WHERE value > 0
