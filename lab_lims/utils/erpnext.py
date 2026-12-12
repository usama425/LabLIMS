"""Optional ERPNext billing: an order for a client with a customer becomes a draft Sales Invoice."""

import frappe
from frappe import _
from frappe.utils import flt

from lab_lims.utils.settings import setting


def has_erpnext() -> bool:
	return "erpnext" in frappe.get_installed_apps()


def get_custom_fields() -> dict:
	return {
		"LabLIMS Settings": [
			{
				"fieldname": "billing_section",
				"label": "Billing (ERPNext)",
				"fieldtype": "Section Break",
				"insert_after": "report_footer",
			},
			{
				"fieldname": "company",
				"label": "Company",
				"fieldtype": "Link",
				"options": "Company",
				"insert_after": "billing_section",
			},
			{
				"fieldname": "lab_item",
				"label": "Item for Laboratory Tests",
				"fieldtype": "Link",
				"options": "Item",
				"insert_after": "company",
			},
		],
		"LIMS Client": [
			{
				"fieldname": "customer",
				"label": "Customer",
				"fieldtype": "Link",
				"options": "Customer",
				"insert_after": "is_active",
			}
		],
		"LIMS Order": [
			{
				"fieldname": "sales_invoice",
				"label": "Sales Invoice",
				"fieldtype": "Link",
				"options": "Sales Invoice",
				"insert_after": "balance",
				"read_only": 1,
				"no_copy": 1,
			}
		],
	}


def sync_custom_fields():
	if not has_erpnext():
		return
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(get_custom_fields(), ignore_validate=True, update=True)


def order_invoice(doc) -> str | None:
	if not has_erpnext() or doc.get("sales_invoice") or not doc.client or not flt(doc.total):
		return None
	customer = frappe.db.get_value("LIMS Client", doc.client, "customer")
	item, company = setting("lab_item"), setting("company")
	if not customer:
		return None
	if not item or not company:
		doc.add_comment(
			"Comment", _("Not invoiced: set the company and laboratory item in LabLIMS Settings.")
		)
		return None
	si = frappe.get_doc(
		{
			"doctype": "Sales Invoice",
			"customer": customer,
			"company": company,
			"posting_date": frappe.utils.nowdate(),
			"due_date": frappe.utils.nowdate(),
			"items": [
				{
					"item_code": item,
					"qty": 1,
					"rate": flt(r.price) * (1 - flt(doc.discount_pct) / 100),
					"description": _("{0} for {1} ({2})").format(r.test_name, doc.patient_name, doc.name),
				}
				for r in doc.tests
				if r.status not in ("Cancelled", "Rejected")
			],
		}
	)
	si.run_method("set_missing_values")
	for row, test in zip(
		si.items, [r for r in doc.tests if r.status not in ("Cancelled", "Rejected")], strict=True
	):
		row.rate = round(flt(test.price) * (1 - flt(doc.discount_pct) / 100), 2)
	si.run_method("calculate_taxes_and_totals")
	si.flags.ignore_permissions = True
	si.insert()
	frappe.db.set_value("LIMS Order", doc.name, "sales_invoice", si.name, update_modified=False)
	return si.name
