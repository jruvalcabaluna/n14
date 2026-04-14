# -*- coding: utf-8 -*-

from odoo import fields, models
from odoo.addons import decimal_precision as dp


class HrPayslipLine(models.Model):
    _inherit = 'hr.payslip.line'

    taxable_amount = fields.Float(digits='Payroll')#dp.get_precision('Payroll')
