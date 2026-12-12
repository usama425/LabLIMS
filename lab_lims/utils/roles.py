"""LabLIMS roles and the checks every endpoint makes."""

import frappe
from frappe import _

MANAGER = "LIMS Manager"
RECEPTION = "LIMS Receptionist"
TECH = "LIMS Technician"
PATHOLOGIST = "LIMS Pathologist"
STAFF = (MANAGER, RECEPTION, TECH, PATHOLOGIST)

# (role, desk access)
ROLES = [(MANAGER, 1), (RECEPTION, 1), (TECH, 1), (PATHOLOGIST, 1)]


def roles(user: str | None = None) -> set[str]:
	return set(frappe.get_roles(user or frappe.session.user))


def has_any(*wanted, user: str | None = None) -> bool:
	mine = roles(user)
	return "System Manager" in mine or bool(mine & set(wanted))


def require(*wanted) -> None:
	if not has_any(*wanted):
		frappe.throw(
			_("You need one of these roles: {0}.").format(", ".join(_(r) for r in wanted)),
			frappe.PermissionError,
		)


def require_reception() -> None:
	require(MANAGER, RECEPTION, TECH)


def require_tech() -> None:
	require(MANAGER, TECH, PATHOLOGIST)


def require_pathologist() -> None:
	require(MANAGER, PATHOLOGIST)


def require_manager() -> None:
	require(MANAGER)


def has_app_permission() -> bool:
	return has_any(*STAFF)
