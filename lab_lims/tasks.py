"""Scheduled jobs."""

import frappe

from lab_lims.utils import quality, samples


def hourly():
	samples.refresh_tat()


def daily():
	samples.refresh_tat()
	quality.daily()
	frappe.db.commit()
