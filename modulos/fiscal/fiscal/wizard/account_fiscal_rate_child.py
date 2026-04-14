# -*- encoding: utf-8 -*-
###########################################################################
#
#    Module Writen to OdooERP, Open Source Management Solution
#
#    Copyright (c) 2021 NubusERP - https://www.nubuserp.com/
#    All Rights Reserved.
#    info NubusERP
#
############################################################################
#
#    Coded by: 
#              Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
############################################################################
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################

from datetime import date
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class AccountFiscalRateChild(models.TransientModel):
    """Agregar indice fiscal"""

    _name = "account.fiscal.rate.child"
    _description = "Indice fiscal anidado"

    @api.model
    def _selection_target_model(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]

    def _get_period_default(self):
        for rate in self:
            rate.period = str(date.today().month)

    def _get_period(self, apply='current'):
        period = str(date.today().month)
        if apply == 'prev':
            period = str(date.today().month - 1)#relativedelta(months=1))
        return period

    def _get_fiscalyear(self, apply='current'):
        """
            Obtiene el ejercicio fiscal ya sea del año actual o anterior
        """
        fiscalyear = date.today().year
        if apply == 'prev':
            fiscalyear = date.today().year - 1#relativedelta(years=1)
        return fiscalyear

    def _get_month(self):
        m = 1
        months = []
        while m < 13:
            months.append({m, str(m)})
            m += 1 
        return months

    def _get_value_rate(self):
        """
            Calcula el valor del Indice fiscal
        """
        result = 0.0
        for child in self:
            if child.type_rate == 'inpc':
                if not child.inpc_id:
                    inpc_id = self.env['account.fiscal.inpc'].sudo().search([], order="id desc", limit=1)
                else:
                    inpc_id = child.inpc_id

                result = inpc_id.value
            
            if child.type_rate == 'val':
                result = child.value

            print("**************************** child result ************************")
            print(result)
            child.result = result

        #return result

    name = fields.Char(string='Nombre', size=64, required=True)
    
    code = fields.Char(string='Codigo', size=32)

    description = fields.Text(string='Descripción')

    parent_id = fields.Many2one('account.fiscal.rate', string='Codigo Padre', index=True)

    type_rate = fields.Selection([
        ('acf_period','Rubro Fiscal'), ('acf_cumulative','Rubro fiscal Acumulable'), ('code_period','Codigo Fiscal'), 
        ('code_cumulative','Codigo fiscal Acumulable'), ('frate','Indice Fiscal'), ('inpc','INPC'), ('asset','Activo Fijo'),
        ('utility','Perdida Fiscal'), ('per','No. Mes Periodo'), ('val','Valor')], default='val', string='Tipo indice', required=True)

    factor= fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division')], string='Factor', required=True, default='sum')

    base= fields.Selection([
                        ('debit','Debe'),
                        ('credit','Haber'),
                        ('dif','Debe - Haber'),
                        ('dif2','Haber - Debe')], string='Calculo base', required=True, default='debit')

    category_id = fields.Many2one('account.fiscal.category', string='Rubro fiscal', index=True)

    rate_id = fields.Many2one('account.fiscal.rate', string='Indice Fiscal', index=True)

    apply_year = fields.Boolean(string='Obtener por Ejercicio Fiscal')

    code_id = fields.Many2one('account.fiscal.code', string='Codigo Fiscal', index=True)

    code_year = fields.Boolean('Codigo anual')

    inpc_id = fields.Many2one('account.fiscal.inpc', string='INPC', index=True)

    apply = fields.Selection([
                        ('prev','Anterior'),
                        ('current','Actual'),
                        ('esp','Especifico')], string="Apĺicar")

    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)

    fiscalyear_id = fields.Date(string='Fecha', default=fields.Date.today)

    type_asset= fields.Selection([
                        ('sold','Vendido'),
                        ('open','No Vendido'),
                        ('all','Obtener Todo')], string='Obtener Activo', default='all')

    value = fields.Float(string='Valor', digits=(16,12), default=1)
         # Aplicar condiciones
    if_apply = fields.Boolean(string='Aplicar condicion', default=False)
    
    condition= fields.Selection([
                        ('if','Si'),
                        ('else','Sino')], string='Condicion', default='if')

    condition_res= fields.Selection([
                        ('res','Resultado'),
                        ('cum','Valor acumulado')], string='Condicion de resultado', default='cum')

    operator= fields.Selection([
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual')], string='Operador', default='=')
  
    condition_type = fields.Selection([
                        ('val','Valor'),
                        ('res','Resultado'),
                        ('per','No. Mes periodo'), 
                        ('ejer','No. periodos ejercicio')], string="Tipo de condicion")

    condition_value = fields.Float(string='Valor condicional', default=0)

    sequence = fields.Integer('Orden')

    reference = fields.Reference(selection='_selection_target_model', string='Referencia', readonly=True, ondelete='restrict')

    result = fields.Float(compute='_get_value_rate', digits=(16,12), string='Monto')#, store=True)

    fiscalyear = fields.Char(string='Ejercicio Fiscal')
    
    @api.onchange('type_rate')
    def onchange_type_rate(self):

        """
            Cambia el valor a aplicar segun sea el caso
        """
        self.ensure_one()
        for child in self:

            if not self.type_rate:
                pass
            else:
                self.apply = 'current'

                if self.type_rate == 'asset':
                    self.apply = 'prev'
                    self.code_year = True
                    self.apply_year =True
            
    @api.onchange('code_id')
    def onchange_code_id(self):
        """
            Revisa si es un codigo anual o mensual
        """
        self.ensure_one()
        code_year = False
        if self.code_id:
            history_ids = self.env['account.fiscal.code.history'].search([('period_id','=',self.period),('type','=','period')])
            # Valida si aplica por año
            self.code_year = self.env['account.fiscal.code'].code_is_year(code_id)
            self.apply_year = self.env['account.fiscal.code'].code_is_year(code_id)
        
    
    def action_add_rate(self):
        """
            Agrega el codigo hijo al indice fiscal
        """
        #link_obj = self.pool.get('links.get.request')
        rate_obj = self.env['account.fiscal.rate']
        #~ Valida que el objeto account.move se encuentre en las referencias
        #link_obj.validate_link(cr, uid, 'account.account.category', 'Account Category', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.rate', 'Account fiscal rate', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.code', 'Account fiscal code', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.inpc', 'INPC', context=context)
        
        id = 0
        # Recorre los registros
        for rate in self:
            base = rate.base if rate.type_rate == 'acf_period' or rate.type_rate == 'acf_cumulative' else 'value'
            if not rate.period:
                rate.period = str(date.today().month)

            if not rate.parent_id:
                rate.parent_id = self._context.get('active_id')
            # Agrega el nuevo registro
            values = {
                'name': rate.name,
                'code': rate.code,
                'description': rate.description,
                'base': base,
                'factor': rate.factor,
                'type_rate': rate.type_rate,
                'parent_id': rate.parent_id.id,
                'apply_year': rate.apply_year,
                'apply': rate.apply,
                'if_apply': rate.if_apply,
                'period': rate.period,
                #'sign': 1
            }
            print(self._context)
            # Obtiene la secuencia para el registro
            self._cr.execute("""
            select (case when max(sequence) > 0 then (max(sequence) + 1) else 1 end) as sequence
            from account_fiscal_rate
            where parent_id=%s"""%(rate.parent_id.id,))
            sequence = [x[0] for x in self._cr.fetchall()]
            values['sequence'] = sequence[0]
            
            # Agrega la referencia sobre el registro
            if rate.type_rate == 'acf_cumulative' or rate.type_rate == 'acf_period':
                values['reference'] = 'account.account.category,' + str(rate.category_id.id)
            elif rate.type_rate == 'frate':
                values['reference'] = 'account.fiscal.rate,' + str(rate.rate_id.id)
            elif rate.type_rate == 'code_cumulative' or rate.type_rate == 'code_period':
                values['reference'] = 'account.fiscal.code,' + str(rate.code_id.id)
                values['code_year'] = code.code_year
                if code.code_year == True:
                    values['apply_year'] = code.code_year
            elif rate.type_rate == 'val':
                values['value'] = rate.value
            elif rate.type_rate == 'inpc':
                
                if rate.apply == 'esp':
                    if not rate.inpc_id:
                        inpc_id = self.env['account.fiscal.inpc'].sudo().search([], order="id desc", limit=1)
                    else:
                        inpc_id = rate.inpc_id
                    
                    values['inpc_id'] = inpc_id.id
                    values['result'] = inpc_id.value
                
            elif rate.type_rate == 'asset':
                values['type_asset'] = rate.type_asset
            
            # Agrega la condicion de ser necesario
            if rate.if_apply:
                values['condition'] = rate.condition
                values['condition_res'] = rate.condition_res
                values['operator'] = rate.operator
                values['condition_type'] = rate.condition_type
                values['condition_value'] = rate.condition_value
            
            # Crea el nuevo registro
            rate_id = rate_obj.create(values)

        return True

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4: