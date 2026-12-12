# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

from lab_lims.utils.reports import col


def execute(filters=None):
	"""Results not yet authorised, oldest first, with how long they have waited and when they are due."""
	filters = frappe._dict(filters or {})
	params = {"department": filters.get("department") or ""}
	cond = " and r.department = %(department)s" if filters.get("department") else ""
	rows = frappe.db.sql(
		f"""select r.name, r.test, r.department, r.status, r.patient_name, r.sample, r.has_critical, o.priority, o.received_at, o.due_at, o.tat_status
		from `tabLIMS Result` r join `tabLIMS Order` o on o.name = r.order
		where r.status in ('Pending', 'Entered', 'Verified', 'Amended'){cond}
		order by case o.priority when 'STAT' then 0 when 'Urgent' then 1 else 2 end, o.due_at""",
		params,
		as_dict=True,
	)
	now = now_datetime()
	for r in rows:
		r.waiting_hours = (
			round((now - get_datetime(r.received_at)).total_seconds() / 3600, 1) if r.received_at else None
		)
	columns = [
		col("Result", "name", "Link", 130, "LIMS Result"),
		col("Status", "status", "Data", 85),
		col("Priority", "priority", "Data", 75),
		col("Test", "test", "Link", 100, "LIMS Test"),
		col("Department", "department", "Link", 120, "LIMS Department"),
		col("Patient", "patient_name", "Data", 140),
		col("Sample", "sample", "Link", 130, "LIMS Sample"),
		col("Waiting (hours)", "waiting_hours", "Float", 110),
		col("Due", "due_at", "Datetime", 145),
		col("TAT", "tat_status", "Data", 80),
		col("Critical", "has_critical", "Check", 70),
	]
	summary = [
		{"label": _(s), "value": sum(1 for r in rows if r.status == s), "indicator": c}
		for s, c in (("Pending", "gray"), ("Entered", "orange"), ("Verified", "blue"))
	] + [{"label": _("Late"), "value": sum(1 for r in rows if r.tat_status == "Late"), "indicator": "red"}]
	return columns, rows, None, None, summary
