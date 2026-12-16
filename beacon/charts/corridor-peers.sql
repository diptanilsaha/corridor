-- title: VPN Peers
-- resource_type: Virtual Machine
-- requires_metric: corridor_peers
-- section: Corridor
-- unit:
-- style: Line
-- is_key_chart: 1
-- sort_order: 10
-- Spokes keep their tunnel alive, so a gap between the server lines is a server cut off.
SELECT toStartOfInterval(s.ts, toIntervalSecond({step:UInt32})) AS ts,
       concat(if(s.metric = 'corridor_peers_connected', 'Connected ', 'All '), s.labels['kind'], 's') AS series,
       avg(s.value) AS value
FROM datum.samples AS s
WHERE s.metric IN ('corridor_peers', 'corridor_peers_connected') AND s.resource_id = {resource_id:String}
    AND s.ts >= {start:DateTime64(3)} AND s.ts < {end:DateTime64(3)}
GROUP BY ts, series
ORDER BY ts, series
