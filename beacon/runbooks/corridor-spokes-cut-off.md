# Corridor servers cannot reach the hub

Some servers failed their last ping to the hub through the tunnel. Engineers cannot reach these servers over the VPN. The value is the number of such servers.

1. Filter the VPN Server list on **Hub Unreachable**.
2. If every enabled spoke is affected, check the hub and its network first:
   - On the hub, run `sudo wg show cor0`. Servers without a recent handshake cannot reach it.
   - Check that UDP 51820 is open to the hub, and that **Hub Endpoint** on VPN Network is its public address.
   - Check `systemctl status wg-quick@cor0 corridor-firewall`.
3. If only some servers are unreachable, check each one:
   - Run `sudo wg show cor0` on the server, and `systemctl status wg-quick@cor0`.
   - Check that the server can send UDP to the hub endpoint, as a cloud firewall or security group may block it.
   - If the hub's key changed, set `hub_public_key` in `/etc/corridor/host.json` on the server.
4. If the tunnel is up, run `ping -n -c 1 -W 1 -I cor0 <hub VPN address>` on the server. A failed ping alone does not prove its services are down, so check them separately.
5. If it still fails, escalate to the network operator with `journalctl -u corridor-update -n 50` from the server and the hub, and the servers' last report times.
