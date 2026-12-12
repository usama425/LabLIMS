# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from lab_lims.utils import formula, ranges


class LIMSAnalyte(Document):
	def validate(self):
		self.code = (self.code or "").strip().upper().replace(" ", "_")
		if self.result_type == "Calculated":
			try:
				formula.check(self.formula)
			except (ValueError, SyntaxError) as e:
				frappe.throw(_("The formula is not valid: {0}").format(e))
			for code in formula.inputs(self.formula):
				if code == self.code:
					frappe.throw(_("A formula cannot use its own analyte."))
				if not frappe.db.exists("LIMS Analyte", code):
					frappe.throw(_("The formula uses {0}, which is not an analyte.").format(code))
		for r in self.ranges:
			for f in ("low", "high", "critical_low", "critical_high"):
				v = r.get(f)
				if v not in (None, "") and ranges.as_number(v) is None:
					frappe.throw(
						_("Range row {0}: {1} must be a number.").format(r.idx, _(f.replace("_", " ")))
					)
			lo, hi = ranges.as_number(r.low), ranges.as_number(r.high)
			if lo is not None and hi is not None and lo > hi:
				frappe.throw(_("Range row {0}: low is above high.").format(r.idx))
			if flt(r.age_to) and flt(r.age_from) >= flt(r.age_to):
				frappe.throw(_("Range row {0}: the age band is empty.").format(r.idx))
