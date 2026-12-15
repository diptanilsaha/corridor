import frappe
from frappe import _
from frappe.website.page_renderers.base_renderer import BaseRenderer


class DeskCAPage(BaseRenderer):
    """The hub's CA certificate at /corridor-desk-ca.crt. Public, so a device can fetch a changed CA while
    the entrance refuses its old one. Frappe renders www templates only for a few extensions."""

    def can_render(self) -> bool:
        return self.path == "corridor-desk-ca.crt"

    def render(self):
        certificate = frappe.db.get_single_value("VPN Network", "desk_ca_certificate")
        # Not Frappe's 404 page: it caches the 404 for this URL until the website cache is cleared.
        response = self.build_response(
            certificate or _("The hub has not made its CA yet."),
            200 if certificate else 404,
            headers={"Cache-Control": "no-cache"},
        )
        if not certificate:
            response.mimetype = "text/plain"
        return response
