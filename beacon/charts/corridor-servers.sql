-- title: VPN Servers by Status
-- resource_type: Virtual Machine
-- requires_metric: corridor_servers
-- section: Corridor
-- unit:
-- style: Bar
-- is_key_chart: 0
-- sort_order: 20
SELECT toStartOfInterval(s.ts, toIntervalSecond({step:UInt32})) AS ts,
       initcap(replaceAll(s.labels['status'], '_', ' ')) AS series, avg(s.value) AS value
FROM datum.samples AS s
WHERE s.metric = 'corridor_servers' AND s.resource_id = {resource_id:String}
    AND s.ts >= {start:DateTime64(3)} AND s.ts < {end:DateTime64(3)}
GROUP BY ts, series
ORDER BY ts, series
