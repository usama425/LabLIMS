"""Emails and bell notifications sent by LabLIMS."""

import frappe
from frappe import _
from frappe.utils import cint, get_url, now_datetime

from lab_lims.utils.roles import MANAGER, PATHOLOGIST, RECEPTION, TECH
from lab_lims.utils.settings import brand_name, setting


def users_with(*roles) -> list[str]:
	users = frappe.get_all(
		"Has Role", filters={"role": ["in", roles], "parenttype": "User"}, pluck="parent", distinct=True
	)
	return [
		u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")
	]


def alert(users, subject: str, doctype: str, name: str) -> None:
	for user in dict.fromkeys(u for u in users if u):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": subject,
				"for_user": user,
				"type": "Alert",
				"document_type": doctype,
				"document_name": name,
			}
		).insert(ignore_permissions=True)


def send(recipients, subject: str, template: str, args: dict, reference=None) -> bool:
	recipients = [r for r in dict.fromkeys(recipients or []) if r]
	if not recipients or frappe.flags.lab_lims_demo:
		return False
	frappe.sendmail(
		recipients=recipients,
		subject=subject,
		template=template,
		args=dict(args, brand=brand_name()),
		reference_doctype=reference[0] if reference else None,
		reference_name=reference[1] if reference else None,
	)
	return True


def report_link(order) -> str | None:
	if not cint(setting("portal_enabled", 1)):
		return None
	from lab_lims.utils.portal import issue_token

	return get_url(f"/lab-report/{issue_token(order)}")


def report_ready(order) -> bool:
	"""The report goes to the patient and, when the client wants it, to the client."""
	if not cint(setting("email_reports", 1)):
		return False
	recipients = [frappe.db.get_value("LIMS Patient", order.patient, "email")]
	if order.client and cint(frappe.db.get_value("LIMS Client", order.client, "report_by_email")):
		recipients.append(frappe.db.get_value("LIMS Client", order.client, "email"))
	amended = bool(frappe.db.exists("LIMS Result", {"order": order.name, "amended_count": [">", 0]}))
	sent = send(
		recipients,
		_("Laboratory report: {0}").format(order.name),
		"lab_lims_report",
		{"doc": order, "link": report_link(order), "amended": amended},
		reference=(order.doctype, order.name),
	)
	if sent:
		frappe.db.set_value("LIMS Order", order.name, "report_sent_on", now_datetime(), update_modified=False)
	return sent


def critical(result) -> None:
	rows = [v for v in result.values if v.flag in ("LL", "HH")]
	subject = _("Critical value for {0}: {1}").format(
		result.patient_name, ", ".join(f"{v.analyte_name} {v.value}" for v in rows)
	)
	alert(users_with(PATHOLOGIST, MANAGER), subject, result.doctype, result.name)
	client = frappe.db.get_value("LIMS Order", result.order, "client")
	email = frappe.db.get_value("LIMS Client", client, "email") if client else None
	send(
		[email],
		_("Critical laboratory value: {0}").format(result.patient_name),
		"lab_lims_critical",
		{"doc": result, "rows": rows},
		reference=(result.doctype, result.name),
	)


def sample_rejected(sample, new_sample: str) -> None:
	alert(
		users_with(RECEPTION, MANAGER),
		_("Sample {0} rejected ({1}); collect {2} again").format(
			sample.name, sample.rejection_reason or sample.condition, new_sample
		),
		"LIMS Sample",
		new_sample,
	)


def qc_rejected(run) -> None:
	alert(
		users_with(TECH, MANAGER),
		_("QC rejected for {0} on {1}: {2}").format(run.analyte, run.instrument or "-", run.violations),
		run.doctype,
		run.name,
	)


def daily_digest(calibrations: int, reagents: dict, disposal: list) -> None:
	parts = []
	if calibrations:
		parts.append(_("{0} instruments due for calibration").format(calibrations))
	if reagents["expiring"]:
		parts.append(_("{0} reagent lots expiring within 14 days").format(len(reagents["expiring"])))
	if reagents["low"]:
		parts.append(_("{0} reagent lots low on stock").format(len(reagents["low"])))
	if disposal:
		parts.append(_("{0} stored samples due for disposal").format(len(disposal)))
	if not parts:
		return
	subject = "; ".join(parts)
	if frappe.db.exists("Notification Log", {"subject": subject, "creation": [">=", frappe.utils.nowdate()]}):
		return
	for user in users_with(MANAGER, TECH):
		frappe.get_doc(
			{
				"doctype": "Notification Log",
				"subject": subject,
				"for_user": user,
				"type": "Alert",
				"document_type": "LIMS Instrument",
			}
		).insert(ignore_permissions=True)
