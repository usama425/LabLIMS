"""Integration tests for LabLIMS (need a site):
bench --site <site> run-tests --app lab_lims --module lab_lims.tests.test_lab_lims"""

import frappe
from frappe.utils import add_days, nowdate

try:
	from frappe.tests import IntegrationTestCase
except ImportError:  # Frappe v14
	from frappe.tests.utils import FrappeTestCase as IntegrationTestCase

from lab_lims.utils import accession, quality, results, samples
from lab_lims.utils.portal import issue_token, order_by_token, released
from lab_lims.utils.settings import clear_cache

DEPT, SPEC = "_LIMS Chem", "_LIMS Serum"


def ensure_masters():
	frappe.db.set_single_value(
		"LabLIMS Settings",
		{
			"sample_prefix": "T",
			"email_reports": 0,
			"two_person_rule": 1,
			"auto_authorise_normal": 0,
			"block_on_qc_reject": 1,
			"delta_check": 1,
		},
	)
	clear_cache()
	if not frappe.db.exists("LIMS Department", DEPT):
		frappe.get_doc({"doctype": "LIMS Department", "department_name": DEPT}).insert()
	if not frappe.db.exists("LIMS Specimen Type", SPEC):
		frappe.get_doc(
			{"doctype": "LIMS Specimen Type", "specimen_name": SPEC, "stability_hours": 48}
		).insert()
	for code, kind, rng, extra in (
		(
			"_TA",
			"Numeric",
			{"low": "10", "high": "20", "critical_high": "50"},
			{"delta_limit_pct": 30, "lis_code": "XTA"},
		),
		("_TB", "Numeric", {"low": "1", "high": "5"}, {}),
		("_TC", "Calculated", {"high": "30"}, {"formula": "{_TA} + {_TB}"}),
	):
		if not frappe.db.exists("LIMS Analyte", code):
			frappe.get_doc(
				dict(
					{
						"doctype": "LIMS Analyte",
						"code": code,
						"analyte_name": code,
						"department": DEPT,
						"result_type": kind,
						"decimals": 1,
						"ranges": [dict({"sex": "Any"}, **rng)],
					},
					**extra,
				)
			).insert()
	if not frappe.db.exists("LIMS Test", "_TPANEL"):
		frappe.get_doc(
			{
				"doctype": "LIMS Test",
				"test_code": "_TPANEL",
				"test_name": "Test Panel",
				"department": DEPT,
				"specimen_type": SPEC,
				"price": 40,
				"tat_hours": 4,
				"analytes": [{"analyte": "_TA"}, {"analyte": "_TB"}, {"analyte": "_TC"}],
			}
		).insert()
	if not frappe.db.exists("LIMS Patient", {"patient_name": "_LIMS Test Patient"}):
		frappe.get_doc(
			{
				"doctype": "LIMS Patient",
				"patient_name": "_LIMS Test Patient",
				"sex": "Female",
				"date_of_birth": "1990-05-05",
			}
		).insert()
	if not frappe.db.exists("LIMS Instrument", "_LIMS Analyser"):
		frappe.get_doc(
			{"doctype": "LIMS Instrument", "instrument_name": "_LIMS Analyser", "department": DEPT}
		).insert()
	if not frappe.db.exists("LIMS QC Material", "_LIMS QC A"):
		frappe.get_doc(
			{
				"doctype": "LIMS QC Material",
				"material_name": "_LIMS QC A",
				"analyte": "_TA",
				"instrument": "_LIMS Analyser",
				"target_mean": 15,
				"target_sd": 1,
				"expiry": add_days(nowdate(), 100),
			}
		).insert()


def patient():
	return frappe.db.get_value("LIMS Patient", {"patient_name": "_LIMS Test Patient"}, "name")


def new_order(priority="Routine"):
	return frappe.get_doc(
		{"doctype": "LIMS Order", "patient": patient(), "priority": priority, "tests": [{"test": "_TPANEL"}]}
	).insert()


def received_result(order=None):
	order = order or new_order()
	s = frappe.get_doc("LIMS Sample", frappe.db.get_value("LIMS Sample", {"order": order.name}, "name"))
	samples.receive(s)
	return frappe.get_doc(
		"LIMS Result", frappe.db.get_value("LIMS Result", {"order": order.name, "status": "Pending"}, "name")
	)


class LabTestCase(IntegrationTestCase):
	def setUp(self):
		frappe.set_user("Administrator")
		ensure_masters()
		self.addCleanup(clear_cache)


class TestSamples(LabTestCase):
	def test_order_makes_samples_and_receipt_opens_results(self):
		o = new_order("Urgent")
		self.assertEqual(o.total, 40)
		self.assertEqual(o.age_years > 30, True)
		sname = frappe.db.get_value("LIMS Sample", {"order": o.name}, "name")
		self.assertTrue(accession.valid(sname, "T"))
		s = frappe.get_doc("LIMS Sample", sname)
		out = samples.receive(s)
		self.assertEqual(out["status"], "Received")
		o.reload()
		self.assertEqual(o.status, "In Progress")
		self.assertTrue(o.due_at)
		self.assertEqual(len(frappe.get_doc("LIMS Sample", sname).custody), 2)  # collected, received
		res = frappe.get_doc("LIMS Result", out["results"][0])
		self.assertEqual([v.analyte for v in res.values], ["_TA", "_TB", "_TC"])

	def test_rejected_specimen_is_recollected(self):
		o = new_order()
		s = frappe.get_doc("LIMS Sample", frappe.db.get_value("LIMS Sample", {"order": o.name}, "name"))
		out = samples.receive(s, "Haemolysed")
		self.assertEqual(out["status"], "Rejected")
		self.assertTrue(out["new_sample"])
		self.assertEqual(
			frappe.db.get_value("LIMS Order Test", {"parent": o.name}, "sample"), out["new_sample"]
		)
		with self.assertRaises(frappe.ValidationError):
			samples.find(s.name[:-1] + str((int(s.name[-1]) + 1) % 10))


class TestResults(LabTestCase):
	def test_flags_calculation_and_signoff(self):
		res = received_result()
		results.save_values(res, {"_TA": "25", "_TB": "3.04"})
		res.reload()
		values = {v.analyte: v for v in res.values}
		self.assertEqual(
			(values["_TA"].flag, values["_TB"].value, values["_TC"].value, values["_TC"].flag),
			("H", "3.0", "28.0", "N"),
		)
		self.assertEqual(values["_TA"].reference, "10 - 20")
		self.assertEqual(res.has_abnormal, 1)
		results.enter(res)
		res.reload()
		results.verify(res)
		res.reload()
		frappe.set_user("Administrator")
		results.authorise(res)  # Administrator is allowed to sign both steps
		self.assertEqual(frappe.db.get_value("LIMS Order", res.order, "status"), "Reported")
		res.reload()
		res.values[0].value = "11"
		with self.assertRaises(frappe.ValidationError):
			res.save()
		res.reload()
		results.amend(res, "transcription error")
		self.assertEqual(frappe.db.get_value("LIMS Order", res.order, "status"), "In Progress")

	def test_critical_needs_a_call_and_delta(self):
		res = received_result()
		results.save_values(res, {"_TA": "60", "_TB": "2"})
		res.reload()
		self.assertEqual(res.has_critical, 1)
		results.enter(res)
		res.reload()
		results.verify(res)
		res.reload()
		with self.assertRaises(frappe.ValidationError):
			results.authorise(res)
		res.critical_notified_to = "Dr Test"
		res.critical_notified_at = frappe.utils.now_datetime()
		res.save()
		results.authorise(res)
		nxt = received_result()
		results.save_values(nxt, {"_TA": "15", "_TB": "2"})
		nxt.reload()
		ta = next(v for v in nxt.values if v.analyte == "_TA")
		self.assertEqual((ta.previous, ta.delta_pct), ("60.0", -75.0))

	def test_mandatory_and_qc_block(self):
		res = received_result()
		results.save_values(res, {"_TA": "15"}, instrument="_LIMS Analyser")
		res.reload()
		with self.assertRaises(frappe.ValidationError):
			results.enter(res)  # _TB missing
		results.save_values(res, {"_TB": "2"})
		res.reload()
		results.enter(res)
		res.reload()
		run = frappe.get_doc(
			{
				"doctype": "LIMS QC Run",
				"material": "_LIMS QC A",
				"run_time": frappe.utils.now_datetime(),
				"value": 19.5,
			}
		).insert()
		self.assertEqual((run.qc_status, run.violations), ("Rejected", "1-3s"))
		with self.assertRaises(frappe.ValidationError):
			results.verify(res)
		results.verify(res, "Repeated on the back-up analyser")
		self.assertEqual(frappe.db.get_value("LIMS Result", res.name, "status"), "Verified")
		frappe.get_doc(
			{
				"doctype": "LIMS QC Run",
				"material": "_LIMS QC A",
				"run_time": frappe.utils.now_datetime(),
				"value": 15.2,
			}
		).insert()


class TestQualityAndPortal(LabTestCase):
	def test_reagent_and_instrument(self):
		lot = frappe.get_doc(
			{
				"doctype": "LIMS Reagent Lot",
				"reagent_name": "_Reagent",
				"lot_number": "1",
				"expiry": add_days(nowdate(), 100),
				"opened_on": nowdate(),
				"stability_days_open": 10,
			}
		).insert()
		self.assertEqual(
			(str(lot.effective_expiry), lot.status),
			(str(frappe.utils.getdate(add_days(nowdate(), 10))), "In Use"),
		)
		frappe.get_doc(
			{
				"doctype": "LIMS Maintenance Log",
				"instrument": "_LIMS Analyser",
				"log_type": "Calibration",
				"performed_on": nowdate(),
				"outcome": "Pass",
				"next_due": add_days(nowdate(), 90),
			}
		).insert()
		inst = frappe.get_doc("LIMS Instrument", "_LIMS Analyser")
		self.assertEqual(
			(inst.status, str(inst.next_calibration)),
			("Active", str(frappe.utils.getdate(add_days(nowdate(), 90)))),
		)

	def test_portal_shows_only_authorised(self):
		res = received_result()
		results.save_values(res, {"_TA": "12", "_TB": "2"})
		res.reload()
		results.enter(res)
		order = frappe.get_doc("LIMS Order", res.order)
		token = issue_token(order)
		self.assertEqual(order_by_token(token).name, order.name)
		self.assertEqual(released(order), [])
		res.reload()
		results.verify(res)
		res.reload()
		results.authorise(res)
		self.assertEqual(len(released(order)), 1)
		self.assertIsNone(order_by_token("x" * 30))

	def test_worklist_import(self):
		res = received_result()
		wl = frappe.get_doc(
			{
				"doctype": "LIMS Worklist",
				"department": DEPT,
				"instrument": "_LIMS Analyser",
				"worklist_date": nowdate(),
				"test": "_TPANEL",
			}
		)
		quality.build_worklist(wl)
		wl.insert()
		self.assertIn(res.name, [i.result for i in wl.items])
		f = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": "_lims_results.csv",
				"content": f"sample,code,value\n{res.sample},XTA,14.2\n{res.sample},_TB,2.5\nNOPE,XTA,1\n",
				"is_private": 1,
			}
		).insert()
		wl.import_file = f.file_url
		wl.save()
		out = quality.import_results(wl)
		self.assertEqual((out["filled"], out["skipped"]), (2, 1))
		self.assertEqual(
			frappe.db.get_value("LIMS Result Value", {"parent": res.name, "analyte": "_TC"}, "value"), "16.7"
		)
