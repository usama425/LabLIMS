frappe.query_reports["LIMS Reagent Expiry"] = {
	filters: [
		{ fieldname: "days", label: __("Expiring within (days)"), fieldtype: "Int", default: 30 },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "LIMS Department" },
	],
};
