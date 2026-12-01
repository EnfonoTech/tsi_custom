# Copyright (c) 2026, Enfono and contributors
# For license information, please see license.txt

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import getdate

from erpnext.setup.doctype.employee.test_employee import make_employee
from hrms.payroll.doctype.salary_slip.test_salary_slip import make_employee_salary_slip, setup_test

from tsi_custom.tsi.report.salary_structure_bank_report import salary_structure_bank_report as report


class TestSalaryStructureBankReport(FrappeTestCase):
	def setUp(self):
		setup_test()

	def test_missing_required_filters_throws(self):
		self.assertRaises(frappe.ValidationError, report.execute, {})
		self.assertRaises(frappe.ValidationError, report.execute, {"company": "_Test Company"})
		self.assertRaises(
			frappe.ValidationError,
			report.execute,
			{"company": "_Test Company", "salary_year": 2026},
		)

	def test_report_returns_one_row_per_employee_with_expected_values(self):
		emp_id = make_employee("test_bank_report@salary.com", company="_Test Company")
		frappe.db.set_value(
			"Employee", emp_id, {"bank_name": "Test Bank", "bank_ac_no": "1234567890"}
		)

		slip = make_employee_salary_slip(emp_id, "Monthly")
		slip.submit()

		start_date = getdate(slip.start_date)
		filters = {
			"company": "_Test Company",
			"salary_year": start_date.year,
			"salary_month": start_date.strftime("%B"),
		}

		columns, data, message, chart, report_summary = report.execute(filters)

		self.assertTrue(columns)

		matching_rows = [row for row in data if row["reference_number"] == emp_id]
		self.assertEqual(len(matching_rows), 1)

		row = matching_rows[0]
		self.assertEqual(row["bank_name"], "Test Bank")
		self.assertEqual(row["employee_account"], "1234567890")
		self.assertEqual(row["number_of_working_days"], slip.payment_days)
		self.assertEqual(row["deduction"], slip.total_deduction)
		self.assertEqual(row["net_salary"], slip.net_pay)

		records_summary = next(s for s in report_summary if s["label"] == "Number of Records")
		self.assertEqual(records_summary["value"], len(data))

		total_summary = next(s for s in report_summary if s["label"] == "Total Salaries")
		self.assertEqual(total_summary["value"], sum(r["net_salary"] for r in data))

	def test_employee_filter_excludes_other_employees(self):
		emp_id = make_employee("test_bank_report_other@salary.com", company="_Test Company")
		slip = make_employee_salary_slip(emp_id, "Monthly")
		slip.submit()

		start_date = getdate(slip.start_date)
		filters = {
			"company": "_Test Company",
			"salary_year": start_date.year,
			"salary_month": start_date.strftime("%B"),
			"employee": "some-other-employee-that-does-not-exist",
		}

		_, data, _, _, _ = report.execute(filters)
		self.assertEqual(data, [])
