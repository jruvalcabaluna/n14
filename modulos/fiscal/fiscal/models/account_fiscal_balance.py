# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OdooERP, Open Source Management Solution
#
#    Copyright (c) 2020 Nubus ERP - http://www.nubuserp.com/
#    All Rights Reserved.
#    info Akkadian
############################################################################
#    Coded by: 
#             Jose Ruvalcaba (jruvalcaba.lune@hotmail.com)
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

import logging
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import time

from odoo import SUPERUSER_ID
from odoo import tools
from odoo import fields, api, models
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round
from odoo.exceptions import UserError

import odoo.addons.decimal_precision as dp

# ---------------------------------------------------------
# Account fiscal - Saldos Fiscales
# ---------------------------------------------------------

class AccountFiscalBalance(models.Model):
    _name = 'account.fiscal.balance'
    _description = 'Account Fiscal Balance'
    _order = "date"

    def validate_period_apply(self, period_id1, period_id2):
        """
            Valida si el periodo 1 es mayor o igual al periodo 2
        """
        #~ Valida que no haya productos repetidos en la solicitud de compra
        #self._cr.execute("""
        #        select (to_char(p.date_start,'yyyyMM'))::int as fecha 
        #            from account_period as p where p.id = %s and (to_char(p.date_start,'yyyyMM'))::int >
        #            (select (to_char(p.date_start,'yyyyMM'))::int as fecha 
        #            from account_period as p where p.id = %s)"""%(period_id1,period_id2))
        #if self._cr.fetchone():
        if period_id1.year <= period_id2.year:

            if period_id1.month < period_id2.month:
                return True
        return False
    
    def get_year_fiscalyear(self, fiscalyear_id):
        """
            Obtiene el mes del ejercicio
        """
        #self._cr.execute("""
        #    select
        #        extract(year from y.date_start) as month
        #    from
        #        account_fiscalyear as y
        #    where y.id = %s"""%(fiscalyear_id))
        year = fiscalyear_id.year#0.0
        #for value in cr.fetchall():
        #    year = value[0]
        #    break
        return int(year)
    
    def get_config_type_statement_id(self):
        """
            Obtiene el tipo de ingreso que esta configurado para obtener la utilidad fiscal
        """
        code_id = False
        self._cr.execute(
            """ select id as id, balance_type_statement_id as type_id 
                from account_fiscal_config_settings 
                order by id desc limit 1 """)
        dat = self._cr.dictfetchall()
        #print "************* dat ************ ", dat
        type_id = dat and dat[0]['type_id'] or False
        #print "************ type_id ************** ", type_id
        return type_id or False
    
    @api.onchange('amount')
    def onchange_amount(self):
        """
            Actualiza el monto del saldo del producto
        """
        self.balance = amount
    
    @api.onchange('type_code')
    def onchange_type_code(self):
        """
            Obtiene los saldos sobre el periodo
        """
        
        #values = {}
        domain = {}
        
        type = 'year'
        if type_code == 'month':
            type = 'period'
        
        #values = {
        #    'code_id': False,
        #}
        for record in self:
            # Revisa el tipo de codigo
            if type_code:
                domain['code_id'] = [('type','=',type),('parent_id','!=',False),('apply_balance','=',True)]
            record.code_id = False
        #return {'value': values, 'domain': domain}
    
    @api.onchange('code_id')
    def onchange_code_id(self):
        """
            Obtiene el codigo de impuesto relacionado con el codigo fiscal
        """
        #values = {}
        if code_id:
            # Obtiene la informacion del codigo fiscal
            code = self.env['account.fiscal.code'].browse(code_id)
            if code.tax_code_id:
                for record in self:
                    record.tax_code_id = code.tax_code_id.id
        #return {'value': values}
    
    def action_confirm(self):
        """
            Cambia el estado del documento a abierto o cerrado
        """
        # Valida que el documento tenga saldo disponible
        for balance in self:
            if balance.amount <= 0:
                raise UserError(_('Error Validacion\nDebe existir un saldo para poder confirmar el documento.'))
            # Actualiza el documento
            balance.write({'state': 'open', 'balance': balance.amount})
        return True
    
    #def get_period(self, cr, uid, context=None):
        """Return default period value"""
        #print "************* get period **************"
        #ctx = dict(self._context or {}, account_period_prefer_normal=True)
        #period_ids = #self.pool.get('account.period').find(cr, uid, context=ctx)
        #return period_ids and period_ids[0] or False
    
    def get_month_period(self, period_id):
        """
            Obtiene el mes del periodo
        """
        #cr.execute("""
        #    select
        #        extract(month from p.date_start) as month
        #    from
        #        account_period as p
        #    where p.id = %s"""%(period_id))
        month = period_id.month
        #for value in cr.fetchall():
        #    month = value[0]
        #    break
        return int(month)
    
    def get_year_period(self, period_id):
        """
            Obtiene el año del periodo
        """
        #cr.execute("""
        #    select
        #        extract(year from p.date_start) as year
        #    from
        #        account_period as p
        #    where p.id = %s"""%(period_id))
        #year = 0.0
        ear = period_id.year#value[0]
        #    break
        return int(year)
    
    def validate_date(self, date):
        """
            Regresa Verdadero si el mes y año de la fecha es igual a la fecha actual
        """
        result = False
        self._cr.execute("""
            select to_char(date('%s'), 'mm/YYYY') """%(date))
        for value in self._cr.fetchall():
            period = value[0]
            break
        cur_date = time.strftime('%m/%Y')
        #print "**************** cur_date **************** ", cur_date, " - ", period
        if period == cur_date:
            result = True
        return result
    
    def _get_balance_update(self):#, cr, uid, ids, field_names, arg, context=None, query='', query_params=()):
        """
            Obtiene el balance actualizado
        """
        # Inicializa variables
        inpc_obj = self.env['account.fiscal.inpc']
        inpc_prev = 0.0
        inpc_cur = 0.0
        next_inpc = False
        last_inpc = False
        update_factor = 0.0
        balance_update = 0.0
        res = {}
        
        # Obtiene el mes actual y el año del periodo
        period_id = date.today()#self.get_period(cr, uid, context=context)
        month = self.get_month_period(period_id)
        year = self.get_year_period(period_id)
        
        if month-1 == 0:
            month = 12
            year = year-1
        else:
            month = month -1
        
        #print "************* month ************** ", month
        #print "************* year  ************** ", year
        
        # Obtiene el inpc del mes anterior al actual
        next_inpc = inpc_obj.get_inpc(month, year)
        
        # Recorre los registros
        for balance in self:
            # Valida que este confirmado el documento para generar el calculo
            if balance.state != 'open':
                balance.balance = 0.0
                balance.balance_update = 0.0
                balance.last_inpc_id = last_inpc
                balance.next_inpc_id = next_inpc
                balance.inpc = next_inpc
                
                continue
            
            balance_amount = 0.0
            if not balance.line_ids:
                balance_amount = balance.amount
            else:
                self._cr.execute("""
                    select period_id, result
                    from account_fiscal_balance_line
                    where balance_id=%s
                    order by write_date desc
                    limit 1"""%(balance.id))
                for value in self._cr.fetchall():
                    #print "************ value *********** ", value
                    p_id = value[0]
                    balance_amount = value[1]
                    break
                # Valida que no se haya aplicado el factor de actualizacion sobre los registros
                if p_id == period_id:
                    balance.balance = balance_amount
                    balance.balance_update = balance_amount
                    balance.last_inpc_id = False
                    balance.next_inpc_id = False
                    balance.inpc = next_inpc
                    
                    continue
                
            # Valida que haya saldo disponible
            if balance.amount <= 0.0:
                balance.balance = balance.amount
                balance.balance_update = 0.0
                balance.last_inpc_id = last_inpc
                balance.next_inpc_id = next_inpc
                balance.inpc = next_inpc
                
                continue
            
            # Valida que la fecha del saldo sea diferente de la del mes actual
            result = self.validate_date(balance.date)
            if result:
                balance.balance = balance_amount
                balance.balance_update = balance_amount
                balance.last_inpc_id = False
                balance.next_inpc_id = False
                balance.inpc = next_inpc
                
                continue
            
            # Obtiene el id del inpc sobre la fecha de adquisicion del saldo
            last_inpc = inpc_obj.get_inpc_to_date(balance.date)
            
            #print "****************** next_inpc ************* ", next_inpc
            #print "****************** last_inpc ************* ", last_inpc
            
            # Valida que esten registrados los inpc
            if next_inpc == False or last_inpc == False:
                raise UserError(_('Warning!\nDebe tener disponible la informacion de los inpc para poder actualizar el remanente!'))
            
            # Obtiene el valor de los inpc
            inpc_prev = inpc_obj.get_value(last_inpc)
            inpc_cur = inpc_obj.get_value(next_inpc)
            #print "************** inpc_prev ********** ", inpc_prev
            #print "************** inpc_cur ********** ", inpc_cur
            
            # Actualiza el remanente
            if inpc_cur != 0:
                update_factor = inpc_prev/inpc_cur
                balance_update = update_factor * balance_amount
            #print "************** factor de actualizacion ******* ", update_factor
            #print "************** monto actualizado ******* ", balance_update
            balance.balance = balance_amount
            balance.balance_update = balance_update
            balance.last_inpc_id = last_inpc
            balance.next_inpc_id = next_inpc
            balance.inpc = next_inpc
            
        return res
    
    def _get_name(self, field, arg):
        """
            Obtiene el nombre del saldo
        """
        #res = {}
        for balance in self:
            if balance.type == 'tax':
                balance.name = 'Saldo - %s'%(balance.tax_code_id.name,)
            else:
                balance.name = 'Saldo - %s'%(balance.code_id.name,)
        #return res
    
    
    name = fields.Char(compute='_get_name', string='Nombre', size=128)
    date = fields.Date('Fecha creacion', required=True, default=fields.Date.today)
    date_update = fields.Date('Ultima actualizacion')
    amount = fields.Float('Saldo', digits=(16,4))
    code_id = fields.Many2one('account.fiscal.code', 'Codigo Fiscal', ondelete='restrict')
    tax_code_id = fields.Many2one('account.tax', 'Impuesto', ondelete='restrict')
    state = fields.Selection([('draft','Borrador'),
                                    ('open','Abierto'),
                                    ('close','Cerrado'),
                                    ('cancel','Cancelado'),], 'Estado', required=True, default='draft')
    type = fields.Selection([('tax','Impuesto'),
                                    ('code','Codigo Fiscal'),], 'Tipo', required=True, default='tax')
    line_ids = fields.One2many('account.fiscal.balance.line', 'balance_id', 'Saldos Aplicados', ondelete='cascade')
    info = fields.Text('Comentarios')
        
    balance = fields.Float(compute='_get_balance_update', string="Saldo Fiscal", store=False, multi='bupdate', digits=(16,4))
    balance_update = fields.Float(compute='_get_balance_update', string="Saldo Actualizado", store=False, multi='bupdate', digits=(16,4))
    next_inpc_id = fields.Many2one('account.fiscal.inpc', compute='_get_balance_update', string='Siguiente INPC', store=False, multi='bupdate', index=True)
    last_inpc_id = fields.Many2one('account.fiscal.inpc', compute='_get_balance_update', string='Ultimo INPC', store=False, multi='bupdate', index=True)
    inpc = fields.Many2one('account.fiscal.inpc', compute='_get_balance_update', string='Ultimo INPC', store=False, multi='bupdate', index=True)
    period_id = fields.Date('Periodo de registro', required=True, default=fields.Date.today)#fields.Many2one('account.period', 'Periodo de registro')
    type_code = fields.Selection([('month','Mensual'),
                                    ('year','Anual'),], 'Tipo codigo Fiscal', default='month')
    fiscalyear_id = fields.Date('Ejercicio de registro', required=True, default=fields.Date.today)#fields.Many2one('account.fiscalyear', 'Ejercicio de registro')
 
    
    def action_apply_balance_apply_tax(self):
        """
            Ejecuta un wizard con el monto a aplicar el saldo sobre el impuesto
        """
        # Obtiene la vista a cargar
        if not self.ids: return []
        dummy, view_id = self.env['ir.model.data'].get_object_reference('fiscal', 'wizard_account_fiscal_balance_apply_tax_view')
        
        return {
            'name':_("Aplicar Saldo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.balance.apply.tax',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
            'context': {
                
            }
        }
    
    def action_apply_balance_apply_code(self):
        """
            Ejecuta un wizard con el monto a aplicar el saldo sobre el codigo fiscal
        """
        # Obtiene la vista a cargar
        if not self.ids: return []
        dummy, view_id = self.env['ir.model.data'].get_object_reference('fiscal', 'wizard_account_fiscal_balance_apply_code_view')
        
        # Obtiene el saldo del registro
        balance = self
        
        return {
            'name':_("Aplicar Codigo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.balance.apply.code',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
            'context': {
                'default_balance_id': self.ids[0],
                'default_update_amount': balance.balance_update,
                'default_type_code_balance': balance.type_code,
                'default_period_id_balance': balance.period_id.id,
                'default_fiscalyear_id_balance': balance.fiscalyear_id.id
            }
        }
    
    def action_apply_balance_return(self):
        """
            Ejecuta un wizard con el monto a devolver sobre el saldo
        """
        # Obtiene la vista a cargar
        if not self.ids: return []
        dummy, view_id = self.env['ir.model.data'].get_object_reference('account_fiscal', 'wizard_account_fiscal_balance_return_view')
        
        # Obtiene el saldo del registro
        balance = self
        
        return {
            'name':_("Devolucion de Saldo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.balance.return',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
            'context': {
                'default_balance_id': self.ids[0],
                'default_amount': balance.balance_update,
                'default_update_amount': balance.balance_update
            }
        }
    
    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        if args is None:
            args = []
        ids = []
        if name and operator in ['=', 'ilike']:
            ids = self.with_context(self._context)._search([('info', operator, name)] + args, limit=limit)
        else:
            ids = self.with_context(self._context)._search(args, limit=limit)
        return self.name_get()
    
    
    @api.depends('name')
    def name_get(self):
        """
            Nombre con el que se visualiza el documento desde otros documentos
        """
        res = []
        for record in self:
            name = ''
            if record.type == 'tax':
                name = 'Saldo Fiscal, impuesto ' + record.tax_code_id.name if record.tax_code_id else 'Saldo fiscal de impuesto'
                if record.period_id:
                    name = '%s - %s'%(name,record.period_id.name)
            else:
                name = 'Saldo Fiscal, codigo fiscal ' + record.code_id.name if record.code_id else 'Saldo fiscal de codigo fiscal'
                if record.type_code == 'year' and record.fiscalyear_id:
                    name = '%s - %s'%(name,record.fiscalyear_id.name)
                else:
                    name = '%s - %s'%(name,record.period_id.name)
            res.append((record.id,name ))
        return res

AccountFiscalBalance()

class AccountFiscalBalanceLine(models.Model):
    _name = 'account.fiscal.balance.line'
    _description = 'Account fiscal balance line'

    @api.model
    def _selection_target_model(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]
    
    
    def _get_balance_update(self):#, field_names, arg, context=None, query='', query_params=()):
        """
            Obtiene el balance actualizado
        """
        # Inicializa variables
        update_factor = 0.0
        balance_current = 0.0
        result = 0.0
        #res = {}
        
        # Recorre los registros
        for line in self:
            #print "****************** lines inpc *********** ", not line.last_inpc_id, "  ", not line.next_inpc_id
            
            if not line.last_inpc_id == False or not line.next_inpc_id == False:
                update_factor = 1.0
            else:
                # Actualiza el remanente
                if line.last_inpc_val != 0:
                    update_factor = line.last_inpc_val/line.next_inpc_val
            # Obtiene el valor actual y el saldo restante
            balance_current = update_factor * line.balance_before
            result = balance_current - line.amount
            # Registra la informacion para retornarla en los campos
            line.update_factor = update_factor
            line.balance_current = balance_current
            line.result = result
            
    
    def action_view_ref(self):
        """
            Redirecciona al ingreso relacionado sobre el ingreso
        """
        line = self
        if line.reference:
            statement_id = line.reference.id
        else:
            return True
        
        dummy, view_id = self.env['ir.model.data'].get_object_reference('fiscal', 'view_account_fiscal_statement_income_form')
        return {
            'name':_("Ingreso"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.statement',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'current',
            'domain': '[]',
            'context': {},
            'res_id' : statement_id, # id of the object to which to redirected
        }
    
    def action_confirm_line(self):
        """
            Pone el ingreso como confirmado
        """
        line_ids = []
        for line in self:
            if line.reference and line.type == 'dev':
                line_ids.append(line.reference.id)
            
        line_ids.action_validate_income()
        return True
    
    def action_delete_line(self):
        """
            Elimina la informacion relacionada al registro
        """
        bline_obj = self.env['account.fiscal.balance.line']
        inc_obj = self.env['account.fiscal.statement']
        code_history_obj = self.env['account.fiscal.code.history']
        code_hline_obj = self.env['account.fiscal.code.history.line']
        tax_history_obj = self.env['account.tax.code.history']
        tax_hline_obj = self.env['account.tax.code.history.line']
        balance_id = False
        # Recorre los registros
        for line in self:
            balance_id = line.balance_id.id
            # Valida que haya una referencia sobre el registro
            if line.reference:
                # Revisa que tenga referencia y si el tipo de movimiento es una devolucion
                if line.type == 'dev':
                    #print "***************** state *********** ", line.reference.state
                    
                    # Valida que el ingreso no se encuentre aplicado
                    if line.reference.state == 'posted':
                        raise UserError(_('Error Validacion\nDebe revisar que el ingreso no se encuentre confirmado para eliminar el registro.'))
                    
                    # Elimina el ingreso relacionado
                    line.reference.unlink()
                else:
                    # Valida si el saldo es de un codigo fiscal o de un impuesto
                    if line.balance_id.type == 'tax':
                        # Actualiza los valores sobre los registros padre
                        history = line.reference.parent_id
                        amount = line.reference.sum_period * -1
                        if history:
                            n = 1
                            while(n == 1):
                                #print "****************** historico ************** ", history.id
                                
                                # Actualiza el resultado
                                history.write({'sum_period': history.sum_period + amount})
                                
                                # Actualiza el resultado de los registros del historial
                                if history.parent_id:
                                    history = history.parent_id
                                else:
                                    n = 0
                        # Disminuye la cantidad de registros donde se afectan saldos en el historico
                        line.reference.history_id.write({'cont': line.reference.history_id.cont-1})
                        
                        # Elimina el registro del historico
                        line.reference.unlink()
                    else:
                        history = line.reference.parent_id
                        # Elimina el registro del historico
                        line.reference.unlink()
                        # Actualiza los registros padre
                        if history:
                            code_hline_obj.update_history_values(history.id)
                        
                        # Disminuye la cantidad de registros donde se afectan saldos en el historico
                        line.reference.history_id.write({'cont': line.reference.history_id.cont-1})
        
        # Elimina los registros del saldo
        self.unlink()
        
        dummy, view_id = self.env['ir.model.data'].get_object_reference('fiscal', 'view_account_fiscal_balance_form')
        return {
            'name':_("Saldo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.balance',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'current',
            'domain': '[]',
            'context': self._context,
            'res_id' : balance_id, # id of the object to which to redirected
        }
    
    def _check_balance(self):#, cr, uid, ids, field_name, arg, context=None):
        """
            Revisa si es el ultimo registro sobre la linea
        """
        res = {}
        
        balance_id = False
        max_id = 0
        # Recorre los registros
        for bal in self:
            edit = False
            if balance_id != bal.balance_id.id:
                # Obtiene el ultimo id registrado sobre el balance
                self._cr.execute("""
                    select max(id)
                    from account_fiscal_balance_line
                    where balance_id = %s"""%(bal.balance_id.id))
                max_id = 0
                for value in self._cr.fetchall():
                    max_id = value[0]
                    break
            # Revisa si es el ultimo registro aplicado sobre el balance
            if bal.id == max_id:
                edit = True
            bal.check_balance = edit
        
    
    balance_id = fields.Many2one('account.fiscal.balance', 'Saldo', index=True, ondelete='cascade')
        
    period_id = fields.Date('Fecha', default=fields.Date.today)
    balance_before = fields.Float('Balance anterior', digits=(16,4))
    amount = fields.Float('Saldo aplicado', digits=(16,4))
    date = fields.Date('Fecha Actualizacion', default=fields.Date.today)
    type = fields.Selection([('dev','Devolucion'),
                                    ('apply','Aplicacion'),], 'Tipo', required=True, default='dev')
        
    next_inpc_id = fields.Many2one('account.fiscal.inpc', 'INPC actual', index=True)
    next_inpc_val = fields.Float(related='next_inpc_id.value', digits=(16,4), string='Valor INPC Actual', store=True, readonly=True)
    last_inpc_id = fields.Many2one('account.fiscal.inpc', 'INPC anterior', index=True)
    last_inpc_val = fields.Float(related='last_inpc_id.value', digits=(16,4), string='Valor INPC Anterior', store=True, readonly=True)
    inpc = fields.Many2one('account.fiscal.inpc', 'INPC actual', index=True)
        
    reference = fields.Reference(string='Referencia', selection='_selection_target_model', size=128, readonly=True, ondelete='restrict')
        
    update_factor = fields.Float(compute='_get_balance_update', string="Factor de actualizacion", digits=(16,4), store=True, multi='bupdate')
    balance_current = fields.Float(compute='_get_balance_update', string="Saldo Actual", store=True, multi='bupdate')
    result = fields.Float(compute='_get_balance_update', string="Saldo pendiente", store=True, multi='bupdate')
    state = fields.Selection([('pending','Pendiente'),
                                    ('done','Aplicado'),], 'Estado', required=True, default="pending")
    check_balance = fields.Boolean(compute='_check_balance', string='ultimo registro')
    reference2 = fields.Reference(string='Aplicado a', selection='_selection_target_model', size=128, readonly=True, ondelete='restrict')
    
    
AccountFiscalBalanceLine()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
