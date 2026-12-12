"""Results: analyte rows from the test, reference ranges and flags for the patient, calculated values, delta
checks, critical values, entry, verification (with QC), authorisation, amendments and rejection."""

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, getdate, now_datetime

from lab_lims.utils import formula, ranges, tat
from lab_lims.utils.settings import setting, today

DONE = ("Authorised",)


def open_result(order, row, sample) -> str:
	"""A pending result for one test of an order, with a row for each of its analytes."""
	test = frappe.get_cached_doc("LIMS Test", row.test)
	doc = frappe.get_doc(
		{
			"doctype": "LIMS Result",
			"order": order.name,
			"order_test": row.name,
			"test": row.test,
			"sample": sample.name,
			"department": test.department,
			"values": [{"analyte": a.analyte} for a in test.analytes],
		}
	).insert(ignore_permissions=True)
	frappe.db.set_value(
		"LIMS Order Test", row.name, {"status": "Received", "result": doc.name}, update_modified=False
	)
	return doc.name


def analyte(code: str):
	return frappe.get_cached_doc("LIMS Analyte", code)


def previous_value(patient: str, code: str, before: str) -> str | None:
	"""The patient's last authorised value of an analyte, from an earlier result."""
	row = frappe.db.sql(
		"""select v.value from `tabLIMS Result Value` v join `tabLIMS Result` r on r.name = v.parent and v.parenttype = 'LIMS Result'
		where r.patient = %s and v.analyte = %s and r.status = 'Authorised' and r.name != %s and coalesce(v.value, '') != ''
		order by r.authorised_at desc limit 1""",
		(patient, code, before),
	)
	return row[0][0] if row else None


def validate(doc) -> None:
	order = frappe.get_cached_doc("LIMS Order", doc.order)
	doc.patient, doc.patient_name, doc.sex, doc.age_years = (
		order.patient,
		order.patient_name,
		order.sex,
		order.age_years,
	)
	if not doc.department:
		doc.department = frappe.get_cached_value("LIMS Test", doc.test, "department")
	if doc.status in ("Authorised", "Rejected") and not doc.flags.allow_change:
		before = doc.get_doc_before_save()
		if before and [(v.analyte, v.value) for v in before.values] != [
			(v.analyte, v.value) for v in doc.values
		]:
			frappe.throw(_("Authorised results cannot be changed; amend the result instead."))
	evaluate(doc)


def evaluate(doc) -> None:
	"""Calculated values, ranges, flags and delta checks for every row."""
	values = {}
	for v in doc.values:
		a = analyte(v.analyte)
		v.analyte_name, v.unit, v.result_type = a.analyte_name, a.unit, a.result_type
		if a.result_type == "Numeric" and v.value not in (None, ""):
			if ranges.as_number(v.value) is None:
				frappe.throw(_("{0}: {1} is not a number.").format(a.analyte_name, v.value))
			v.value = str(ranges.round_result(v.value, cint(a.decimals)))
		if a.result_type == "Option" and v.value and a.options:
			allowed = [o.strip() for o in a.options.splitlines() if o.strip()]
			if v.value not in allowed:
				frappe.throw(_("{0}: choose one of {1}.").format(a.analyte_name, ", ".join(allowed)))
		values[v.analyte] = ranges.as_number(v.value)
	calcs = {
		v.analyte: analyte(v.analyte).formula
		for v in doc.values
		if analyte(v.analyte).result_type == "Calculated" and analyte(v.analyte).formula
	}
	for code in formula.order(calcs):
		result = formula.evaluate(calcs[code], values)
		values[code] = result
		row = next(v for v in doc.values if v.analyte == code)
		row.value = "" if result is None else str(ranges.round_result(result, cint(analyte(code).decimals)))
	dob = frappe.get_cached_value("LIMS Patient", doc.patient, "date_of_birth")
	age = ranges.age_years(getdate(dob), today()) if dob else None
	do_delta = cint(setting("delta_check", 1))
	for v in doc.values:
		a = analyte(v.analyte)
		rng = ranges.pick([r.as_dict() for r in a.ranges], doc.sex, age)
		v.reference = ranges.range_text(rng, a.unit or "")
		v.flag = ranges.flag(v.value, rng, "Numeric" if a.result_type == "Calculated" else a.result_type)
		if ranges.below_detection(v.value, a.lod) and not str(v.value).startswith("<"):
			v.comment = v.comment or _("Below the limit of detection ({0})").format(ranges.fmt(a.lod))
		if do_delta and a.delta_limit_pct and v.value not in (None, ""):
			v.previous = previous_value(doc.patient, v.analyte, doc.name or "")
			v.delta_pct = ranges.delta(v.value, v.previous, a.delta_limit_pct)
	doc.has_abnormal = 1 if any(v.flag in ("L", "H", "A", "LL", "HH") for v in doc.values) else 0
	doc.has_critical = 1 if any(ranges.critical(v.flag) for v in doc.values) else 0


def missing(doc) -> list[str]:
	needed = {a.analyte for a in frappe.get_cached_doc("LIMS Test", doc.test).analytes if a.mandatory}
	return [v.analyte_name or v.analyte for v in doc.values if v.analyte in needed and v.value in (None, "")]


def check_stability(doc) -> None:
	if not doc.sample:
		return
	s = frappe.db.get_value("LIMS Sample", doc.sample, ["collected_at", "specimen_type"], as_dict=True)
	hours = frappe.get_cached_value("LIMS Specimen Type", s.specimen_type, "stability_hours") if s else 0
	if s and not tat.stable(
		get_datetime(s.collected_at) if s.collected_at else None, now_datetime(), float(hours or 0)
	):
		doc.add_comment(
			"Comment", _("Tested after the specimen's stability window of {0} hours.").format(hours)
		)


def enter(doc) -> None:
	if doc.status not in ("Pending", "Entered", "Amended"):
		frappe.throw(_("Result {0} is {1}.").format(doc.name, _(doc.status)))
	gaps = missing(doc)
	if gaps:
		frappe.throw(_("Enter: {0}.").format(", ".join(gaps)))
	doc.status = "Entered" if doc.status != "Amended" else "Amended"
	doc.entered_by, doc.entered_at = frappe.session.user, now_datetime()
	doc.save(ignore_permissions=True)
	set_order_test(doc, "Entered")
	if doc.has_critical:
		from lab_lims.utils import notify

		notify.critical(doc)
	check_stability(doc)


def qc_blocked(doc) -> list[str]:
	"""Analytes of this result whose last QC run today on its instrument was rejected."""
	if not doc.instrument or not cint(setting("block_on_qc_reject", 1)):
		return []
	blocked = []
	for v in doc.values:
		last = frappe.get_all(
			"LIMS QC Run",
			filters={"analyte": v.analyte, "instrument": doc.instrument, "run_time": [">=", today()]},
			fields=["qc_status"],
			order_by="run_time desc",
			limit=1,
		)
		if last and last[0].qc_status == "Rejected":
			blocked.append(v.analyte_name or v.analyte)
	return blocked


def verify(doc, qc_override_reason: str | None = None) -> None:
	if doc.status not in ("Entered", "Amended"):
		frappe.throw(_("Only entered results can be verified."))
	blocked = qc_blocked(doc)
	if blocked and not (qc_override_reason or "").strip():
		frappe.throw(
			_("QC was rejected today on {0} for {1}. Fix the QC or give a reason to override.").format(
				doc.instrument, ", ".join(blocked)
			)
		)
	if blocked:
		doc.qc_override_reason = qc_override_reason
	doc.status = "Verified"
	doc.verified_by, doc.verified_at = frappe.session.user, now_datetime()
	doc.save(ignore_permissions=True)
	set_order_test(doc, "Verified")
	if cint(setting("auto_authorise_normal")) and not doc.has_abnormal:
		authorise(doc, auto=True)


def authorise(doc, auto: bool = False) -> None:
	if doc.status != "Verified":
		frappe.throw(_("Only verified results can be authorised."))
	if (
		not auto
		and cint(setting("two_person_rule", 1))
		and doc.verified_by == frappe.session.user
		and frappe.session.user != "Administrator"
	):
		frappe.throw(_("Someone other than the verifier must authorise this result."))
	if doc.has_critical and not (doc.critical_notified_to and doc.critical_notified_at):
		frappe.throw(_("Record who was told about the critical value, and when, before authorising."))
	doc.status = "Authorised"
	doc.authorised_by, doc.authorised_at = frappe.session.user, now_datetime()
	doc.flags.allow_change = True
	doc.save(ignore_permissions=True)
	set_order_test(doc, "Authorised")
	from lab_lims.utils import samples

	samples.refresh_order(doc.order)


def amend(doc, reason: str) -> None:
	"""Reopen an authorised result for correction; the report is sent again once it is authorised."""
	if doc.status != "Authorised":
		frappe.throw(_("Only authorised results can be amended."))
	if not (reason or "").strip():
		frappe.throw(_("Give the reason for the amendment."))
	doc.status = "Amended"
	doc.amendment_reason = reason
	doc.amended_count = cint(doc.amended_count) + 1
	doc.flags.allow_change = True
	doc.save(ignore_permissions=True)
	set_order_test(doc, "Entered")
	frappe.db.set_value("LIMS Order", doc.order, {"report_sent_on": None}, update_modified=False)
	from lab_lims.utils import samples

	samples.refresh_order(doc.order)


def reject(doc, reason: str) -> None:
	"""The result cannot be used (e.g. interference): a new sample is requested for the test."""
	if doc.status == "Authorised":
		frappe.throw(_("Amend an authorised result instead."))
	doc.status = "Rejected"
	doc.rejection_reason = reason
	doc.flags.allow_change = True
	doc.save(ignore_permissions=True)
	set_order_test(doc, "Pending", clear=True)
	if doc.sample:
		from lab_lims.utils import samples

		s = frappe.get_doc("LIMS Sample", doc.sample)
		s.rejection_reason = reason
		samples.custody(s, "Rejected", reason)
		s.status = "Rejected"
		s.save(ignore_permissions=True)
		samples.recollect(s)
		samples.refresh_order(doc.order)


def set_order_test(doc, status: str, clear: bool = False) -> None:
	if not doc.order_test:
		return
	values = {"status": status}
	if clear:
		values["result"] = None
	frappe.db.set_value("LIMS Order Test", doc.order_test, values, update_modified=False)


def save_values(doc, values: dict, instrument: str | None = None) -> None:
	"""Values from the bench grid or an instrument file: {analyte code: value}."""
	if doc.status not in ("Pending", "Entered", "Amended"):
		frappe.throw(_("Result {0} is {1}; it cannot be changed.").format(doc.name, _(doc.status)))
	for v in doc.values:
		if v.analyte in values and analyte(v.analyte).result_type != "Calculated":
			v.value = "" if values[v.analyte] is None else str(values[v.analyte]).strip()[:140]
	if instrument:
		doc.instrument = instrument
	doc.save(ignore_permissions=True)
