# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from lab_lims.utils.reports import col, date_range


def execute(filters=None):
	"""Specimens rejected at receipt by reason and specimen type, as a share of everything received."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {"start": start, "end": end, "specimen_type": filters.get("specimen_type") or ""}
	cond = " and specimen_type = %(specimen_type)s" if filters.get("specimen_type") else ""
	rows = frappe.db.sql(
		f"""select condition, specimen_type, count(*) as samples, count(distinct collected_by) as collectors
		from `tabLIMS Sample`
		where status = 'Rejected' and received_at >= %(start)s and received_at < %(end)s{cond}
		group by condition, specimen_type order by samples desc""",
		params,
		as_dict=True,
	)
	received = frappe.db.sql(
		f"select count(*) from `tabLIMS Sample` where received_at >= %(start)s and received_at < %(end)s and parent_sample is null{cond}",
		params,
	)[0][0]
	for r in rows:
		r.share = round(100 * r.samples / received, 2) if received else 0
	columns = [
		col("Reason", "condition", "Data", 150),
		col("Specimen Type", "specimen_type", "Link", 160, "LIMS Specimen Type"),
		col("Rejected", "samples", "Int", 85),
		col("Share of Received %", "share", "Percent", 140),
		col("Collectors", "collectors", "Int", 90),
	]
	summary = [
		{"label": _("Received"), "value": received, "indicator": "blue"},
		{"label": _("Rejected"), "value": sum(r.samples for r in rows), "indicator": "red"},
	]
	chart = {
		"data": {
			"labels": [_(r.condition) for r in rows],
			"datasets": [{"name": _("Rejected"), "values": [r.samples for r in rows]}],
		},
		"type": "donut",
	}
	return columns, rows, None, chart if rows else None, summary
