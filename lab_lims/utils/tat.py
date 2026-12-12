"""Turnaround times with no Frappe imports."""

from datetime import datetime, timedelta

PRIORITY_FACTOR = {"Routine": 1.0, "Urgent": 0.5, "STAT": 0.25}


def due(received: datetime, hours: float, priority: str = "Routine", stat_cap_hours: float = 1.0) -> datetime:
	h = hours * PRIORITY_FACTOR.get(priority, 1.0)
	if priority == "STAT":
		h = min(h, stat_cap_hours)
	return received + timedelta(hours=h)


def state(
	due_at: datetime | None,
	now: datetime,
	done_at: datetime | None = None,
	warn_fraction: float = 0.8,
	received: datetime | None = None,
) -> str:
	if not due_at:
		return ""
	if done_at:
		return "On Time" if done_at <= due_at else "Late"
	if now > due_at:
		return "Late"
	if received and (now - received) >= (due_at - received) * warn_fraction:
		return "At Risk"
	return "On Time"


def minutes(start: datetime, end: datetime) -> int:
	return int((end - start).total_seconds() // 60)


def percentile(values: list[float], pct: float) -> float | None:
	"""Linear-interpolated percentile (pct 0-100)."""
	if not values:
		return None
	s = sorted(values)
	k = (len(s) - 1) * pct / 100
	f = int(k)
	c = min(f + 1, len(s) - 1)
	return round(s[f] + (s[c] - s[f]) * (k - f), 1)


def stable(collected: datetime | None, at: datetime, stability_hours: float) -> bool:
	"""A specimen tested after its stability window gives unreliable results."""
	return not collected or not stability_hours or at <= collected + timedelta(hours=stability_hours)
