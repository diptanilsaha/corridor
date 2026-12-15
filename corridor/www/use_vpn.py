from urllib.parse import urlencode

import frappe
from frappe import _

from corridor.corridor.desk_entrance import DeskEntrance
from corridor.corridor.request_check import RequestCheck

no_cache = 1


def get_context(context):
    if frappe.session.user == "Guest":
        raise frappe.PermissionError
    check = RequestCheck(frappe.get_cached_doc("VPN Network"))
    path = RequestCheck.get_local_path(frappe.form_dict.get("redirect-to")) or "/desk"
    location = check.hand_over(path, connected=bool(frappe.form_dict.get("connected")))
    if location:
        frappe.local.flags.redirect_location = location
        raise frappe.Redirect(302)  # not 301: browsers cache it, and the key works once
    context.connected_url = (
        "/use-vpn?" + urlencode({"redirect-to": path, "connected": 1})
        if DeskEntrance(check.network).get_url()
        else None
    )
    context.title = _("Use the VPN")
