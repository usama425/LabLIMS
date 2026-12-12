frappe.query_reports["LIMS Pending Work"] = {
	filters: [
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "LIMS Department" },
	],
};
