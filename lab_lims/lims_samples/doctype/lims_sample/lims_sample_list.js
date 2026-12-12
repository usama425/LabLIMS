frappe.listview_settings["LIMS Sample"] = {
	add_fields: ["status"],
	get_indicator: (doc) => lab_lims.indicator(doc.status, "status"),
};

frappe.listview_settings["LIMS Sample"].onload = (list) => {
	list.page.add_inner_button(__("Sample Reception"), () => frappe.set_route("lims-reception"));
};
