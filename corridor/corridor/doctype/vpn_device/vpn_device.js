frappe.ui.form.on("VPN Device", {
	refresh(frm) {
		new VPNDeviceForm(frm).refresh();
	},
	async before_save(frm) {
		await new VPNDeviceForm(frm).before_save();
	},
	after_save(frm) {
		new VPNDeviceForm(frm).after_save();
	},
});

// The private key exists only in this page until the file is downloaded; the app never sees it.
class VPNDeviceForm {
	constructor(frm) {
		this.frm = frm;
	}

	refresh() {
		const frm = this.frm;
		frm.set_intro(
			frm.doc.enabled || frm.is_new() ? "" : __("Disabled."),
			"orange"
		);
		if (!frm.is_new()) frm.add_custom_button(__("New Configuration"), () => this.new_configuration());
		if (frm.doc.__onload?.ca) frm.add_custom_button(__("Download CA Certificate"), () => this.download_ca());
	}

	async before_save() {
		const frm = this.frm;
		if (!frm.doc.public_key) {
			const keys = await VPNDeviceForm.generate_keys();
			frm.vpn_private_key = keys.private_key;
			frm.doc.public_key = keys.public_key;
		}
		frm.vpn_download = frm.is_new() || Boolean(frm.vpn_private_key);
	}

	after_save() {
		const frm = this.frm;
		if (frm.vpn_download) this.download_configuration(frm.vpn_private_key);
		frm.vpn_private_key = null;
		frm.vpn_download = false;
	}

	new_configuration() {
		const frm = this.frm;
		frappe.confirm(
			__("Make new keys for {0}? Its current configuration stops working once the hub applies the change.", [
				frappe.utils.escape_html(frm.doc.label),
			]),
			async () => {
				const keys = await VPNDeviceForm.generate_keys();
				frm.vpn_private_key = keys.private_key;
				await frm.set_value("public_key", keys.public_key);
				frm.save();
			}
		);
	}

	download_configuration(private_key) {
		const frm = this.frm;
		const snapshot = frm.doc.__onload?.configuration;
		if (!snapshot?.peers.length) {
			frappe.msgprint(__("This device is not active on the network yet, so there is no configuration to download."));
			return;
		}
		const [hub] = snapshot.peers;
		const text = [
			"[Interface]",
			`PrivateKey = ${private_key || "<private key of this device>"}`,
			`Address = ${snapshot.address}/${snapshot.subnet.split("/")[1]}`,
			"",
			"[Peer]",
			`PublicKey = ${hub.public_key}`,
			`AllowedIPs = ${hub.allowed_ips}`,
			`Endpoint = ${hub.endpoint}`,
			"PersistentKeepalive = 25",
			"",
		].join("\n");
		// WireGuard names a tunnel after its file: at most 15 of [A-Za-z0-9_=+.-].
		const name = `cor-${frm.doc.label.toLowerCase().replace(/[^a-z0-9_=+.-]+/g, "-")}`.slice(0, 15).replace(/-+$/, "");
		const link = document.createElement("a");
		link.href = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
		link.download = `${name}.conf`;
		link.click();
		setTimeout(() => URL.revokeObjectURL(link.href), 1000);
		frappe.show_alert({ message: __("Import {0} into the WireGuard app.", [link.download]), indicator: "green" });
	}

	download_ca() {
		const { certificate, fingerprint } = this.frm.doc.__onload.ca;
		const link = document.createElement("a");
		link.href = URL.createObjectURL(new Blob([certificate], { type: "application/x-x509-ca-cert" }));
		link.download = "corridor-desk-ca.crt";
		link.click();
		setTimeout(() => URL.revokeObjectURL(link.href), 1000);
		// Devices show the fingerprint as upper-case byte pairs.
		const pairs = fingerprint.toUpperCase().match(/../g).join(":");
		frappe.msgprint({
			title: __("Trust the CA on this device"),
			message: __("Trust {0} on this device for the HTTPS Desk entrance. Check that its SHA-256 fingerprint is {1}. See HTTPS entrance in the host guide for each platform.", [
				link.download,
				`<code>${pairs}</code>`,
			]),
		});
	}

	// WebCrypto needs a secure context: the HTTPS entrance. Over the plain HTTP entrance it uses tweetnacl.
	static async generate_keys() {
		try {
			const pair = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
			const { d, x } = await crypto.subtle.exportKey("jwk", pair.privateKey);
			const base64 = (url) => url.replaceAll("-", "+").replaceAll("_", "/") + "=";
			return { private_key: base64(d), public_key: base64(x) };
		} catch {
			return VPNDeviceForm.generate_nacl_keys();
		}
	}

	static async generate_nacl_keys() {
		await frappe.require("/assets/corridor/js/tweetnacl-1.0.3/nacl.min.js");
		const secret = nacl.randomBytes(32);
		secret[0] &= 248;
		secret[31] = (secret[31] & 127) | 64;
		const base64 = (bytes) => btoa(String.fromCharCode(...bytes));
		return { private_key: base64(secret), public_key: base64(nacl.scalarMult.base(secret)) };
	}
}
