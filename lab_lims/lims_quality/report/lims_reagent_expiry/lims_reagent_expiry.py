# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import add_days, cint, date_diff, flt

from lab_lims.utils.reports import col
from lab_lims.utils.settings import today


def execute(filters=None):
	"""Reagent lots in stock that expire soon (counting stability after opening) or are below their reorder level."""
	filters = frappe._dict(filters or {})
	query = {"status": ["in", ["Unopened", "In Use", "Expired"]]}
	if filters.get("department"):
		query["department"] = filters.department
	horizon = add_days(today(), cint(filters.get("days") or 30))
	rows = []
	for r in frappe.get_all(
		"LIMS Reagent Lot",
		filters=query,
		fields=[
			"name",
			"reagent_name",
			"lot_number",
			"department",
			"instrument",
			"status",
			"expiry",
			"opened_on",
			"effective_expiry",
			"quantity",
			"unit",
			"reorder_level",
		],
		order_by="effective_expiry asc",
	):
		low = flt(r.reorder_level) and flt(r.quantity) <= flt(r.reorder_level)
		if (r.effective_expiry and r.effective_expiry <= horizon) or low:
			r.days_left = date_diff(r.effective_expiry, today()) if r.effective_expiry else None
			r.low_stock = 1 if low else 0
			rows.append(r)
	columns = [
		col("Lot", "name", "Link", 110, "LIMS Reagent Lot"),
		col("Reagent", "reagent_name", "Data", 170),
		col("Lot Number", "lot_number", "Data", 100),
		col("Department", "department", "Link", 120, "LIMS Department"),
		col("Instrument", "instrument", "Link", 110, "LIMS Instrument"),
		col("Status", "status", "Data", 85),
		col("Use By", "effective_expiry", "Date", 95),
		col("Days Left", "days_left", "Int", 80),
		col("Quantity", "quantity", "Float", 80),
		col("Unit", "unit", "Data", 60),
		col("Low Stock", "low_stock", "Check", 80),
	]
	return columns, rows
