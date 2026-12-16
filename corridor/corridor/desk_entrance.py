import ipaddress
import re
from datetime import date
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import frappe
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from frappe import _
from frappe.utils import cint, cstr, date_diff, formatdate, get_url, getdate, strip_html_tags

from corridor.host import ENTRANCE_FIELDS, WireGuard

if TYPE_CHECKING:
    from frappe.model.document import Document

    from corridor.corridor.doctype.vpn_network.vpn_network import VPNNetwork

REPORTED_FIELDS = (
    "desk_https",
    "desk_served_name",
    "desk_certificate_expires",
    "desk_certificate_error",
    "desk_ca_certificate",
    "desk_ca_fingerprint",
)


class DeskEntrance:
    def __init__(self, network: "VPNNetwork"):
        self.network = network

    def validate(self, before: "Document"):
        network = self.network
        if network.desk_hostname:
            network.desk_hostname = network.parse_or_throw(WireGuard.parse_hostname, network.desk_hostname)
            if network.desk_hostname in (frappe.local.site, urlsplit(get_url()).hostname):
                frappe.throw(_("Desk Hostname must differ from this site's own address"))
        network.desk_hostname = network.desk_hostname or None
        if network.desk_hostname == before.desk_hostname and cint(network.https_entrance) == cint(
            before.https_entrance
        ):
            return
        if not network.desk_hostname and not network.https_entrance:
            return
        if not network.hub:
            frappe.throw(_("Set the hub before the Desk entrance"))
        if frappe.db.get_value("VPN Server", network.hub, "agent_outdated", for_update=True):
            frappe.throw(_("Upgrade the hub's agent first: older agents refuse these settings"))

    def get_url(self) -> str | None:
        network = self.network
        address = frappe.db.get_value("VPN Server", network.hub, "address") if network.hub else None
        if self.is_https_served:
            return f"https://{network.desk_hostname or address}"
        return f"http://{address}" if address else None

    @property
    def is_https_served(self) -> bool:
        network = self.network
        return bool(
            network.https_entrance
            and network.desk_https
            and (network.desk_served_name or None) == (network.desk_hostname or None)
            and network.desk_certificate_expires
            and getdate(network.desk_certificate_expires) >= getdate()
        )

    def get_certificate_problem(self) -> str | None:
        network = self.network
        if network.desk_certificate_error:
            return _("The hub's Desk entrance has a problem: {0}").format(network.desk_certificate_error)
        expires = network.desk_https and network.desk_certificate_expires
        if network.https_entrance and expires and getdate(expires) < getdate():
            return _("The hub's Desk certificate expired on {0}. Check corridor-entrance on the hub.").format(
                formatdate(expires)
            )
        if self.is_https_served and date_diff(network.desk_certificate_expires, getdate()) < 14:
            return _("The hub's Desk certificate expires on {0}. Check corridor-entrance on the hub.").format(
                formatdate(network.desk_certificate_expires)
            )
        return None

    def record(self, entrance: dict):
        network = self.network
        values = {
            "desk_https": int(entrance["https"]),
            "desk_served_name": entrance["name"],
            "desk_certificate_expires": entrance["expires"],
            "desk_certificate_error": strip_html_tags(entrance["error"] or "")[:500] or None,
            "desk_ca_certificate": entrance["ca_certificate"],
            "desk_ca_fingerprint": entrance["ca_fingerprint"],
        }
        changed = {
            field: value
            for field, value in values.items()
            if (cstr(network.get(field)) or None) != (cstr(value) or None)
        }
        if changed:
            network.db_set(changed, update_modified=False)

    @staticmethod
    def is_report(entrance: dict, subnet: str) -> bool:
        if set(entrance) != set(ENTRANCE_FIELDS):
            return False
        name, expires, error = entrance["name"], entrance["expires"], entrance["error"]
        if not isinstance(entrance["https"], bool) or not DeskEntrance.is_ca(
            entrance["ca_certificate"], entrance["ca_fingerprint"], subnet
        ):
            return False
        if entrance["https"] and not (expires and entrance["ca_certificate"]):
            return False
        try:
            if name is not None and WireGuard.parse_hostname(name) != name:
                return False
            if expires is not None and not (
                isinstance(expires, str)
                and re.fullmatch(r"\d{4}-\d{2}-\d{2}", expires)
                and date.fromisoformat(expires)
            ):
                return False
        except (TypeError, ValueError):
            return False
        return error is None or isinstance(error, str)

    @staticmethod
    def is_ca(certificate: str | None, fingerprint: str | None, subnet: str) -> bool:
        """Engineers trust this CA, so it must be limited as the hub makes it."""
        if certificate is None or fingerprint is None:
            return certificate is fingerprint
        if not isinstance(certificate, str) or not isinstance(fingerprint, str) or len(certificate) > 4096:
            return False
        # Exactly one block: the loader would ignore text around it.
        if not re.fullmatch(
            r"-----BEGIN CERTIFICATE-----\n[A-Za-z0-9+/=\n]+-----END CERTIFICATE-----\n", certificate
        ):
            return False
        try:
            ca = x509.load_pem_x509_certificate(certificate.encode())
            constraints = ca.extensions.get_extension_for_class(x509.BasicConstraints).value
            names = ca.extensions.get_extension_for_class(x509.NameConstraints)
        except (ValueError, x509.ExtensionNotFound):
            return False
        return (
            constraints.ca
            and DeskEntrance.is_limited(names, WireGuard.parse_subnet(subnet))
            and ca.fingerprint(hashes.SHA256()).hex() == fingerprint
        )

    @staticmethod
    def is_limited(names: x509.Extension, subnet: ipaddress.IPv4Network) -> bool:
        """Without a permitted IP and DNS subtree, a device would trust the CA for every address or name."""
        permitted = names.value.permitted_subtrees or []
        addresses = [name.value for name in permitted if isinstance(name, x509.IPAddress)]
        hosts = [name.value for name in permitted if isinstance(name, x509.DNSName)]
        try:
            return (
                names.critical
                and names.value.excluded_subtrees is None
                and len(addresses) + len(hosts) == len(permitted)
                and bool(addresses and hosts)
                and all(
                    isinstance(address, ipaddress.IPv4Network) and address.subnet_of(subnet)
                    for address in addresses
                )
                and all(host == "invalid" or WireGuard.parse_hostname(host) == host for host in hosts)
            )
        except ValueError:
            return False
