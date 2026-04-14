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

from odoo.addons import decimal_precision as dp

class AccountFiscalIsr(models.Model):
    _name = 'account.fiscal.isr'
    _description = 'Account Fiscal ISR'

    def _get_year(self):
        year_id = self.env['account.fiscal.year'].sudo().search([], order="id desc", limit=1)
        if year_id:
            return year_id.id
        else:
            return False
    
    name = fields.Char('Nombre', size=128)
    sequence = fields.Integer('Orden', default=5)
    limit_down = fields.Float('Limite inferior', digits='Account', required=True)
    limit_top = fields.Float('Limite superior', digits='Account', required=True)
    amount = fields.Float('Cuota fija', digits='Account', required=True)
    percent = fields.Float('(%) S/EXC. L.I', digits='Account', required=True, help="Porcentaje sobre excedente limite inferior")
    month = fields.Selection([
            ('1','Enero'),('2','Febrero'),('3','Marzo'),('4','Abril'),
            ('5','Mayo'),('6','Junio'),('7','Julio'),('8','Agosto'),
            ('9','Septiembre'),('10','Octubre'),('11','Noviembre'),('12','Diciembre')], string="Mes", default=str(int(date.today().month)))
    year_id = fields.Many2one('account.fiscal.year', string="Año", default=_get_year)
    
