// Payroll Entry
// 1. "Submit Salary Slip" only for a Payroll Approver, and only once the Payroll Reviewer has approved
//    (state "Pending Approval"). The server refuses it as well -- see overrides/payroll_entry.py.
// 2. The blue banner at the top says who does what next, instead of only "not editable due to a Workflow".

// state -> [who acts next, what they do]
const TSI_PAYROLL_NEXT = {
	Draft: ["Payroll Initiator", "Submit."],
	"Pending Review": [
		"Payroll Reviewer",
		"Check the draft slips in the Salary Register report (Document Status = Draft), then Approve Review or Reject.",
	],
	"Pending Approval": ["Payroll Approver", "Click Submit Salary Slip."],
	Rejected: ["Payroll Initiator", "Cancel this entry and create a new Payroll Entry."],
};
const TSI_PAYROLL_END = { Approved: "Done. The Salary Slips are submitted.", Cancelled: "Cancelled." };

function tsi_payroll_next_step(frm) {
	const state = frm.doc.workflow_state;
	if (!state || frm.is_new()) return;

	let text, color;
	if (TSI_PAYROLL_NEXT[state]) {
		const [role, todo] = TSI_PAYROLL_NEXT[state];
		const mine = frappe.user.has_role(role);
		color = mine ? "orange" : "blue";
		text =
			`<b>${__(state)}</b> &ndash; ${__("Waiting for")} <b>${__(role)}</b>: ${__(todo)}` +
			(mine ? ` <b>(${__("your turn")})</b>` : "");
	} else if (TSI_PAYROLL_END[state]) {
		color = state === "Approved" ? "green" : "blue";
		text = `<b>${__(state)}</b> &ndash; ${__(TSI_PAYROLL_END[state])}`;
	} else {
		return;
	}

	// replaces the standard "This form is not editable due to a Workflow." banner (shown on every tab)
	frm.layout.show_message(`<div>${text}</div>`, color, true);
}

frappe.ui.form.on("Payroll Entry", {
	refresh(frm) {
		const has_workflow =
			frm.doc.workflow_state !== undefined &&
			frappe.workflow &&
			frappe.workflow.workflows &&
			frappe.workflow.workflows["Payroll Entry"];
		if (!has_workflow) return;

		tsi_payroll_next_step(frm);

		const allowed =
			frm.doc.workflow_state === "Pending Approval" && frappe.user.has_role("Payroll Approver");
		if (!allowed) frm.remove_custom_button(__("Submit Salary Slip"));
	},
});
