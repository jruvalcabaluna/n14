# -*- coding: utf-8 -*-

from odoo import fields, models


class AccountJournal(models.Model):
    _inherit = 'account.journal'

    mx_cfdi_payment_method_id = fields.Many2one(
        comodel_name='mx_cfdi.payment.method',
        string="Payment Way",
        help="Indicates the way the payment was/will be received, where the options could be: "
             "Cash, Nominal Check, Credit Card, etc.")
