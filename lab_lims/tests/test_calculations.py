"""Pure tests for accession numbers, ranges, flags, formulas, Westgard rules and turnaround (no database needed).

Run with: bench --site <site> run-tests --app lab_lims --module lab_lims.tests.test_calculations
"""

import unittest
from datetime import date, datetime, timedelta

from lab_lims.utils import accession, barcode, formula, ranges, tat, westgard

GLU = [
	{
		"sex": "Any",
		"age_from": 0,
		"age_to": 0,
		"low": 70,
		"high": 99,
		"critical_low": 40,
		"critical_high": 400,
	},
	{"sex": "Any", "age_from": 0, "age_to": 1, "low": 40, "high": 90},
]
HB = [
	{"sex": "Male", "low": 13.5, "high": 17.5},
	{"sex": "Female", "low": 12, "high": 15.5},
	{"sex": "Any", "low": 12, "high": 17.5},
]


class TestAccession(unittest.TestCase):
	def test_luhn(self):
		self.assertEqual(accession.luhn_digit("7992739871"), 3)  # the classic Luhn example
		code = accession.make("L", date(2026, 12, 12), 42)
		self.assertEqual(code[:11], "L2612120042")
		self.assertTrue(accession.valid(code, "L"))
		bad = code[:-1] + str((int(code[-1]) + 1) % 10)
		self.assertFalse(accession.valid(bad, "L"))
		self.assertFalse(accession.valid("X" + code[1:], "L"))
		self.assertEqual(accession.clean(" l2612 12 "), "L261212")
		self.assertEqual(accession.aliquot(code, 2), code + "-2")
		self.assertEqual(barcode.codes("L1")[0], 104)


class TestRanges(unittest.TestCase):
	def test_pick(self):
		self.assertEqual(ranges.pick(HB, "Male", 40)["low"], 13.5)
		self.assertEqual(ranges.pick(HB, "Female", 40)["low"], 12)
		self.assertEqual(ranges.pick(HB, None, 40)["sex"], "Any")
		self.assertEqual(ranges.pick(GLU, "Male", 0.5)["low"], 40)  # the narrow newborn band wins
		self.assertEqual(ranges.pick(GLU, "Male", 30)["low"], 70)
		self.assertEqual(ranges.age_years(date(2000, 1, 1), date(2026, 1, 1)), 26.001)

	def test_flags(self):
		adult = ranges.pick(GLU, "Male", 30)
		self.assertEqual([ranges.flag(v, adult) for v in (35, 60, 85, 120, 450)], ["LL", "L", "N", "H", "HH"])
		self.assertEqual(ranges.flag("<10", adult), "LL")
		self.assertEqual(ranges.flag("n/a", adult), "")
		self.assertEqual(ranges.flag("Negative", {"normal_text": "Negative, Nil"}, "Option"), "N")
		self.assertEqual(ranges.flag("Positive", {"normal_text": "Negative"}, "Option"), "A")
		self.assertTrue(ranges.critical("HH"))
		self.assertEqual(ranges.range_text(adult, "mg/dL"), "70 - 99 mg/dL")
		self.assertEqual(ranges.range_text({"high": 200}, "mg/dL"), "< 200 mg/dL")
		self.assertEqual(ranges.round_result("5.456", 2), 5.46)
		self.assertEqual(ranges.round_result("<0.5", 2), "<0.5")
		self.assertEqual(ranges.delta(150, 100, 30), 50.0)
		self.assertIsNone(ranges.delta(110, 100, 30))
		self.assertTrue(ranges.below_detection(0.1, 0.2))


class TestFormula(unittest.TestCase):
	def test_evaluate(self):
		ldl = "{CHOL} - {HDL} - {TG} / 5"
		self.assertEqual(formula.inputs(ldl), ["CHOL", "HDL", "TG"])
		self.assertEqual(formula.evaluate(ldl, {"CHOL": 200, "HDL": 50, "TG": 150}), 120.0)
		self.assertIsNone(formula.evaluate(ldl, {"CHOL": 200, "HDL": 50}))
		self.assertIsNone(formula.evaluate("{A} / {B}", {"A": 1, "B": 0}))
		self.assertAlmostEqual(formula.evaluate("sqrt({H} * {W} / 3600)", {"H": 180, "W": 80}), 2.0, places=2)
		for bad in ("__import__('os')", "{A}.real", "[1][0]", "2 ** 100"):
			with self.assertRaises((ValueError, SyntaxError)):
				formula.check(bad)

	def test_order(self):
		f = {"NONHDL": "{CHOL} - {HDL}", "RATIO": "{NONHDL} / {HDL}", "LDL": "{CHOL} - {HDL} - {TG} / 5"}
		order = formula.order(f)
		self.assertLess(order.index("NONHDL"), order.index("RATIO"))
		with self.assertRaises(ValueError):
			formula.order({"A": "{B}", "B": "{A}"})


class TestWestgard(unittest.TestCase):
	def test_rules(self):
		self.assertEqual(westgard.z(110, 100, 5), 2.0)
		self.assertEqual(westgard.rules([0.5]), [])
		self.assertEqual(westgard.rules([2.5]), ["1-2s"])
		self.assertEqual(westgard.rules([3.2]), ["1-3s"])
		self.assertIn("2-2s", westgard.rules([2.1, 2.4]))
		self.assertIn("R-4s", westgard.rules([2.1, -2.2]))
		self.assertIn("4-1s", westgard.rules([1.2, 1.5, 1.1, 1.3]))
		self.assertIn("10x", westgard.rules([0.2] * 10))
		self.assertEqual(westgard.status(["1-2s"]), "Warning")
		self.assertEqual(westgard.status(["1-2s", "2-2s"]), "Rejected")
		self.assertEqual(westgard.status([]), "Accepted")
		s = westgard.stats([98, 100, 102])
		self.assertEqual((s["n"], s["mean"], s["sd"], s["cv"]), (3, 100.0, 2.0, 2.0))
		self.assertEqual(westgard.bias(102, 100), 2.0)
		self.assertIsNone(westgard.stats([])["mean"])


class TestTAT(unittest.TestCase):
	def test_due_and_state(self):
		r = datetime(2026, 12, 12, 8)
		self.assertEqual(tat.due(r, 24), r + timedelta(hours=24))
		self.assertEqual(tat.due(r, 24, "Urgent"), r + timedelta(hours=12))
		self.assertEqual(tat.due(r, 24, "STAT"), r + timedelta(hours=1))
		d = r + timedelta(hours=10)
		self.assertEqual(tat.state(d, r + timedelta(hours=2), received=r), "On Time")
		self.assertEqual(tat.state(d, r + timedelta(hours=9), received=r), "At Risk")
		self.assertEqual(tat.state(d, r + timedelta(hours=11), received=r), "Late")
		self.assertEqual(tat.state(d, r + timedelta(hours=30), done_at=r + timedelta(hours=5)), "On Time")
		self.assertEqual(tat.minutes(r, r + timedelta(hours=1, minutes=30)), 90)
		self.assertEqual(tat.percentile([10, 20, 30, 40], 90), 37.0)
		self.assertIsNone(tat.percentile([], 50))
		self.assertTrue(tat.stable(r, r + timedelta(hours=5), 8))
		self.assertFalse(tat.stable(r, r + timedelta(hours=9), 8))


if __name__ == "__main__":
	unittest.main()
