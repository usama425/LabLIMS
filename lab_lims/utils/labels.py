"""Barcodes and report data for print formats (exposed through the jinja hook)."""

import base64


def lims_barcode(text: str) -> str:
	from lab_lims.utils.barcode import svg

	return (
		"data:image/svg+xml;base64,"
		+ base64.b64encode(svg(text or "-", height=40, module=1.4, quiet=6).encode()).decode()
	)


def lims_released(order: str) -> list[dict]:
	import frappe

	from lab_lims.utils.portal import released

	return released(frappe.get_doc("LIMS Order", order))
