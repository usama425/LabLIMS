"""Accession (sample) numbers with no Frappe imports: prefix, date, running number and a Luhn check digit."""

from datetime import date


def luhn_digit(digits: str) -> int:
	total = 0
	for i, ch in enumerate(reversed(digits)):
		d = int(ch)
		if i % 2 == 0:
			d *= 2
			if d > 9:
				d -= 9
		total += d
	return (10 - total % 10) % 10


def make(prefix: str, day: date, serial: int, width: int = 4) -> str:
	body = f"{day:%y%m%d}{serial:0{width}d}"
	return f"{prefix}{body}{luhn_digit(body)}"


def valid(code: str, prefix: str) -> bool:
	code = clean(code)
	if not code.startswith(prefix.upper()):
		return False
	digits = code[len(prefix) :]
	return digits.isdigit() and len(digits) >= 2 and luhn_digit(digits[:-1]) == int(digits[-1])


def clean(scanned: str) -> str:
	return "".join((scanned or "").split()).upper()


def aliquot(parent: str, n: int) -> str:
	return f"{parent}-{n}"
