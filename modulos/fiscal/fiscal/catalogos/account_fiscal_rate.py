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
import time

from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, timedelta, datetime
from dateutil.relativedelta import relativedelta

from odoo.osv import expression
from odoo.addons import decimal_precision as dp

# ---------------------------------------------------------
# Account fiscal Rate - Indices Fiscales
# ---------------------------------------------------------

class AccountFiscalRate(models.Model):
    _name = 'account.fiscal.rate'
    _description = 'Account Fiscal Rate'
    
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
    
    
    def get_inpc_value(self, period, fiscalyear):
        """
            Obtiene el inpc del periodo
        """
        result = 0.0
        values = self.env['account.fiscal.inpc'].search([('period','=',period),('fiscalyear','=',fiscalyear)])
        for value in values:
            result = value.value
            break
        return result
    
    
    def _get_asset_values(self, fiscalyear, type_asset='all'):
        """
            Obtiene el valor total sobre los activos en el ejercicio fiscal
        """
        asset_obj = self.env['account.asset.asset']
        result = 0.0
        ids = []
        where = ""
        # Valida si se obtienen los activos vendidos o no vendidos
        if type_asset == 'sold':
            where = """ and a.state = 'sold' and extract(year from a.sale_date) <= %s)"""%(fiscalyear,)

        elif type_asset == 'open':
            where = """ and (a.sale_date is Null or extract(year from a.sale_date) > %s))"""%(fiscalyear,)
        
        # Obtiene el listado de los activos disponibles sobre el año o anteriores
        self._cr.execute("""
            select id
                from account_asset_asset as a 
                where
                    extract(year from a.purchase_date) <= %s) %s """%(fiscalyear, where))
        for value in self._cr.fetchall():
            ids.append(value[0])
        
        # Valida que se hayan encontrado registros
        if not ids:
            return result
        
        # Recorre los registros
        for asset in asset_obj.browse(ids):
            # Obtiene el valor fiscal del activo sobre el ejercicio (Solo si no fue vendido o cerrado varia el proceso)
            amount = asset_obj.get_value_fiscal(asset.id, fiscalyear)
            result += amount
        return result
    
    
    def get_value_code_cumulative(self, period, fiscalyear, code_id, apply_year=False):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal
        """
        # Valida si el codigo fiscal es de tipo anual
        code_year = self.env['account.fiscal.code'].code_is_year(code_id)
        apply_year = code_year if code_year == True else apply_year
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el año fiscal anterior
            self._cr.execute("""
                select
                    case when sum(value) <> 0 then sum(value) else 0.0 end as value
                from
                    account_fiscal_code_history_line
                where code_id = %s and period_id in (select id from account_period where fiscalyear_id = %s)"""%(code_id,fiscalyear))
        else:
            # Obtiene la fecha inicial del periodo
            #period = period#self.pool.get('account.period').read(cr, uid, period_id, ['date_start'], context=context)
            date = datetime.strptime('01/'+str(period)+'/'+str(fiscalyear), '%m/%d/%Y')#period['date_start']
            
            # Obtiene los anterior al periodo sobre el año fiscal
            self._cr.execute("""
                select
                    case when sum(value) <> 0 then sum(value) else 0.0 end as value
                from
                    account_fiscal_code_history_line
                where code_id = %s and period in [%s]"""%(code_id,period))#,date,fiscalyear))
        amount = 0.0
        for value in self._cr.fetchall():
            amount = value[0]
            break
        #print "**************** amount **************** ", amount
        return amount
    
        
    def get_value_code_period(self, period_id, fiscalyear, code_id, apply='current', apply_year=False):
        """
            Retorna el valor de los movimientos anteriores sobre periodo o por año del rubro fiscal
        """
        # Valida si el codigo fiscal es de tipo anual
        code_year = self.env['account.fiscal.code'].code_is_year(code_id)
        apply_year = code_year if code_year == True else apply_year
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el id del año fiscal y la fecha inicial del periodo
            #period = self.pool.get('account.period').read(cr, uid, period_id, ['fiscalyear_id','date_start'], context=context)
            #fiscalyear = period['fiscalyear_id']
            
            # Obtiene el año fiscal actual sobre el historial
            self._cr.execute("""
                select
                    case when sum(value) <> 0 then sum(value) else 0.0 end as value
                from
                    account_fiscal_code_history_line
                where code_id = %s and period in [%s]"""%(code_id,period))#(code_id,fiscalyear))
        else:
            # Obtiene el valor del periodo actual sobre el historial
            self._cr.execute("""
                select
                    case when sum(l.value) <> 0 then sum(l.value) else 0.0 end as value
                from
                    account_fiscal_code_history_line as l
                where l.code_id = %s
                    and period = %s"""%(code_id,period))
        amount = 0.0
        for value in self._cr.fetchall():
            amount = value[0]
            break
        #print "**************** amount **************** ", amount
        return amount
    
    
    def get_value_account_period(self, base, period, fiscalyear, category_id, apply_year=False, target_move='posted'):
        """
            Retorna el valor del periodo sobre los movimientos del rubro fiscal
        """
        get_asset = ''
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el id del año fiscal
            #period = self.pool.get('account.period').read(cr, uid, period_id, ['fiscalyear_id'], context=context)
            #fiscalyear = period['fiscalyear_id']
            #print "******** fiscalyear rubro fiscal *********** ", fiscalyear
            # Obtiene el resultado de movimientos sobre el año fiscal
            self._cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
        else:
            self._cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.period_id = %s and r.category_id = %s """%(get_asset,period,category_id))
        for credit, debit in self._cr.fetchall():
            res = {
                'debit': debit,
                'credit': credit
            }
            break;
        
        #print "**************** res *************** ", res
        amount = 0.0
        if base == 'debit':
            amount = res['debit']
        elif base == 'credit':
            amount = res['credit']
        elif base == 'dif':
            amount = res['debit'] - res['credit']
        else:
            amount = res['credit'] - res['debit']
        return amount
    
    
    def get_value_account_cumulative(self, base, period, fiscalyear, category_id, apply_year=False, target_move='posted'):
        """
            Retorna el valor de los movimientos anteriores a la fecha del periodo sobre el rubro fiscal
        """
        get_asset = ''
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        
        # Obtiene el id del año fiscal y la fecha inicial del periodo
        #period = self.pool.get('account.period').read(cr, uid, period_id, ['fiscalyear_id','date_start'], context=context)
        #fiscalyear = period['fiscalyear_id']
        date = datetime.strptime('01/'+str(period)+'/'+str(fiscalyear),'%d/%m/%Y')#period['date_start']
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el año fiscal anterior
            self._cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
        else:
            self._cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
        for credit, debit in self._cr.fetchall():
            res = {
                'debit': debit,
                'credit': credit
            }
            break;
        
        #print "**************** res *************** ", res
        amount = 0.0
        if base == 'debit':
            amount = res['debit']
        elif base == 'credit':
            amount = res['credit']
        elif base == 'dif':
            amount = res['debit'] - res['credit']
        else:
            amount = res['credit'] - res['debit']
        return amount
    
    
    def _check_code_condition(self, condition, result, operator, value):
        """
            Valida si la condicion es verdadera o falsa segun el operador
        """
        res = False
        # Compara operadores
        if operator == '=' and result == value:
            res = True
        elif operator == '<>' and result != value:
            res = True
        elif operator == '>' and result > value:
            res = True
        elif operator == '>=' and result >= value:
            res = True
        elif operator == '<' and result < value:
            res = True
        elif operator == '<=' and result <= value:
            res = True
        # Valida si hay operador
        if not operator:
            res = True
        return res
    
    
    def action_update(self):
        """
            Actualiza el resultado del registro
        """
        date = time.strftime('%Y-%m-%d')
        for record in self:
            record.write({'date': date})

        # Recorre los codigos de todos los registros
        self._get_value_rate()

        return True
    
    def _get_value_rate(self):
        """
            Calcula el valor del Indice fiscal
        """
        #result = {}
        # Inicializa valores
        #for id in ids:
        #    result[id] = 0.0
        # Obtiene el periodo actual
        
        #self.result = 0.0
        period = self._get_period(apply='current')
        fiscalyear = self._get_fiscalyear(apply='current')
        # Obtiene el periodo anterior
        period_ant = self._get_period(apply='prev')
        fiscalyear_ant = self._get_fiscalyear(apply='prev')
        
        # Recorre los codigos de todos los registros
        #rate_ids = self.search([('type_rate','=','view')])
        #print(rate_ids)
        amt = 0.0
        #print "******************** rate ids **************** ", rate_ids

        for rate in self:#.child_ids:#rate_ids:
            result = 0.0
            print("*********************************result********************************")
            print(rate.result)
            print("***********************************************************************")

            # Verifica si es un proceso manual o calculado
            if rate.mode == 'manual':
                print(rate.mode)
                #rate.rate = rate.value
            else:
                print(rate.mode)
                apply_condition = False
                count = 1
                # Recorre los hijos del indice
                print(rate.child_ids)
                for child in rate.child_ids:
                    print("********************************** child type rate ***************************")
                    print(child.type_rate)

                    if child.type_rate != 'asset':
                        # Obtiene el parametro del periodo periodo segun sea el caso
                        if child.apply == 'current':
                            p_id = period
                        elif child.apply == 'prev':
                            p_id = period_ant
                        elif child.apply == 'esp':
                            if child.period:
                                p_id = child.period
                        
                        # Obtiene el año fiscal segun sea el caso
                        if child.apply_year == True:
                            if child.apply == 'prev':
                                fyear = fiscalyear_ant
                            elif child.apply == 'esp':
                                fyear = self._get_fiscalyear(apply='current')
                            else:
                                fyear = fiscalyear
                        else:
                            fyear = fiscalyear
                        
                        #print "*************+ fyear ************ ", fyear
                    
                    amount = 0.0
                    # Obtiene el resultado del acumulador
                    if child.type_rate == 'acf_period':
                        #print "***************** reference ************ ", child.reference
                        amount = self.get_value_account_period(child.base, p_id, fyear, child.reference.id, child.apply_year)
                    elif child.type_rate == 'acf_cumulative':
                        amount = self.get_value_account_cumulative(child.base, p_id, fyear, child.reference.id, child.apply_year)
                    elif child.type_rate == 'code_period':
                        amount = self.get_value_code_period(p_id, fyear, child.reference.id, child.apply_year)
                    elif child.type_rate == 'code_cumulative':
                        amount = self.get_value_code_cumulative(p_id, fyear, child.reference.id, child.apply_year)
                    elif child.type_rate == 'frate':
                        if child.reference and child.reference.id:
                            #print "********monto frate *********** ", child.reference.result
                            amount = child.reference.result
                            # Cambiar a result
                    elif child.type_rate == 'inpc':
                        if child.apply == 'prev' or child.apply == 'current':
                            amount = self.get_inpc_value(p_id, fiscalyear)
                        else:
                            amount = child.inpc_id.value

                        if not child.inpc_id:
                                inpc = self.env['account.fiscal.inpc'].search([], order="id desc", limit=1)
                                
                        else:
                            inpc = child.inpc_id

                        #child.write({'value': round(inpc.value, 3)})
                        #child.result = round(inpc.value, 3)

                        print('INPC amount '+str(amount))

                    elif child.type_rate == 'val':
                        amount = child.value
                    elif child.type_rate == 'per':
                        amount = p_id#self._get_month_period(cr, uid, p_id, context=context)
                    elif child.type_rate == 'utility':
                        amount = self.env['account.fiscal.utility'].get_remnant()
                    elif child.type_rate == 'asset':
                        # Obtiene el año fiscal segun sea el caso
                        if child.apply == 'prev':
                            fyear = fiscalyear_ant_id
                        elif child.apply == 'esp':
                            fyear = child.fiscalyear_id.id
                        else:
                            fyear = fiscalyear_id
                            
                        # Obtiene el valor de los activos sobre el periodo
                        amount = self._get_asset_values(fyear, child.type_asset)
                        
                    # Guarda el resultado
                    #self.write({'result': amount})
                    #result = amount
                    #amt = amount
                    
                    # Valida si tiene que aplicar alguna condicion sobre el valor ya calculado
                    if child.if_apply == True and child.type_rate != 'view':
                        # Valida que la condicion aplique en el resultado 
                        if child.condition == 'if':
                            # Hace que deje la condicion por aplicar
                            apply_condition = True
                        elif child.condition == 'else' and apply_condition == False:
                            continue
                        
                        condition = child.condition
                        if child.condition_res == 'res':
                            condition_res = amount
                        elif child.condition_res == 'cum':
                            condition_res = self.result
                        elif child.condition_res == 'per':
                            condition_res = p_id#self._get_month_period(cr, uid, p_id, context=context)
                        else:
                            condition_res = 12#self._get_num_period_fiscalyear(cr, uid, fyear, context=context)
                        operator = child.operator 
                        if child.condition_type == 'val':
                            condition_val = child.condition_value
                        elif child.condition_type == 'res':
                            condition_val = amount
                        elif child.condition_type == 'per':
                            condition_val = p_id#self._get_month_period(cr, uid, p_id, context=context)
                        else:
                            condition_val = 12#self._get_num_period_fiscalyear(cr, uid, fyear, context=context)
                        # Realiza la validacion de campos
                        condition = self._check_code_condition(condition, condition_res, operator, condition_val)
                        # Valida la condicion
                        if condition == False:
                            # Continua con la siguiente condicion
                            continue
                        else:
                            # Se pone como aplicada la condicion
                            apply_condition = False
                    # Si no hay condicion continua con el proceso
                    else:
                        apply_condition = False
                    
                    # Actualiza el resultado
                    #if count == 1:
                    #    self.result = amount
                    #    result = amount
                    #    count += 1
                    #else:
                    if True:
                        #print "************* child name ************ ", child.name, " -  ", child.type_rate
                        if child.factor == 'sum':
                            #print "**************** amount sum ********** ", self.result, " + ", amount
                            #self.result += amount
                            result += round(child.result, 3)#amount

                        elif child.factor == 'res':
                            #print "**************** amount res ********** ", self.result, " - ", amount
                            #self.result -= amount
                            result -= round(child.result, 3)#amount

                        elif child.factor == 'mul':
                            #print "**************** amount mul ********** ", self.result, " * ", amount
                            #self.result = self.result * amount
                            result = round(result * child.result, 3)#amount

                        elif child.factor == 'div':# and amount == 0:
                            #self.result = 0.0
                            if child.value > 0:
                                result = round(result / child.result, 3)#0.0
                            else:
                                result = round(child.result, 3)

                        print("************************* result calculado *************************")
                        print(child.value)
                        print(result)
                        #elif child.factor == 'div':
                            #print "**************** amount div ********** ", self.result, " / ", amount
                        #    self.result = self.result / amount
                        #    result = result / amount
                        #    amt = amt / amount

                    #child.write({'result': amt})
            # Valida el indice fiscal
            if rate.if_apply:
                condition = self._check_code_condition('if', self.result, rate.operator, rate.condition_value)
                #if condition:
            #self.write({'result': amt})
            rate.result = result
        #return result

    name = fields.Char('Nombre', size=64, required=True)
    code = fields.Char('Codigo', size=32)
    sequence = fields.Integer('Orden', help="Orden en el que se ejecutaran los calculos", default=0)
    parent_id = fields.Many2one('account.fiscal.rate','Indice Fiscal', index=True, ondelete='set null', domain=[('type_rate','=','view')])
    child_ids = fields.One2many('account.fiscal.rate.child', 'parent_id', 'Indices Fiscales', ondelete='cascade')
    date = fields.Date('Ultima actualizacion', default=date.today())
    mode = fields.Selection([
                        ('manual','Manual'),
                        ('calc','Calculado')], 'Modo', required=True, default="manual")
    value = fields.Float('Valor', digits=(16,12), default=0.0)
    description = fields.Text('Descripcion')
    type_rate = fields.Selection([
                        ('view','Vista'),
                        ('acf_period','Rubro Fiscal'),
                        ('acf_cumulative','Rubro fiscal Acumulable'),
                        ('code_period','Codigo Fiscal'),
                        ('frate','Indice Fiscal'),
                        ('inpc','INPC'),
                        ('asset','Activo Fijo'),
                        ('utility','Perdida Fiscal'),
                        ('per','No. Mes Periodo'),
                        ('val','Valor')], 'Tipo Codigo', required=True, default="view")
        # Obtencion de valores para acumuladores especificos
    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)
    #period_char = fields.Char(compute='_get_period_char', string='Periodo', size=2)
    fiscalyear = fields.Char(string='Ejercicio Fiscal')
    type_asset = fields.Selection([
                        ('sold','Vendido'),
                        ('open','No Vendido'),
                        ('all','Obtener Todo')], 'Obtener Activo')
    inpc_id = fields.Many2one('account.fiscal.inpc', 'INPC', index=True)
        # Campos para obtencion valores calculados
    factor = fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division')], 'Factor', default="sum")
    base = fields.Selection([
                        ('debit','Debe'),
                        ('credit','Haber'),
                        ('value','Valor'),
                        ('dif','Debe - Haber'),
                        ('dif2','Haber - Debe')], 'Calculo base', default="value")

    reference = fields.Reference(selection='_selection_target_model', string='Referencia', readonly=True, ondelete='restrict')

    code_year = fields.Boolean('Codigo Fiscal Anual')
        # Aplicacion sobre periodo o año para campos calculados
    apply_year = fields.Boolean('Obtener por año')
    apply = fields.Selection([
                        ('prev','Anterior'),
                        ('current','Actual'),
                        ('esp','Especifico')], 'Aplicar', default="current")
    apply_prev = fields.Float('Anterior a')
        # Aplicar condiciones
    if_apply = fields.Boolean('Aplicar condicion', default=False)
    condition = fields.Selection([
                        ('if','Si'),
                        ('else','Sino'),], 'Condicion')
    condition_res = fields.Selection([
                        ('res','Resultado'),
                        ('cum','Valor acumulado'),
                        ('per','No. Mes periodo'),
                        ('ejer','No. periodos ejercicio'),], 'condicion valor')
    operator = fields.Selection([
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual'),], 'Operador', default="=")
    condition_type = fields.Selection([
                        ('val','Valor'),
                        ('res','Resultado'),
                        ('per','No. Mes periodo'),
                        ('ejer','No. periodos ejercicio'),], 'Tipo de condicion', defaut="val")
    condition_value = fields.Float('Condicion de Valor')
        # Historial
    log_ids = fields.One2many('account.fiscal.rate.log', 'rate_id', 'Historial', ondelete='cascade', readonly=True)
    result = fields.Float(compute='_get_value_rate', digits=(16,12), string='Monto')#, store=True)

    
    def action_add_rate(self):
        """
            Ejecuta un wizard con las opciones para generar calculos en los indices fiscales
        """
        # Obtiene la vista a cargar
        if not self.ids:
            return []
        view_id = self.env.ref('fiscal.wizard_account_fiscal_rate_child_view')
        wiz = self.env['account.fiscal.rate.child'].create({'name': 'Indice fiscal'})
        print(view_id)
        print(wiz)
        return {
            'name':_("Indice fiscal"),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'view_type': 'form',
            'res_model': 'account.fiscal.rate.child',
            'views': [(view_id.id, 'form')],
            'view_id': view_id.id,
            'target': 'new',
            'res_id': wiz.id,
            'domain': '[]',
            'context': self.env.context,
        }

    # @api.model
    # def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
    #     args = args or []
    #     domain = []
    #     if name:
    #         domain = ['|', ('code', '=ilike', name.split(' ')[0] + '%'), ('name', operator, name)]
    #         if operator in expression.NEGATIVE_TERM_OPERATORS:
    #             domain = ['&', '!'] + domain[1:]
    #     account_ids = self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)
    #     return self.browse(account_ids).name_get()
    
    
    def write(self, vals):
        """
            Actualiza los registros del historial
        """
        # Recorre los registros
        for rate in self:
            # Si es un indice fiscal actualiza el historial
            if rate.type_rate == 'view':
                values = {
                    'rate_id': rate.id,
                    'date': rate.date,
                    'value': rate.result
                }
                # Crea un nuevo registro
                log_id = self.env['account.fiscal.rate.log'].create(values)
        
        # Si no trae la fecha de actualizacion la actualiza
        if vals.get('date',False) == False:
            vals['date'] = time.strftime('%Y-%m-%d')
        
        # Funcion original de modificar
        super(AccountFiscalRate, self).write(vals)
        return True
    
    
    def unlink(self):
        """
            Valida que no este relacionado con un codigo fiscal
        """
        #print "**************** funcion unlink ************************** "
        
        #Recorre los registros a eliminar
        for record in self:
            reference = 'account.fiscal.rate,' + str(record.id)
            #~ Valida que el presupuesto a borrar no se encuentre en estado validado
            self._cr.execute("""
                        select id 
                        from account_fiscal_code
                        where reference ='%s'"""%(reference,))
            if self._cr.fetchone():
                raise UserError(_('Error! \n No se puede eliminar el indice fiscal porque esta relacionado con codigos fiscales!'))
        
        return super(AccountFiscalRate, self).unlink()


class AccountFiscalRateLog(models.Model):
    """ Registro de Bitacora sobre contabilidad fiscal """
    _name = 'account.fiscal.rate.log'
    _description = 'Account Fiscal Rate Log'
    _order = 'date desc'
    
    rate_id = fields.Many2one('account.fiscal.rate','Indice Fiscal', index=True, ondelete='cascade', required=True)
    name = fields.Char(related='rate_id.name', string='Nombre', store=True, readonly=True)
    code = fields.Char(related='rate_id.code', string='Codigo', store=True, readonly=True)
    mode = fields.Selection(related='rate_id.mode', selection=[('manual','Manual'),('calc','Calculado')], string='Tipo', store=True, readonly=True)
    date = fields.Date('Fecha', default=date.today())
    period = fields.Selection(related='rate_id.period', string='Periodo', store=True, readonly=True)
    value = fields.Float('Valor', digits=(16,4), default=0.0)
    

    @api.model
    def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        args = args or []
        domain = []
        if name:
            domain = ['|', ('code', '=ilike', name.split(' ')[0] + '%'), ('name', operator, name)]
            if operator in expression.NEGATIVE_TERM_OPERATORS:
                domain = ['&', '!'] + domain[1:]
        account_ids = self._search(expression.AND([domain, args]), limit=limit, access_rights_uid=name_get_uid)
        return self.browse(account_ids).name_get()
    
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
