# Corridor hub stopped sending metrics

The Corridor hub sent no `corridor_peers` for 10 minutes, while Pilot on the same server still sends. No other Corridor alert can fire, so a broken VPN goes unseen. Engineers may notice nothing yet.

1. Open VPN Network on the site. If **Send Telemetry** was turned off on purpose, silence this alert. It resolves once the old samples expire, after 2 days.
2. Check that the site's scheduler runs: `pilot frappe --site <site> doctor`. If it is off, run `pilot frappe --site <site> enable-scheduler`.
3. Open Error Log, filter on the title "Corridor telemetry failed", and read the newest error:
   - "Set corridor_interface": set `corridor_interface` to `cor0` in the hub's site config.
   - "Configure the Datum endpoint and token": with **Datum Credential** Pilot, check `[telemetry]` in the bench's `common_config.toml`, or run `pilot setup telemetry`. With Site Config, renew `corridor_datum_endpoint` and `corridor_datum_token`.
   - "Pilot telemetry is turned off": `enabled` is false in `[telemetry]`.
   - 401 from Datum: the token expired. Pilot fetches a new one on its next send. Run `pilot setup telemetry` to fetch it now.
   - No such file under `/sys/class/net`: `ip link show cor0` must show the interface. If `cor0` is gone, follow [Corridor hub not applying changes](corridor-hub-not-applying.md).
4. If none of these fit, escalate to the Corridor maintainers with that Error Log.
