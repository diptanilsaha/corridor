# Corridor servers failing

Some enabled servers' agents fail. Desk also notifies VPN managers when a server turns Failed or Stale. Engineers may not reach these servers, or may keep access that was revoked.

The alert key is the status:

- `failed`: the agent reports that it could not apply the network. Read `journalctl -u corridor-update -n 50` on the server: each error names the failed stage.
- `stale`: the server sent no report for **Stale After** minutes. Check that the server runs, that `corridor-update.timer` is active, and that the server reaches the site over HTTPS.
- `never_reported`: the server enrolled but never reported. Check that the enrollment command finished on it. If the server was rebuilt, use **New Enrollment** and run the new command.

Filter the VPN Server list on the status to find them, and compare their labels and last report times. Fix the most recent change first: a failed upgrade, a rebuilt server, or a changed firewall.
