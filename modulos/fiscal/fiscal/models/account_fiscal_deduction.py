# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2013 Nubus ERP - http://www.nubuserp.com/
#    All Rights Reserved.
#    info Nubus ERP
############################################################################
#    Coded by: 
#             Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
############################################################################

import logging
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import time

from odoo import SUPERUSER_ID
from odoo import tools
from odoo import api, fields, models
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round

import odoo.addons.decimal_precision as dp

# ---------------------------------------------------------
# Account fiscal - Deducciones de Codigos Fiscales
# ---------------------------------------------------------

class AccountFiscalDeduction(models.Model):
    _name='account.fiscal.deduction'
    _description = 'Account Fiscal Deduction'
    
    name = fields.Char('Nombre', size=64, required=True)
    description = fields.Text('Notas')
    date = fields.Date('Fecha', default=fields.Date.today)
    amount = fields.Float('Monto', digits='Account', default=0.0)
    category_id = fields.Many2one('account.fiscal.category','Rubro fiscal', index=True)
    period_id = fields.Date('Fecha', default=fields.Date.today)#fields.Many2one('account.period', 'Periodo de registro')
    fiscalyear_id = fields.Date('Fecha', default=fields.Date.today)#fields.Many2one(related='period_id.fiscalyear_id', relation='account.fiscalyear', string='Ejercicio Fiscal', store=True, readonly=True)
    invoice_id = fields.Many2one('account.move', 'Factura')
    payment_id = fields.Many2one('account.payment', 'Pago', ondelete="cascade")
    type = fields.Selection([
                        ('sale','Ventas'),
                        ('purchase','Compras')], 'Tipo', required=True, default='purchase')
        

AccountFiscalDeduction()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
