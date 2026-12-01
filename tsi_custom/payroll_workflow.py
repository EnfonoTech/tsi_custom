"""Permissions the Payroll Workflow roles need, set after every migrate (idempotent).

Role permissions are written through frappe's own helpers: they copy the standard permissions into Custom DocPerm
before adding to them, so nobody else loses a permission. The Salary Register report is opened to the Reviewer by
adding the roles to the report's existing list.
"""

import frappe
from frappe.permissions import add_permission, update_permission_property

PERMISSIONS = {
	"Payroll Entry": {
		"Payroll Initiator": ("read", "write", "create", "submit", "cancel", "report"),
		# Moving a submitted document to the next state is an "update after submit", which frappe allows only with the
		# write AND submit permissions. The workflow still limits who may do what in which state.
		"Payroll Reviewer": ("read", "write", "submit", "report"),
		"Payroll Approver": ("read", "write", "report"),
	},
	"Salary Slip": {
		"Payroll Reviewer": ("read", "report", "print", "export"),
		"Payroll Approver": ("read", "write", "submit", "report", "print"),
	},
}
REPORT = "Salary Register"
ROLES = ("Payroll Initiator", "Payroll Reviewer", "Payroll Approver")


def ensure_permissions():
	if not all(frappe.db.exists("Role", r) for r in ROLES):
		return
	for doctype, by_role in PERMISSIONS.items():
		for role, ptypes in by_role.items():
			for ptype in ptypes:
				add_permission(doctype, role, 0, ptype)
				update_permission_property(doctype, role, 0, ptype, 1)

	if frappe.db.exists("Report", REPORT):
		report = frappe.get_doc("Report", REPORT)
		existing = {r.role for r in report.roles}
		if not set(ROLES) <= existing:
			roles = sorted(existing | set(ROLES))
			if frappe.db.exists("Custom Role", {"report": REPORT}):
				custom = frappe.get_doc("Custom Role", {"report": REPORT})
				custom.set("roles", [])
			else:
				custom = frappe.new_doc("Custom Role")
				custom.report = REPORT
			for role in roles:
				custom.append("roles", {"role": role})
			custom.save(ignore_permissions=True)
