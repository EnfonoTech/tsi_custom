// Copyright (c) 2026, Enfono and contributors
// For license information, please see license.txt

frappe.query_reports["Salary Structure Bank Report"] = {
	filters: [
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
			default: frappe.defaults.get_user_default("Company"),
			reqd: 1,
		},
		{
			fieldname: "salary_year",
			label: __("Salary Year"),
			fieldtype: "Int",
			default: new Date().getFullYear(),
			reqd: 1,
		},
		{
			fieldname: "salary_month",
			label: __("Salary Month"),
			fieldtype: "Select",
			options: [
				"January", "February", "March", "April", "May", "June",
				"July", "August", "September", "October", "November", "December",
			].join("\n"),
			default: frappe.datetime.str_to_obj(frappe.datetime.get_today()).toLocaleString("en-US", { month: "long" }),
			reqd: 1,
		},
		{
			fieldname: "salary_structure",
			label: __("Salary Structure"),
			fieldtype: "Link",
			options: "Salary Structure",
			get_query: function () {
				let company = frappe.query_report.get_filter_value("company");
				return company ? { filters: { company } } : {};
			},
		},
		{
			fieldname: "employee",
			label: __("Employee"),
			fieldtype: "Link",
			options: "Employee",
			get_query: function () {
				let company = frappe.query_report.get_filter_value("company");
				return company ? { filters: { company } } : {};
			},
		},
		{
			fieldname: "department",
			label: __("Department"),
			fieldtype: "Link",
			options: "Department",
			get_query: function () {
				let company = frappe.query_report.get_filter_value("company");
				return company ? { filters: { company } } : {};
			},
		},
	],

	onload: function (report) {
		report.page.add_inner_button(__("Download Bank Excel"), function () {
			let filters = report.get_values();
			if (!filters.company || !filters.salary_year || !filters.salary_month) {
				frappe.msgprint(__("Please set Company, Salary Year and Salary Month first"));
				return;
			}
			window.location.href = frappe.urllib.get_full_url(
				"/api/method/tsi_custom.tsi.report.salary_structure_bank_report.salary_structure_bank_report.download_bank_excel?"
				+ "filters=" + encodeURIComponent(JSON.stringify(filters))
			);
		});
	},
};
