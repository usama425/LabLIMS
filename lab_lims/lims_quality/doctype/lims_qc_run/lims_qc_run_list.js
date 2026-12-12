frappe.listview_settings["LIMS QC Run"] = {
	add_fields: ["qc_status"],
	get_indicator: (doc) => lab_lims.indicator(doc.qc_status, "qc_status"),
};
