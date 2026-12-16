# Corridor Desk certificate expiring

The certificate that the hub serves for VPN Desk expires soon. The hub renews it from 30 days before expiry, so renewal has likely been failing. When it expires, engineers see a certificate error and Desk links fall back to HTTP. Under 3 days left, the alert pages.

1. Open VPN Network. The form shows the entrance error that the hub reported.
2. On the hub, read `journalctl -u corridor-entrance -n 50`, then run `sudo systemctl start corridor-entrance.service` and read it again.
3. If a file in `/var/lib/corridor/ca/` is damaged or missing, restore the folder from a backup first. Removing it makes a new CA, which every device must trust again. See HTTPS entrance in the host guide.
4. If renewal still fails before expiry, turn off **HTTPS Entrance** on VPN Network, so Desk serves HTTP on the VPN address instead of a certificate error.
5. After the hub's next report, check from a VPN device that `http://<hub VPN address>` serves Desk without redirecting to HTTPS. If it still redirects, use the console in the host guide.
