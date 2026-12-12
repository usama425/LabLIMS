# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from lab_lims.utils import quality


class LIMSQCRun(Document):
	def validate(self):
		quality.evaluate_run(self)

	def after_insert(self):
		quality.after_run(self)
