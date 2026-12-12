import frappe
from frappe import _

from lab_lims.utils.portal import order_by_token, released
from lab_lims.utils.settings import brand_name, setting

no_cache = 1


def get_context(context):
	token = (frappe.form_dict.get("token") or "").strip()[:80]
	order = order_by_token(token)
	context.brand = brand_name()
	context.title = _("Laboratory Report")
	context.no_breadcrumbs = 1
	context.token = token
	context.order = order if order and order.status in ("Reported", "Partly Reported") else None
	context.results = released(order) if context.order else []
	context.footer = setting("report_footer")
	context.accreditation = setting("accreditation")
	return context
