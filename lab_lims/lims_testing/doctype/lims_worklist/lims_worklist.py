# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from lab_lims.utils import quality
from lab_lims.utils.roles import require_tech


class LIMSWorklist(Document):
	def validate(self):
		for i, item in enumerate(self.items, 1):
			item.position = item.position or i
			r = frappe.db.get_value("LIMS Result", item.result, ["sample", "test", "status"], as_dict=True)
			if r:
				item.sample, item.test, item.status = r.sample, r.test, r.status
		if self.items and all(i.status in ("Verified", "Authorised", "Rejected") for i in self.items):
			self.status = "Completed"

	@frappe.whitelist()
	def fill(self):
		require_tech()
		added = quality.build_worklist(self)
		self.save()
		frappe.msgprint(_("{0} results added.").format(added), alert=True)

	@frappe.whitelist()
	def import_results(self):
		require_tech()
		return quality.import_results(self)
