# -*- coding: utf-8 -*-

from datetime import datetime

from odoo import api, fields, models


class HrContract(models.Model):
    _inherit = 'hr.contract'

    struct_id = fields.Many2one('hr.payroll.structure', string='Salary Structure')
    isr_table = fields.Many2one(
        'isr.table.type', 'Tipo de Pago', required=True,
        help='Utilizado para calculo de ISR',
    )
    vacaciones = fields.Integer('Vacation Days', required=True)
    prima_v = fields.Float('Prima Vacacional %', required=True)
    aguinaldo = fields.Integer('Dias de Aguinaldo', required=True)
    tipo_regimen = fields.Many2one(
        'regimen.employee', 'Tipo de Regimen', required=True,
    )
    riesgo_puesto = fields.Many2one('since.risk', 'Since risk')
    integrated_wage = fields.Float(
        compute='_compute_integrated_wage', store=True,
        help='Utilizado para calculo de cuotas IMSS',
    )
    daily_wage = fields.Float(compute='_compute_wages', store=True)
    hourly_wage = fields.Float(compute='_compute_wages', store=True)
    infonavit_loan_amount = fields.Float(
        compute='_compute_infonavit_loan_amount', store=True,
        help='Daily amount to discount employee because of infonavit loan',
    )
    working_hours = fields.Many2one(
        'resource.calendar', 'Working Schedule',
    )
    worked_days_on_year = fields.Integer(
        compute='_compute_days_on_year',
        help='Helper field to compute days worked on current year for use'
        'in Christmas box calculations',
    )
    days_on_year = fields.Integer(
        compute='_compute_days_on_year',
        help='Helper field to compute days for current year for use'
        'in Christmas box calculations',
    )
    contract_type = fields.Selection([
        ('01', 'Contrato de trabajo por tiempo indeterminado'),
        ('02', 'Contrato de trabajo para obra determinada'),
        ('03', 'Contrato de trabajo por tiempo determinado'),
        ('04', 'Contrato de trabajo por temporada'),
        ('05', 'Contrato de trabajo sujeto a prueba'),
        ('06', 'Contrato de trabajo con capacitación inicial'),
        ('07', 'Modalidad de contratación por pago de hora laborada'),
        ('08', 'Modalidad de trabajo por comisión laboral'),
        ('09', 'Modalidades de contratación donde no existe relación de trabajo'),
        ('10', 'Jubilación, pensión, retiro.'),
        ('99', 'Otro contrato')], string='Tipo de contrato', default='01')
    
    @api.depends('wage', 'isr_table', 'working_hours')
    def _compute_wages(self):
        worked_days = self.isr_table.number_of_days
        working_hours = self.working_hours.hours_day
        try:
            self.daily_wage = self.wage / worked_days
            self.hourly_wage = self.daily_wage / working_hours
        except ZeroDivisionError:
            pass

    
    @api.depends('wage', 'vacaciones', 'prima_v', 'aguinaldo')
    def _compute_integrated_wage(self):
        factor = (365 + self.aguinaldo + self.vacaciones * self.prima_v) / 365
        try:
            daily_wage = self.wage / self.isr_table.number_of_days
        except ZeroDivisionError:
            daily_wage = 0
        self.integrated_wage = daily_wage * factor

    
    @api.depends('integrated_wage', 'employee_id')
    def _compute_infonavit_loan_amount(self):
        amount = 0
        for contract in self:
            if contract.employee_id.infonavit_loan_type == 'fixed':
                # Fixed amount is deduction per month. For calculate the daily
                # deduction we divide between 30.4 (standard days per month)
                amount = contract.employee_id.infonavit_loan_qty / 30.4
            elif contract.employee_id.infonavit_loan_type == 'percent':
                # When percent amount, simply multiply Base Wage (Integrated Wage)
                # per percentage indicated on field
                amount = contract.integrated_wage * contract.employee_id.infonavit_loan_qty
            elif contract.employee_id.infonavit_loan_type == 'smvdf':
                # For this we need to get current Minimal Wage first
                min_wage = self.env['hr.payroll'].search(
                    [('date_start', '<=', contract.date_from)], limit=1,
                    order='date_start desc',
                ).smgvdf
                # Then multiply the wage per qty on employee loan and divide
                # between 30.4 (standard days per month)
                amount = min_wage * contract.employee_id.infonavit_loan_qty / 30.4
            contract.infonavit_loan_amount = amount

    
    def _compute_days_on_year(self):
        first = datetime(datetime.today().year, 1, 1)
        last = datetime(datetime.today().year, 12, 31)
        begin = datetime.strptime(self.date_start, '%Y-%m-%d')
        # If contracts begins on past years, begin becomes first day
        # for this year
        if first > begin:
            begin = first

        if not self.date_end:
            end = last
        else:
            end = datetime.strptime(self.date_end, '%Y-%m-%d')

        self.worked_days_on_year = (end - begin).days + 1
        self.days_on_year = (last - first).days + 1

class HrContractType(models.Model):
    _inherit = 'hr.contract.type'

    code = fields.Char(help='Code that will be used in the CFDI generation')
