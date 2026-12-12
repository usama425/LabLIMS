# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import get_datetime

from lab_lims.utils.reports import col, date_range


def execute(filters=None):
	"""Every critical value in the period and how quickly it was told to someone."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {"start": start, "end": end, "department": filters.get("department") or ""}
	cond = " and r.department = %(department)s" if filters.get("department") else ""
	rows = frappe.db.sql(
		f"""select r.name, r.order, r.patient_name, r.test, r.department, v.analyte_name, v.value, v.unit, v.flag, v.reference,
			r.entered_at, r.critical_notified_to, r.critical_notified_at, r.entered_by
		from `tabLIMS Result Value` v join `tabLIMS Result` r on r.name = v.parent and v.parenttype = 'LIMS Result'
		where v.flag in ('LL', 'HH') and r.entered_at >= %(start)s and r.entered_at < %(end)s{cond}
		order by r.entered_at desc""",
		params,
		as_dict=True,
	)
	for r in rows:
		r.minutes_to_call = (
			int((get_datetime(r.critical_notified_at) - get_datetime(r.entered_at)).total_seconds() // 60)
			if r.critical_notified_at and r.entered_at
			else None
		)
	columns = [
		col("Result", "name", "Link", 130, "LIMS Result"),
		col("Patient", "patient_name", "Data", 140),
		col("Test", "test", "Link", 90, "LIMS Test"),
		col("Analyte", "analyte_name", "Data", 130),
		col("Value", "value", "Data", 80),
		col("Unit", "unit", "Data", 70),
		col("Flag", "flag", "Data", 55),
		col("Reference", "reference", "Data", 110),
		col("Entered", "entered_at", "Datetime", 145),
		col("Told to", "critical_notified_to", "Data", 150),
		col("Told at", "critical_notified_at", "Datetime", 145),
		col("Minutes to Call", "minutes_to_call", "Int", 115),
	]
	return columns, rows
