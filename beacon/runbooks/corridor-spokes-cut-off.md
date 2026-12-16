# Corridor servers cannot reach the hub

Some servers failed their last ping to the hub through the tunnel. Engineers cannot reach these servers over the VPN. The value is the number of such servers.

1. Filter the VPN Server list on **Hub Unreachable**.
2. If every server is unreachable, the hub is the cause:
   - On the hub, run `sudo wg show cor0`. Servers without a recent handshake cannot reach it.
   - Check that UDP 51820 is open to the hub, and that **Hub Endpoint** on VPN Network is its public address.
   - Check `systemctl status wg-quick@cor0 corridor-firewall`.
3. If only some servers are unreachable, check each one:
   - Run `sudo wg show cor0` on the server, and `systemctl status wg-quick@cor0`.
   - Check that the server can send UDP to the hub endpoint, as a cloud firewall or security group may block it.
   - If the hub's key changed, set `hub_public_key` in `/etc/corridor/host.json` on the server.
4. If the tunnel is up but the ping fails, read `journalctl -u corridor-update -n 50` on the server.
