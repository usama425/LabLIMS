# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from lab_lims.utils.settings import default_currency


class LIMSTest(Document):
	def validate(self):
		self.test_code = (self.test_code or "").strip().upper()
		self.currency = self.currency or default_currency()
		codes = [a.analyte for a in self.analytes]
		if len(codes) != len(set(codes)):
			frappe.throw(_("Each analyte can be on the test only once."))
		from lab_lims.utils import formula

		for a in self.analytes:
			doc = frappe.get_cached_doc("LIMS Analyte", a.analyte)
			if doc.result_type == "Calculated":
				missing = [c for c in formula.inputs(doc.formula) if c not in codes]
				if missing:
					frappe.throw(
						_("{0} is calculated from {1}; add them to the test.").format(
							doc.analyte_name, ", ".join(missing)
						)
					)
				a.mandatory = 0
