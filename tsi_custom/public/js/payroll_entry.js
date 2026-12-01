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
	let text, color;
	if (state && !frm.is_new() && TSI_PAYROLL_NEXT[state]) {
		const [role, todo] = TSI_PAYROLL_NEXT[state];
		const mine = frappe.user.has_role(role);
		color = mine ? "orange" : "blue";
		text =
			`<b>${__(state)}</b> &ndash; ${__("Waiting for")} <b>${__(role)}</b>: ${__(todo)}` +
			(mine ? ` <b>(${__("your turn")})</b>` : "");
	} else if (state && !frm.is_new() && TSI_PAYROLL_END[state]) {
		color = state === "Approved" ? "green" : "blue";
		text = `<b>${__(state)}</b> &ndash; ${__(TSI_PAYROLL_END[state])}`;
	}

	// One banner at the top, shown on every tab, in place of the standard
	// "This form is not editable due to a Workflow." It is a single block that is updated, never added again,
	// so refreshes and workflow actions cannot show it twice.
	const render = () => {
		const $box = frm.layout.message;
		const standard = __("This form is not editable due to a Workflow.");
		$box.find(".form-message").filter((i, el) => el.textContent.trim() === standard).remove();

		let $el = $box.find(".tsi-payroll-next");
		$el.slice(1).remove();
		if (!text) {
			$el.remove();
			if (!$box.find(".form-message").length) $box.addClass("hidden");
			return;
		}
		if (!$el.length) $el = $('<div class="tsi-payroll-next"></div>').appendTo($box);
		$el.first().attr("class", `form-message tsi-payroll-next ${color}`).html(`<div>${text}</div>`);
		$box.removeClass("hidden");
	};
	render();
	// frappe can add its standard banner after this refresh
	frappe.after_ajax(render);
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
