# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OdooERP, Open Source Management Solution
#
#    Copyright (c) 2020 NubusERP - http://www.nubuserp.com/
#    All Rights Reserved.
#    info Akkadian
############################################################################
#    Coded by: 
#             Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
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

from datetime import datetime
from odoo import api, fields, models, _ 
from odoo.exceptions import UserError

class AccountFiscalCodeChild(models.TransientModel):
    """ Agregar codigo fiscal """
    _name = 'account.fiscal.code.child'
    _description = 'Codigo Fiscal nuevo'
    
    @api.onchange('code_id')
    
    def onchange_code_id(self):
        """
            Revisa si es un codigo anual o mensual
        """
        code_year = False
        if self.code_id:
            # Valida si aplica por año
            self.code_id.code_is_year()
        return {'value': {'code_year': code_year, 'apply_year': code_year}}
    
    
    def action_add_code(self):
        """
            Agrega el codigo hijo al codigo fiscal
        """
        self.ensure_one()
        #link_obj = self.env[]
        code_obj = self.env['account.fiscal.code']
        inv_obj = self.env['account.move']
        com_obj = self.env['account.fiscal.code.compute']
        
        #~ Valida que el objeto account.move se encuentre en las referencias
        #link_obj.validate_link(cr, uid, 'account.fiscal.category', 'Account Category', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.rate', 'Account fiscal rate', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.code', 'Account fiscal code', context=context)

        id = 0
        # Recorre los registros
        for code in self:
            base = 'value' if code.type_code == 'frate' or code.type_code == 'code_cumulative' or code.type_code == 'code_period' else code.base
            # Agrega el nuevo registro
            values = {
                'sequence': code.sequence,
                'code': code.code,
                'name': code.name,
                'info': code.info,
                'base': base,
                'factor': code.factor,
                'type_code': code.type_code,
                'parent_id': code.parent_id.id,
                'apply_year': code.apply_year,
                'compute': code.compute,
                'apply': code.apply,
                'apply_balance': code.apply_balance,
                'sign': 1,
                'if_apply2': code.if_apply2,
                'condition2': code.condition2,
                'condition_res2': code.condition_res2,
                'operator2': code.operator2,
                'condition_value2': code.condition_value2,
                'type_move': code.type_move,
                'value_isr': code.value_isr
            }
            code_id = code_obj.sudo().create(values)

            # Obtiene la secuencia para el registro
            sequence = code.sequence
            if code.parent_id:
                try:
                    self._cr.execute("""
                    select (case when max(sequence) > 0 then (max(sequence) + 1) else 1 end) as sequence
                    from account_fiscal_code
                    where parent_id=%s"""%(code.parent_id.id,))
                    sequence = int([x[0] for x in self._cr.fetchall()])
                    code_id.write({'sequence': sequence[0]})
                except:
                    pass
                    #if code.sequence
                    #code_id.write({'sequence': 1})
            #raise UserError(_(sequence))
            # Agrega la referencia sobre el registro
            if code.type_code == 'acf_cumulative' or code.type_code == 'acf_period':
                code_id.write({'reference': 'account.fiscal.category,' + str(code.category_id.id)})

            elif code.type_code == 'frate':
                code_id.write({'reference': 'account.fiscal.rate,' + str(code.rate_id.id)})

            elif code.type_code == 'code_cumulative' or code.type_code == 'code_period' or code.type_code == 'code_isr':
                code_id.write({'reference': 'account.fiscal.code,' + str(code.code_id.id)})
                code_id.write({'code_year': code.code_year})
                if code.code_year == True:
                    code_id.write({'apply_year': code.code_year})

            
            # Crea el nuevo registro
            #raise UserError(_(values.items()))
            
            # Valida si agrega calculos extra al codigo
            if code.compute:
                for com in code.compute_ids:
                    # Agrega el nuevo registro
                    values = {
                        'code_id': code_id.id,
                        'factor': com.factor,
                        'type': com.type,
                        'value': com.value
                    }
                    # Obtiene la secuencia para el registro
                    self._cr.execute("""
                    select (case when max(sequence) > 0 then (max(sequence) + 1) else 1 end) as sequence
                    from account_fiscal_code_compute
                    where code_id=%s"""%(code_id.id,))
                    sequence = [x[0] for x in self._cr.fetchall()]
                    values['sequence'] = sequence[0]
                    # Crea el nuevo registro
                    com_id = com_obj.create(values)
        return True
    
    @api.model
    def _selection_target_model(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]

    def action_view_code(self):
        """
            Redirecciona a la vista formulario del codigo fiscal seleccionado
        """
        # Obtiene la vista a cargar
        try:
            view_id = self.env['ir.ui.view'].search([('name', '=', 'view_account_fiscal_code_form')], limit=1).id
        except:
            view_id = False
        #view_id = self.env.ref('fiscal.view_account_fiscal_code_form').render(template_values)

        return {
            'name':_("Codigo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.code',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'current',
            'domain': '[]',
            'context': self._context,
            'res_id': self.id
        }
    
    def action_add_condition(self):
        """
            Ejecuta un wizard para agregar una nueva condicion
        """
        # Obtiene la vista a cargar
        if not self.ids: return []
        view_id = self.env.ref('fiscal.wizard_account_fiscal_code_child_condition_view')
        
        return {
            'name':_("Condicion Codigo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.code.child.condition',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
        }
    
        
    sequence = fields.Integer(string='Orden')
    name = fields.Char('Nombre', size=64, required=True)
    code = fields.Char('Codigo', size=32)
    info = fields.Text('Descripcion')
    parent_id = fields.Many2one('account.fiscal.code', 'Codigo Padre', index=True)
    sign = fields.Float('Coeficiente Padre', required=True, help="Indica el coheficiente que se utilizara cuando se consolide el codigo de este con el codigo dentro de su padre (Usualmente 1 o -1).", default=1)
    type_code = fields.Selection([
                    ('view','Vista'),
                    ('acf_period','Rubro Fiscal'),
                    ('acf_cumulative','Rubro fiscal Acumulable'),
                    ('code_period','Codigo Fiscal'),
                    ('code_cumulative','Codigo fiscal Acumulable'),
                    ('code_isr','Tabla ISR (PF)'),
                    ('frate','Indice Fiscal')], 'Tipo Codigo', required=True, default='acf_period')
    factor = fields.Selection([
                    ('sum','Suma'),
                    ('res','Resta'),
                    ('mul','Multiplicacion'),
                    ('div','Division'),
                    ('none','Nulo')], 'Factor', required=True, default='sum')
    base = fields.Selection([
                    ('value','Valor'),
                    ('debit','Debe'),
                    ('credit','Haber'),
                    ('dif','Debe - Haber'),
                    ('dif2','Haber - Debe')], 'Calculo base', required=True, default='debit')

    ###################### Rubro fiscal #############################333
    category_id = fields.Many2one('account.fiscal.category','Rubro fiscal', index=True)
    
    rate_id = fields.Many2one('account.fiscal.rate', string='Indice Fiscal', index=True)
    #indice_id = fields.Many2one('account.fiscal.rate','Indice')
    
    apply_year = fields.Boolean('Obtener por Ejercicio Fiscal')
    code_id = fields.Many2one('account.fiscal.code', 'Codigo Fiscal', index=True)
    code_year = fields.Boolean('Codigo anual')
    compute_ids = fields.One2many('account.fiscal.code.child.compute', 'code_id', 'Calculos Extra', ondelete='cascade')
    compute = fields.Boolean('Agregar Calculos extra')
    apply = fields.Selection([
                    ('prev','Anterior'),
                    ('current','Actual')], 'Aplicar', default='prev')
    #apply_true: fields.boolean('Aplicar condicion'),
    is_year = fields.Boolean('Aplica por año')
        # Aplicar condiciones sobre acumulador
    if_apply = fields.Boolean(string='Aplicar condicion sobre result. calculo', store=True)
    operator = fields.Selection(selection=[
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual'),], string='Operador', store=True)
    condition_value = fields.Float(string='Valor', store=True)
    if_apply2 = fields.Boolean('Aplicar condicion sobre acumulacion', default=False)
    condition2 = fields.Selection([
                ('if','Si'),
                ('else','Sino'),], 'Condicion', default='if')
    condition_res2 = fields.Selection([
                    ('res','Resultado'),
                    ('cum','Valor acumulado'),
                    ('per','No. Mes periodo'),
                    ('ejer','No. periodos ejercicio'),], 'condicion valor', default='res')
    operator2 = fields.Selection([
                    ('=','Igual'),
                    ('<>','Diferente'),
                    ('>','Mayor'),
                    ('>=','Mayor o Igual'),
                    ('<','Menor'),
                    ('<=','Menor o Igual'),], 'Operador', default='=')
    condition_value2 = fields.Float('Valor', default=0.0)
    apply_balance = fields.Boolean('Aplica en Saldos Fiscales')
    type_move = fields.Selection([
                    ('reconciled','Conciliado'),
                    ('not_reconciled','No conciliado'),
                    ('all','Todo')], 'Tipo Movimiento', default='all')
    value_isr = fields.Selection([
                    ('limit_down','Limite Inferior'),
                    ('limit_top','Limite Superior'),
                    ('amount','Cuota Fija'),
                    ('percent','(%) S/EXC. L.I')], 'Valor Obtenido', default='limit_down')
    reference = fields.Reference(selection='_selection_target_model', string='Referencia', readonly=True, ondelete='restrict')
    

AccountFiscalCodeChild()

class AccountFiscalCodeChildCompute(models.TransientModel):
    _name = 'account.fiscal.code.child.compute'
    _description = 'Account Fiscal Code Child Compute'
    
    code_id = fields.Many2one('account.fiscal.code.child', 'Codigo', index=True, ondelete='cascade')
    sequence = fields.Integer('Orden', help="Orden en el que se ejecutaran los codigos para el calculo de impuesto", default=0)
    factor = fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division')], 'Factor', default='sum')
    type = fields.Selection([
                        ('val','Valor Fijo'),
                        ('anio','No. año fiscal'),
                        ('per','No. Mes periodo')], 'Tipo', default='val')
    value = fields.Float('Valor', digits=(16,4), default=0.0)
  
AccountFiscalCodeChildCompute()

class AccountFiscalCodeChildCondition(models.TransientModel):
    """ Agregar condicion sobre codigo fiscal """
    _name = 'account.fiscal.code.child.condition'
    _description = 'Condicion sobre Codigo Fiscal nuevo'
    
    
    def action_add_code(self):
        """
            Agrega la condicion al codigo fiscal
        """
        #link_obj = self.pool.get('links.get.request')
        code_obj = self.env['account.fiscal.code']
        #~ Valida que el objeto account.move se encuentre en las referencias
        #link_obj.validate_link(cr, uid, 'account.fiscal.category', 'Account Category', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.rate', 'Account fiscal rate', context=context)
        #link_obj.validate_link(cr, uid, 'account.fiscal.code', 'Account fiscal code', context=context)
        
        id = 0
        # Recorre los registros
        for code in self:
            base = 'value' if code.type_code == 'frate' or code.type_code == 'code_cumulative' or code.type_code == 'code_period' else code.base
            # Agrega el nuevo registro
            values = {
                'name': code.name,
                'code': code.code,
                'info': code.info,
                'base': base,
                'factor': code.factor,
                'type_code': code.type_code,
                'parent_id': code.parent_id.id,
                'apply_year': code.apply_year,
                'apply': code.apply,
                'if_value': True,
                'condition': code.condition,
                'operator': code.operator,
                'condition_value': code.condition_value,
                'sign': 1
            }
            # Obtiene la secuencia para el registro
            self._cr.execute("""
            select (case when max(sequence) > 0 then (max(sequence) + 1) else 1 end) as sequence
            from account_fiscal_code
            where parent_id=%s"""%(code.parent_id.id,))
            sequence = [x[0] for x in self._cr.fetchall()]
            values['sequence'] = sequence[0]
            
            # Agrega la referencia sobre el registro
            if code.type_code == 'acf_cumulative' or code.type_code == 'acf_period':
                values['reference'] = 'account.fiscal.category,' + str(code.category_id.id)
            elif code.type_code == 'frate':
                values['reference'] = 'account.fiscal.rate,' + str(code.rate_id.id)
            elif code.type_code == 'code_cumulative' or code.type_code == 'code_period':
                values['reference'] = 'account.fiscal.code,' + str(code.code_id.id)
            
            # Crea el nuevo registro
            code_id = code_obj.create(values)
        return True
        
    name = fields.Char('Nombre', size=64, required=True)
    code = fields.Char('Codigo', size=32)
    info = fields.Text('Descripcion')
    parent_id = fields.Many2one('account.fiscal.code', 'Codigo Padre', index=True)
    type_code = fields.Selection([
                        ('acf_period','Rubro Fiscal'),
                        ('acf_cumulative','Rubro fiscal Acumulable'),
                        ('code_period','Codigo Fiscal'),
                        ('code_cumulative','Codigo fiscal Acumulable'),
                        ('frate','Indice Fiscal')], 'Tipo Codigo', required=True, default='acf_period')
    factor = fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division'),
                        ('none','Nulo')], 'Factor', required=True, default='sum')
    base = fields.Selection([
                        ('debit','Debe'),
                        ('credit','Haber'),
                        ('dif','Debe - Haber'),
                        ('dif2','Haber - Debe')], 'Calculo base', required=True, default='debit')
    category_id = fields.Many2one('account.fiscal.category','Rubro fiscal', index=True)
    rate_id = fields.Many2one('account.fiscal.rate','Indice Fiscal', index=True)
    apply_year = fields.Boolean('Obtener por Ejercicio Fiscal')
    code_id = fields.Many2one('account.fiscal.code', 'Codigo Fiscal', index=True)
    apply = fields.Selection([
                        ('prev','Anterior'),
                        ('current','Actual')], 'Aplicar', default='current')
    condition = fields.Selection([
                        ('if','Si'),
                        ('else','Sino'),], 'Condicion', default='if')
    operator = fields.Selection([
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual'),], 'Operador', default='=')
    condition_value = fields.Float('Valor', default=0.0)
    
AccountFiscalCodeChildCondition()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
