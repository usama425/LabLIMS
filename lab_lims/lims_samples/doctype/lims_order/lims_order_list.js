frappe.listview_settings["LIMS Order"] = {
	add_fields: ["status"],
	get_indicator: (doc) => lab_lims.indicator(doc.status, "status"),
};
