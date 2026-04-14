# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError

class MoveDistributionLine(models.Model):
    _name = 'move.distribution.line'
    _description = 'Move distribution line'

    #distribution_id = fields.Many2one('payment.distribution', 'Distribution Wizard')

    amount_to_pay = fields.Monetary(string='Monto', required=True, default=0.0, store=True)
    date_invoice = fields.Date(string='Fecha', readonly=True)
    invoice_total = fields.Monetary(string='Total', readonly=True)
    residual = fields.Monetary(string='Saldo', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Contacto', readonly=True)
    nc_id = fields.Many2one('account.move', string="Nota de credito")
    invoice_id = fields.Many2one('account.move', string="Factura")
    nc_num = fields.Char(string='Número NC')
    invoice_num = fields.Char(string='Número factura')
    currency_id = fields.Many2one('res.currency', string="Moneda", readonly=True)
    concilie = fields.Boolean(string="Saldar")
    #payment_form = fields.Many2one(related='invoice_id.mx_cfdi_payment_method_id', readonly=True)

    # @api.onchange('concilie')
    # def onchange_concilie(self):
    #     for line in self:
    #         if line.concilie:
    #             line.amount_to_pay = line.residual
    #         else:
    #             line.amount_to_pay = 0

    @api.onchange('concilie')
    def onchange_concilie(self):
        if self.concilie:
            self.amount_to_pay = self.invoice_id.amount_residual
        else:
            self.amount_to_pay = 0.0

