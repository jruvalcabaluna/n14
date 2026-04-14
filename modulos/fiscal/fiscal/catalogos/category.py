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

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date

class AccountFiscalCategory(models.Model):
    _name = 'account.fiscal.category'
    _description = 'Account Fiscal Category'
    
    name = fields.Char('Nombre', size=64, required=True)
    code = fields.Char('Codigo', size=32, required=True)
    description = fields.Text('Descripcion')
    active = fields.Boolean('Activo', default=True)
    exclude_deduction = fields.Boolean('Excluir deducciones por flujo')
    exclude_cum_income = fields.Boolean('Excluir Ingresos Acumulados por flujo')
    account_ids = fields.Many2many('account.account', 'account_account_category_rel', 'category_id', 'account_id', string='Cuentas contables', help="Cuentas donde se aplica el rubro fiscal")    
    value = fields.Float('Valor', default=0.0)

    _sql_constraints = [
        ('code_unique', 'UNIQUE(code)', 'El codigo debe ser unico para cada rubro fiscal')
    ]
    
class AccountAccount(models.Model):
    _inherit='account.account'

    category_id = fields.Many2many('account.fiscal.category', 'account_fiscal_category_rel', 'account_id', 'category_id', string='Rubros Fiscales', help="Rubros fiscales de la cuenta")
    #user_type = fields.Many2one('account.account.type', 'Tipo de cuenta', domain=[('active','=',True)])
    #fields.Boolean(string='Allow Reconciliation', default=True,
    #    help="Check this box if this account allows invoices & payments matching of journal items.")
    
