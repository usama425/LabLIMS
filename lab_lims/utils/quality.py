"""Quality: QC runs judged by Westgard rules, Levey-Jennings data, instrument calibration and maintenance,
and reagent lots."""

import csv
import io

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, now_datetime

from lab_lims.utils import samples, westgard
from lab_lims.utils.settings import today


def evaluate_run(doc) -> None:
	m = frappe.get_cached_doc("LIMS QC Material", doc.material)
	if doc.is_new() and not m.is_active:
		frappe.throw(_("QC material {0} is not in use.").format(m.name))
	if m.expiry and getdate(doc.run_time) > getdate(m.expiry):
		frappe.throw(
			_("QC material {0} expired on {1}.").format(
				m.name, frappe.format_value(m.expiry, {"fieldtype": "Date"})
			)
		)
	doc.analyte, doc.instrument = m.analyte, m.instrument
	doc.run_by = doc.run_by or frappe.session.user
	doc.z_score = westgard.z(flt(doc.value), flt(m.target_mean), flt(m.target_sd))
	earlier = frappe.get_all(
		"LIMS QC Run",
		filters={"material": doc.material, "run_time": ["<", doc.run_time], "name": ["!=", doc.name or ""]},
		fields=["z_score"],
		order_by="run_time desc",
		limit=9,
	)
	zs = [flt(r.z_score) for r in reversed(earlier)] + [doc.z_score]
	found = westgard.rules(zs)
	doc.violations = ", ".join(found)
	doc.qc_status = westgard.status(found)


def after_run(doc) -> None:
	if doc.qc_status == "Rejected":
		from lab_lims.utils import notify

		notify.qc_rejected(doc)


def chart(material: str, limit: int = 30) -> dict:
	"""Levey-Jennings data: the runs with the target lines at ±1, 2 and 3 SD."""
	m = frappe.get_cached_doc("LIMS QC Material", material)
	runs = list(
		reversed(
			frappe.get_all(
				"LIMS QC Run",
				filters={"material": material},
				fields=["name", "run_time", "value", "z_score", "qc_status", "violations"],
				order_by="run_time desc",
				limit=limit,
			)
		)
	)
	s = westgard.stats([flt(r.value) for r in runs])
	mean, sd = flt(m.target_mean), flt(m.target_sd)
	return {
		"material": m.name,
		"analyte": m.analyte,
		"level": m.level,
		"lot": m.lot_number,
		"target_mean": mean,
		"target_sd": sd,
		"lines": {k: round(mean + k * sd, 4) for k in (-3, -2, -1, 0, 1, 2, 3)},
		"runs": runs,
		"stats": s,
		"bias": westgard.bias(s["mean"], mean),
	}


# ---------------------------------------------------------------- instruments
def validate_instrument(doc) -> None:
	if doc.last_calibration and cint(doc.calibration_interval_days):
		doc.next_calibration = add_days(doc.last_calibration, cint(doc.calibration_interval_days))
	if doc.status == "Active" and doc.next_calibration and getdate(doc.next_calibration) < today():
		doc.status = "Calibration Due"


def log_maintenance(doc) -> None:
	inst = frappe.get_doc("LIMS Instrument", doc.instrument)
	if doc.log_type == "Calibration" and doc.outcome == "Pass":
		inst.last_calibration = doc.performed_on
		if doc.next_due:
			inst.calibration_interval_days = (getdate(doc.next_due) - getdate(doc.performed_on)).days
		if inst.status == "Calibration Due":
			inst.status = "Active"
	elif doc.log_type in ("Preventive Maintenance", "Repair"):
		inst.last_maintenance = doc.performed_on
		if doc.outcome == "Pass" and inst.status == "Down":
			inst.status = "Active"
	if doc.outcome == "Fail":
		inst.status = "Down"
	inst.save(ignore_permissions=True)


def calibrations_due() -> int:
	count = 0
	for i in frappe.get_all(
		"LIMS Instrument", filters={"status": "Active", "next_calibration": ["<", today()]}, pluck="name"
	):
		frappe.db.set_value("LIMS Instrument", i, "status", "Calibration Due")
		count += 1
	return count


# ---------------------------------------------------------------- reagents
def validate_reagent(doc) -> None:
	expiry = getdate(doc.expiry)
	if doc.opened_on and cint(doc.stability_days_open):
		expiry = min(expiry, getdate(add_days(doc.opened_on, cint(doc.stability_days_open))))
	doc.effective_expiry = expiry
	if doc.finished:
		doc.status = "Finished"
	elif expiry < today():
		doc.status = "Expired"
	elif doc.opened_on:
		doc.status = "In Use"
	else:
		doc.status = "Unopened"


def reagent_alerts() -> dict:
	soon = add_days(today(), 14)
	expiring = frappe.get_all(
		"LIMS Reagent Lot",
		filters={"status": ["in", ["Unopened", "In Use"]], "effective_expiry": ["<=", soon]},
		fields=["name", "reagent_name", "lot_number", "effective_expiry"],
	)
	low = frappe.db.sql(
		"""select name, reagent_name, lot_number, quantity, reorder_level from `tabLIMS Reagent Lot`
		where status in ('Unopened', 'In Use') and reorder_level > 0 and quantity <= reorder_level""",
		as_dict=True,
	)
	for r in frappe.get_all(
		"LIMS Reagent Lot",
		filters={"status": ["in", ["Unopened", "In Use"]], "effective_expiry": ["<", today()]},
		pluck="name",
	):
		frappe.db.set_value("LIMS Reagent Lot", r, "status", "Expired")
	return {"expiring": expiring, "low": low}


# ---------------------------------------------------------------- worklists
def build_worklist(doc) -> int:
	"""Fill a worklist with received results of its department (and test) not yet on another open worklist."""
	filters = {"department": doc.department, "status": ["in", ["Pending", "Entered"]]}
	if doc.test:
		filters["test"] = doc.test
	on_lists = set(
		frappe.db.sql_list(
			"""select i.result from `tabLIMS Worklist Item` i join `tabLIMS Worklist` w on w.name = i.parent
			where w.status in ('Open', 'Running') and w.name != %s""",
			doc.name or "",
		)
	)
	have = {i.result for i in doc.items}
	added = 0
	for r in frappe.get_all(
		"LIMS Result", filters=filters, fields=["name", "sample", "test"], order_by="creation asc"
	):
		if r.name in on_lists or r.name in have:
			continue
		doc.append(
			"items",
			{
				"position": len(doc.items) + 1,
				"result": r.name,
				"sample": r.sample,
				"test": r.test,
				"status": "Pending",
			},
		)
		added += 1
	return added


def import_results(doc) -> dict:
	"""Read the attached CSV (accession, instrument analyte code, value) and fill the worklist's results."""
	from lab_lims.utils import results

	if not doc.import_file:
		frappe.throw(_("Attach the result file first."))
	f = frappe.get_doc("File", {"file_url": doc.import_file})
	content = f.get_content()
	text = content.decode("utf-8-sig") if isinstance(content, bytes) else content
	by_code = {
		a.lis_code: a.name
		for a in frappe.get_all(
			"LIMS Analyte", filters={"lis_code": ["is", "set"]}, fields=["name", "lis_code"]
		)
	}
	by_sample: dict = {}
	for i in doc.items:
		by_sample.setdefault(i.sample, []).append(i.result)
	filled, skipped = 0, []
	updates: dict = {}
	for n, row in enumerate(csv.reader(io.StringIO(text)), 1):
		if len(row) < 3 or (n == 1 and not row[2].strip().replace(".", "", 1).lstrip("<>-").isdigit()):
			continue
		sample, code, value = row[0].strip().upper(), row[1].strip(), row[2].strip()
		analyte_code = by_code.get(code) or (code if frappe.db.exists("LIMS Analyte", code) else None)
		if sample not in by_sample or not analyte_code:
			skipped.append(f"{n}: {sample} {code}")
			continue
		for res in by_sample[sample]:
			if frappe.db.exists("LIMS Result Value", {"parent": res, "analyte": analyte_code}):
				updates.setdefault(res, {})[analyte_code] = value
				filled += 1
	for res, values in updates.items():
		results.save_values(frappe.get_doc("LIMS Result", res), values, doc.instrument)
	for i in doc.items:
		i.status = frappe.db.get_value("LIMS Result", i.result, "status")
	doc.import_log = _("{0} values filled at {1}.").format(
		filled, now_datetime().strftime("%Y-%m-%d %H:%M")
	) + ("\n" + _("Skipped: ") + "; ".join(skipped[:30]) if skipped else "")
	doc.status = "Running"
	doc.save(ignore_permissions=True)
	return {"filled": filled, "skipped": len(skipped)}


def daily() -> dict:
	from lab_lims.utils import notify

	due = calibrations_due()
	reagents = reagent_alerts()
	disposal = samples.due_for_disposal()
	notify.daily_digest(due, reagents, disposal)
	return {
		"calibrations": due,
		"reagents": len(reagents["expiring"]) + len(reagents["low"]),
		"disposal": len(disposal),
	}
