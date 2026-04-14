# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError

class MoveDistributionLine(models.Model):
    _inherit = 'move.distribution.line'

    due_date_invoice = fields.Date(string='Invoice Due Date', readonly=True)
    ref = fields.Char('Referencia')
    
    @api.onchange('concilie')
    def onchange_concilie(self):
        print("************ onchange concilie nc_multiple_upgrade ***********")
        for line in self:
            if line.concilie:
                if line.amount_to_pay < line.nc_id.residual_amount:
                    if line.amount_to_pay > line.nc_id.residual_amount:
                        if line.nc_id.residual_amount > 0:
                            line.amount_to_pay = line.nc_id.residual_amount
                        else:
                            line.amount_to_pay = 0
                    else:
                        line.amount_to_pay = line.residual
                else:
                    line.amount_to_pay = line.residual
            else:
                line.nc_id.residual_amount += line.amount_to_pay
                line.amount_to_pay = 0

    @api.onchange('amount_to_pay')
    def onchange_amount_to_pay(self):
        for line in self:
            if line.amount_to_pay > line.residual:
                if line.residual > line.nc_id.residual_amount:
                    line.amount_to_pay = line.nc_id.residual_amount
                else:
                    line.amount_to_pay = line.residual

            if line.amount_to_pay > line.nc_id.residual_amount:
                if line.nc_id.residual_amount > 0:
                    line.amount_to_pay = line.nc_id.residual_amount
                else:
                    line.amount_to_pay = 0
                    
            elif line.amount_to_pay <= line.residual:
                if line.amount_to_pay > line.nc_id.residual_amount:
                    line.amount_to_pay = line.nc_id.residual_amount

