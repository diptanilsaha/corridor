frappe.listview_settings["VPN Device"] = {
	add_fields: ["enabled", "last_handshake"],
	get_indicator(doc) {
		if (!doc.enabled) return [__("Disabled"), "gray", "enabled,=,0"];
		// No filter: one would also list devices in another state.
		if (!doc.last_handshake) return [__("Never connected"), "orange"];
		// CONNECTED_MINUTES in request_check.py: the hub reports a rekey, every two minutes, within a minute.
		const minutes = frappe.datetime.get_minute_diff(frappe.datetime.system_datetime(), doc.last_handshake);
		if (minutes < 4) return [__("Connected"), "green"];
		return [__("Seen {0} ago", [frappe.datetime.prettyDate(doc.last_handshake, true)]), "gray"];
	},
};
