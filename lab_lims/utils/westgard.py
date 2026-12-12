"""Quality control with no Frappe imports: z-scores, Westgard rules and run statistics."""

from math import sqrt

REJECT_RULES = ("1-3s", "2-2s", "R-4s", "4-1s", "10x")


def z(value: float, mean: float, sd: float) -> float:
	return round((value - mean) / sd, 3) if sd else 0.0


def rules(zs: list[float]) -> list[str]:
	"""Violations for the newest value given the run of z-scores, oldest first."""
	if not zs:
		return []
	out = []
	last = zs[-1]
	if abs(last) > 3:
		out.append("1-3s")
	elif abs(last) > 2:
		out.append("1-2s")
	if len(zs) >= 2:
		a, b = zs[-2], zs[-1]
		if (a > 2 and b > 2) or (a < -2 and b < -2):
			out.append("2-2s")
		if (a > 2 and b < -2) or (a < -2 and b > 2):
			out.append("R-4s")
	if len(zs) >= 4:
		w = zs[-4:]
		if all(x > 1 for x in w) or all(x < -1 for x in w):
			out.append("4-1s")
	if len(zs) >= 10:
		w = zs[-10:]
		if all(x > 0 for x in w) or all(x < 0 for x in w):
			out.append("10x")
	return out


def status(violations: list[str]) -> str:
	if any(v in REJECT_RULES for v in violations):
		return "Rejected"
	if violations:
		return "Warning"
	return "Accepted"


def stats(values: list[float]) -> dict:
	n = len(values)
	if not n:
		return {"n": 0, "mean": None, "sd": None, "cv": None}
	mean = sum(values) / n
	sd = sqrt(sum((v - mean) ** 2 for v in values) / (n - 1)) if n > 1 else 0.0
	return {
		"n": n,
		"mean": round(mean, 4),
		"sd": round(sd, 4),
		"cv": round(100 * sd / mean, 2) if mean else None,
	}


def bias(mean: float | None, target: float) -> float | None:
	return round(100 * (mean - target) / target, 2) if mean is not None and target else None
