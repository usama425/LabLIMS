# Copyright (c) 2026, Usama Abdullah and contributors
# For license information, please see license.txt

from frappe.model.document import Document

from lab_lims.utils import quality


class LIMSMaintenanceLog(Document):
	def on_update(self):
		quality.log_maintenance(self)
