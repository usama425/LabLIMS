frappe.query_reports["LIMS Sample Rejections"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.month_start(), reqd: 1 },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today(), reqd: 1 },
		{ fieldname: "specimen_type", label: __("Specimen Type"), fieldtype: "Link", options: "LIMS Specimen Type" },
	],
};
