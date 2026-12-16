-- title: Corridor Desk certificate expiring
-- description: The hub's HTTPS certificate for VPN Desk expires soon. Engineers then see a certificate error.
-- severity: High
-- resource_type: Virtual Machine
-- runbook_url: https://github.com/frappe/corridor/blob/develop/beacon/runbooks/corridor-desk-certificate.md
-- interval: 900
-- pending_for: 900
-- resolve_after: 1800
-- The hub renews from 30 days before expiry, so under 21 days means renewal is failing.
SELECT resource_id, '' AS alert_key, days AS value,
       concat('the Desk certificate expires in ', toString(round(days, 1)), ' days (limit 21 days)') AS detail,
       if(days < 3, 'High', 'Medium') AS severity
FROM (
    SELECT resource_id, value / 86400 AS days
    FROM datum.latest_value(metric = 'corridor_desk_certificate_expiry_seconds', window = 900)
)
WHERE days < 21
