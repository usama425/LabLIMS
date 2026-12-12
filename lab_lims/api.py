"""Endpoints for the bench (result entry), sample reception, the QC chart, the report portal and the settings buttons."""

import json

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint

from lab_lims.utils import quality, results, samples
from lab_lims.utils.portal import order_by_token
from lab_lims.utils.roles import STAFF, require, require_manager, require_reception, require_tech


@frappe.whitelist()
def bench(department: str | None = None, worklist: str | None = None, status: str = "Open"):
	"""Results waiting at the bench with their rows, ranges and flags."""
	require(*STAFF)
	if worklist:
		names = frappe.get_all(
			"LIMS Worklist Item",
			filters={"parent": worklist, "parenttype": "LIMS Worklist"},
			pluck="result",
			order_by="position",
		)
		filters = {"name": ["in", names or [""]]}
	else:
		wanted = {
			"Open": ["Pending", "Entered", "Amended"],
			"To Verify": ["Entered", "Amended"],
			"To Authorise": ["Verified"],
		}.get(status, ["Pending", "Entered", "Amended"])
		filters = {"status": ["in", wanted]}
		if department:
			filters["department"] = department
	rows = frappe.get_all(
		"LIMS Result",
		filters=filters,
		fields=[
			"name",
			"order",
			"test",
			"sample",
			"status",
			"patient_name",
			"sex",
			"age_years",
			"has_critical",
			"has_abnormal",
			"instrument",
			"critical_notified_to",
			"verified_by",
		],
		order_by="creation asc",
		limit=200,
	)
	priority = {
		o.name: o
		for o in frappe.get_all(
			"LIMS Order",
			filters={"name": ["in", list({r.order for r in rows}) or [""]]},
			fields=["name", "priority", "due_at", "tat_status"],
		)
	}
	for r in rows:
		r.values = frappe.get_all(
			"LIMS Result Value",
			filters={"parent": r.name, "parenttype": "LIMS Result"},
			fields=[
				"analyte",
				"analyte_name",
				"result_type",
				"value",
				"unit",
				"flag",
				"reference",
				"previous",
				"delta_pct",
			],
			order_by="idx",
		)
		o = priority.get(r.order) or {}
		r.priority, r.due_at, r.tat_status = o.get("priority"), o.get("due_at"), o.get("tat_status")
	order = {"STAT": 0, "Urgent": 1, "Routine": 2}
	rows.sort(key=lambda r: (order.get(r.priority, 3), str(r.due_at or "")))
	options = {
		a.name: [o.strip() for o in (a.options or "").splitlines() if o.strip()]
		for a in frappe.get_all("LIMS Analyte", filters={"result_type": "Option"}, fields=["name", "options"])
	}
	return {"results": rows, "options": options}


@frappe.whitelist(methods=["POST"])
def save_result(result: str, values, instrument: str | None = None, submit: int = 0):
	require_tech()
	doc = frappe.get_doc("LIMS Result", result)
	results.save_values(doc, json.loads(values) if isinstance(values, str) else values, instrument)
	if cint(submit):
		doc.reload()
		results.enter(doc)
	doc.reload()
	return {
		"status": doc.status,
		"values": [
			{
				"analyte": v.analyte,
				"value": v.value,
				"flag": v.flag,
				"reference": v.reference,
				"delta_pct": v.delta_pct,
			}
			for v in doc.values
		],
		"has_critical": doc.has_critical,
	}


@frappe.whitelist(methods=["POST"])
def verify_many(names, qc_override_reason: str | None = None):
	require_tech()
	done, failed = [], []
	for n in json.loads(names) if isinstance(names, str) else names:
		try:
			results.verify(frappe.get_doc("LIMS Result", n), qc_override_reason)
			done.append(n)
		except frappe.ValidationError as e:
			frappe.clear_messages()
			failed.append({"name": n, "error": str(e)})
	return {"done": done, "failed": failed}


@frappe.whitelist(methods=["POST"])
def authorise_many(names):
	from lab_lims.utils.roles import require_pathologist

	require_pathologist()
	done, failed = [], []
	for n in json.loads(names) if isinstance(names, str) else names:
		try:
			results.authorise(frappe.get_doc("LIMS Result", n))
			done.append(n)
		except frappe.ValidationError as e:
			frappe.clear_messages()
			failed.append({"name": n, "error": str(e)})
	return {"done": done, "failed": failed}


@frappe.whitelist(methods=["POST"])
def receive(code: str, condition: str = "Acceptable", note: str | None = None):
	"""One scan at sample reception."""
	require_reception()
	try:
		out = samples.receive(samples.find(code), condition, note)
	except frappe.ValidationError as e:
		frappe.db.rollback()
		frappe.clear_messages()
		return {"ok": False, "code": code, "message": str(e)}
	return dict(out, ok=True, code=code)


@frappe.whitelist()
def qc_chart(material: str, limit: int = 30):
	require(*STAFF)
	return quality.chart(material, cint(limit) or 30)


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=30, seconds=60 * 60)
def report_pdf(token: str):
	"""The released report as a PDF, for the portal link."""
	order = order_by_token(token)
	if not order or order.status not in ("Reported", "Partly Reported"):
		frappe.throw(_("This link is not valid."), frappe.PermissionError)
	from lab_lims.utils.settings import run_as

	with run_as():
		pdf = frappe.get_print("LIMS Order", order.name, "LIMS Lab Report", as_pdf=True, no_letterhead=1)
	frappe.local.response.filename = f"{order.name}.pdf"
	frappe.local.response.filecontent = pdf
	frappe.local.response.type = "pdf"


@frappe.whitelist(methods=["POST"])
def run_checks():
	require_manager()
	from lab_lims import tasks

	tasks.daily()
	return _("Scheduled checks done.")


@frappe.whitelist(methods=["POST"])
def load_demo():
	require_manager()
	from lab_lims.utils import demo

	return demo.load()
