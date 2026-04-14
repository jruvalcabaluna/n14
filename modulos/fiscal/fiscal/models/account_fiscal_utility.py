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
from datetime import datetime, timedelta, date
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import time

from odoo import SUPERUSER_ID
from odoo import fields, api, models
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round

import odoo.addons.decimal_precision as dp

# ---------------------------------------------------------
# Account fiscal utility - Perdida/Utilidad Fiscal
# ---------------------------------------------------------

class AccountFiscalUtility(models.Model):
    _name = 'account.fiscal.utility'
    _description = 'Account Fiscal Utility'
    _order = 'fiscalyear asc'

    
    @api.onchange('utility')
    def onchange_utility(self):
        """
            Actualiza el remanente
        """
        #print "************ utility *********** ", utility
        remnant = 0.0
        for record in self:
            if record.utility < 0.0:
                remnant = record.utility * -1
                #print "************ remnant ******** ", remnant
        record.remnant = remnant
    
    
    def get_config_code_id(self):
        """
            Obtiene el codigo fiscal que esta configurado para obtener la utilidad fiscal
        """
        code_id = False
        for record in self:
            record._cr.execute(
                """ select id as id, code_id as code_id 
                    from account_fiscal_config_settings 
                    order by id desc limit 1 """)
            dat = record._cr.dictfetchall()
            #print "************* dat ************ ", dat
            code_id = dat and dat[0]['code_id'] or False
            #print "************ code_id ************** ", code_id
        return code_id or False
    
    
    def get_config_utility(self):
        """
            Obtiene la configuracion de los codigos fiscales que afectan la perdida/utilidad
        """
        config_id = False
        for record in self:
        #res = {
        #    'code_id': False,
        #    'result_code_id': False,
        #    'balance_code_id': False,
        #    'balance_code_id2': False
        #}
            record._cr.execute(
                """ select id as id
                    from account_fiscal_config_settings 
                    order by id desc limit 1 """)
            dat = record._cr.dictfetchall()
            #print "************* dat ************ ", dat
            config_id = dat and dat[0]['id'] or False
            #print "************ id ************** ", config_id
            # Obtiene la configuracion de la utilidad
            if config_id:
                config = self.env['account.fiscal.config.settings'].browse(config_id)
                record.code_id = config.code_id.id
                record.result_code_id = config.result_code_id.id
                record.balance_code_id = config.balance_code_id.id
                record.balance_code_id2 = config.balance_code_id2.id
        #return res
    
    
    def get_value_code(self, code_id, fiscalyear):
        """
            Retorna el valor del codigo fiscal sobre el ejercicio
        """
        amount = 0.0
        # Obtiene el año fiscal actual sobre el historial
        self._cr.execute("""
            select
                case when sum(value) <> 0 then sum(value) else 0.0 end as value
            from
                account_fiscal_code_history_line
            where code_id = %s"""%(code_id))#,fiscalyear))
        dat = self._cr.dictfetchall()
        if dat:
            amount = dat and dat[0]['value'] or False
        #print "**************** amount **************** ", amount
        return amount
    
    
    def get_remnant(self):
        """
            Obtiene el remanente disponible sobre perdida fiscal
        """
        # Obtiene el año del periodo
        period_id = self._get_period_default()
        year = self.get_year_period(period_id)
        year = year - 10
        remnant = 0.0
        # Obtiene el periodo actual
        util_ids = self.with_context(self._context).search([('state','=','open'),('remnant','>',0.0),('fiscalyear','>=',year)])
        if util_ids:
            for util in util_ids:
                remnant += util.remnant_update
        return remnant
    
    def action_confirm(self):
        """
            Cambia el estado del documento a abierto o cerrado
        """
        line_obj = self.env['account.fiscal.utility.line']
        amortized_values = {}
        close_ids = []
        
        # Recorre los registros
        for util in self:
            # Busca que no se encuentre otro documento para el mismo ejercicio fiscal 
            util_ids = self.with_context(self._context).search([('state','in',['open','close']),('fiscalyear', '=', util.fiscalyear)])
            # Valida si encontro documentos para ese ejercicio fiscal
            if util_ids:
                raise UserError(_('Error Validacion', 'Ya existe un documento de Perdida Fiscal con el periodo %s.'%(util.fiscalyear)))
            
            # Valida que en el movimiento no haya ejercicios cerrados en las lineas de perdida fiscal
            line_ids = line_obj.with_context(self._context).search([('fiscalyear_amortized','=',util.fiscalyear)])
            
            if util.remnant <= 0.0:
                # Recorre los registros de los montos amortizados
                for amortized in util.amortized_ids:
                    amortized_values[amortized.fiscalyear] = amortized.remnant_amortized
            
            # Recorre las lineas de los ejercicios
            for line in line_ids:
                # Valida que la linea no este cerrada
                if line.close == True:
                    if amortized_values.get(line.fiscalyear, False):
                        raise UserError(_('Error Validacion', 'El ejercicio %s no se puede aplicar porque la perdida fiscal del ejercicio ya esta cerrada.'%(line.fiscalyear)))
                    continue
                # Actualiza el monto a amortizar
                line.with_context(self._context).write({'close': True, 'remnant_amortized': amortized_values.get(line.fiscalyear, 0.0)})
            
            state = 'open'
            # Valida si el registro tiene remanente
            if util.remnant <= 0.0:
                # Cambia el estatus a cerrado
                state = 'close'
            
            balance_id = False
            # Revisa si aplica el saldo fiscal en la utilidad
            if util.utility > 0.0 and util.balance <= 0.0:
                # Registra el saldo fiscal si el saldo es negativo y actualiza el registro de utilidad
                balance = util.balance * -1
                balance_id = self.with_context(self._context).create_fiscal_balance(balance)
                util.with_context(self._context).write({'state': state, 'balance_id': balance_id})
            
            # Revisa si aplica el saldo fiscal en la perdida
            if util.utility <= 0.0 and util.balance2 >= 0.0:
                # Registra el saldo fiscal si el saldo es negativo y actualiza el registro de utilidad
                balance = util.balance2
                balance_id = self.create_fiscal_balance(cr, uid, balance, context=context)
                self.write(cr, uid, [util.id], {'state': state, 'balance_id': balance_id}, context=context)
            
            # Revisa si hay documentos sin cerrar y con utilidad en cero
            util_ids = self.search(cr, uid, [('state','in',['open'])], context=context)
            # Valida si encontro documentos para ese ejercicio fiscal
            if util_ids:
                for util in util_ids:
                    if util.remnant == 0:
                        close_ids.append(util.id)
            if len(close_ids) > 0:
                close_ids.with_context(self._context).write({'state': state})
        return True
    
    def action_re_open(self):
        """
            Cambia el estado a abierto del documento
        """
        # Recorre los registros
        for util in self:
            state = 'open'
            # Valida si el registro tiene remanente
            if util.remnant <= 0.0:
                # Cambia el estatus a cerrado
                state = 'close'
            util.with_context(self._context).write({'state': state})
        return True
    
    def _get_period_default(self):
        for record in self:
            record.period = str(date.today().month)
    
    def get_period_ant(self, period_id):
        """
            Obtiene el valor del periodo anterior
        """
        #self._cr.execute("""
        #    select
        #        id
        #    from
        #        account_period as p
        #    where
        #        extract(year from p.date_start) = (select extract(year from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
        #        and extract(month from p.date_start) = (select extract(month from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
        #        and p.special=False"""%(period_id,period_id))
        #for record in self:
        period = str(date.today().month - timedelta(months=1))
            #period_id = False
        #for value in self._cr.fetchall():
        #    period_id = value[0]
        #    break
        return period
    
    def get_month_period(self, period_id):
        """
            Obtiene el mes del periodo
        """
        #self._cr.execute("""
        #    select
        #        extract(month from p.date_start) as month
        #    from
        #        account_period as p
        #    where p.id = %s"""%(period_id))
        month = date.today().month#0.0
        #for value in self._cr.fetchall():
        #    month = value[0]
        #    break
        return int(month)
    
    def get_year_period(self,period_id):
        """
            Obtiene el año del periodo
        """
        #self._cr.execute("""
        #    select
        #        extract(year from p.date_start) as year
        #    from
        #        account_period as p
        #    where p.id = %s"""%(period_id))
        year = date.today().year#0.0
        #for value in self._cr.fetchall():
        #    year = value[0]
        #    break
        return int(year)
    
    def create_fiscal_balance(self, balance):
        """
            Crea un saldo fiscal sobre el saldo obtenido, de ser negativo y lo carga al impuesto preconfigurado
        """
        balance_id = False
        if balance > 0:
            # Obtiene el codigo fiscal del que se va a obtener la utilidad del ejercicio fiscal
            config = self.with_context(self._context).get_config_utility()
            
            # Valida que este registrado el codigo fiscal en la configuracion
            if config['balance_code_id'] == False:
                raise UserError(_('Error Validacion', u'Para continuar con la aplicacion, debe tener completa la configuracion de Perdida/Utilidad Fiscal. Revisar en configuracion de Codigos Fiscales '))
            
            # Obtiene del codigo si es anual, mensual y el periodo sobre el que aplica
            code = self.env['account.fiscal.code'].with_context(self._context).browse(onfig['balance_code_id'])
            
            type_code = 'year'
            if code.type == 'period':
                type_code = 'month'
            
            # Crea un nuevo registro sobre los saldos fiscales
            balance_id = self.env['account.fiscal.balance'].with_context(self._context).create({
                'amount': balance,
                'balance': balance,
                'code_id': config['balance_code_id'],
                'type_code': type_code,
                'period_id': code.period_id.id,
                'fiscalyear_id': code.period_id.fiscalyear_id.id,
                'state': 'open',
                'type': 'code'
                })
        return balance_id
    
    def update_utility(self, fiscalyear, fiscalyear_id, closed=True):
        """
            Actualiza la perdida fiscal de los ejercicios fiscales y registra el nuevo ejercicio
        """
        # Obtiene el codigo fiscal del que se va a obtener la utilidad del ejercicio fiscal
        config = self.with_context(self._context).get_config_utility()
        
        # Valida que este registrado el codigo fiscal en la configuracion
        if config['code_id'] == False or config['result_code_id'] == False or config['balance_code_id'] == False:
            raise UserError(_('Error Validacion', u'Para continuar con la aplicacion, debe tener completa la configuracion de Perdida/Utilidad Fiscal. Revisar en configuracion de Codigos Fiscales '))
        
        # Obtiene la utilidad del ejercicio fiscal, el total a pagar y el saldo
        utility = self.with_context(self._context).get_value_code(config['code_id'], fiscalyear_id)
        result = self.with_context(self._context).get_value_code(config['result_code_id'], fiscalyear_id)
        balance = self.with_context(self._context).get_value_code(config['balance_code_id'], fiscalyear_id)
        balance2 = self.with_context(self._context).get_value_code(config['balance_code_id2'], fiscalyear_id)
        
        # Inicializa variables
        line_obj = self.env['account.fiscal.utility.line']
        amortized_obj = self.env['account.fiscal.utility.amortized']
        inpc_obj = self.env['account.fiscal.inpc']
        date = time.strftime('%Y-%m-%d')
        total = utility if utility > 0.0 else 0.0
        state = 'draft'
        close_ids = []
        month = 0
        balance_id = False
        
        # Obtiene el año del periodo
        period_id = self.with_context(self._context)._get_period_default()
        year = self.with_context(self._context).get_year_period(period_id)
        limit_year = year - 10
        
        # Valida si se cierra el ejercicio fiscal o no
        if closed == True:
            state = 'open'
            # Revisa si aplica el saldo fiscal en la perdida
            if utility > 0.0 and balance < 0.0:
                balance = balance * -1
                # Registra el saldo fiscal si el saldo es negativo
                balance_id = self.with_context(self._context).create_fiscal_balance(balance)
            
            # Si la utilidad viene de una perdida revisa si hay saldo en positivo
            if utility < 0.0 and balance2 > 0.0:
                # Registra el saldo fiscal si el saldo es positivo
                balance_id = self.with_context(self._context).create_fiscal_balance(balance2)
        
        # Elimina los registros anteriores al documento registrado
        util_ids = self.with_context(self._context).search([('state','in',['draft']),('fiscalyear', '=', fiscalyear)])
        # Valida si encontro documentos para ese ejercicio fiscal
        if util_ids:
            util_ids.with_context(self._context).unlink()
        line_ids = line_obj.with_context(self._context).search([('fiscalyear_amortized', '=', fiscalyear)])
        # Valida si encontro documentos para ese ejercicio fiscal
        if line_ids:
            line_ids.with_context(self._context).unlink()
        
        # Valida si se cierra el ejercicio fiscal o no
        if closed == True:
            state = 'open'
        
        # Si la utilidad es negativa registra una nueva perdida fiscal
        if utility < 0:
            values = {
                'fiscalyear': fiscalyear,
                'utility': utility,
                'remnant': utility * -1,
                'total': result,
                'balance': balance,
                'balance2': balance2,
                'state': state,
                'last_fiscalyear': fiscalyear,
                'date': date,
                'date_update': date,
                'balance_id': balance_id
            }
        # Actualiza el registro en base a la perdida fiscal obtenida
        else:
            values = {
                'fiscalyear': fiscalyear,
                'utility': utility,
                'total': result,
                'remnant': 0.0,
                'balance': balance,
                'balance2': balance2,
                'state': state,
                'last_fiscalyear': fiscalyear,
                'date': date,
                'date_update': date,
                'balance_id': balance_id
            }
        
        # Crea el nuevo registro
        util_id = self.with_context(self._context).create(values)
        
        # Obtiene el periodo actual
        util_ids = self.with_context(self._context).search([('state','=','open')])
        if util_ids:
            for util in util_ids:
                # Valida que la utilidad sea menor a 10 años o el remanente es igual a cero
                if (util.fiscalyear < limit_year) or util.remnant == 0.0:
                    close_ids.append(util.id)
                    continue
                
                # Valida que esten registrados los necesarios para actualizar la informacion
                if util.last_inpc_id == False or util.next_inpc_id == False:
                    raise UserError(_('Warning! \n Debe tener disponible la informacion de los inpc para poder actualizar el remanente!'))
                
                # Obtiene el mes aplicado en el inpc
                month = util.next_inpc_id.period
                if total > 0.0:
                    # Resta de la perdida actualizada la perdida a amortizar
                    if total < util.remnant_update:
                        # Actualiza la perdida
                        line_id = line_obj.with_context(self._context).create({
                            'utility_id': util.id,
                            'remnant_before': util.remnant,
                            'inpc_id1': util.last_inpc_id.id,
                            'inpc_id2': util.next_inpc_id.id,
                            'remnant_amortized': total,
                            'fiscalyear_amortized': fiscalyear,
                            'close': closed})
                        # Actualiza el valor amortizado en el documento donde dio positivo
                        amortized_id = amortized_obj.create({
                            'utility_id': util_id,
                            'remnant_before': util.remnant_update,
                            'remnant_amortized': total,
                            'fiscalyear': util.fiscalyear
                        })
                        total = 0.0
                    # Si el total es mayor o igual actualiza el monto en base a la cantidad disponible
                    elif total >= util.remnant_update:
                        total = total - util.remnant_update
                        #print "************** total ", total, "  - remanente  ", util.remnant_update
                        # Actualiza la perdida
                        line_id = line_obj.with_context(self._context).create({
                            'utility_id': util.id,
                            'remnant_before': util.remnant,
                            'inpc_id1': util.last_inpc_id.id,
                            'inpc_id2': util.next_inpc_id.id,
                            'remnant_amortized': util.remnant_update,
                            'fiscalyear_amortized': fiscalyear,
                            'close': closed })
                        # Actualiza el valor amortizado en el documento donde dio positivo
                        amortized_id = amortized_obj.create({
                            'utility_id': util_id,
                            'remnant_before': util.remnant_update,
                            'remnant_amortized': util.remnant_update,
                            'fiscalyear': util.fiscalyear
                        })
                        if closed == True:
                            # Actualiza el remanente del registro
                            util.with_context(self._context).write({
                                'state': 'close'})
                # Actualiza la perdida fiscal
                else:
                    # Actualiza la perdida
                    line_id = line_obj.with_context(self._context).create({
                        'utility_id': util.id,
                        'remnant_before': util.remnant,
                        'inpc_id1': util.last_inpc_id.id,
                        'inpc_id2': util.next_inpc_id.id,
                        'remnant_amortized': 0.0,
                        'fiscalyear_amortized': fiscalyear,
                        'close': closed })
        
        # Actualiza fecha
        util_ids.with_context(self._context).write({'date_update': date})
        
        if len(close_ids) > 0:
            close_ids.with_context(self._context).write({'state': 'close'})
        
        # Actualiza el total de la utilidad
        #if total > 0.0:
        #    self.write(cr, uid, [util_id], {'total': total}, context=context)
        
        return util_id
    
    def _get_remnant_update(self):#, field_names, arg, context=None, query='', query_params=()):
        """
            Obtiene el remanente actualizado de la perdida del ejercicio
        """
        # Inicializa variables
        inpc_obj = self.env['account.fiscal.inpc']
        inpc_prev = 0.0
        inpc_cur = 0.0
        inpc2 = 0
        next_inpc = False
        update_factor = 0.0
        res = {}
        
        # Obtiene el mes actual y el año del periodo
        period_id = self.with_context(self._context)._get_period_default()
        month = self.with_context(self._context).get_month_period(period_id)
        year = self.with_context(self._context).get_year_period(period_id)
        
        # Recorre los registros
        for util in self:
            # Valida que este confirmado el documento para generar el calculo
            if util.state != 'open' and util.state != 'draft':
                res[util.id] = {
                    'remnant_update': 0.0,
                    'next_inpc_id': next_inpc,
                }
                continue
            # Valida que haya utilidad negativa
            if util.utility > 0.0:
                res[util.id] = {
                    'remnant_update': 0.0,
                    'next_inpc_id': next_inpc,
                }
                continue
            # Obtiene el inpc del ejercicio fiscal
            if util.last_fiscalyear >= util.fiscalyear and len(util.line_ids) == 0:
                # Obtiene el inpc de diciembre del año del ejercicio fiscal
                inpc_ids = inpc_obj.search([('fiscalyear','=',util.fiscalyear),('period','=',12)])
                next_inpc = inpc_ids[0] if inpc_ids else False
            else:
                # Obtiene el inpc de diciembre del año en curso
                inpc_ids = inpc_obj.search([('fiscalyear','=',util.last_fiscalyear + 1),('period','=',6)])
                next_inpc = inpc_ids[0] if inpc_ids else False
            #print "************** next inpc *********** ", next_inpc
            
            # Valida si el año del ejercicio es igual al actual
            if util.last_fiscalyear >= year:
                res[util.id] = {
                    'remnant_update': util.remnant,
                    'next_inpc_id': next_inpc
                }
            elif util.last_fiscalyear < year:
                if util.last_fiscalyear == year - 1:
                    # Si el mes es menor a junio, deja el monto del remanente actual
                    if month < 6:
                        res[util.id] = {
                            'remnant_update': util.remnant,
                            'next_inpc_id': next_inpc
                        }
                        continue
                #    else:
                #        # Actualiza el valor del inpc sobre el ultimo periodo aplicado y junio del año en curso
                #        inpc2 = next_inpc
                #else:
                #    # Actualiza el valor del inpc sobre el ultimo periodo aplicado y junio del año en curso
                #    inpc2 = inpc_obj.get_inpc(cr, uid, 6, year-1, context=context)
            
            # Valida que esten registrados los inpc
            if next_inpc == False:
                raise UserError(_(_('Warning! \n Debe tener disponible la informacion de los inpc para poder actualizar el remanente!')))
                
            # Obtiene el valor de los inpc
            inpc_prev = util.last_inpc_id.value or 0.0
            inpc_cur = inpc_obj.with_context(self._context).get_value(next_inpc)
            #print "************** inpc_prev ********** ", inpc_prev
            #print "************** inpc_cur ********** ", inpc_cur
            
            # Actualiza el remanente
            if inpc_prev != 0:
                update_factor = inpc_cur/inpc_prev
            #print "************** factor de actualizacion ******* ", update_factor
            #print "************* perdida actualizada - ", util.fiscalyear, " ********* ", util.remnant * update_factor
            res[util.id] = {
                'remnant_update': util.remnant * update_factor,
                'next_inpc_id': next_inpc
            }
        return res
    
    
    def _get_last_fiscalyear(self):#, field_names, arg, context=None, query='', query_params=()):
        """
            Obtiene el ultimo año de la depreciacion del ejercicio fiscal
        """
        inpc_obj = self.env['account.fiscal.inpc']
        res = {}
        # Recorre los registros
        for util in self:
            fiscalyear = False
            have_lines = False
            last_inpc = False
            remnant = 0.0
            # Si tiene utilidad revisa cual es el año siguiente
            if util.utility < 0.0 and (util.state == 'draft' or util.state == 'open', util.state == 'close'):
                num_lines = len(util.line_ids)
                if num_lines > 0:
                    have_lines = True
                    self._cr.execute(
                        """ select fiscalyear_amortized as fiscalyear, inpc_id2, remnant 
                            from account_fiscal_utility_line where utility_id = %s 
                            order by fiscalyear desc limit 1 """%(util.id,))
                    dat = self._cr.dictfetchall()
                    #print "************ dat ********* ", dat
                    fiscalyear = dat and dat[0]['fiscalyear'] or False
                    last_inpc = dat and dat[0]['inpc_id2'] or False
                    remnant = dat and dat[0]['remnant'] or 0.0
                    
                if fiscalyear == False:
                    fiscalyear = util.fiscalyear
                if last_inpc == False:
                    remnant = util.utility * -1
                    have_lines = False
                    # Obtiene el inpc de julio del año en curso
                    inpc_ids = inpc_obj.search([('fiscalyear','=',fiscalyear),('period','=',7)])
                    last_inpc = inpc_ids[0] if inpc_ids else False
            #print "********** remnant ********** ", remnant
            # Actualiza el resultado
            util.last_fiscalyear = fiscalyear
            util.have_lines = have_lines
            util.last_inpc_id = last_inpc
            util.remnant = remnant
            
        return True#res
    
    def _get_currency(self):
        """
            Obtiene la moneda de la compañia por default
        """
        res = self.env['res.users'].with_context(self._context).browse(self._uid).company_id.currency_id.id
        return res
    
    
    date = fields.Date('Fecha creacion', default= fields.Date.today)
    fiscalyear = fields.Integer('Ejercicio Fiscal', size=4)
    utility = fields.Float('Utilidad Fiscal', digits=(16,4))
        #'remnant': fields.float('Remanente', digits=(16,4)),
    remnant = fields.Float(compute='_get_last_fiscalyear', digits=(16,4), string='Remanente', store=False, multi='lastyear')
    total = fields.Float('Total Pagado', digits=(16,4))
    balance = fields.Float('Saldo Fiscal', digits=(16,4))
    balance2 = fields.Float('Saldo Fiscal', digits=(16,4))
    state = fields.Selection([('draft','Borrador'),
                                    ('open','Abierto'),
                                    ('close','Cerrado'),
                                    ('cancel','Cancelado'),], 'Estado', required=True, default= 'draft')
    line_ids = fields.One2many('account.fiscal.utility.line', 'utility_id', 'Perdida Fiscal', ondelete='cascade')
    amortized_ids = fields.One2many('account.fiscal.utility.amortized', 'utility_id', 'Utilidad Fiscal amortizada', ondelete='cascade')
    info = fields.Text('Comentarios')
        # Calcular remanente actualizado
    remnant_update = fields.Float(compute='_get_remnant_update', string="Perdida Actualizada", store=False, multi='rupdate')
        #'inpc1': fields.function(_get_remnant_update, string="INPC1", type='integer', store=False, multi='rupdate'),
        #'inpc2': fields.function(_get_remnant_update, string="INPC2", type='integer', store=False, multi='rupdate'),
    next_inpc_id = fields.Many2one('account.fiscal.inpc', compute='_get_remnant_update', string='Siguiente INPC', store=False, multi='rupdate', index=True)
    date_update = fields.Date('Ultima actualizacion')
        #'last_fiscalyear': fields.integer('Ultimo Ejercicio fiscal', size=4),
    last_inpc_id = fields.Many2one('account.fiscal.inpc', compute='_get_last_fiscalyear', string='Ultimo INPC aplicado', store=False, multi='lastyear', index=True)
    last_fiscalyear = fields.Integer(compute='_get_last_fiscalyear', string="Ultimo Ejercicio fiscal", size=4, store=False, multi='lastyear')
    have_lines = fields.Boolean(compute='_get_last_fiscalyear', string="Tiene Perdida fiscal", size=4, store=False, multi='lastyear')
    currency_id = fields.Many2one('res.currency', 'Moneda', readonly=True, track_visibility='always', default= _get_currency)
    balance_id = fields.Many2one('account.fiscal.balance', 'Saldo', index=True, ondelete='restrict')

    
    def action_add_utility(self):
        """
            Ejecuta un wizard para agregar una nueva perdida sobre el registro
        """
        # Obtiene la vista a cargar
        if not ids: return []
        dummy, view_id = self.env['ir.model.data'].get_object_reference('account_fiscal', 'wizard_account_fiscal_utility_line_new_view')
        
        # Obtiene la informacion de la utilidad
        util = self[0]
        fiscalyear = util.last_fiscalyear
        if len(util.line_ids) > 0:
            fiscalyear += 1
        
        cur_year = time.strftime('%Y')
        
        # Valida que el año a agregar no sea el año en curso
        if cur_year == str(fiscalyear):
            raise UserError(_('Error Validacion', u'No puede agregar perdidas fiscales sobre el año en curso.'))
        
        return {
            'name':_("Agregar Perdida Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.utility.line.new',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
            'context': {
                'default_utility_id': util.id,
                'default_fiscalyear_amortized': fiscalyear,
                'default_remnant_before': util.remnant,
                'default_inpc_id1': util.last_inpc_id.id,
                'default_remnant_amortized': 0.0,
                'default_inpc_id2': util.next_inpc_id.id
            }
        }
    
    @api.model_create_multi
    def create(self, vals):
        """
            Crea la primera depreciacion sobre el año
        """
        # Funcion original de crear
        res = super(AccountFiscalUtility, self).with_context(self._context).create(vals)
        
        # Obtiene el primer valor del remanente sobre el año
        line_obj = self.env['account.fiscal.utility.line']
        
        # Obtiene la informacion de la utilidad
        util = self
        
        if util.utility < 0.0:
            # Agrega el nuevo registro
            values = {
                'utility_id': res,
                'remnant_before': util.remnant,
                'inpc_id1': util.last_inpc_id.id,
                'inpc_id2': util.next_inpc_id.id,
                'fiscalyear_amortized': util.fiscalyear
            }
            #print "**************** values ************** ", values
            line_id = line_obj.with_context(self._context).create(values)
        return res
    
    
    def unlink(self):
        """
            Valida que no pueda eliminar registros que no esten en borrador o cancelado
        """
        #if type(ids) != list:
        #    ids = [ids]
        
        #print "**************** funcion unlink ************************** "
        util_ids = self.with_context(self._context).search([('state','in',['open','close'])])
        # Valida si encontro documentos para ese ejercicio fiscal
        if util_ids:
            raise UserError(_('Error Validacion', u'No se pueden eliminar documentos en estado Abierto o Cerrado.'))
        
        # Elimina los registros
        res = super(AccountFiscalUtility, self).with_context(self._context).unlink()
        return res
    
    def action_apply_utility_lost(self):
        """
            Ejecuta un wizard que aplica la perdida del periodo
        """
        # Obtiene la vista a cargar
        if not ids: return []
        dummy, view_id = self.env['ir.model.data'].get_object_reference('account_fiscal', 'wizard_account_fiscal_utility_validate_view')
        
        return {
            'name':_("Aplicar Perdida/Utilidad"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.utility.validate',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
            'context': {}
        }

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        if args is None:
            args = []
        ids = []
        if name and operator in ['=', 'ilike']:
            ids = self.with_context(self._context)._search([('info', operator, name)] + args, limit=limit)
            if not ids:
                ids = self.with_context(self._context)._search([('fiscalyear', operator, name)] + args, limit=limit)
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
            name = 'Ejercicio ' + str(record.fiscalyear)
            res += [(record.id, name)]
        return res

AccountFiscalUtility()

class AccountFiscalUtilityLine(models.Model):
    _name = 'account.fiscal.utility.line'
    _description = 'Account Fiscal utility Line'
    _order = "fiscalyear_amortized,date"

    def action_delete_line(self):
        """
            Elimina la linea del ejercicio de la perdida fiscal
        """
        line = self.with_context(self._context).read(['utility_id'])
        line_id = line['utility_id'][0]
        #if type(ids) != list:
        #    ids = [ids]
        self.unlink()
        
        dummy, view_id = self.env['ir.model.data'].get_object_reference('account_fiscal', 'view_account_fiscal_utility_form')
        return {
            'name':_("Perdida Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.utility',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'current',
            'domain': '[]',
            'context': self._context,
            'res_id' : line_id, # id of the object to which to redirected
        }
    
    def _get_remnant(self):#, cr, uid, ids, field_names, arg, context=None, query='', query_params=()):
        """
            Obtiene el factor de actualizacion y el remanente actualizado
        """
        res = {}
        # Recorre los registros
        for util in self:
            # Calcula el factor de actualizacion
            update_factor = 0.0
            if util.inpc_id1.value != 0.0:
                update_factor = (util.inpc_id2.value/util.inpc_id1.value)
            # Calcula la perdida actualizada
            remnant_update = util.remnant_before * update_factor
            # Calcula el remanente
            remnant = remnant_update - util.remnant_amortized
            
            # Actualiza los resultados
            util.update_factor = update_factor
            util.remnant_update = remnant_update
            util.remnant = remnant
            
        return True#res
    
    def _check_modify(self):#, cr, uid, ids, field_name, arg, context=None):
        """
            Revisa si se puede modificar la linea
        """
        res = {}
        # Recorre los registros
        for util in self:
            edit = True
            # Valida que el estado del documento no sea cerrado o cancelado
            if util.utility_id.state == 'cancel' or util.utility_id.state == 'close':
                edit = False
            # Valida si se puede modificar
            elif util.close == True:
                edit = False
            elif util.fiscalyear_amortized != util.last_fiscalyear:
                edit = False
            util = edit
        return True#res
    
    utility_id = fields.Many2one('account.fiscal.utility', 'Perdida/Utilidad', ondelete='cascade', required=True)
        #'fiscalyear': fields.char('Ejercicio Fiscal', size=4),
    fiscalyear = fields.Integer(related='utility_id.fiscalyear', string='Ejercicio Fiscal', store=True, readonly=True)
    remnant_before = fields.Float('Remanente Anterior', digits=(16,4))
    inpc_id1 = fields.Many2one('account.fiscal.inpc', 'INPC anterior', index=True)
        #'inpc_val1': fields.float('Valor INPC Anterior', digits=(16,4)),
    inpc_val1 = fields.Float(related='inpc_id1.value', digits=(16,4), string='Valor INPC Anterior', store=True, readonly=True)
    inpc_id2 = fields.Many2one('account.fiscal.inpc', 'INPC actual', index=True)
    inpc_val2 = fields.Float(related='inpc_id2.value', digits=(16,4), string='Valor INPC Actual', store=True, readonly=True)
        #'inpc_val2': fields.float('Valor INPC Actual', digits=(16,4)),
    update_factor = fields.Float(compute='_get_remnant', digits=(16,4), string='Factor de Actualizacion', store=True, multi='remnant')
    remnant_update = fields.Float(compute='_get_remnant', digits=(16,4), string='Perdida actualizada', store=True, multi='remnant')
    remnant_amortized = fields.Float('Perdida amortizada', digits=(16,4))
    fiscalyear_amortized = fields.Integer('Ejercicio Fiscal', size=4)
    remnant = fields.Float(compute='_get_remnant', digits=(16,4), string='Remanente', store=True, multi='remnant')
    date = fields.Date('Fecha Actualizacion', default= fields.Date.today)
    currency_id = fields.Many2one(related='utility_id.currency_id', relation='res.currency', string='Moneda', store=True, readonly=True)
    last_fiscalyear = fields.Integer(related='utility_id.last_fiscalyear', string='Ultimo año registrado sobre el ejercicio', readonly=True)
    close = fields.Boolean('Ejercicio cerrado', readonly=True)
    modify = fields.Boolean(compute='_check_modify', string='Valida modificacion')
    

AccountFiscalUtilityLine()

class AccountFiscalUtilityAmortized(models.Model):
    _name = 'account.fiscal.utility.amortized'
    _description = 'Account Fiscal Utility Amortized'
    _order = "fiscalyear"

    utility_id = fields.Many2one('account.fiscal.utility', 'Perdida/Utilidad', ondelete='cascade', required=True)
    fiscalyear = fields.Integer('Ejercicio Fiscal', size=4)
    remnant_before = fields.Float('Remanente Anterior', digits=(16,4))
    remnant_amortized = fields.Float('Utilidad aplicada', digits=(16,4))
    

AccountFiscalUtilityAmortized()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
