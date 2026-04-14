# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2013 Akkadian - http://www.akkadian.com.mx/
#    All Rights Reserved.
#    info Akkadian
############################################################################
#    Coded by: 
#              Roberto Ivan Serrano Saldaña (riss_600@hotmail.com)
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
from datetime import datetime
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import time

from odoo import SUPERUSER_ID
from odoo import api, fields, models
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round

import odoo.addons.decimal_precision as dp
from odoo.exceptions import UserError

# ---------------------------------------------------------
# Account statement
# ---------------------------------------------------------


class AccountFiscalStatementType(models.Model):
    _name = "account.fiscal.statement.type"
    _description = "Statement Type"
    _order = "sequence,name"
    
    #def _get_amount_tax(self, cr, uid, ids, context=None):
    #    """
    #        Obtiene el monto a aplicar con los impuestos
    #    """
    #    result = {}
    #    for line in self.browse(cr, uid, ids, context=context):
    #        result[line.id] = line.base * line.percent
    #    return result
    
    name = fields.Char('Nombre', size=64, required=True)
    sequence = fields.Integer('aplicar prioridad sobre tipo de movimiento', default=10)
    account_id =fields.Many2one('account.account', 'Cuenta', required=True)
    tax_ids = fields.Many2many('account.tax', 'account_fiscal_statement_type_tax', 'category_id', 'tax_id', 'Impuestos', help="Impuestos que se aplicaran a la cuenta")#, domain=[('parent_id','=',False)]
    type = fields.Selection([
            ('income','Ingreso'),
            ('expense','Egreso')],'Tipo', required=True)
    active = fields.Boolean('Activo', default=True)
    description = fields.Text('Descripcion')
    
    
AccountFiscalStatementType()

class AccountFiscalStatement(models.Model):
    _name='account.fiscal.statement'
    _description = 'Account Fiscal Statement'
    _table='account_fiscal_statement'
    
    
    def action_validate_expense(self):
        """ 
            Esta funcion Genera los asientos para el egreso
        """
        # Actualiza los impuestos
        #self.action_update()
        # Asignacion inicial de variables
        aft_obj = self.env['account.fiscal.statement.tax']
        cur_obj = self.env['res.currency']
        #period_obj = self.env['account.period']
        journal_obj = self.env['account.journal']
        move_obj = self.env['account.move']
        move_line_obj = self.env['account.move.line']
        obj_seq = self.env['ir.sequence']
        date = time.strftime('%Y-%m-%d')
        #link_obj = self.env['links.get.request')
        #if context is None:
        #    context = {}
        
        #print "*************** Actualiza pagos conciliacion **************** "
        
        #~ Valida que el objeto account.move se encuentre en las referencias
        #link_obj.validate_link(cr, uid, 'account.fiscal.statement', 'Income/Expense', context=None)
        
        # Recorre los egresos
        for exp in self:
            # Valida que no haya un movimiento ya ligado al egreso
            if exp.move_id:
                continue
            
            ctx = self._context.copy()
            ctx.update({'check_move_validity':False})
            # Si hay un contacto seleccionado obtiene el lenguaje--
            if exp.partner_id:
                ctx.update({'lang': exp.partner_id.lang})
            
            # Inicializa las variables para generar el movimiento
            mov_lines = []
            
            # Obtiene el numero de la secuencia del movimiento
            exp_number = obj_seq.with_context(ctx).next_by_code('account.fiscal.statement.expense')
            mov_number = '/'
            if exp.journal_id.sequence_id:
                mov_number = exp.journal_id.sequence_id.with_context(ctx).next_by_id()
            
            #print "************* serie mov ************* ", mov_number
            #print "************* serie exp ************* ", exp_number
            
            # Genera el asiento contable
            mov = {
                'name': mov_number,
                'ref': exp_number,
                'journal_id': exp.journal_id.id,
                'period_id': exp.period_id,
                'date': exp.date,
                'narration': exp.notes,
                'company_id': exp.company_id.id,
                'to_check': False,
                'reference': 'account.fiscal.statement,' + str(exp.id)
            }
            move_id = move_obj.with_context(ctx).create(mov)
            
            # Genera las lineas de movimiento sobre el egreso
            move_line = {
                'journal_id': exp.journal_id.id,
                'period_id': exp.period_id,
                'name': '/',
                'account_id': exp.journal_id.default_debit_account_id.id,
                'move_id': move_id.id,
                'partner_id': exp.partner_id.id or False,
                'amount_currency': 0.0,
                'quantity': 1,
                'credit': exp.amount_total,
                'debit': 0.0,
                'date': exp.date,
                'ref': exp_number,
                'reference': 'account.fiscal.statement,' + str(exp.id)
            }
            new_id = move_line_obj.with_context(ctx).create(move_line)
            mov_lines.append(new_id)
            move_line = {
                'journal_id': exp.journal_id.id,
                'period_id': exp.period_id,
                'name': mov_number or '/',
                'account_id': exp.account_id.id,
                'move_id': move_id.id,
                'partner_id': exp.partner_id.id or False,
                'amount_currency': 0.0,
                'quantity': 1,
                'credit': 0.0,
                'debit': exp.amount_untaxed,
                'date': exp.date,
                'ref': exp_number,
                'reference': 'account.fiscal.statement,' + str(exp.id)
            }
            new_id = move_line_obj.with_context(ctx).create(move_line)
            mov_lines.append(new_id)
            # Agrega las lineas de movimiento sobre los impuestos
            for tax_line in exp.tax_line:
                move_line = {
                    'journal_id': exp.journal_id.id,
                    'period_id': exp.period_id,
                    'name': tax_line.name or '/',
                    'account_id': tax_line.account_id.id,
                    'move_id': move_id.id,
                    'partner_id': exp.partner_id.id or False,
                    'amount_currency': 0.0,
                    'quantity': 1,
                    'credit': 0.0,
                    'debit': tax_line.amount,
                    'date': exp.date,
                    'ref': exp_number,
                    'tax_id': tax_line.tax_id.id,
                    'tax_amount': tax_line.amount,
                    'base': tax_line.base,
                    'reference': 'account.fiscal.statement,' + str(exp.id)
                }
                new_id = move_line_obj.with_context(ctx).create(move_line)
                mov_lines.append(new_id)
            
            # Actualiza en el egreso el asiento contable y el estatus
            exp.write({'move_id': move_id.id, 'state': 'posted', 'date_posted': date, 'name': exp_number, 'number': exp_number})
            
        return True
    
    
    def action_validate_income(self):
        """ 
            Esta funcion Genera los asientos para el ingreso
        """
        # Actualiza los impuestos
        #self.action_update()
        # Asignacion inicial de variables
        aft_obj = self.env['account.fiscal.statement.tax']
        cur_obj = self.env['res.currency']
        #period_obj = self.env['account.period')
        journal_obj = self.env['account.journal']
        move_obj = self.env['account.move']
        move_line_obj = self.env['account.move.line']
        obj_seq = self.env['ir.sequence']
        date = time.strftime('%Y-%m-%d')
        #link_obj = self.env['links.get.request')
        #if context is None:
        #    context = {}
        
        #~ Valida que el objeto account.move se encuentre en las referencias
        #link_obj.validate_link(cr, uid, 'account.fiscal.statement', 'Income/Expense', context=None)
        
        # Recorre los ingresos
        for inc in self:
            # Valida que no haya un movimiento ya ligado al ingreso
            if inc.move_id:
                continue
            
            ctx = self._context.copy()
            # Si hay un contacto seleccionado obtiene el lenguaje--
            if inc.partner_id:
                ctx.update({'lang': inc.partner_id.lang})
            
            # Inicializa las variables para generar el movimiento
            mov_lines = []
            
            # Obtiene el numero de la secuencia del movimiento
            inc_number = obj_seq.with_context(ctx).next_by_code('account.fiscal.statement.income')
            mov_number = '/'
            if inc.journal_id.sequence_id:
                mov_number = inc.journal_id.sequence_id.with_context(ctx).next_by_id()
            
            #print "************* serie mov ************* ", mov_number
            #print "************* serie inc ************* ", inc_number
            
            # Genera el asiento contable
            mov = {
                'name': mov_number,
                'ref': inc_number,
                'journal_id': inc.journal_id.id,
                'period_id': inc.period_id,
                'date': inc.date,
                'narration': inc.notes,
                'company_id': inc.company_id.id,
                'to_check': False,
                'reference': 'account.fiscal.statement,' + str(inc.id)
            }
            move_id = move_obj.with_context(check_move_validity=False).create(mov)
            
            # Genera las lineas de movimiento sobre el ingreso
            move_line = {
                'journal_id': inc.journal_id.id,
                'period_id': inc.period_id,
                'name': '/',
                'account_id': inc.journal_id.default_debit_account_id.id,
                'move_id': move_id.id,
                'partner_id': inc.partner_id.id or False,
                'amount_currency': 0.0,
                'quantity': 1,
                'credit': 0.0,
                'debit': inc.amount_total,
                'date': inc.date,
                'ref': inc_number,
                'reference': 'account.fiscal.statement,' + str(inc.id)
            }
            new_id = move_line_obj.with_context(check_move_validity=False).create(move_line)
            
            mov_lines.append(new_id)
            move_line = {
                'journal_id': inc.journal_id.id,
                'period_id': inc.period_id,
                'name': mov_number or '/',
                'account_id': inc.account_id.id,
                'move_id': move_id.id,
                'partner_id': inc.partner_id.id or False,
                'amount_currency': 0.0,
                'quantity': 1,
                'credit': inc.amount_untaxed,
                'debit': 0.0,
                'date': inc.date,
                'ref': inc_number,
                'reference': 'account.fiscal.statement,' + str(inc.id)
            }
            new_id = move_line_obj.with_context(check_move_validity=False).create(move_line)
            mov_lines.append(new_id)
            # Agrega las lineas de movimiento sobre los impuestos
            for tax_line in inc.tax_line:
                move_line = {
                    'journal_id': inc.journal_id.id,
                    'period_id': inc.period_id,
                    'name': tax_line.name or '/',
                    'account_id': tax_line.account_id.id,
                    'move_id': move_id.id,
                    'partner_id': inc.partner_id.id or False,
                    'amount_currency': 0.0,
                    'quantity': 1,
                    'credit': tax_line.amount,
                    'debit': 0.0,
                    'date': inc.date,
                    'ref': inc_number,
                    'tax_id': tax_line.tax_id.id,
                    'tax_amount': tax_line.amount,
                    'base': tax_line.base,
                    'reference': 'account.fiscal.statement,' + str(inc.id)
                }
                new_id = move_line_obj.with_context(check_move_validity=False).create(move_line)
                mov_lines.append(new_id)
            
            # Actualiza en el ingreso el asiento contable y el estatus
            inc.with_context(self._context).write({'move_id': move_id.id, 'state': 'posted', 'date_posted': date, 'name': inc_number, 'number': inc_number})
            
            # Si tiene relacionado un balance cambia el estado del saldo a aplicado
            if inc.balance_line_id:
                inc.balance_line_id.write({'state': 'done'})
        return True
    
    
    def action_cancel_income(self):
        """ 
            Esta funcion elimina la poliza y pone el registro como cancelado
        """
        move_obj = self.env['account.move']
        for reg in self:
            if reg.state == 'posted':
                move_id = False
                if reg.move_id:
                    move_id = reg.move_id.id
                # Elimina la relacion con el movimiento y cambia el estado a cancelado
                reg.write({'state': 'cancel', 'move_id': False})
                
                # Elimina la poliza
                reg.move_id.button_cancel()
                reg.move_id.unlink()
        return True
    
    
    def action_cancel_to_draft(self):
        """ 
            Esta funcion Cambia un documento cancelado a borrador
        """
        for reg in self:
            reg.write({'state': 'draft', 'date_posted': False})

        return True
    
    #def _get_period(self):
    #    """
    #        Obtiene el periodo actual
    #    """
    #    if context is None: context = {}
    #    if context.get('period_id', False):
    #        return context.get('period_id')
    #    ctx = dict(context, account_period_prefer_normal=True)
    #    periods = self.env['account.period').find(cr, uid, context=ctx)
    #    return periods and periods[0] or False
    
    def _get_type_statement_default(self):
        """
            Obtiene el tipo de movimiento por default
        """
        if self._context is None: self._context = {}
        #print "************ context ********* ", context
        res = self.env['account.fiscal.statement.type'].search([('type','=', self._context.get('default_type', 'Income')),('active','=',True)])
        return res and res[0] or False
    
    def _get_amount_total(self):
        """
            Regresa el total a pagar enl los ingresos
        """
        
        for income in self:
            income.amount_untaxed = 0.0
            income.amount_tax = 0.0
            income.amount_total = income.amount
            
            amount_tax = 0.0
            
            # Recorre las lineas de impuestos y calcula el total
            for tax in income.tax_line:
                amount_tax += tax.amount
            # Actualiza el total de impuestos y monto total
            income.amount_tax = amount_tax
            income.amount_untaxed = income.amount - amount_tax
    
    @api.onchange('type_statement_id','amount','tax_line')
    
    def onchange_statement(self):
        """
            Actualiza la informacion que proviene del tipo de ingreso/egreso
        """
        type_statement = self.type_statement_id
        values = {}
        
        # Obtiene la cuenta del tipo de ingreso
        try:
            self.account_id = type_statement.account_id.id
            result_values = []
            percent_total = 1
            # Obtiene el porcentaje total del total del importe mas impuestos
            for tax in type_statement.tax_ids:
                percent_total += tax.amount
            #print "*************** percent_total ****** ", percent_total
            
            # Obtiene los impuestos y los agrega
            for tax in type_statement.tax_ids:
                # Genera los impuestos para el modelo
                base = amount/percent_total
                amount_tax = (amount * tax.amount)/percent_total
                result_values.append([0, False, {'name': tax.name, 'tax_id': tax.id, 'percent': tax.amount, 'account_id': tax.cash_basis_account_id.id, 'base': base, 'amount': amount_tax}])
            #print "****** tax line *************** ", tax_line
            #Elimina las lineas anteriores de la lista
            for line in tax_line:
                if line[0] != 0:
                    result_values.append([2, line[1], line[2]])
            
            self.tax_line = result_values
            #return {'value': values}
        except Exception:
            return {}

    @api.onchange('journal_id')
    
    def onchange_journal_id(self):
        """
            Actualiza la moneda del ingreso segun el diario
        """
        journal = self.journal_id
        currency_id = journal.default_debit_account_id.currency_id.id
        if not currency_id:
            currency_ids = self.env['res.currency'].search([('name', '=', 'MXN'),])
            if currency_ids:
                currency_id = currency_ids[0]
        if currency_id:
            self.currency_id = currency_id
        # Obtiene la moneda
        
    # @api.onchange('amount','tax_line')
    # 
    # def onchange_amount(self):
    #     """
    #         Actualiza la moneda del ingreso segun el diario
    #     """
    #     #print "********** onchange amount ************ "
    #     #print "***************** amount **************** ", amount
    #     #print "***************** tax_line **************** ", tax_line
        
    #     if self.amount == 0 and self.tax_line == []:
    #         continue
        
    #     percent_total = 1
    #     amount_tax = 0.0
    #     tax_ids = []
        
    #     # Recorre las lineas de impuestos y calcula el porcentaje total
    #     for line in self.tax_line:
    #         #print "*************** line *********** ", line
    #         if line[0] == 0:
    #             percent_total += line.tax_id.percent
    #         elif line[0] == 4 or line[0] == 1:
    #             #print "************ es modificado ************ "
    #             if not line.tax_id:
    #                 #print "*************** obtiene la linea de impuesto ********* "
    #                 statement_tax = self.statement_id
    #                 percent_total += statement_tax.percent
    #             else:
    #                 #print "************ obtiene de la linea el valor ********** ", line[2].get('percent',0.0)
    #                 percent_total += line[2].get('percent',0.0)
                
    #     #print "********** total percent *********** ", percent_total
    #     for line in tax_line:
    #         retorno = 0
    #         # Valida si es nuevo registro
    #         if line[0] == 0:
    #             value = line[2]
    #         # Valida si es un registro modificado o guardado
    #         elif line[0] == 4 or line[0] == 1:
    #             # Valor de retorno para el detalle
    #             retorno = 1
    #             # Valida que sea un registro y que contenga el valor que necesita
    #             if not line[2]:
    #                 statement_tax = self.env['account.fiscal.statement.tax').browse(cr, uid, line[1], context=context)
    #                 #print "************** statement tax ********************* ", statement_tax
    #                 value = {
    #                     'base': statement_tax.base,
    #                     'amount': statement_tax.amount,
    #                     'percent': statement_tax.percent
    #                 }
    #             elif not line[2]['percent']:
    #                 statement_tax = self.env['account.fiscal.statement.tax').browse(cr, uid, line[1], context=context)
    #                 #print "************** statement tax ********************* ", statement_tax
    #                 value = {
    #                     'base': statement_tax.base,
    #                     'amount': statement_tax.amount,
    #                     'percent': statement_tax.percent
    #                 }
    #             else:
    #                 value = line[2]
    #         else:
    #             continue
            
    #         #print "************* value *************** ", value
            
    #         base = amount/percent_total
    #         amount_tax_line = (amount * value['percent'])/percent_total
            
    #         value['base'] = base
    #         value['amount'] = amount_tax_line
    #         amount_tax += amount_tax_line
    #         tax_ids.append([retorno, line[1], value])
    #     values['tax_line'] = tax_ids 
    #     values['amount_untaxed'] = amount - amount_tax
    #     values['amount_tax'] = amount_tax
    #     values['amount_total'] = amount
    #     # Obtiene la moneda
    #     return {'value': values}
    
    
    def action_update(self):
        """
            Actualiza la tabla de impuestos y recalcula el total
        """
        percent_total = 1.0
        amount_tax = 0.0
        # Recorre los registros
        raise UserError(_('aqui'))
        for stmt in self:
            # Obtiene el total de porcentaje de impuestos
            for line in stmt.tax_line:
                percent_total += line.percent
            # Recalcula por cada linea su impuesto
            for line in stmt.tax_line:
                base = stmt.amount/percent_total
                amount_tax_line = (stmt.amount * line.percent)/percent_total
                amount_tax += amount_tax_line
                line.write({'base': base, 'amount': amount_tax_line})
            stmt.write({})
        return True
    
    @api.onchange('amount','tax_line')
    
    def onchange_tax_line(self):
        """
            Actualiza los totales del ingreso
        """
        #print "********** get total tax line ************ "
        
        if self.amount > 0:
    #        percent_total = 1
    #        amount_tax = 0.0
    #        tax_ids = []
            
        
        
        #print "***************** amount **************** ", amount
        #print "***************** tax_line **************** ", tax_line
        
        # Recorre las lineas de impuestos y calcula el porcentaje total
            amount_tax = 0
            for line in self.tax_line:
                if line.tax_id.amount > 0:
                    amount_tax += self.amount * (line.tax_id.amount / 100)

            self.amount_untaxed = self.amount
            self.amount_tax = amount_tax
            self.amount_total = self.amount + amount_tax
            #print "************* line *************** ", line
    #         if line[0] == 0:
    #             percent_total += line[2].get('percent',0.0)
    #         elif line[0] == 4 or line[0] == 1:
    #             if not line[2] or line[2]['percent']:
    #                 statement_tax = self.statement_id
    #                 percent_total += statement_tax.percent
    #             else:
    #                 percent_total += line[2].get('percent',0.0)
        
    #     for line in tax_line:
    #         retorno = 0
    #         # Valida si es nuevo registro
    #         if line[0] == 0:
    #             value = line[2]
    #         # Valida si es un registro modificado o guardado
    #         elif line[0] == 4 or line[0] == 1:
    #             # Valor de retorno para el detalle
    #             retorno = 1
    #             # Valida que sea un registro y que contenga el valor que necesita
    #             if not line[2]:
    #                 statement_tax = self.env['account.fiscal.statement.tax').browse(cr, uid, line[1], context=context)
    #                 value = {
    #                     'base': statement_tax.base,
    #                     'amount': statement_tax.amount,
    #                     'percent': statement_tax.percent
    #                 }
    #             elif not line[2]['percent']:
    #                 statement_tax = self.env['account.fiscal.statement.tax').browse(cr, uid, line[1], context=context)
    #                 value = {
    #                     'base': statement_tax.base,
    #                     'amount': statement_tax.amount,
    #                     'percent': statement_tax.percent
    #                 }
    #             else:
    #                 value = line[2]
    #         else:
    #             continue
            
    #         base = amount/percent_total
    #         amount_tax_line = (amount * value['percent'])/percent_total
            
    #         line.base = base
    #         line.amount = amount_tax_line
    #         amount_tax += amount_tax_line
    #         tax_ids.append([retorno, line[1], value])
    #     self.tax_line = tax_ids 
    #     self.amount_untaxed = amount - amount_tax
    #     self.amount_tax = amount_tax
    #     self.amount_total = amount
        # Obtiene la moneda
    
    def _check_statement(self):
        """
            Indica True si ya fue conciliado con los movimientos del banco
        """
        # Recorre los registros
        for statement in self:
            # Obtiene la base del impuesto
            statement.concilie_bank = True if statement.statement_id else False

    name = fields.Char('Nombre', size=64, readonly=True, states={'draft':[('readonly',False)]}, default='/')
    journal_id = fields.Many2one('account.journal', 'Diario', required=True, readonly=True, states={'draft':[('readonly',False)]})
    amount = fields.Float('Importe', digits='Account', required=True, readonly=True, states={'draft':[('readonly',False)]}, default=0.0)
    amount_untaxed = fields.Float(string='Subtotal', multi="total", store=True, readonly=True, digits= dp.get_precision('Account'))
    amount_tax = fields.Float(string='Impuestos', multi="total", store=True, readonly=True, digits= dp.get_precision('Account'), default=0.0)
    amount_total = fields.Float(string='Total', multi="total", store=True, readonly=True, digits= dp.get_precision('Account'), default=0.0)
    period_id = fields.Date('Periodo de registro', required=True, readonly=True, states={'draft':[('readonly',False)]}, default=fields.Date.today)
    account_id = fields.Many2one('account.account', 'Cuenta', required=True, readonly=True, states={'draft':[('readonly',False)]}, help="Cuenta donde se registra el ingreso.")
    type =fields.Selection([
            ('income','Ingreso'),
            ('expense','Egreso')],'Tipo', readonly=True, default='income')
    state = fields.Selection(
            [('draft','Borrador'),
             ('cancel','Cancelado'),
             ('posted','Aplicado')
            ], 'Estatus', readonly=True, size=32, track_visibility='onchange',
            help=' * The \'Borrador\' Estado utilizado para indicar nuevos ingresos. \
                        \n* The \'Aplicado\' El estado esta aplicado en la contabilidad \
                        \n* The \'Cancelado\' El estado es utilizado cuando se cancela el ingreso (No puedes cancelar ingresos aplicados).', default='draft')
    date = fields.Date('Fecha', required=True, readonly=True, states={'draft':[('readonly',False)]}, index=True, default=fields.Date.today)
    date_posted = fields.Date('Fecha Validacion', readonly=True, index=True)
    partner_id = fields.Many2one('res.partner', 'Contacto', readonly=True, states={'draft':[('readonly',False)]})
    currency_id = fields.Many2one('res.currency', 'Moneda', required=True, readonly=True, states={'draft':[('readonly',False)]}, track_visibility='always')
    tax_line = fields.One2many('account.fiscal.statement.tax', 'statement_id', 'Lineas de Impuestos', readonly=True, states={'draft':[('readonly',False)]})
    move_id = fields.Many2one('account.move', 'Asiento Contable', readonly=True, index=1, ondelete='restrict')
    move_ids = fields.One2many('account.move.line', related='move_id.line_ids', string='Apuntes Contables', readonly=True)
    number = fields.Char(related='move_id.name', readonly=True, size=64, relation='account.move', store=True, string='Numero')
    type_statement_id = fields.Many2one('account.fiscal.statement.type', string='Tipo Movimiento', required=True, readonly=True, states={'draft':[('readonly',False)]}, default=_get_type_statement_default)
    notes = fields.Text('Notas')
    ref = fields.Char('Referencia', size=128)
    company_id = fields.Many2one('res.company', related='account_id.company_id', string='Company', store=True, readonly=True)
    statement_id = fields.Many2one('account.bank.statement', 'Statement', index=True, ondelete='restrict', help="conciliacion sobre el pago")
    concilie_bank = fields.Boolean(compute='_check_statement', store=True, string="Conciliado", default=False)
        # Informacion sobre saldo
    balance_id = fields.Many2one('account.fiscal.balance', 'Saldo', index=True, ondelete='cascade', readolny=True)
    balance_line_id = fields.Many2one('account.fiscal.balance.line', 'Linea de Saldo', index=True, ondelete='cascade', readonly=True)

AccountFiscalStatement()

class AccountFiscalStatementTax(models.Model):
    _name = "account.fiscal.statement.tax"
    _description = "Statement Tax"
    
    def _get_amount_tax(self):
        """
            Obtiene el monto a aplicar con los impuestos
        """
        for line in self:
            line.amount = line.base * line.percent
        
    @api.onchange('tax_id')
    
    def onchange_tax(self):
        """
            Actualiza los campos relacionados con los impuestos
        """
        percent = 0
        if self.tax_id.amount > 0:
            percent = self.tax_id.amount / 100

        self.base = self.statement_id.amount / (1 + percent)


        self.amount = self.statement_id.amount * percent
        tax = self.tax_id
   
        self.name = self.tax_id.name
        self.percent = self.tax_id.amount
        self.account_id = self.tax_id.cash_basis_account_id.id
        #values['base'] = base_amount
        #values['amount'] = base_amount * values['percent']
        #print "******************* values ********************* ", values
        # Obtiene la moneda
    

    statement_id = fields.Many2one('account.fiscal.statement', 'Invoice Line', ondelete='cascade', index=True)
    name = fields.Char('Nombre', size=64, required=True)
    account_id = fields.Many2one('account.account', 'Cuenta', required=True, domain=[('type','<>','view'),('type','<>','income'), ('type', '<>', 'closed')])
    base = fields.Float('Base', digits=dp.get_precision('Account'), default=0.0)
    amount = fields.Float(string="Importe", store=True, digits=dp.get_precision('Account'), default=0.0)
    tax_id = fields.Many2one('account.tax', 'Impuesto', required=True, help="Impuesto a aplicar al gasto.")
    percent = fields.Float('Porcentaje', digits=dp.get_precision('Account'))  
    
AccountFiscalStatementTax()

class AccountTax(models.Model):
    _inherit = 'account.tax'

    statement_id = fields.Many2one('account.fiscal.statement', string="Declaracion Fiscal")

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
