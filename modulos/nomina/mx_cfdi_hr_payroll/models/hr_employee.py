# -*- coding: utf-8 -*-

import re

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    work_number = fields.Char(
        'ID Empleado', required=True, size=15,
    )
    vat = fields.Char(string='RFC', required=True)
    curp = fields.Char('CURP', required=True)
    address_fiscal_id = fields.Many2one(
        'res.partner', string='Dirección fiscal', required=True,
    )
    syndicated = fields.Boolean(string="Sindicalizado",
        help='Helper field to indicate if employee is syndicated or not',
    )
    # Other employee benefits
    infonavit_loan_type = fields.Selection([
        ('none', 'Ninguno'),
        ('percent', 'Porcentaje'),
        ('fixed', 'Cantidad fija'), 
        ('smvdf', 'Veces el salario minimo')],
        string='Infonavit',
        default='none',
        help='Select the Infonavit loan that employee is currently paying.'
        'The amount will be deducted from paysilp automatically according'
        'with loan type you selected on this field\n'
        'Use none for employees with no active infonavit loan to pay.',
    )
    infonavit_loan_qty = fields.Float(
        string='Monto',
        help='For loan percent the decimal percent amount.\n'
        'For Minimal Wage the qty of Minimal Wage',
    )
    infonavit_loan_amount = fields.Float(
        help='Amount per day to deduct when employee have an active credit',
    )

    @api.constrains('work_number')
    def _check_work_number(self):
        pattern = re.compile(
            '([A-Z]|[a-z]|[0-9]|Ñ|ñ|!|"|%|&|\'|´|-|:|;|>|=|<|@|_|,|{|}|`|~|á'
            '|é|í|ó|ú|Á|É|Í|Ó|Ú|ü|Ü){1,15}',
        )
        wrong = self.mapped(
            lambda r: not bool(pattern.match(r.work_number)),
        )
        if any(wrong):
            raise ValidationError(
                _('Invalid Employee Number'),
            )
        return

    @api.constrains('ssnid')
    def _check_medical_insurance(self):
        pattern = re.compile('[0-9]{1,15}')
        wrong = self.mapped(
            lambda r: not bool(pattern.match(r.work_number)),
        )
        if any(wrong):
            raise ValidationError(
                _('Invalid Social Security Number'),
            )
        return

    @api.onchange('address_fiscal_id')
    def onchange_fiscal_address(self):
        if self.address_fiscal_id:
            self.address_home_id = self.address_fiscal_id.id
            if self.address_fiscal_id.vat:
                self.vat = self.address_fiscal_id.vat

            if self.address_fiscal_id.mx_cfdi_curp:
                self.curp = self.address_fiscal_id.mx_cfdi_curp

            if self.address_fiscal_id.country_id:
                self.country_id =  self.address_fiscal_id.country_id.id

    @api.onchange('work_number')
    def onchange_work_number(self):
        work_number = self.env['hr.employee'].sudo().search([], order="work_number desc", limit=1)
        if work_number:
            work_number = int(work_number.work_number) + 1

        else:
            work_number = 1
            
        self.work_number = work_number
