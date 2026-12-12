# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from lab_lims.utils.settings import today


class LIMSPatient(Document):
	def validate(self):
		if self.date_of_birth and getdate(self.date_of_birth) > today():
			frappe.throw(_("The date of birth is in the future."))

	@frappe.whitelist()
	def history(self, analyte: str):
		"""The patient's authorised values of one analyte over time, for a trend chart."""
		return frappe.db.sql(
			"""select r.authorised_at as at, v.value, v.flag from `tabLIMS Result Value` v
			join `tabLIMS Result` r on r.name = v.parent and v.parenttype = %s
			where r.patient = %s and v.analyte = %s and r.status = %s order by r.authorised_at""",
			("LIMS Result", self.name, analyte, "Authorised"),
			as_dict=True,
		)
