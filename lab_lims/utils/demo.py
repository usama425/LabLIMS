"""Demo data: analytes with reference ranges (one calculated), six tests, instruments with calibration logs,
QC materials with a month of runs (one rejection), reagent lots, clients and patients, ten days of orders taken
through the real code from collection to authorised reports (a rejected specimen recollected, a critical value
with its call record), and today's work at every stage. No emails are sent."""

import random
from datetime import datetime, time, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, getdate, now_datetime, nowdate

from lab_lims.utils import results, samples
from lab_lims.utils.settings import clear_cache

ANALYTES = [
	# code, name, department, type, unit, decimals, ranges, lis code, delta %, formula/options
	(
		"HB",
		"Haemoglobin",
		"Haematology",
		"Numeric",
		"g/dL",
		1,
		[("Male", "13.5", "17.5", "7", "20"), ("Female", "12", "15.5", "7", "20")],
		"HGB",
		20,
		None,
	),
	(
		"WBC",
		"White Cell Count",
		"Haematology",
		"Numeric",
		"10^9/L",
		1,
		[("Any", "4", "11", "2", "30")],
		"WBC",
		0,
		None,
	),
	(
		"PLT",
		"Platelets",
		"Haematology",
		"Numeric",
		"10^9/L",
		0,
		[("Any", "150", "400", "50", "1000")],
		"PLT",
		0,
		None,
	),
	(
		"GLU",
		"Glucose (fasting)",
		"Clinical Chemistry",
		"Numeric",
		"mg/dL",
		0,
		[("Any", "70", "99", "40", "400")],
		"GLU",
		0,
		None,
	),
	(
		"CHOL",
		"Total Cholesterol",
		"Clinical Chemistry",
		"Numeric",
		"mg/dL",
		0,
		[("Any", "", "200", "", "")],
		"CHOL",
		0,
		None,
	),
	(
		"HDL",
		"HDL Cholesterol",
		"Clinical Chemistry",
		"Numeric",
		"mg/dL",
		0,
		[("Male", "40", "", "", ""), ("Female", "50", "", "", "")],
		"HDL",
		0,
		None,
	),
	(
		"TG",
		"Triglycerides",
		"Clinical Chemistry",
		"Numeric",
		"mg/dL",
		0,
		[("Any", "", "150", "", "1000")],
		"TRIG",
		0,
		None,
	),
	(
		"LDL",
		"LDL Cholesterol (calculated)",
		"Clinical Chemistry",
		"Calculated",
		"mg/dL",
		0,
		[("Any", "", "100", "", "")],
		None,
		0,
		"{CHOL} - {HDL} - {TG} / 5",
	),
	(
		"CREA",
		"Creatinine",
		"Clinical Chemistry",
		"Numeric",
		"mg/dL",
		2,
		[("Male", "0.7", "1.3", "", "10"), ("Female", "0.6", "1.1", "", "10")],
		"CREA",
		30,
		None,
	),
	(
		"NA",
		"Sodium",
		"Clinical Chemistry",
		"Numeric",
		"mmol/L",
		0,
		[("Any", "135", "145", "120", "160")],
		"NA",
		0,
		None,
	),
	(
		"K",
		"Potassium",
		"Clinical Chemistry",
		"Numeric",
		"mmol/L",
		1,
		[("Any", "3.5", "5.1", "2.5", "6.5")],
		"K",
		0,
		None,
	),
	(
		"CRP",
		"C-Reactive Protein",
		"Immunology",
		"Numeric",
		"mg/L",
		1,
		[("Any", "", "5", "", "")],
		"CRP",
		0,
		None,
	),
	(
		"UPRO",
		"Urine Protein",
		"Urinalysis",
		"Option",
		"",
		0,
		[("Any", "", "", "", "", "Negative")],
		None,
		0,
		"Negative\nTrace\n1+\n2+\n3+",
	),
	(
		"UGLU",
		"Urine Glucose",
		"Urinalysis",
		"Option",
		"",
		0,
		[("Any", "", "", "", "", "Negative")],
		None,
		0,
		"Negative\nTrace\n1+\n2+\n3+",
	),
]
TESTS = [
	("CBC", "Complete Blood Count", "Haematology", "Whole Blood EDTA", 15, 4, ["HB", "WBC", "PLT"]),
	("LIPID", "Lipid Profile", "Clinical Chemistry", "Serum", 25, 24, ["CHOL", "HDL", "TG", "LDL"]),
	("FBS", "Fasting Blood Sugar", "Clinical Chemistry", "Plasma Fluoride", 5, 2, ["GLU"]),
	("RFT", "Renal Function", "Clinical Chemistry", "Serum", 20, 6, ["CREA", "NA", "K"]),
	("CRP", "C-Reactive Protein", "Immunology", "Serum", 12, 6, ["CRP"]),
	("URINE", "Urine Routine", "Urinalysis", "Urine", 8, 4, ["UPRO", "UGLU"]),
]
NORMAL = {
	"HB": (12.5, 16.0),
	"WBC": (4.5, 10.0),
	"PLT": (160, 380),
	"GLU": (72, 98),
	"CHOL": (150, 230),
	"HDL": (38, 70),
	"TG": (80, 190),
	"CREA": (0.7, 1.2),
	"NA": (136, 144),
	"K": (3.6, 5.0),
	"CRP": (0.5, 9.0),
}
PATIENTS = [
	("Maya Collins", "Female", 1988),
	("Daniel Ortiz", "Male", 1975),
	("Priya Nair", "Female", 1993),
	("Samuel Okoro", "Male", 1960),
	("Hana Suzuki", "Female", 2001),
	("Lukas Weber", "Male", 1984),
	("Fatima Rahman", "Female", 1969),
	("George Hall", "Male", 1952),
	("Elena Petrova", "Female", 1990),
	("Kofi Mensah", "Male", 1998),
]
CLIENTS = [
	("Dr. Lena Morris", "Doctor", 0),
	("Northside Clinic", "Clinic", 10),
	("Acme Corp Wellness", "Corporate", 15),
]


def load() -> str:
	if frappe.db.exists("LIMS Analyte", "HB"):
		return _("The demo data is already there.")
	rng = random.Random(26)
	frappe.db.set_single_value(
		"LabLIMS Settings",
		{
			"lab_name": "Riverside Diagnostics",
			"accreditation": "ISO 15189 #0000",
			"email_reports": 0,
			"two_person_rule": 0,
			"report_footer": "Results relate only to the samples tested. Riverside Diagnostics, 1 River Road.",
		},
	)
	frappe.flags.lab_lims_demo = True
	clear_cache()
	try:
		catalogue()
		quality(rng)
		people = parties()
		count = history(rng, people)
		count += today_work(rng, people)
	finally:
		frappe.flags.lab_lims_demo = False
		frappe.db.set_single_value("LabLIMS Settings", {"email_reports": 1, "two_person_rule": 1})
		clear_cache()
	return _(
		"Demo data created: {0} orders with samples and results, QC runs, instruments and reagents."
	).format(count)


def catalogue():
	for code, name, dept, kind, unit, dec, rngs, lis, delta, extra in ANALYTES:
		rows = []
		for r in rngs:
			rows.append(
				{
					"sex": r[0],
					"low": r[1],
					"high": r[2],
					"critical_low": r[3],
					"critical_high": r[4],
					"normal_text": r[5] if len(r) > 5 else None,
				}
			)
		frappe.get_doc(
			{
				"doctype": "LIMS Analyte",
				"code": code,
				"analyte_name": name,
				"department": dept,
				"result_type": kind,
				"unit": unit,
				"decimals": dec,
				"lis_code": lis,
				"delta_limit_pct": delta,
				"formula": extra if kind == "Calculated" else None,
				"options": extra if kind == "Option" else None,
				"ranges": rows,
			}
		).insert(ignore_permissions=True)
	for code, name, dept, specimen, price, hours, analytes in TESTS:
		frappe.get_doc(
			{
				"doctype": "LIMS Test",
				"test_code": code,
				"test_name": name,
				"department": dept,
				"specimen_type": specimen,
				"price": price,
				"tat_hours": hours,
				"analytes": [{"analyte": a} for a in analytes],
			}
		).insert(ignore_permissions=True)


def quality(rng):
	day = getdate(nowdate())
	for name, dept, model, last in (
		("Sysmex XN-1000", "Haematology", "XN-1000", -40),
		("Cobas c311", "Clinical Chemistry", "c311", -200),
	):
		frappe.get_doc(
			{
				"doctype": "LIMS Instrument",
				"instrument_name": name,
				"department": dept,
				"manufacturer": name.split()[0],
				"model": model,
				"serial_number": f"SN{rng.randint(10000, 99999)}",
				"calibration_interval_days": 180,
			}
		).insert(ignore_permissions=True)
		log = frappe.get_doc(
			{
				"doctype": "LIMS Maintenance Log",
				"instrument": name,
				"log_type": "Calibration",
				"performed_on": add_days(day, last),
				"performed_by": "Service engineer",
				"outcome": "Pass",
				"next_due": add_days(day, last + 180),
			}
		)
		log.insert(ignore_permissions=True)
	from lab_lims.utils import quality as q

	q.calibrations_due()
	for mat, analyte, inst, mean, sd in (
		("GLU Control Normal", "GLU", "Cobas c311", 100, 3),
		("HB Control Normal", "HB", "Sysmex XN-1000", 13.5, 0.3),
		("K Control Normal", "K", "Cobas c311", 4.5, 0.12),
	):
		frappe.get_doc(
			{
				"doctype": "LIMS QC Material",
				"material_name": mat,
				"analyte": analyte,
				"instrument": inst,
				"level": "Normal",
				"lot_number": f"QC{rng.randint(1000, 9999)}",
				"expiry": add_days(day, 200),
				"target_mean": mean,
				"target_sd": sd,
			}
		).insert(ignore_permissions=True)
		for back in range(25, -1, -1):
			z = rng.gauss(0, 0.9)
			if mat.startswith("GLU") and back == 5:
				z = 3.4  # a rejected run, fixed by recalibrating
			value = round(mean + z * sd, 2)
			run = frappe.get_doc(
				{
					"doctype": "LIMS QC Run",
					"material": mat,
					"run_time": datetime.combine(add_days(day, -back), time(7, 30)),
					"value": value,
					"corrective_action": "Recalibrated and repeated: within limits." if z > 3 else None,
				}
			)
			run.insert(ignore_permissions=True)
	for name, lot, dept, inst, expiry, opened, stable, qty, reorder in (
		("Glucose reagent", "G2291", "Clinical Chemistry", "Cobas c311", 120, -10, 30, 4, 2),
		("Creatinine reagent", "C7720", "Clinical Chemistry", "Cobas c311", 9, None, 0, 6, 2),
		("Haematology lyse", "L5512", "Haematology", "Sysmex XN-1000", 60, -3, 60, 1, 2),
		("CRP latex", "R0931", "Immunology", None, 300, None, 0, 10, 2),
	):
		frappe.get_doc(
			{
				"doctype": "LIMS Reagent Lot",
				"reagent_name": name,
				"lot_number": lot,
				"department": dept,
				"instrument": inst,
				"received_on": add_days(day, -30),
				"expiry": add_days(day, expiry),
				"opened_on": add_days(day, opened) if opened is not None else None,
				"stability_days_open": stable,
				"quantity": qty,
				"unit": "kits",
				"reorder_level": reorder,
			}
		).insert(ignore_permissions=True)


def parties() -> list[str]:
	for name, kind, disc in CLIENTS:
		frappe.get_doc(
			{
				"doctype": "LIMS Client",
				"client_name": name,
				"client_type": kind,
				"discount_pct": disc,
				"email": f"results@{name.lower().replace(' ', '').replace('.', '')}.example.com",
			}
		).insert(ignore_permissions=True)
	out = []
	for name, sex, year in PATIENTS:
		p = frappe.get_doc(
			{
				"doctype": "LIMS Patient",
				"patient_name": name,
				"sex": sex,
				"date_of_birth": f"{year}-0{(year % 9) + 1}-15",
				"phone": f"+1 555 02{len(out):02d}",
				"email": f"{name.lower().replace(' ', '.')}@example.com",
			}
		)
		p.insert(ignore_permissions=True)
		out.append(p.name)
	return out


def value_for(rng, code: str, abnormal: bool):
	if code in ("UPRO", "UGLU"):
		return rng.choice(["Trace", "1+"]) if abnormal else "Negative"
	lo, hi = NORMAL[code]
	v = rng.uniform(hi, hi * 1.35) if abnormal else rng.uniform(lo, hi)
	return round(v, 2)


def order(rng, patient, tests, priority="Routine"):
	client = rng.choice([None, "Dr. Lena Morris", "Northside Clinic", "Acme Corp Wellness"])
	return frappe.get_doc(
		{
			"doctype": "LIMS Order",
			"patient": patient,
			"client": client,
			"referring_doctor": "Dr. Lena Morris" if client == "Dr. Lena Morris" else None,
			"priority": priority,
			"fasting": 1 if "FBS" in tests or "LIPID" in tests else 0,
			"tests": [{"test": t} for t in tests],
		}
	).insert(ignore_permissions=True)


def work(rng, doc, stop: str = "Authorised", critical: bool = False, reject_first: bool = False):
	"""Take an order's samples and results as far as `stop` through the real code."""
	for s in frappe.get_all("LIMS Sample", filters={"order": doc.name}, pluck="name", order_by="creation"):
		sample = frappe.get_doc("LIMS Sample", s)
		samples.collect(sample)
		if stop == "Collected":
			continue
		sample.reload()
		if reject_first:
			out = samples.receive(sample, "Haemolysed", "Visibly haemolysed")
			reject_first = False
			fresh = frappe.get_doc("LIMS Sample", out["new_sample"])
			samples.collect(fresh)
			fresh.reload()
			samples.receive(fresh)
		else:
			samples.receive(sample)
	if stop in ("Collected", "Received"):
		return
	for r in frappe.get_all("LIMS Result", filters={"order": doc.name, "status": "Pending"}, pluck="name"):
		res = frappe.get_doc("LIMS Result", r)
		values = {}
		for v in res.values:
			if v.analyte == "LDL":
				continue
			values[v.analyte] = value_for(rng, v.analyte, rng.random() < 0.18)
		if critical and "K" in values:
			values["K"] = 6.9
		inst = (
			"Cobas c311"
			if res.department == "Clinical Chemistry"
			else ("Sysmex XN-1000" if res.department == "Haematology" else None)
		)
		results.save_values(res, values, inst)
		res.reload()
		results.enter(res)
		res.reload()
		if stop == "Entered":
			continue
		results.verify(res, "Demo: QC repeated and accepted" if results.qc_blocked(res) else None)
		res.reload()
		if stop == "Verified" or res.status == "Authorised":
			continue
		if res.has_critical:
			res.critical_notified_to = "Dr. Lena Morris (requesting doctor)"
			res.critical_notified_at = now_datetime()
			res.flags.allow_change = True
			res.save(ignore_permissions=True)
		results.authorise(res)


def backdate(doc_name: str, day):
	"""Move an order and everything on it to a past working day, keeping the order of events."""
	start = datetime.combine(getdate(day), time(8, random.Random(doc_name).randint(0, 50)))
	o = frappe.get_doc("LIMS Order", doc_name)
	received = start + timedelta(minutes=35)
	frappe.db.set_value(
		"LIMS Order", doc_name, {"ordered_at": start, "received_at": received}, update_modified=False
	)
	for s in frappe.get_all("LIMS Sample", filters={"order": doc_name}, fields=["name", "status"]):
		frappe.db.set_value(
			"LIMS Sample",
			s.name,
			{
				"collected_at": start + timedelta(minutes=10),
				"received_at": received if s.status != "Awaiting Collection" else None,
			},
			update_modified=False,
		)
		frappe.db.sql(
			"update `tabLIMS Custody Event` set event_time = %s where parent = %s", (received, s.name)
		)
	last = received
	for r in frappe.get_all(
		"LIMS Result", filters={"order": doc_name}, fields=["name", "test", "status", "entered_at"]
	):
		hours = float(frappe.get_cached_value("LIMS Test", r.test, "tat_hours") or 4)
		took = timedelta(hours=hours * random.Random(r.name).uniform(0.3, 1.25))
		entered = received + took * 0.6
		authorised = received + took
		values = {"entered_at": entered, "verified_at": entered + took * 0.2}
		if r.status == "Authorised":
			values["authorised_at"] = authorised
			last = max(last, authorised)
		if frappe.db.get_value("LIMS Result", r.name, "critical_notified_at"):
			values["critical_notified_at"] = entered + timedelta(minutes=12)
		frappe.db.set_value("LIMS Result", r.name, values, update_modified=False)
	if o.status == "Reported":
		frappe.db.set_value("LIMS Order", doc_name, "reported_at", last, update_modified=False)
	samples.refresh_order(doc_name)


def history(rng, people) -> int:
	count = 0
	for back in range(10, 0, -1):
		day = add_days(nowdate(), -back)
		if getdate(day).weekday() == 6:
			continue
		for i in range(rng.randint(3, 5)):
			tests = rng.sample([t[0] for t in TESTS], rng.randint(1, 3))
			doc = order(
				rng,
				rng.choice(people),
				tests,
				rng.choice(["Routine", "Routine", "Routine", "Urgent", "STAT"]),
			)
			work(
				rng,
				doc,
				critical=(back == 4 and i == 0 and "RFT" in tests),
				reject_first=(back == 6 and i == 1),
			)
			backdate(doc.name, day)
			count += 1
	# make sure the demo has a critical value with its call record
	doc = order(rng, people[3], ["RFT"], "STAT")
	work(rng, doc, critical=True)
	backdate(doc.name, add_days(nowdate(), -2))
	return count + 1


def today_work(rng, people) -> int:
	stages = [
		("Collected", ["CBC"]),
		("Received", ["LIPID", "FBS"]),
		("Entered", ["RFT"]),
		("Entered", ["CBC", "CRP"]),
		("Verified", ["LIPID"]),
		("Verified", ["URINE"]),
	]
	for stage, tests in stages:
		doc = order(rng, rng.choice(people), tests)
		work(rng, doc, stop=stage)
	order(rng, people[0], ["CBC", "RFT"], "STAT")  # just ordered, awaiting collection
	wl = frappe.get_doc(
		{
			"doctype": "LIMS Worklist",
			"department": "Clinical Chemistry",
			"instrument": "Cobas c311",
			"worklist_date": nowdate(),
		}
	)
	from lab_lims.utils import quality as q

	q.build_worklist(wl)
	wl.insert(ignore_permissions=True)
	return len(stages) + 1
