# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError

class PaymentDistributionLine(models.Model):
    _name = 'payment.distribution.line'
    _description = 'Payment Distribution Line'

    #distribution_id = fields.Many2one('payment.distribution', 'Distribution Wizard')

    amount_to_pay = fields.Monetary(string='Amount', required=True, default=0.0, store=True)
    date_invoice = fields.Date(string='Invoice Date', readonly=True)
    due_date_invoice = fields.Date(string='Invoice Due Date', readonly=True)
    ref = fields.Char('Referencia')
    invoice_total = fields.Monetary(string='Invoice Total', readonly=True)
    residual = fields.Monetary(string='Amount Due', readonly=True)
    partner_id = fields.Many2one('res.partner', string='Partner', readonly=True)
    payment_id = fields.Many2one('account.payment', string="Payment")
    invoice_id = fields.Many2one('account.move', string="Invoice")
    payment_num = fields.Char(string='Pago')
    invoice_num = fields.Char(string='Factura')
    currency_id = fields.Many2one('res.currency', string="Currency", readonly=True)
    concilie = fields.Boolean(string="Saldar")
    payment_form = fields.Many2one(related='invoice_id.mx_cfdi_payment_method_id', readonly=True)

    @api.onchange('concilie')
    def onchange_concilie(self):
        for line in self:
            if line.concilie:
                print('********** Distribution line residual *********************')
                print(line.payment_id.residual_amount)
                if line.amount_to_pay < line.payment_id.residual_amount:
                    if line.amount_to_pay > line.payment_id.residual_amount:
                        line.amount_to_pay = line.payment_id.residual_amount
                    else:
                        line.amount_to_pay = line.residual
                else:
                    line.amount_to_pay = line.residual
            else:
                line.amount_to_pay = 0

    @api.onchange('amount_to_pay')
    def onchange_amount_to_pay(self):
        for line in self:
            if line.amount_to_pay > line.residual:
                if line.amount_to_pay > line.payment_id.residual_amount:
                    line.amount_to_pay = line.payment_id.residual_amount
                else:
                    line.amount_to_pay = line.residual
            elif line.amount_to_pay <= line.residual:
                if line.amount_to_pay > line.payment_id.residual_amount:
                    line.amount_to_pay = line.payment_id.residual_amount
