frappe.listview_settings["LIMS Instrument"] = {
	add_fields: ["status"],
	get_indicator: (doc) => lab_lims.indicator(doc.status, "status"),
};
