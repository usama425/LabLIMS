# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from lab_lims.utils import samples
from lab_lims.utils.roles import require_reception, require_tech


class LIMSSample(Document):
	def autoname(self):
		self.accession = self.accession or samples.next_accession()
		self.name = self.accession

	@frappe.whitelist()
	def collect(self, collected_at: str | None = None):
		require_reception()
		samples.collect(self, collected_at)

	@frappe.whitelist()
	def receive(self, condition: str = "Acceptable", note: str | None = None):
		require_reception()
		return samples.receive(self, condition, note)

	@frappe.whitelist()
	def make_aliquots(self, count: int = 1):
		require_tech()
		return samples.aliquot(self, count)

	@frappe.whitelist()
	def store(self, location: str):
		require_tech()
		samples.store(self, location)

	@frappe.whitelist()
	def dispose(self, note: str | None = None):
		require_tech()
		samples.dispose(self, note)

	@frappe.whitelist()
	def move(self, location: str, note: str | None = None):
		require_tech()
		samples.custody(self, "Moved", note, location)
		self.storage_location = location
		self.save()
		frappe.msgprint(_("Moved to {0}.").format(location), alert=True)
