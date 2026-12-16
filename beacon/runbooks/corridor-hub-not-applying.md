# Corridor hub not applying changes

The hub's agent failed to apply the network, or stayed behind the app's revision for 15 minutes. New devices, grants and revocations do not take effect, so a revoked engineer may still connect. The detail says whether the last apply failed.

1. Open the hub's VPN Server. **Applied**, **Reported Revision** and **Reported At** show its last report. The error itself is only in the agent's journal on the hub.
2. On the hub, read `journalctl -u corridor-update -n 50`. Each error names the failed stage.
3. Run the agent once: `sudo systemctl start corridor-update.service`, then read the journal again.
4. Fix the stage that failed:
   - **Outdated Agent** on the form: run `sudo python3 /opt/corridor/host.py upgrade --config /etc/corridor/host.json`.
   - WireGuard or firewall: `systemctl status wg-quick@cor0 corridor-firewall`. Restarting `corridor-firewall` also restarts `cor0`.
   - The agent cannot call the site: check that the bench answers on `127.0.0.1` and that the host token in `/etc/corridor/host.json` is current.
5. If a revocation cannot wait, remove the peer by hand on the hub: `sudo wg set cor0 peer <public key> remove`. The next good apply makes the hub match the app again.
6. If the stage error has no fix here, escalate to the Corridor maintainers with the journal.
