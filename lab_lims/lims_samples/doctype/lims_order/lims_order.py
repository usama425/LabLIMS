# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from lab_lims.utils import samples
from lab_lims.utils.roles import require_reception


class LIMSOrder(Document):
	def validate(self):
		samples.validate_order(self)

	def after_insert(self):
		samples.make_samples(self)

	def on_update(self):
		if not self.is_new() and self.status not in ("Cancelled", "Reported"):
			samples.make_samples(self)

	def on_trash(self):
		if frappe.db.exists("LIMS Sample", {"order": self.name, "status": ["!=", "Awaiting Collection"]}):
			frappe.throw(_("Samples of this order have been collected; cancel it instead."))
		for s in frappe.get_all("LIMS Sample", filters={"order": self.name}, pluck="name"):
			frappe.delete_doc("LIMS Sample", s, ignore_permissions=True)

	@frappe.whitelist()
	def cancel_order(self, reason: str):
		require_reception()
		samples.cancel_order(self, reason)

	@frappe.whitelist()
	def samples_list(self):
		return frappe.get_all(
			"LIMS Sample",
			filters={"order": self.name},
			fields=[
				"name",
				"specimen_type",
				"container",
				"status",
				"tests_summary",
				"collected_at",
				"received_at",
			],
			order_by="creation",
		)

	@frappe.whitelist()
	def send_report(self):
		require_reception()
		from lab_lims.utils import notify

		if self.status not in ("Reported", "Partly Reported"):
			frappe.throw(_("Nothing has been authorised yet."))
		if not notify.report_ready(self):
			frappe.throw(
				_("No email address for the patient or the client, or report emails are switched off.")
			)
		frappe.msgprint(_("Report sent."), alert=True)
