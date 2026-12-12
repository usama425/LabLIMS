"""Orders and samples: prices and turnaround, one sample per specimen type, collection, receipt with specimen
checks, chain of custody, aliquots, storage and disposal."""

import frappe
from frappe import _
from frappe.model.naming import getseries
from frappe.utils import add_days, cint, flt, get_datetime, getdate, now_datetime

from lab_lims.utils import accession, ranges, tat
from lab_lims.utils.settings import default_currency, setting, setting_float, setting_int, today

OPEN_TESTS = ("Pending", "Received", "Entered", "Verified")


# ---------------------------------------------------------------- orders
def validate_order(doc) -> None:
	patient = frappe.get_cached_doc("LIMS Patient", doc.patient)
	doc.patient_name, doc.sex = patient.patient_name, patient.sex
	doc.age_years = (
		ranges.age_years(getdate(patient.date_of_birth), today()) if patient.date_of_birth else None
	)
	if not doc.ordered_at:
		doc.ordered_at = now_datetime()
	doc.currency = doc.currency or default_currency()
	seen = set()
	for row in doc.tests:
		if row.test in seen:
			frappe.throw(_("Test {0} is on the order twice.").format(row.test))
		seen.add(row.test)
		t = frappe.get_cached_doc("LIMS Test", row.test)
		if doc.is_new() and not t.is_active:
			frappe.throw(_("Test {0} is not offered.").format(row.test))
		row.test_name, row.department, row.specimen_type = t.test_name, t.department, t.specimen_type
		if row.price in (None, "") or (doc.is_new() and not flt(row.price)):
			row.price = t.price
	if doc.client and not flt(doc.discount_pct):
		doc.discount_pct = frappe.get_cached_value("LIMS Client", doc.client, "discount_pct") or 0
	live = [r for r in doc.tests if r.status != "Cancelled"]
	doc.subtotal = round(sum(flt(r.price) for r in live), 2)
	doc.discount_amount = round(doc.subtotal * flt(doc.discount_pct) / 100, 2)
	doc.total = round(doc.subtotal - doc.discount_amount, 2)
	doc.balance = round(doc.total - flt(doc.amount_paid), 2)
	set_due(doc)


def set_due(doc) -> None:
	if not doc.received_at:
		return
	hours = max(
		[
			flt(frappe.get_cached_value("LIMS Test", r.test, "tat_hours")) or 24
			for r in doc.tests
			if r.status != "Cancelled"
		]
		or [24]
	)
	doc.due_at = tat.due(
		get_datetime(doc.received_at), hours, doc.priority, setting_float("stat_cap_hours", 1)
	)
	done = get_datetime(doc.reported_at) if doc.reported_at else None
	doc.tat_status = tat.state(
		get_datetime(doc.due_at),
		now_datetime(),
		done,
		setting_float("tat_warn_pct", 80) / 100,
		get_datetime(doc.received_at),
	)


def make_samples(doc) -> list[str]:
	"""One sample (tube) for each specimen type on the order, for tests that have none yet."""
	made = []
	groups: dict = {}
	for row in doc.tests:
		if row.status == "Cancelled" or row.sample:
			continue
		groups.setdefault(row.specimen_type, []).append(row)
	for specimen, rows in groups.items():
		spec = frappe.get_cached_doc("LIMS Specimen Type", specimen)
		s = frappe.get_doc(
			{
				"doctype": "LIMS Sample",
				"order": doc.name,
				"patient": doc.patient,
				"patient_name": doc.patient_name,
				"specimen_type": specimen,
				"container": f"{spec.container or ''} {('(' + spec.container_colour + ')') if spec.container_colour else ''}".strip(),
				"tests_summary": ", ".join(r.test for r in rows),
			}
		).insert(ignore_permissions=True)
		for r in rows:
			frappe.db.set_value("LIMS Order Test", r.name, "sample", s.name, update_modified=False)
			r.sample = s.name
		made.append(s.name)
	return made


def refresh_order(order: str) -> None:
	"""Order status from its tests, and the report release when everything is authorised."""
	doc = frappe.get_doc("LIMS Order", order)
	if doc.status == "Cancelled":
		return
	states = [r.status for r in doc.tests if r.status not in ("Cancelled", "Rejected")]
	samples = frappe.get_all("LIMS Sample", filters={"order": order}, pluck="status")
	if states and all(s == "Authorised" for s in states):
		status = "Reported"
	elif any(s == "Authorised" for s in states):
		status = "Partly Reported"
	elif any(s in ("Received", "Entered", "Verified") for s in states):
		status = "In Progress"
	elif any(s not in ("Awaiting Collection",) for s in samples):
		status = "Collected"
	else:
		status = "Ordered"
	values = {"status": status}
	if status == "Reported" and not doc.reported_at:
		values["reported_at"] = now_datetime()
	doc.db_set(values)
	doc.reload()
	set_due(doc)
	doc.db_set({"due_at": doc.due_at, "tat_status": doc.tat_status}, update_modified=False)
	if status == "Reported" and not doc.report_sent_on:
		from lab_lims.utils import erpnext, notify

		notify.report_ready(doc)
		erpnext.order_invoice(doc)


def cancel_order(doc, reason: str) -> None:
	if any(r.status in ("Verified", "Authorised") for r in doc.tests):
		frappe.throw(_("Results have been verified; cancel the tests one by one instead."))
	for r in doc.tests:
		r.status = "Cancelled"
		if r.result:
			frappe.db.set_value("LIMS Result", r.result, {"status": "Rejected", "rejection_reason": reason})
	doc.status = "Cancelled"
	doc.cancel_reason = reason
	doc.save(ignore_permissions=True)
	for s in frappe.get_all(
		"LIMS Sample",
		filters={"order": doc.name, "status": ["in", ["Awaiting Collection", "Collected"]]},
		pluck="name",
	):
		frappe.db.set_value("LIMS Sample", s, "status", "Rejected")


# ---------------------------------------------------------------- samples
def next_accession() -> str:
	prefix = (setting("sample_prefix") or "L").strip().upper()
	day = today()
	serial = int(getseries(f"LIMS-ACC-{prefix}-{day:%y%m%d}-", 4))
	return accession.make(prefix, day, serial)


def find(scanned: str):
	code = accession.clean(scanned)
	prefix = (setting("sample_prefix") or "L").strip().upper()
	base = code.split("-")[0]
	if base.startswith(prefix) and not accession.valid(base, prefix):
		frappe.throw(_("{0} is not a valid sample number: the check digit does not match.").format(code))
	name = frappe.db.exists("LIMS Sample", code)
	if not name:
		frappe.throw(_("No sample {0}.").format(code))
	return frappe.get_doc("LIMS Sample", name)


def custody(doc, action: str, note: str | None = None, location: str | None = None, when=None) -> None:
	doc.append(
		"custody",
		{
			"event_time": when or now_datetime(),
			"action": action,
			"user": frappe.session.user,
			"note": note,
			"location": location,
		},
	)


def collect(doc, when=None, by: str | None = None) -> None:
	if doc.status != "Awaiting Collection":
		frappe.throw(_("Sample {0} is {1}.").format(doc.name, _(doc.status)))
	doc.collected_at = get_datetime(when) if when else now_datetime()
	doc.collected_by = by or frappe.session.user
	hours = flt(frappe.get_cached_value("LIMS Specimen Type", doc.specimen_type, "stability_hours"))
	doc.stability_expires = frappe.utils.add_to_date(doc.collected_at, hours=hours) if hours else None
	doc.status = "Collected"
	custody(doc, "Collected", when=doc.collected_at)
	doc.save(ignore_permissions=True)
	refresh_order(doc.order)


def receive(doc, condition: str = "Acceptable", note: str | None = None) -> dict:
	"""Receipt at the lab: an unacceptable specimen is rejected and must be collected again; an acceptable one
	opens a result for each of its tests and starts the turnaround clock."""
	if doc.status == "Awaiting Collection":
		collect(doc)
		doc.reload()
	if doc.status != "Collected":
		frappe.throw(_("Sample {0} is {1}.").format(doc.name, _(doc.status)))
	doc.condition = condition or "Acceptable"
	doc.received_at = now_datetime()
	doc.received_by = frappe.session.user
	if doc.condition != "Acceptable":
		doc.status = "Rejected"
		doc.rejection_reason = note or _(doc.condition)
		custody(doc, "Rejected", doc.rejection_reason)
		doc.save(ignore_permissions=True)
		recollect(doc)
		return {"sample": doc.name, "status": "Rejected", "new_sample": doc.flags.new_sample}
	doc.status = "Received"
	custody(doc, "Received", note)
	doc.save(ignore_permissions=True)
	order = frappe.get_doc("LIMS Order", doc.order)
	if not order.received_at:
		order.db_set("received_at", doc.received_at)
	from lab_lims.utils import results

	opened = []
	for row in order.tests:
		if row.sample == doc.name and row.status == "Pending":
			opened.append(results.open_result(order, row, doc))
	refresh_order(order.name)
	return {"sample": doc.name, "status": "Received", "results": opened, "tests": doc.tests_summary}


def recollect(doc) -> None:
	"""A rejected sample is replaced by a fresh one awaiting collection, with the same tests."""
	new = frappe.get_doc(
		{
			"doctype": "LIMS Sample",
			"order": doc.order,
			"patient": doc.patient,
			"patient_name": doc.patient_name,
			"specimen_type": doc.specimen_type,
			"container": doc.container,
			"tests_summary": doc.tests_summary,
		}
	).insert(ignore_permissions=True)
	for row in frappe.get_all(
		"LIMS Order Test",
		filters={"parent": doc.order, "parenttype": "LIMS Order", "sample": doc.name},
		pluck="name",
	):
		frappe.db.set_value("LIMS Order Test", row, "sample", new.name, update_modified=False)
	doc.flags.new_sample = new.name
	from lab_lims.utils import notify

	notify.sample_rejected(doc, new.name)


def aliquot(doc, count: int = 1) -> list[str]:
	if doc.status not in ("Received", "In Process"):
		frappe.throw(_("Only received samples can be split."))
	made = []
	existing = frappe.db.count("LIMS Sample", {"parent_sample": doc.name})
	for i in range(cint(count)):
		child = frappe.get_doc(
			{
				"doctype": "LIMS Sample",
				"accession": accession.aliquot(doc.name, existing + i + 1),
				"order": doc.order,
				"patient": doc.patient,
				"patient_name": doc.patient_name,
				"specimen_type": doc.specimen_type,
				"container": doc.container,
				"tests_summary": doc.tests_summary,
				"parent_sample": doc.name,
				"status": "Received",
				"collected_at": doc.collected_at,
				"received_at": now_datetime(),
				"received_by": frappe.session.user,
			}
		)
		custody(child, "Aliquoted", _("From {0}").format(doc.name))
		child.insert(ignore_permissions=True)
		made.append(child.name)
	custody(doc, "Aliquoted", _("{0} aliquots").format(count))
	doc.save(ignore_permissions=True)
	return made


def store(doc, location: str) -> None:
	if doc.status not in ("Received", "In Process"):
		frappe.throw(_("Only received samples can be stored."))
	doc.status = "Stored"
	doc.storage_location = location
	doc.stored_at = now_datetime()
	doc.dispose_after = add_days(today(), setting_int("retention_days", 7))
	custody(doc, "Stored", location=location)
	doc.save(ignore_permissions=True)


def dispose(doc, note: str | None = None) -> None:
	if doc.status not in ("Stored", "Rejected", "Received", "In Process"):
		frappe.throw(_("Sample {0} is {1}.").format(doc.name, _(doc.status)))
	doc.status = "Disposed"
	custody(doc, "Disposed", note)
	doc.save(ignore_permissions=True)


def due_for_disposal() -> list[str]:
	return frappe.get_all(
		"LIMS Sample", filters={"status": "Stored", "dispose_after": ["<=", today()]}, pluck="name"
	)


def refresh_tat() -> int:
	"""Hourly: move At Risk and Late flags on orders still in the lab."""
	changed = 0
	for o in frappe.get_all(
		"LIMS Order",
		filters={"status": ["in", ["Collected", "In Progress", "Partly Reported"]], "due_at": ["is", "set"]},
		fields=["name", "tat_status", "due_at", "received_at"],
	):
		new = tat.state(
			get_datetime(o.due_at),
			now_datetime(),
			None,
			setting_float("tat_warn_pct", 80) / 100,
			get_datetime(o.received_at) if o.received_at else None,
		)
		if new != o.tat_status:
			frappe.db.set_value("LIMS Order", o.name, "tat_status", new, update_modified=False)
			changed += 1
	return changed
