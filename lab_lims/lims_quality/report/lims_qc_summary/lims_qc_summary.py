# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import flt

from lab_lims.utils import westgard
from lab_lims.utils.reports import col, date_range


def execute(filters=None):
	"""QC performance per material: runs, observed mean, SD, CV, bias against the target, warnings and rejections."""
	filters = frappe._dict(filters or {})
	start, end = date_range(filters)
	query = {"run_time": ["between", [start, f"{frappe.utils.add_days(end, -1)} 23:59:59"]]}
	if filters.get("instrument"):
		query["instrument"] = filters.instrument
	runs = frappe.get_all(
		"LIMS QC Run", filters=query, fields=["material", "analyte", "instrument", "value", "qc_status"]
	)
	by: dict = {}
	for r in runs:
		by.setdefault(r.material, []).append(r)
	rows = []
	for material, items in by.items():
		m = frappe.get_cached_doc("LIMS QC Material", material)
		s = westgard.stats([flt(i.value) for i in items])
		rows.append(
			{
				"material": material,
				"analyte": m.analyte,
				"level": m.level,
				"instrument": items[0].instrument,
				"runs": s["n"],
				"target_mean": m.target_mean,
				"mean": s["mean"],
				"sd": s["sd"],
				"cv": s["cv"],
				"bias": westgard.bias(s["mean"], flt(m.target_mean)),
				"warnings": sum(1 for i in items if i.qc_status == "Warning"),
				"rejections": sum(1 for i in items if i.qc_status == "Rejected"),
			}
		)
	rows.sort(key=lambda r: (-r["rejections"], r["material"]))
	columns = [
		col("Material", "material", "Link", 160, "LIMS QC Material"),
		col("Analyte", "analyte", "Link", 100, "LIMS Analyte"),
		col("Level", "level", "Data", 75),
		col("Instrument", "instrument", "Link", 120, "LIMS Instrument"),
		col("Runs", "runs", "Int", 60),
		col("Target", "target_mean", "Float", 80),
		col("Mean", "mean", "Float", 80),
		col("SD", "sd", "Float", 70),
		col("CV %", "cv", "Float", 70),
		col("Bias %", "bias", "Float", 75),
		col("Warnings", "warnings", "Int", 80),
		col("Rejections", "rejections", "Int", 85),
	]
	return columns, rows
