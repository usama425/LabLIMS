# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _

from lab_lims.utils.reports import col, date_range


def execute(filters=None):
	"""Tests ordered in the period, with revenue after client discounts."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	params = {
		"start": start,
		"end": end,
		"client": filters.get("client") or "",
		"department": filters.get("department") or "",
	}
	cond = (" and o.client = %(client)s" if filters.get("client") else "") + (
		" and t.department = %(department)s" if filters.get("department") else ""
	)
	rows = frappe.db.sql(
		f"""select t.test, t.test_name, t.department, count(*) as ordered,
			sum(t.status = 'Authorised') as reported, sum(t.status in ('Cancelled', 'Rejected')) as cancelled,
			sum(case when t.status not in ('Cancelled', 'Rejected') then t.price * (1 - coalesce(o.discount_pct, 0) / 100) else 0 end) as revenue
		from `tabLIMS Order Test` t join `tabLIMS Order` o on o.name = t.parent and t.parenttype = 'LIMS Order'
		where o.ordered_at >= %(start)s and o.ordered_at < %(end)s and o.status != 'Cancelled'{cond}
		group by t.test, t.test_name, t.department order by ordered desc""",
		params,
		as_dict=True,
	)
	columns = [
		col("Test", "test", "Link", 100, "LIMS Test"),
		col("Name", "test_name", "Data", 180),
		col("Department", "department", "Data", 130),
		col("Ordered", "ordered", "Int", 80),
		col("Reported", "reported", "Int", 80),
		col("Cancelled", "cancelled", "Int", 80),
		col("Revenue", "revenue", "Currency", 120),
	]
	chart = {
		"data": {
			"labels": [r.test for r in rows[:15]],
			"datasets": [{"name": _("Ordered"), "values": [r.ordered for r in rows[:15]]}],
		},
		"type": "bar",
		"colors": ["#7c3aed"],
	}
	return columns, rows, None, chart if rows else None
