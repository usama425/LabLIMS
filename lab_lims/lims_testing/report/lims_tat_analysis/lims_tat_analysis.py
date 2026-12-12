# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import get_datetime

from lab_lims.utils import tat
from lab_lims.utils.reports import col, date_range
from lab_lims.utils.settings import setting_float


def execute(filters=None):
	"""From receipt to authorisation, per test: how long results took and how many met the turnaround."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {
		"start": start,
		"end": end,
		"department": filters.get("department") or "",
		"priority": filters.get("priority") or "",
	}
	cond = (" and r.department = %(department)s" if filters.get("department") else "") + (
		" and o.priority = %(priority)s" if filters.get("priority") else ""
	)
	rows = frappe.db.sql(
		f"""select r.test, r.department, o.priority, o.received_at, r.authorised_at
		from `tabLIMS Result` r join `tabLIMS Order` o on o.name = r.order
		where r.status = 'Authorised' and o.received_at is not null and r.authorised_at >= %(start)s and r.authorised_at < %(end)s{cond}""",
		params,
		as_dict=True,
	)
	cap = setting_float("stat_cap_hours", 1)
	groups: dict = {}
	for r in rows:
		g = groups.setdefault(
			(r.test, r.priority),
			{"test": r.test, "department": r.department, "priority": r.priority, "minutes": [], "met": 0},
		)
		received, done = get_datetime(r.received_at), get_datetime(r.authorised_at)
		g["minutes"].append(tat.minutes(received, done))
		hours = frappe.get_cached_value("LIMS Test", r.test, "tat_hours") or 24
		g["met"] += 1 if done <= tat.due(received, float(hours), r.priority, cap) else 0
	out = []
	for g in groups.values():
		m = g.pop("minutes")
		g.update(
			{
				"results": len(m),
				"median": tat.percentile(m, 50),
				"p90": tat.percentile(m, 90),
				"within_pct": round(100 * g["met"] / len(m), 1),
				"target_hours": frappe.get_cached_value("LIMS Test", g["test"], "tat_hours"),
			}
		)
		out.append(g)
	out.sort(key=lambda g: g["within_pct"])
	columns = [
		col("Test", "test", "Link", 110, "LIMS Test"),
		col("Department", "department", "Link", 130, "LIMS Department"),
		col("Priority", "priority", "Data", 80),
		col("Results", "results", "Int", 75),
		col("Target (hours)", "target_hours", "Float", 105),
		col("Median (min)", "median", "Float", 100),
		col("90th Percentile (min)", "p90", "Float", 145),
		col("Within Target", "met", "Int", 100),
		col("Within Target %", "within_pct", "Percent", 115),
	]
	total = sum(g["results"] for g in out)
	summary = [
		{"label": _("Results"), "value": total, "indicator": "blue"},
		{
			"label": _("Within target"),
			"value": f"{round(100 * sum(g['met'] for g in out) / total, 1)}%" if total else "-",
			"indicator": "green",
		},
	]
	return columns, out, None, None, summary
