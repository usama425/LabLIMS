# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from lab_lims.utils import quality


class LIMSInstrument(Document):
	def validate(self):
		quality.validate_instrument(self)
