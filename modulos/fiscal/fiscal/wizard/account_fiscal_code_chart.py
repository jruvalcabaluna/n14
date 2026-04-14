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

from odoo import api, fields, models
from odoo.tools.translate import _
from odoo.exceptions import UserError
from datetime import datetime, date

class AccountFiscalCodeChart(models.TransientModel):
    """
        For Chart of taxes
    """
    _name = "account.fiscal.code.chart"
    _description = "Account fiscal code chart"
    

    #def _get_period(self, cr, uid, context=None):
    #    """Return default period value"""
    #    ctx = dict(context or {}, account_period_prefer_normal=True)
    #    period_ids = self.env['account.period').find(cr, uid, context=ctx)
    #    return period_ids and period_ids[0] or False
    def _get_month(self):
        m = 1
        months = []
        while m < 13:
            months.append((m, str(m)))
            m += 1 
        return months

    def _get_year(self):
        y = int(date.today().year) - 1
        years = []
        while y < 2100:
            years.append((y, str(y)))
            y += 1 
        return years

    
    def years(self):
        y = 1 
        while y < 12:
            y += 1
            if y >= 10:
                raise UserError(_(str(y)))

    #def _get_actual_month(self):
    #    return str(date.today().month)

    #def _get_actual_year(self):
    #    return str(date.today().year)

    period_id = fields.Selection([
            ('1','Enero'),('2','Febrero'),('3','Marzo'),('4','Abril'),
            ('5','Mayo'),('6','Junio'),('7','Julio'),('8','Agosto'),
            ('9','Septiembre'),('10','Octubre'),('11','Noviembre'),('12','Diciembre')
            ],string="Periodo", default=str(int(date.today().month)))#selection='_get_month', default=_get_actual_month)#Date('Periodo', required=True, default=fields.Date.today)#Many2one('account.period', 'Periodo', required=True)
    fiscalyear = fields.Selection(selection='_get_year', string="Año", default=int(date.today().year))#, default=_get_actual_year)
    target_move = fields.Selection([('posted', 'Todos los asientos asentados'),
                                        ('all', 'Todos los asientos'),
                                        ], 'Movimientos', required=True, default='posted')
    period_reg = fields.Boolean('Periodo registrado')
    year_reg = fields.Boolean('Año registrado')
    
    @api.onchange('period_id')
    def onchange_period_id(self):
        """
            Actualiza registros cuando se cambia el diario
        """
        #print "********** onchange_period_id ******** ", period_id
        for record in self:
            period_reg = False
            year_reg = False
            if not record.period_id:
                period_reg = False
                year_reg = False
            else:
                history_ids = self.env['account.fiscal.code.history'].search([('period','=',str(record.period_id)),('fiscalyear_id','=',int(record.fiscalyear)),('type','=','period')])
                #print "************** history_ids ******* ", history_ids
                if history_ids:
                    period_reg = True
                fiscalyear_id = int(record.fiscalyear)
                history_ids = self.env['account.fiscal.code.history'].search([('fiscalyear_id','=',fiscalyear_id),('type','=','year')])
                #print "************** history_ids ******* ", history_ids
                if history_ids:
                    year_reg = True
        
            record.period_reg = period_reg
            record.year_reg = year_reg
        #return {'value': {'period_reg': period_reg, 'year_reg': year_reg}}
    
    
    def update_value_code(self, period_id, target_move=False):
        """
            Actualiza el valor del codigo fiscal
        """
        self.ensure_one()
        code_ids = self.env['account.fiscal.code'].search([])
        code_ids.write({'period': str(period_id), 'fiscalyear':self.fiscalyear,'target_move': target_move})

        for code in code_ids:
            result = 0.0
            move_ids = []
            for child in code.child_ids:
                result_1 = 0.0
                #raise UserError(_(child))
                try:    
                    for account in child.reference.account_ids: #.reference
                        #raise UserError(_(self.period_id))
                        if int(self.period_id) < 10:
                            mes = '0'+str(self.period_id)
                        else:
                            mes = str(self.period_id)

                        if child.apply_year:
                            date_init = '01/01/'+str(self.fiscalyear)
                        else:
                            date_init = '01/'+mes+'/'+str(self.fiscalyear)
                            #date_end = 
                        move_ids = self.env['account.move.line'].search([('date','>=',date_init),('account_id','=',account.id)])

                        print('moves')
                        print(move_ids)
                        if len(move_ids) > 0:
                            for move in move_ids:
                                result += move.credit#.debit Correccion 19-03-2021
                                result_1 += move.credit
                    print(result_1)
                    child.reference.write({'value': result_1})
                except Exception as e:
                    print(e)
                    pass

            code.write({'result':result}) 
        
        return True
    
    def update_value_code_history_childs(self, parent_id, history_id, child_ids):
        """
            Agrega al historial los hijos y los relaciona
        """
        history_line_obj = self.env['account.fiscal.code.history.line']
        # Recorre los hijos del codigo
        for child in child_ids:
            # Registra el codigo en el historial
            line_id = history_line_obj.create({
                'name': child.name,
                'history_id': history_id,
                'code_id': child.id,
                'value': child.result,
                'sequence': child.sequence,
                'factor': child.factor,
                'parent_id': parent_id})
            # Valida si tiene hijos el codigo
            if child.child_ids:
                self.update_value_code_history_childs(line_id, history_id, child.child_ids)
        return True
    
    def update_value_code_history(self, period_id, fiscalyear_id, target_move):
        """
            Actualiza el valor del codigo fiscal
        """
        code_obj = self.env['account.fiscal.code']
        history_obj = self.env['account.fiscal.code.history']
        history_line_obj = self.env['account.fiscal.code.history.line']
        code_ids = code_obj.search([])#('parent_id','=',False)
        period = period_id.month#self.env['account.period').read(cr, uid, period_id, ['name'], context=context)
        # Valida que no existan registros para ese periodo
        history_ids = history_obj.search([('period_id','=',period_id.month),('fiscalyear_id','=',period_id.year),('target_move','=',target_move)])
        if history_ids:
            # Elimina los registros para actualizar el periodo
            history_ids.unlink()
        name = 'HST-POS-' + period['name'] if target_move == 'posted' else 'HST-ALL-' + period['name']
        # Registra el encabezado del historial
        history_id = history_obj.create({
            'name': name,
            'period_id': period_id,
            'target_move': target_move})
        # Recorre los registros de los codigos fiscales
        for code in code_ids:
            # Registra el codigo en el historial
            line_id = history_line_obj.create({
                'name': code.name + '- ' + code.period_id.name,
                'history_id': history_id,
                'code_id': code.id,
                'sequence': code.sequence,
                'factor': code.factor,
                'value': code.result})
            # Valida si tiene hijos el codigo
            if code.child_ids:
                self.update_value_code_history_childs(line_id, history_id, code.child_ids)
        return True
      
    def account_fiscal_code_chart_open_window(self):
        """
            Opens chart of Accounts
            @param cr: the current row, from the database cursor,
            @param uid: the current user’s ID for security checks,
            @param ids: List of account chart’s IDs
            @return: dictionary of Open account chart window on given fiscalyear and all Entries or posted entries
        """
        self.ensure_one()

        self.update_value_code(self.period_id, self.target_move)
   
        result = self.env.ref('fiscal.action_account_fiscal_code_chart_tree').read()[0]
   
        result['context'] = str({'period': self.period_id, \
                                        'fiscalyear': self.fiscalyear, \
                                        'state': self.target_move})
        period_code = str(self.period_id)
   
        result['name'] += period_code and (':' + period_code) or ''
   
        return result
    
    
    def account_fiscal_code_chart_save_window(self):
        """
            Ejecuta un wizard con los movimientos posibles a relacionar
        """
        # Obtiene la vista a cargar
        if not self.ids: return []
        view_id = self.env.ref('fiscal.view_account_fiscal_code_chart_save')#self.env['ir.model.data'].get_object_reference('fiscal', 'view_account_fiscal_code_chart_save')
        
        # Obtiene la informacion del registro
        for code in self:
        # Envia la informacion del registro en el context
            ctx = self._context.copy()
            ctx['default_period_id'] = code.period_id.id
            ctx['default_target_move'] = code.target_move
            ctx['default_period_reg'] = code.period_reg
            ctx['default_year_reg'] = code.year_reg
            
            return {
                'name':_("Guardar Calculo de Codigos Fiscales"),
                'view_mode': 'form',
                'view_id': view_id.id,
                'view_type': 'form',
                'res_model': 'account.fiscal.code.chart.save',
                'type': 'ir.actions.act_window',
                'nodestroy': True,
                'target': 'new',
                'domain': '[]',
                'context': ctx
            }

AccountFiscalCodeChart()

class AccountFiscalCodeChartSave(models.TransientModel):
    """
        For Chart of taxes
    """
    _name = "account.fiscal.code.chart.save"
    _description = "Account fiscal code chart"
    
    
    period_id = fields.Date('Periodo', required=True, default=fields.Date.today)#Many2one('account.period', 'Periodo', required=True),
    target_move = fields.Selection([('posted', 'Todos los asientos asentados'),
                                        ('all', 'Todos los asientos'),
                                        ], 'Movimientos', required=True)
    period_reg = fields.Boolean('Periodo registrado')
    year_reg = fields.Boolean('Año registrado')
    
    
    def update_value_code(self, period_id, target_move='all'):
        """
            Actualiza el valor del codigo fiscal
        """
        code_ids = self.env['account.fiscal.code'].search(cr, uid, [], context=context)
        code_ids.write({'period_id': period_id.month, 'fiscalyear_id':period_id.year, 'target_move': target_move})

        return True
    
    def update_value_code_history_childs(self, parent_id, history_id, child_ids, period_id, fiscalyear_id, type='period'):
        """
            Agrega al historial los hijos y los relaciona
        """
        balance_obj = self.env['account.fiscal.balance']
        history_line_obj = self.env['account.fiscal.code.history.line']
        # Recorre los hijos del codigo
        for child in child_ids:
            # Registra el codigo en el historial
            line_id = history_line_obj.create({
                'name': child.name,
                'history_id': history_id,
                'code_id': child.id,
                'value': child.result,
                'sequence': child.sequence,
                'factor': child.factor,
                'parent_id': parent_id})
            
            ## Revisa si el codigo registra un saldo, si es un saldo
            #if child.result < 0 and child.apply_balance == True:
            #    balance_ids = False
            #    # Revisa si es un codigo por proceso anual o mensual
            #    if type == 'period':
            #        # Valida si ya existe un saldo sobre ese periodo
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',child.id),('type','=','code'),('state','=','open'),('type_code','=','month'),('period_id','=',period_id)], context=context)
            #    else:
            #        # Valida si ya existe un saldo sobre el ejercicio
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',child.id),('type','=','code'),('state','=','open'),('type_code','=','year'),('fiscalyear_id','=',fiscalyear_id)], context=context)
            #    
            #    if balance_ids:
            #        raise osv.except_osv(_('Error de Validacion!'),_("Ya existe un saldo registrado con el codigo fiscal %s en el estado abierto!"%(child.name)))
            #    
            #    # Revisa si hay impuestos sobre ese periodo
            #    if type == 'period':
            #        # Revisa si hay saldos sobre ese periodo
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',child.id),('type','=','code'),('type_code','=','month'),('period_id','=',period_id)], context=context)
            #    else:
            #        # Revisa si hay saldos sobre el ejercicio
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',child.id),('type','=','code'),('type_code','=','year'),('fiscalyear_id','=',fiscalyear_id)], context=context)
            #    # Elimina los registros sobre el codigo fiscal
            #    if balance_ids:
            #        balance_obj.unlink(cr, uid, balance_ids, context=context)
            #    
            #    # Registra el saldo
            #    balance_obj.create(cr, uid, {
            #        'amount': child.result * -1,
            #        'type': 'code',
            #        'type_code': 'month' if type == 'period' else 'year',
            #        'period_id': period_id,
            #        'fiscalyear_id': fiscalyear_id,
            #        'code_id': child.id,
            #        'state': 'draft'
            #        }, context=context)
            
            # Valida si tiene hijos el codigo
            if child.child_ids:
                self.update_value_code_history_childs(line_id, history_id, child.child_ids, period_id, fiscalyear_id, type)
        return True
    
    def update_value_code_history(self, period_id, fiscalyear_id, target_move, type='period'):
        """
            Actualiza el valor del codigo fiscal
        """
        code_obj = self.env['account.fiscal.code']
        balance_obj = self.env['account.fiscal.balance']
        history_obj = self.env['account.fiscal.code.history']
        history_line_obj = self.env['account.fiscal.code.history.line']
        
        # Valida que no se hayan aplicado saldos sobre los impuestos
        if type == 'period':
            self._cr.execute("""
                select cont
                from account_fiscal_code_history
                where period_id = %s and fiscalyear_id = %s and type = '%s'"""%(period_id.month, fiscalyear_id.year,type))
        else:
            self._cr.execute("""
                select cont
                from account_fiscal_code_history
                where fiscalyear_id = %s and type = '%s'"""%(fiscalyear_id,type))
        num_balance = 0.0
        for value in self._cr.fetchall():
            num_balance = value[0]
            break
        if num_balance > 0:
            raise UserError(_('Error de Validacion!\nYa existe un saldo aplicado sobre el historial en el periodo'))
        
        # Valida si debe obtener procesos anuales o mensuales
        apply_year = False if type == 'period' else True
        code_ids = code_obj.search([('parent_id','=',False),('apply_year','=',apply_year)])
        if type == 'period':
            # Valida que no existan registros para ese periodo
            history_ids = history_obj.search([('period_id','=',period_id.month),('fiscalyear_id','=',fiscalyear_id),('type','=',type)])
            if history_ids:
                # Elimina los registros para actualizar el periodo
                history_ids.unlink()
        else:
            # Valida que no existan registros para ese periodo
            history_ids = history_obj.search([('fiscalyear_id','=',fiscalyear_id),('type','=',type)])
            if history_ids:
                # Elimina los registros para actualizar el periodo
                history_ids.unlink()
        if type == 'period':
            period = str(period_id.month)+'/'+str(fiscalyear_id) #self.env['account.period'].read(cr, uid, period_id, ['name'], context=context)
            name = 'HST-POS-' + period['name'] if target_move == 'posted' else 'HST-ALL-' + period['name']
        else:
            year = str(fiscalyear_id)#self.env['account.fiscalyear').read(cr, uid, fiscalyear_id, ['name'], context=context)
            name = 'HST-POS-' + year['name'] if target_move == 'posted' else 'HST-ALL-' + year['name']
        # Registra el encabezado del historial
        history_id = history_obj.create({
            'name': name,
            'period_id': period_id,
            'type': type,
            'target_move': target_move,
            'cont': 0.0})
        # Recorre los registros de los codigos fiscales
        for code in code_ids:
            if type == 'period':
                name_hist = code.name + '- ' + code.period_id.name
            else:
                name_hist = code.name + '- ' + code.period_id.fiscalyear_id.name
            
            # Registra el codigo en el historial
            line_id = history_line_obj.with_context(context).create({
                'name': name_hist,
                'history_id': history_id,
                'code_id': code.id,
                'value': code.result,
                'sequence': code.sequence,
                'factor': code.factor})
            
            ## Revisa si el codigo registra un saldo, si es un saldo
            #if code.result < 0 and code.apply_balance == True:
            #    balance_ids = False
            #    # Revisa si es un codigo por proceso anual o mensual
            #    if type == 'period':
            #        # Valida si ya existe un saldo sobre ese periodo
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',code.id),('type','=','code'),('state','=','open'),('type_code','=','month'),('period_id','=',period_id)], context=context)
            #    else:
            #        # Valida si ya existe un saldo sobre el ejercicio
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',code.id),('type','=','code'),('state','=','open'),('type_code','=','year'),('fiscalyear_id','=',fiscalyear_id)], context=context)
            #    
            #    if balance_ids:
            #        raise osv.except_osv(_('Error de Validacion!'),_("Ya existe un saldo registrado con el codigo fiscal %s en el estado abierto!"%(code.name)))
            #    
            #    # Revisa si hay impuestos sobre ese periodo
            #    if type == 'period':
            #        # Revisa si hay saldos sobre ese periodo
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',code.id),('type','=','code'),('type_code','=','month'),('period_id','=',period_id)], context=context)
            #    else:
            #        # Revisa si hay saldos sobre el ejercicio
            #        balance_ids = balance_obj.search(cr, uid, [('code_id','=',code.id),('type','=','code'),('type_code','=','year'),('fiscalyear_id','=',fiscalyear_id)], context=context)
            #    # Elimina los registros sobre el codigo fiscal
            #    if balance_ids:
            #        balance_obj.unlink(cr, uid, balance_ids, context=context)
            #    
            #    # Registra el saldo
            #    balance_obj.create(cr, uid, {
            #        'amount': code.result * -1,
            #        'type': 'code',
            #        'type_code': 'month' if type == 'period' else 'year',
            #        'period_id': period_id,
            #        'fiscalyear_id': fiscalyear_id,
            #        'code_id': code.id,
            #        'state': 'draft'
            #        }, context=context)
            
            # Valida si tiene hijos el codigo
            if code.child_ids:
                self.with_context(context).update_value_code_history_childs(line_id, history_id, code.child_ids, period_id, fiscalyear_id, type)
        return True
    
    def account_fiscal_code_chart_open(self, data):
        """
            Obtiene el valor del resultado para la carga del sistema
        """
        mod_obj = self.env['ir.model.data']
        act_obj = self.env['ir.actions.act_window']
        
        # Obtiene la informacion para mostrar la vista
        result = mod_obj.get_object_reference('fiscal', 'action_account_fiscal_code_chart_tree')
        id = result and result[1] or False
        result = act_obj.read([id])[0]
        if data.period_id:
            result['context'] = str({'period_id': data.period_id.month, \
                                        'fiscalyear_id': data.period_id.year, \
                                        'state': data.target_move})
            period_code = data.period_id
            result['name'] += period_code and (':' + period_code) or ''
        else:
            result['context'] = str({'state': data.target_move})
        #print "************* resultado reporte ******** ", result
        return result
    
    def account_fiscal_code_chart_save_period_window(self):
        """
            Opens chart of Accounts
            @param cr: the current row, from the database cursor,
            @param uid: the current user’s ID for security checks,
            @param ids: List of account chart’s IDs
            @return: dictionary of Open account chart window on given fiscalyear and all Entries or posted entries
        """
        data = self
        
        # Valida que el mes a calcular no sea enero
        self._cr.execute("""
                    select extract(month from p.date_start) as month
                    from account_period as p
                        inner join account_period as p2 on (p.date_start - interval '1 month')=(p2.date_start) and p2.date_start<>p2.date_stop
                    where p.id = %s"""%(data.period_id))
        values = [x[0] for x in self._cr.fetchall()]
        #print "******************** valores mes ************* ", values
        if values:
            if values > 1:
                # Valida que este registrado el periodo anterior al periodo a guardar sino marca error
                self._cr.execute("""
                            select p.id 
                            from account_period as p
                                inner join account_fiscal_code_history as h on h.period_id=p.id
                            where extract(year from p.date_start) = (select extract(year from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
                                and extract(month from p.date_start) = (select extract(month from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
                                and p.special=False"""%(data.period_id,data.period_id))
                value = self._cr.fetchone()
                #print "************ value ************* ", value
                if not value:
                    period_ant_id = self.env['account.fiscal.code']._get_period_ant(data.period_id.id, context=context)
                    period_ant = self.env['account.period'].browse(cr, uid, period_ant_id, context=context)
                    
                    raise UserError(_('Error de Validacion!\nDebes registrar el periodo anterior para poder guardar el siguente periodo!. \n (Periodo: %s ). \n\n NOTA. En caso de no utilizar el periodo debe eliminarlo para continuar con el proceso.'%(period_ant.name,)))
        
        # Actualiza el periodo en los codigos fiscales para los movimientos con todos los asientos y sin ellos
        #target = 'all' if data.target_move == 'posted' else 'posted'
        #self.update_value_code(cr, uid, data.period_id.id, target, context=context)
        # Guarda la informacion de los codigos fiscales en el historial para el caso contrario al que se mostrara
        #self.update_value_code_history(cr, uid, data.period_id.id, data.period_id.fiscalyear_id.id, target, context=None)
        
        # Guarda la informacion de los codigos fiscales en el historial para el caso que se mostrara
        self.update_value_code(data.period_id, data.target_move, context=context)
        self.update_value_code_history(data.period_id, data.period_id.year, data.target_move, 'period')
        
        # Obtiene la informacion para mostrar la vista
        result = self.account_fiscal_code_chart_open(data)
        return result
    
    def account_fiscal_code_chart_save_year_window(self):
        """
            Opens chart of Accounts
            @param cr: the current row, from the database cursor,
            @param uid: the current user’s ID for security checks,
            @param ids: List of account chart’s IDs
            @return: dictionary of Open account chart window on given fiscalyear and all Entries or posted entries
        """
        data = self
        
        # Guarda la informacion de los codigos fiscales en el historial para el caso que se mostrara
        self.update_value_code(data.period_id, data.target_move)
        self.update_value_code_history(data.period_id, data.period_id.year, data.target_move, 'year')
        
        # Obtiene la informacion para mostrar la vista
        result = self.account_fiscal_code_chart_open(data)
        return result

AccountFiscalCodeChartSave()

class AccountFiscalCodeChartHistory(models.TransientModel):
    """
        For Chart of taxes
    """
    _name = "account.fiscal.code.chart.history"
    _description = "Account fiscal code chart"
    
    #def _get_fiscalyear(self):
    #    """Return default period value"""
        #ctx = dict(context or {}, account_period_prefer_normal=True)
        #period_ids = self.env['account.period'].find(cr, uid, context=ctx)
        #fiscalyear_id = False
        #if period_ids:
        #   period = self.env['account.period'].browse(cr, uid, period_ids[0], context=context)
        #   fiscalyear_id = period.fiscalyear_id.id
    #    return date.today().year#fiscalyear_id

    fiscalyear_id = fields.Date('Ejercicio Fiscal', default=fields.Date.today)#many2one('account.fiscalyear', 'Ejercicio Fiscal', required=True),
    get_year = fields.Boolean('Obtener Historico anual')
       #'target_move': fields.selection([('posted', 'Todos los asientos asentados'),('all', 'Todos los asientos'),], 'Movimientos', required=True)
    
    def account_fiscal_code_chart_open(self, data):
        """
            Obtiene el valor del resultado para la carga del sistema
        """
        mod_obj = self.env['ir.model.data']
        act_obj = self.env['ir.actions.act_window']
        
        # Obtiene la informacion para mostrar la vista
        result = mod_obj.get_object_reference('fiscal', 'action_account_fiscal_code_chart_history_tree')
        id = result and result[1] or False
        result = act_obj.read([id])[0]
        if data.fiscalyear_id and data.get_year == False:
            result['context'] = str({'fiscalyear_id': data.fiscalyear_id, \
                                        #'target_move': data.target_move})
                                        })
            fiscalyear_code = data.fiscalyear_id.year
            result['name'] += fiscalyear_code and (':' + fiscalyear_code) or ''
            #result['domain'] = "[('parent_id','=',False),('fiscalyear_id','=',%s),('target_move','=','%s')]"%(data.fiscalyear_id.id,data.target_move)
            result['domain'] = "[('parent_id','=',False),('fiscalyear_id','=',%s),('type','=','period')]"%(data.fiscalyear_id)
        else:
            #result['context'] = str({'target_move': data.target_move})
            #result['domain'] = "[('parent_id','=',False),('target_move','=','%s')]"%(data.target_move)
            result['name'] = 'Historico Anual'
            result['context'] = str({})
            result['domain'] = "[('parent_id','=',False),('type','=','year')]"
        #print "************* resultado reporte ******** ", result
        return result
    
    def account_fiscal_code_chart_history_open_window(self):
        """
            Opens chart of Accounts
            @param cr: the current row, from the database cursor,
            @param uid: the current user’s ID for security checks,
            @param ids: List of account chart’s IDs
            @return: dictionary of Open account chart window on given fiscalyear and all Entries or posted entries
        """
        data = self
        
        # Obtiene la informacion para mostrar la vista
        result = self.account_fiscal_code_chart_open(data)
        return result
    
AccountFiscalCodeChartHistory()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
