"""Payroll Entry: the "Submit Salary Slip" action is an Approver's, and only after the Reviewer approved.

The Payroll Workflow cannot control that button: it is an action on an already submitted document, not the
document's own submit. The button is hidden in the browser (public/js/payroll_entry.js) and refused here, so
a direct call to the method cannot get around it. Where no workflow is active on Payroll Entry the standard
behaviour is left alone.
"""

import frappe
from frappe import _
from hrms.payroll.doctype.payroll_entry.payroll_entry import PayrollEntry

APPROVER_ROLE = "Payroll Approver"
READY_STATE = "Pending Approval"
DONE_STATE = "Approved"


def workflow_is_active() -> bool:
	return bool(frappe.db.exists("Workflow", {"document_type": "Payroll Entry", "is_active": 1}))


class TSIPayrollEntry(PayrollEntry):
	@frappe.whitelist()
	def submit_salary_slips(self):
		if workflow_is_active():
			if APPROVER_ROLE not in frappe.get_roles():
				frappe.throw(_("Only a {0} can submit the Salary Slips.").format(APPROVER_ROLE), frappe.PermissionError)
			if self.get("workflow_state") != READY_STATE:
				frappe.throw(
					_("The Salary Slips can be submitted only after the Payroll Reviewer has approved this payroll. It is now: {0}.").format(
						self.get("workflow_state") or _("not in review")
					)
				)
		super().submit_salary_slips()
		if workflow_is_active():
			# the slips are submitted (or queued) by the Approver: the payroll is complete
			self.db_set("workflow_state", DONE_STATE)
