# Copyright (c) 2026, Enfono and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import cint, flt, get_last_day, getdate

MONTH_NAME_TO_NUMBER = {
	"January": 1, "February": 2, "March": 3, "April": 4,
	"May": 5, "June": 6, "July": 7, "August": 8,
	"September": 9, "October": 10, "November": 11, "December": 12,
}
MONTH_NUMBER_TO_NAME = {v: k for k, v in MONTH_NAME_TO_NUMBER.items()}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	validate_filters(filters)

	columns = get_columns()
	data = get_data(filters)
	report_summary = get_report_summary(filters, data)

	return columns, data, None, None, report_summary


def validate_filters(filters):
	if not filters.get("company"):
		frappe.throw(_("Company is required"))
	if not filters.get("salary_year"):
		frappe.throw(_("Salary Year is required"))
	if not filters.get("salary_month"):
		frappe.throw(_("Salary Month is required"))
	if filters.get("salary_month") not in MONTH_NAME_TO_NUMBER:
		frappe.throw(_("Invalid Salary Month"))


def get_columns():
	return [
		{"label": _("Reference Number"), "fieldname": "reference_number", "fieldtype": "Link", "options": "Employee", "width": 140},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 180},
		{"label": _("Bank Name"), "fieldname": "bank_name", "fieldtype": "Data", "width": 140},
		{"label": _("Employee Account"), "fieldname": "employee_account", "fieldtype": "Data", "width": 160},
		{"label": _("Salary Frequency"), "fieldname": "salary_frequency", "fieldtype": "Data", "width": 120},
		{"label": _("Number of Working Days"), "fieldname": "number_of_working_days", "fieldtype": "Float", "precision": "2", "width": 150},
		{"label": _("Basic Salary"), "fieldname": "basic_salary", "fieldtype": "Currency", "width": 120},
		{"label": _("Deduction"), "fieldname": "deduction", "fieldtype": "Currency", "width": 120},
		{"label": _("Net Salary"), "fieldname": "net_salary", "fieldtype": "Currency", "width": 120},
	]


def get_period(filters):
	year = cint(filters.salary_year)
	month = MONTH_NAME_TO_NUMBER[filters.salary_month]
	from_date = getdate(f"{year}-{month:02d}-01")
	to_date = get_last_day(from_date)
	return from_date, to_date


def get_data(filters):
	from_date, to_date = get_period(filters)

	slip_filters = {
		"docstatus": 1,
		"company": filters.company,
		"start_date": ["between", [from_date, to_date]],
	}
	if filters.get("salary_structure"):
		slip_filters["salary_structure"] = filters.salary_structure
	if filters.get("employee"):
		slip_filters["employee"] = filters.employee
	if filters.get("department"):
		slip_filters["department"] = filters.department

	slips = frappe.get_all(
		"Salary Slip",
		filters=slip_filters,
		fields=[
			"name", "employee", "employee_name", "salary_structure",
			"payment_days", "total_deduction", "net_pay",
			"bank_name", "bank_account_no", "posting_date",
		],
		order_by="employee asc, posting_date desc",
	)

	# Each employee should appear only once — keep the most recent slip per employee.
	slips_by_employee = {}
	for slip in slips:
		slips_by_employee.setdefault(slip.employee, slip)
	slips = list(slips_by_employee.values())

	if not slips:
		return []

	slip_names = [s.name for s in slips]
	employee_names = [s.employee for s in slips]
	structure_names = list({s.salary_structure for s in slips if s.salary_structure})

	basic_by_slip = get_basic_salary_by_slip(slip_names)
	frequency_by_structure = get_payroll_frequency_by_structure(structure_names)
	employee_bank_details = get_employee_bank_details(employee_names)

	rows = []
	for slip in slips:
		emp_bank = employee_bank_details.get(slip.employee, {})
		rows.append({
			"reference_number": slip.employee,
			"employee_name": slip.employee_name,
			# Employee's own bank fields take precedence; the Salary Slip's
			# bank_name/bank_account_no are only a cached copy taken at slip
			# creation and can go stale if the employee's bank details change later.
			"bank_name": emp_bank.get("bank_name") or slip.bank_name,
			"employee_account": emp_bank.get("bank_ac_no") or slip.bank_account_no,
			"salary_frequency": frequency_by_structure.get(slip.salary_structure),
			"number_of_working_days": flt(slip.payment_days),
			"basic_salary": flt(basic_by_slip.get(slip.name)),
			"deduction": flt(slip.total_deduction),
			"net_salary": flt(slip.net_pay),
		})

	rows.sort(key=lambda r: r["employee_name"] or "")
	return rows


def get_basic_salary_by_slip(slip_names):
	# Different salary structures name the basic-pay component "Basic" or
	# "Basic Salary" — match both rather than hard-coding a single label.
	details = frappe.get_all(
		"Salary Detail",
		filters={
			"parent": ["in", slip_names],
			"parentfield": "earnings",
			"salary_component": ["in", ["Basic", "Basic Salary"]],
		},
		fields=["parent", "amount"],
	)
	return {d.parent: d.amount for d in details}


def get_payroll_frequency_by_structure(structure_names):
	if not structure_names:
		return {}
	structures = frappe.get_all(
		"Salary Structure",
		filters={"name": ["in", structure_names]},
		fields=["name", "payroll_frequency"],
	)
	return {s.name: s.payroll_frequency for s in structures}


def get_employee_bank_details(employee_names):
	employees = frappe.get_all(
		"Employee",
		filters={"name": ["in", employee_names]},
		fields=["name", "bank_name", "bank_ac_no"],
	)
	return {e.name: {"bank_name": e.bank_name, "bank_ac_no": e.bank_ac_no} for e in employees}


def get_company_bank_account(company):
	accounts = frappe.get_all(
		"Bank Account",
		filters={"company": company, "is_company_account": 1},
		fields=["bank", "bank_account_no", "iban", "is_default"],
		order_by="is_default desc",
		limit_page_length=1,
	)
	if not accounts:
		return None, None

	account = accounts[0]
	# Bank is autonamed by its bank_name field, so the link value IS the short name.
	return account.bank, (account.bank_account_no or account.iban)


def get_report_summary(filters, data):
	payer_bank, payer_account = get_company_bank_account(filters.company)
	total_salaries = sum(flt(row["net_salary"]) for row in data)

	return [
		{"label": _("Payer Bank Short Name"), "value": payer_bank or "", "datatype": "Data"},
		{"label": _("Payer Account Number"), "value": payer_account or "", "datatype": "Data"},
		{"label": _("Salary Year"), "value": filters.salary_year, "datatype": "Data"},
		{"label": _("Salary Month"), "value": filters.salary_month, "datatype": "Data"},
		{"label": _("Total Salaries"), "value": total_salaries, "datatype": "Currency"},
		{"label": _("Number of Records"), "value": len(data), "datatype": "Int"},
		{"label": _("Payment Type"), "value": _("Salary"), "datatype": "Data"},
	]


@frappe.whitelist()
def download_bank_excel(filters=None):
	"""Export the report as an Excel file with the bank header block on top,
	matching the bank's upload template layout (report_summary cards are not
	included in Frappe's standard query-report export, only columns/data are)."""
	from frappe.utils.xlsxutils import make_xlsx

	if not frappe.has_permission("Salary Slip", "report"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)

	filters = frappe.parse_json(filters) if isinstance(filters, str) else frappe._dict(filters or {})
	validate_filters(filters)

	columns = get_columns()
	data = get_data(filters)
	payer_bank, payer_account = get_company_bank_account(filters.company)
	total_salaries = sum(flt(row["net_salary"]) for row in data)

	rows = [
		[_("Payer Bank Short Name"), payer_bank or ""],
		[_("Payer Account Number"), payer_account or ""],
		[_("Salary Year"), filters.salary_year],
		[_("Salary Month"), filters.salary_month],
		[_("Total Salaries"), total_salaries],
		[_("Number of Records"), len(data)],
		[_("Payment Type"), _("Salary")],
		[],
	]
	rows.append([col["label"] for col in columns])
	for row in data:
		rows.append([row.get(col["fieldname"], "") for col in columns])

	xlsx_file = make_xlsx(rows, "Salary Structure Bank Report")

	frappe.response["filename"] = f"Salary-Structure-Bank-Report-{filters.salary_month}-{filters.salary_year}.xlsx"
	frappe.response["filecontent"] = xlsx_file.getvalue()
	frappe.response["type"] = "binary"
