"""Reference ranges, flags and checks with no Frappe imports."""

from datetime import date

FLAG_TEXT = {
	"LL": "Critically low",
	"L": "Low",
	"N": "",
	"H": "High",
	"HH": "Critically high",
	"A": "Abnormal",
}


def age_years(dob: date | None, on: date) -> float | None:
	if not dob:
		return None
	return round((on - dob).days / 365.25, 3)


def pick(ranges: list[dict], sex: str | None, age: float | None) -> dict | None:
	"""The most specific range [{"sex": Any/Male/Female, "age_from", "age_to", ...}] for the subject: a matching
	sex beats Any, then the narrowest age band."""
	best, best_key = None, None
	for r in ranges:
		rs = r.get("sex") or "Any"
		if rs not in ("Any", sex):
			continue
		lo = float(r.get("age_from") or 0)
		hi = float(r.get("age_to") or 0) or 200.0
		if age is not None and not (lo <= age < hi):
			continue
		if age is None and (lo or hi < 200):
			continue
		key = (0 if rs == sex else 1, hi - lo)
		if best_key is None or key < best_key:
			best, best_key = r, key
	return best


def as_number(value) -> float | None:
	"""A result as a number; '<0.5' and '>100' count as their limit."""
	if value is None or value == "":
		return None
	if isinstance(value, int | float):
		return float(value)
	text = str(value).strip().replace(",", "")
	if text[:1] in "<>":
		text = text[1:].lstrip("=")
	try:
		return float(text)
	except ValueError:
		return None


def flag(value, rng: dict | None, result_type: str = "Numeric") -> str:
	if not rng or value in (None, ""):
		return ""
	if result_type in ("Text", "Option"):
		normal = [x.strip().lower() for x in (rng.get("normal_text") or "").split(",") if x.strip()]
		if not normal:
			return ""
		return "N" if str(value).strip().lower() in normal else "A"
	v = as_number(value)
	if v is None:
		return ""
	cl, ch = rng.get("critical_low"), rng.get("critical_high")
	lo, hi = rng.get("low"), rng.get("high")
	if cl not in (None, "") and v < float(cl):
		return "LL"
	if ch not in (None, "") and v > float(ch):
		return "HH"
	if lo not in (None, "") and v < float(lo):
		return "L"
	if hi not in (None, "") and v > float(hi):
		return "H"
	return "N"


def critical(f: str) -> bool:
	return f in ("LL", "HH")


def range_text(rng: dict | None, unit: str = "") -> str:
	if not rng:
		return ""
	if rng.get("normal_text"):
		return rng["normal_text"]
	lo, hi = rng.get("low"), rng.get("high")
	has_lo, has_hi = lo not in (None, ""), hi not in (None, "")
	if has_lo and has_hi:
		text = f"{fmt(lo)} - {fmt(hi)}"
	elif has_hi:
		text = f"< {fmt(hi)}"
	elif has_lo:
		text = f"> {fmt(lo)}"
	else:
		return ""
	return f"{text} {unit}".strip()


def fmt(v) -> str:
	f = float(v)
	return str(int(f)) if f == int(f) else f"{f:g}"


def round_result(value, decimals: int):
	v = as_number(value)
	if v is None or (isinstance(value, str) and value.strip()[:1] in "<>"):
		return value
	return round(v, decimals) if decimals else round(v)


def delta(current, previous, limit_pct: float) -> float | None:
	"""Percent change from the subject's previous result when it is more than the analyte's limit, else None."""
	c, p = as_number(current), as_number(previous)
	if c is None or p in (None, 0) or not limit_pct:
		return None
	change = round(100 * (c - p) / abs(p), 1)
	return change if abs(change) > limit_pct else None


def below_detection(value, lod) -> bool:
	v = as_number(value)
	return v is not None and lod not in (None, "", 0) and v < float(lod)
