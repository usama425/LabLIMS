# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document

from lab_lims.utils import results
from lab_lims.utils.roles import require_pathologist, require_tech


class LIMSResult(Document):
	def validate(self):
		results.validate(self)

	@frappe.whitelist()
	def submit_values(self):
		require_tech()
		results.enter(self)

	@frappe.whitelist()
	def verify(self, qc_override_reason: str | None = None):
		require_tech()
		results.verify(self, qc_override_reason)

	@frappe.whitelist()
	def authorise(self):
		require_pathologist()
		results.authorise(self)

	@frappe.whitelist()
	def amend(self, reason: str):
		require_pathologist()
		results.amend(self, reason)

	@frappe.whitelist()
	def reject_result(self, reason: str):
		require_tech()
		results.reject(self, reason)

	@frappe.whitelist()
	def record_critical_call(self, told_to: str):
		require_tech()
		self.critical_notified_to = told_to
		self.critical_notified_at = frappe.utils.now_datetime()
		self.flags.allow_change = True
		self.save()
