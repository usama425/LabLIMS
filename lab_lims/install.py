"""Install LabLIMS: roles, common departments and specimen types, and ERPNext fields when ERPNext is there."""

import frappe
from frappe import _

from lab_lims.utils import erpnext
from lab_lims.utils.roles import ROLES
from lab_lims.utils.settings import clear_cache

DEPARTMENTS = [
	("Haematology", "HAEM"),
	("Clinical Chemistry", "CHEM"),
	("Immunology", "IMM"),
	("Microbiology", "MICRO"),
	("Urinalysis", "URINE"),
]
SPECIMENS = [
	("Whole Blood EDTA", "EDTA tube", "Lavender", 3, 24, "Refrigerated"),
	("Serum", "Plain tube with gel", "Gold", 5, 48, "Refrigerated"),
	("Plasma Fluoride", "Fluoride oxalate tube", "Grey", 2, 24, "Refrigerated"),
	("Citrate Plasma", "Citrate tube", "Light Blue", 2.7, 4, "Room Temperature"),
	("Urine", "Sterile container", "Sterile", 20, 2, "Refrigerated"),
	("Swab", "Transport swab", "Other", 0, 48, "Room Temperature"),
]


def after_install():
	create_roles()
	create_defaults()
	erpnext.sync_custom_fields()
	frappe.db.commit()
	print(_("LabLIMS installed."))


def after_migrate():
	create_roles()
	erpnext.sync_custom_fields()


def before_uninstall():
	pass


def before_tests():
	frappe.clear_cache()
	after_install()


def create_roles():
	for role, desk_access in ROLES:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)
	clear_cache()


def create_defaults():
	for name, code in DEPARTMENTS:
		if not frappe.db.exists("LIMS Department", name):
			frappe.get_doc({"doctype": "LIMS Department", "department_name": name, "code": code}).insert(
				ignore_permissions=True
			)
	for name, container, colour, volume, hours, storage in SPECIMENS:
		if not frappe.db.exists("LIMS Specimen Type", name):
			frappe.get_doc(
				{
					"doctype": "LIMS Specimen Type",
					"specimen_name": name,
					"container": container,
					"container_colour": colour,
					"volume_ml": volume,
					"stability_hours": hours,
					"storage": storage,
				}
			).insert(ignore_permissions=True)
