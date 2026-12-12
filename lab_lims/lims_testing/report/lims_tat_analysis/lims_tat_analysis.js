frappe.query_reports["LIMS TAT Analysis"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.month_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "LIMS Department" },
		{ fieldname: "priority", label: __("Priority"), fieldtype: "Select", options: "\nRoutine\nUrgent\nSTAT" },
	],
};
