from datetime import UTC, datetime, time
from pathlib import Path

import frappe
import requests
import tomllib
from frappe import _
from frappe.query_builder import DocType
from frappe.query_builder.functions import Count, Max, Sum
from frappe.utils import add_to_date, cint, get_bench_path, getdate, now_datetime

from corridor.corridor.request_check import CONNECTED_MINUTES

KINDS = {"VPN Server": "server", "VPN Device": "device"}


class Telemetry:
    """VPN health for Datum, sent by the hub. It reads what the hub's interface has and the stored
    statuses without the network lock, so a slow Datum never holds up membership changes."""

    def __init__(self, network):
        self.network = network
        self.now = datetime.now(UTC)
        self.rows = []

    def get_credential(self) -> tuple[str, str]:
        if self.network.telemetry == "Pilot":
            path = Path(get_bench_path()).parent / "common_config.toml"
            try:
                config = tomllib.loads(path.read_text()).get("telemetry", {}) if path.exists() else {}
            except (OSError, ValueError):
                frappe.throw(_("Check that {0} is readable and valid TOML").format(path))
            if not config.get("enabled", True):
                frappe.throw(_("Pilot telemetry is turned off on this server"))
            endpoint, token = config.get("endpoint"), config.get("token")
        else:
            endpoint = frappe.conf.get("corridor_datum_endpoint")
            token = frappe.conf.get("corridor_datum_token")
        if not endpoint or not token:
            frappe.throw(
                _("Configure the Datum endpoint and token for {0}, or turn off Send Telemetry").format(
                    _(self.network.telemetry)
                )
            )
        return endpoint.rstrip("/"), token

    @classmethod
    def send_from_hub(cls):
        network = frappe.get_doc("VPN Network")
        if not (network.hub and network.send_telemetry):
            return
        try:
            if not frappe.conf.get("corridor_interface"):
                frappe.throw(_("Set corridor_interface to cor0 in the hub's site config"))
            cls(network).send()
        except (frappe.ValidationError, OSError, ValueError):
            # Frappe keeps no log of a failed cron job.
            frappe.log_error("Corridor telemetry failed")

    def send(self):
        endpoint, token = self.get_credential()
        response = requests.post(
            f"{endpoint}/v1/ingest",
            headers={"Authorization": f"Bearer {token}"},
            json={"samples": self.get_samples()},
            timeout=10,
        )
        response.raise_for_status()

    def get_samples(self) -> list[dict]:
        self.add_peers()
        self.add_traffic(frappe.conf.get("corridor_interface"))
        self.add_statuses()
        self.add_hub_pings()
        self.add_certificate()
        return self.rows

    def add(self, metric: str, value: float, **labels: str):
        self.rows.append({"metric": metric, "value": value, "ts": self.now.isoformat(), "labels": labels})

    def add_peers(self):
        """Spokes keep their tunnel alive, so a spoke without a recent handshake is disconnected."""
        deadline = add_to_date(now_datetime(), minutes=-CONNECTED_MINUTES)
        for doctype, kind in KINDS.items():
            filters = {"enabled": 1, "public_key": ("is", "set"), "name": ("!=", self.network.hub)}
            self.add("corridor_peers", frappe.db.count(doctype, filters), kind=kind)
            connected = frappe.db.count(doctype, {**filters, "last_handshake": (">", deadline)})
            self.add("corridor_peers_connected", connected, kind=kind)

    def add_traffic(self, interface: str):
        statistics = Path("/sys/class/net", interface, "statistics")
        for direction, counter in (("receive", "rx_bytes"), ("transmit", "tx_bytes")):
            value = int((statistics / counter).read_text())
            self.add(f"system_network_{direction}_bytes_total", value, interface=interface)

    def add_statuses(self):
        counts = dict.fromkeys(frappe.get_meta("VPN Server").get_field("status").options.split("\n"), 0)
        server = DocType("VPN Server")
        query = (
            frappe.qb.from_(server)
            .select(server.status, Count("*"))
            .where(server.enabled == 1)
            .groupby(server.status)
        )
        counts.update({status: count for status, count in query.run() if status in counts})
        for status, count in counts.items():
            self.add("corridor_servers", count, status=frappe.scrub(status))
        hub = frappe.db.get_value(
            "VPN Server", self.network.hub, ["reported_revision", "apply_success"], as_dict=True
        )
        self.add("corridor_hub_revision_lag", cint(self.network.revision) - cint(hub.reported_revision))
        self.add("corridor_hub_apply_success", cint(hub.apply_success))

    def add_hub_pings(self):
        server = DocType("VPN Server")
        ((unreachable, slowest),) = (
            frappe.qb.from_(server)
            .select(Sum(server.hub_unreachable), Max(server.hub_rtt_ms))
            .where((server.enabled == 1) & (server.name != self.network.hub))
            # A server that stopped reporting keeps its last ping. corridor-servers-failing covers it.
            .where(server.status.notin(["Stale", "Never Reported", "Not Enrolled"]))
            .run()
        )
        self.add("corridor_servers_hub_unreachable", cint(unreachable))
        if slowest:
            self.add("corridor_hub_rtt_max_seconds", slowest / 1000)

    def add_certificate(self):
        network = self.network
        if network.desk_https and network.desk_certificate_expires:
            expires = datetime.combine(getdate(network.desk_certificate_expires), time.min, UTC)
            self.add("corridor_desk_certificate_expiry_seconds", (expires - self.now).total_seconds())


def send_telemetry():
    Telemetry.send_from_hub()
