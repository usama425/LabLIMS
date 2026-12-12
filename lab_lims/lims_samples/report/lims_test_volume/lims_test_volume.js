frappe.query_reports["LIMS Test Volume"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.month_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "LIMS Client" },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "LIMS Department" },
	],
};
