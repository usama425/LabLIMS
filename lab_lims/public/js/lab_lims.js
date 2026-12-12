frappe.provide("lab_lims");

// where the desk lives: /desk from Frappe v16, /app before
lab_lims.desk = "/desk";

lab_lims.COLORS = {
	Ordered: "gray",
	Collected: "blue",
	"In Progress": "orange",
	"Partly Reported": "purple",
	Reported: "green",
	Cancelled: "red",
	"Awaiting Collection": "gray",
	Received: "blue",
	"In Process": "orange",
	Stored: "purple",
	Disposed: "gray",
	Rejected: "red",
	Pending: "gray",
	Entered: "orange",
	Verified: "blue",
	Authorised: "green",
	Amended: "purple",
	Open: "blue",
	Running: "orange",
	Completed: "green",
	Accepted: "green",
	Warning: "orange",
	Active: "green",
	Down: "red",
	"Calibration Due": "orange",
	Retired: "gray",
	Expired: "red",
	"In Use": "blue",
	"On Time": "green",
	"At Risk": "orange",
	Late: "red",
	N: "green",
	L: "orange",
	H: "orange",
	LL: "red",
	HH: "red",
	A: "orange",
};

lab_lims.e = (value) => frappe.utils.escape_html(value == null ? "" : String(value));

lab_lims.call = (method, args) => frappe.xcall(`lab_lims.api.${method}`, args || {});

lab_lims.num = (value, decimals = 3) => (value == null || value === "" ? "—" : format_number(value, null, decimals));

lab_lims.pct = (value, decimals = 1) => (value == null ? "—" : `${flt(value, decimals)}%`);

lab_lims.money = (value, currency) => format_currency(value || 0, currency || frappe.defaults.get_default("currency"));

lab_lims.pill = (text, color) =>
	`<span class="indicator-pill ${color || lab_lims.COLORS[text] || "gray"}">${lab_lims.e(__(text))}</span>`;

lab_lims.indicator = (status, field = "status") => [__(status), lab_lims.COLORS[status] || "gray", `${field},=,${status}`];

lab_lims.url = (doctype, name) => `${lab_lims.desk}/${frappe.router.slug(doctype)}${name ? "/" + encodeURIComponent(name) : ""}`;

lab_lims.link = (doctype, name, label) => `<a href="${lab_lims.url(doctype, name)}">${lab_lims.e(label || name)}</a>`;

lab_lims.kpi = (label, value, color, href) => `
	<a class="lims-kpi ${color || ""}" ${href ? `href="${href}"` : ""}>
		<div class="lims-kpi-value">${value}</div>
		<div class="lims-kpi-label">${lab_lims.e(label)}</div>
	</a>`;

lab_lims.table = (columns, rows, empty) => {
	if (!rows.length) return `<div class="lims-empty">${lab_lims.e(empty || __("Nothing here yet."))}</div>`;
	const head = columns.map((c) => `<th class="${c.num ? "num" : ""}">${lab_lims.e(c.label)}</th>`).join("");
	const body = rows
		.map((r) => `<tr>${columns.map((c) => `<td class="${c.num ? "num" : ""}">${c.html ? c.html(r) : lab_lims.e(r[c.field])}</td>`).join("")}</tr>`)
		.join("");
	return `<table class="lims-table"><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
};

// call a whitelisted method of a saved document (from pages that do not hold the form)
lab_lims.doc_call = (doctype, name, method, args) =>
	frappe.xcall("run_doc_method", { dt: doctype, dn: name, method, args: JSON.stringify(args || {}) });

lab_lims.camera = (on_scan) => {
	if (!frappe.ui.Scanner) return frappe.msgprint(__("Camera scanning needs a newer Frappe."));
	new frappe.ui.Scanner({ dialog: true, multiple: false, on_scan: (r) => on_scan(r.decodedText) });
};

lab_lims.flag = (f) => (f && f !== "N" ? `<span class="lims-flag ${lab_lims.e(f)}">${lab_lims.e(f)}</span>` : "");
