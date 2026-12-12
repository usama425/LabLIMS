# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from lab_lims.utils.settings import clear_cache


class LabLIMSSettings(Document):
	def validate(self):
		self.sample_prefix = (self.sample_prefix or "L").strip().upper()
		if not self.sample_prefix.isalpha() or len(self.sample_prefix) > 3:
			frappe.throw(_("The accession prefix must be one to three letters."))

	def on_update(self):
		clear_cache()
