"""The report portal: a private link per order, only its hash stored."""

import secrets

import frappe

from lab_lims.utils.settings import hash_token


def issue_token(order) -> str:
	token = secrets.token_urlsafe(24)
	frappe.db.set_value("LIMS Order", order.name, "report_token", hash_token(token), update_modified=False)
	frappe.flags.lab_lims_links = dict(frappe.flags.lab_lims_links or {}, **{order.name: token})
	return token


def order_by_token(token: str):
	if not token or len(token) < 20:
		return None
	name = frappe.db.get_value("LIMS Order", {"report_token": hash_token(token)}, "name")
	return frappe.get_doc("LIMS Order", name) if name else None


def released(order) -> list[dict]:
	"""Authorised results of an order, grouped by department, for the portal and the printed report."""
	out = []
	for r in frappe.get_all(
		"LIMS Result",
		filters={"order": order.name, "status": "Authorised"},
		fields=["name", "test", "department", "comments", "authorised_by", "authorised_at", "amended_count"],
		order_by="department, test",
	):
		r.test_name = frappe.get_cached_value("LIMS Test", r.test, "test_name")
		r.values = frappe.get_all(
			"LIMS Result Value",
			filters={"parent": r.name, "parenttype": "LIMS Result"},
			fields=["analyte_name", "value", "unit", "flag", "reference", "comment"],
			order_by="idx",
		)
		r.authorised_by_name = frappe.utils.get_fullname(r.authorised_by) if r.authorised_by else ""
		out.append(r)
	return out
