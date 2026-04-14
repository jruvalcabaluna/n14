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
from datetime import date, timedelta

# ---------------------------------------------------------
# Account fiscal - Codigos Fiscales
# ---------------------------------------------------------

class AccountFiscalCode(models.Model):
    _name = 'account.fiscal.code'
    _description = 'Account Fiscal Code'
    _order = "sequence"

    def _get_period_default(self):
        for rate in self:
            rate.period = str(date.today().month)

    #@api.model
    #def create(self, vals):

    #    code = super(AccountFiscalCode, self).create(vals)
    #    raise UserError(_(code))
    #    return code
    # 
    # def action_view_deduction_ref(self):
    #     """
    #         Redirecciona al detalle de las deducciones de los rubros fiscales
    #     """
    #     # Obtiene las cuentas donde aplican los rubros fiscales
    #     code = self
    #     # Obtiene la compañia
    #     company = self.env['res.users'].browse(self._uid).company_id
        
    #     deduction_ids = []
    #     get_asset = ''
    #     if code.target_move == 'posted':
    #         get_asset = " and m.state = 'posted'"
    #     category_id = code.reference.id
    #     fiscalyear = code.period_id.fiscalyear_id.id
    #     period_id = code.period_id.id
    #     date = code.period_id.date_start
        
    #     # Revisa si el flujo aplica por año
    #     if code.apply_year == True:
    #         # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #         if code.type_code == 'acf_period':
    #             cr.execute("""
    #                 select id
    #                 from account_fiscal_deduction
    #                 where category_id = %s and type='purchase' and fiscalyear_id=%s"""%(category_id,fiscalyear))
    #         elif code.type_code == 'acf_cumulative':
    #             cr.execute("""
    #                 select id
    #                 from account_fiscal_deduction
    #                 where category_id = %s and period_id in (select id from account_period where fiscalyear_id in
    #                     (select id from account_fiscalyear where extract(year from date_start) =
    #                     (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = 1)))"""%(category_id,fiscalyear))
    #         else:
    #             return True
    #     else:
    #         # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #         if code.type_code == 'acf_period':
    #             cr.execute("""
    #                 select id
    #                 from account_fiscal_deduction
    #                 where category_id = %s and type='purchase' and period_id=%s"""%(category_id,period_id))
    #         elif code.type_code == 'acf_cumulative':
    #             cr.execute("""
    #                 select sum(amount) as amount
    #                 from account_fiscal_deduction
    #                 where date < '%s' and category_id = %s  and period_id in (select id from account_period where fiscalyear_id = %s)"""%(date,category_id,fiscalyear))
    #         else:
    #             return True
            
    #     # Recorre los registros de la consulta y guarda los ids en un arreglo
    #     for deduction_id in cr.fetchall():
    #         deduction_ids.append(str(deduction_id[0]))
            
    #     # Convierte a string la lista de ids obtenida
    #     deduction_string = ",".join(deduction_ids)
        
    #     view_id = self.pool.get('ir.model.data').get_object_reference('fiscal.view_account_fiscal_deduction_tree')
    #     return {
    #         'name':_("Deducciones aplicadas"),
    #         'view_mode': 'tree',
    #         'view_id': view_id,
    #         'view_type': 'form',
    #         'res_model': 'account.fiscal.deduction',
    #         'type': 'ir.actions.act_window',
    #         'nodestroy': True,
    #         'target': 'current',
    #         'domain': "[('id','in',[%s])]"%(deduction_string,),
    #         'context': {}
    #     }
    
    # def action_view_ref(self, ids, context=None):
    #     """
    #         Redirecciona al detalle del que se obtiene el codigo fiscal
    #     """
    #     # Obtiene las cuentas donde aplican los rubros fiscales
    #     code = self.browse(ids[0])
    #     # Obtiene la compañia
    #     company = self.pool.get('res.users').browse(uid).company_id
        
    #     move_ids = []
    #     get_asset = ''
    #     if code.target_move == 'posted':
    #         get_asset = " and m.state = 'posted'"
    #     category_id = code.reference.id
    #     fiscalyear = code.period_id.fiscalyear_id.id
    #     period_id = code.period_id.id
    #     date = code.period_id.date_start
        
    #     # Valida si se aplican deducciones sobre el rubro fiscal
    #     if code.reference.exclude_deduction and company.partner_id.title == 'title_2':
    #         # Revisa si el flujo aplica por año
    #         if code.apply_year == True:
    #             # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #             if code.type_code == 'acf_period':
    #                 cr.execute("""
    #                     select
    #                         l.id 
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                         inner join res_partner as p on p.id=l.partner_id
    #                         inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
    #                     where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
    #             elif code.type_code == 'acf_cumulative':
    #                 # Obtiene el año fiscal anterior
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                         inner join res_partner as p on p.id=l.partner_id
    #                         inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
    #                     where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id in
    #                         (select id from account_fiscalyear where extract(year from date_start) =
    #                         (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(get_asset,category_id,fiscalyear))
    #             else:
    #                 return True
    #         else:
    #             # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #             if code.type_code == 'acf_period':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                         inner join res_partner as p on p.id=l.partner_id
    #                         inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
    #                     where l.period_id = %s and r.category_id = %s """%(get_asset,period_id,category_id))
    #             elif code.type_code == 'acf_cumulative':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                         inner join res_partner as p on p.id=l.partner_id
    #                         inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
    #                     where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
    #             else:
    #                 return True
    #     else:
    #         # Revisa si el flujo aplica por año
    #         if code.apply_year == True:
    #             # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #             if code.type_code == 'acf_period':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                     where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
                    
    #             elif code.type_code == 'acf_cumulative':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                     where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id in
    #                         (select id from account_fiscalyear where extract(year from date_start) =
    #                         (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(get_asset,category_id,fiscalyear))
    #             else:
    #                 return True
                
    #         else:
    #             # Valida si es un rubro fiscal o un rubro fiscal acumulable
    #             if code.type_code == 'acf_period':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                     where l.period_id = %s and r.category_id = %s """%(get_asset,period_id,category_id))
    #             elif code.type_code == 'acf_cumulative':
    #                 cr.execute("""
    #                     select
    #                         l.id
    #                     from
    #                         account_move_line as l 
    #                         inner join account_account_category_rel as r on l.account_id=r.account_id
    #                         inner join account_move as m on m.id = l.move_id %s
    #                     where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
    #             else:
    #                 return True
    #     line_ids = []
    #     # Recorre los registros de la consulta
    #     for move_id in cr.fetchall():
    #         line_ids.append(move_id[0])
        
    #     # Recorre los movimientos y valida si son conciliados o no conciliados
    #     if code.type_move == 'all':
    #         for line in line_ids:
    #             move_ids.append(str(line))
    #     elif code.type_move == 'reconciled' or code.type_move == 'not_reconciled':
    #         acc_move_line = self.pool.get('account.move.line')
    #         for move in acc_move_line.browse(line_ids):
    #             mcredit = 0.0
    #             mdebit = 0.0
    #             c_move_lines = []
    #             #print "********************* move ******************** ", move
    #             # Valida si tiene conciliaciones el movimientos y sobre que periodo se aplicaron
    #             if move.reconcile_id:
    #                 if apply_year == True:
    #                     c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('period_id.fiscal_year_id','=',move.period_id.fiscalyear_id)])
    #                 else:
    #                     c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('date','<=',date)])
    #             elif move.reconcile_partial_id:
    #                 if apply_year == True:
    #                     c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('period_id.fiscal_year_id','=',move.period_id.fiscalyear_id)])
    #                 else:
    #                     c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('date','<=',date)])
                
    #             # Obtiene el resultado de lo conciliado sobre el periodo
    #             mcredit += move.credit
    #             mdebit += move.debit
    #             for cline in acc_move_line.browse(c_move_lines):
    #                 mcredit += cline.credit
    #                 mdebit += cline.debit
                
    #             # Valida si se va a considerar movimientos conciliados o no conciliados
    #             if code.type_move == 'reconciled':
    #                 # Valida si el movimiento aplica sobre el haber
    #                 if move.debit == 0.0:
    #                     # Valida que la suma sobre el debe no rebase el resultado
    #                     if move.credit <= mdebit:
    #                         move_ids.append(str(move.id))
    #                     else:
    #                         move_ids.append(str(move.id))
    #                 # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
    #                 else:
    #                     # Valida que la suma sobre el debe no rebase el resultado
    #                     if move.debit <= mcredit:
    #                         move_ids.append(str(move.id))
    #                     else:
    #                         move_ids.append(str(move.id))
    #             elif code.type_move == 'not_reconciled':
    #                  # Valida si el movimiento aplica sobre el haber
    #                 if move.debit == 0.0:
    #                     # Valida que la suma sobre el debe no rebase el resultado
    #                     if move.credit > mdebit:
    #                         move_ids.append(str(move.id))
    #                 # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
    #                 else:
    #                     # Valida que la suma sobre el debe no rebase el resultado
    #                     if move.debit > mcredit:
    #                         move_ids.append(str(move.id))
    #     else:
    #         for line in line_ids:
    #             move_ids.append(str(line))
    #     #print "************* move ids *********** ", move_ids
        
    #     # Convierte a string la lista de ids obtenida
    #     move_string = ",".join(move_ids)
        
    #     view_id = self.pool.get('ir.model.data').get_object_reference('account', 'view_move_line_tree')
    #     return {
    #         'name':_("Movimientos aplicados"),
    #         'view_mode': 'tree',
    #         'view_id': view_id,
    #         'view_type': 'form',
    #         'res_model': 'account.move.line',
    #         'type': 'ir.actions.act_window',
    #         'nodestroy': True,
    #         'target': 'current',
    #         'domain': "[('id','in',[%s])]"%(move_string,),
    #         'context': {}
    #     }
    
    @api.model
    def _selection_target_model(self):
        models = self.env['ir.model'].search([])
        return [(model.model, model.name) for model in models]
    
    # def _get_period_ant(self, period_id, context=None):
    #     """
    #         Obtiene el valor del periodo anterior
    #     """
    #     cr.execute("""
    #         select
    #             id
    #         from
    #             account_period as p
    #         where
    #             extract(year from p.date_start) = (select extract(year from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
    #             and extract(month from p.date_start) = (select extract(month from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
    #             and p.special=False"""%(period_id,period_id))
    #     period_id = False
    #     for value in cr.fetchall():
    #         period_id = value[0]
    #         break
    #     return period_id
    
    # def _get_month_period(self, period_id, context=None):
    #     """
    #         Obtiene el mes del periodo
    #     """
    #     cr.execute("""
    #         select
    #             extract(month from p.date_start) as month
    #         from
    #             account_period as p
    #         where p.id = %s"""%(period_id))
    #     month = 0.0
    #     for value in cr.fetchall():
    #         month = value[0]
    #         break
    #     return month
    
    # def _get_num_period_fiscalyear(self, fiscalyear_id, context=None):
    #     """
    #         Obtiene el numero de periodos del año fiscal
    #     """
    #     cr.execute("""
    #         select
    #             count(id) as period
    #         from
    #             account_period as p
    #         where
    #             fiscalyear_id = %s
    #             and p.special=False"""%(fiscalyear_id))
    #     period_id = False
    #     for value in cr.fetchall():
    #         period_id = value[0]
    #         break
    #     return period_id
    
    def code_is_year(self):
        """
            Indica si la raiz del arbol en el codigo fiscal es de un proceso anual o mensual
        """
        code = self
        # Valida que no sea el codigo raiz o codigo padre principal
        if code.parent_id:
            c = 1
            parent = code.parent_id
            # Recorre los registros hasta llegar al codigo raiz
            while(c==1):
                if parent.parent_id:
                    parent = parent.parent_id
                else:
                    # Fin del flujo
                    c+= 1
        else:
            parent = code
        # Retorna si aplica por año o no
        return parent.apply_year
    
    def onchange_apply_year(self, ids, apply_year, context=None):
        """
            Aplica filtro sobre los padres que puede utilizar en los codigos fiscales segun aplique por año o por procesos mensaules
        """
        if apply_year == True:
            domain = {'parent_id': [('type_code','=','view'),('apply_year','=',True)]}
            values = {'parent_id': False}
        else:
            domain = {'parent_id': [('type_code','=','view'),('apply_year','=',False)]}
            values = {'parent_id': False}
        return {'domain':domain, 'value': values}
    
    def get_value_code_cumulative(self, date, code_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal
        """
        # Valida si el codigo fiscal es de tipo anual
        code_year = self.code_is_year(code_id)
        apply_year = code_year if code_year == True else apply_year
        #print "************* code_year get_value_code_cumulative *********** ", code_id, ' - ', code_year, " - ", apply_year
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el año fiscal anterior
            cr.execute("""
                select
                    case when sum(value) <> 0 then sum(value) else 0.0 end as value
                from
                    account_fiscal_code_history_line
                where code_id = %s and period_id in (select id from account_period where fiscalyear_id in
                    (select id from account_fiscalyear where extract(year from date_start) =
                    (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(code_id,fiscalyear))
        else:
            # Obtiene los anterior al periodo sobre el año fiscal
            cr.execute("""
                select
                    case when sum(value) <> 0 then sum(value) else 0.0 end as value
                from
                    account_fiscal_code_history_line
                where code_id = %s and period_id in (select id from account_period where date_start < '%s' and fiscalyear_id = %s)"""%(code_id,date,fiscalyear))
        amount = 0.0
        for value in cr.fetchall():
            amount = value[0]
            break
        #print "**************** amount **************** ", amount
        return amount
    
    def get_value_code_isr(self, period_id, code_id, code_amount, value_isr='amount', apply_year=False, context=None):
        """
            Retorna el valor obtenido de la tabla de isr a travez del codigo fiscal como referencia para el limite inferior y limite superior
        """
        print("****************** periodo *********** ", period_id)
        print("****************** codigo *********** ", code_id)
        print("****************** codigo monto *********** ", code_amount)
        print("****************** valor tabla *********** ", value_isr)
        print("****************** aplica por año *********** ", apply_year)

        # Valida si el codigo fiscal es de tipo anual
        if code_id:
            code_year = self.code_is_year(code_id)
            apply_year = code_year if code_year == True else apply_year
        
        # Obtiene el numero del periodo que registra
        num_period = self._get_month_period(period_id)

        # Si aplica por año se consideran los 12 meses del periodo para el calculo
        if apply_year == True:
            num_period = 12

        print("************* numero periodo ********** ", num_period)

        # Genera un diccionario con las equivalencias del valor a retornar
        res = {
            'limit_down': 0,
            'limit_top': 1,
            'amount': 2,
            'percent': 3
        }

        print("************* valor de la tabla ********** ", res.get(value_isr,0))

        # Obtiene el valor del registro sobre el que aplica en la tabla de isr
        cr.execute("""
            select
                limit_down, limit_top, amount, percent
            from
                (
                    select 
                    case when limit_down <= 0.01 then limit_down else limit_down * %s end as limit_down, 
                    (limit_top * %s) as limit_top, (amount * %s) as amount, percent 
                    from account_fiscal_isr
                ) as ISR
            where limit_down <= %s and limit_top >= %s
                """%(num_period,num_period,num_period,code_amount,code_amount))
        amount = 0.0
        for value in cr.fetchall():
            # Obtiene el resultado segun la etiqueta solicitada
            amount = value[res.get(value_isr,0)]
            break
        return amount
    
    def get_value_code_period(self, period_id, code_id, fiscalyear, apply_year=False, apply='prev', target_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores sobre periodo o por año del codigo fiscal en el historial
        """
        #print "***************** apply ************** ", apply
        # Valida si el codigo fiscal es de tipo anual
        code_year = self.code_is_year(code_id)
        apply_year = code_year if code_year == True else apply_year
        #print "************* code_year get_value_code_period *********** ", code_id, ' - ', code_year, " - ", apply_year
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            if apply == 'prev':
                # Obtiene el año fiscal anterior
                cr.execute("""
                    select
                        case when sum(value) <> 0 then sum(value) else 0.0 end as value
                    from
                        account_fiscal_code_history_line
                    where code_id = %s and period_id in (select id from account_period where fiscalyear_id in
                        (select id from account_fiscalyear where extract(year from date_start) =
                        (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(code_id,fiscalyear))
            else:
                # Obtiene el año fiscal actual sobre el historial
                cr.execute("""
                    select
                        case when sum(value) <> 0 then sum(value) else 0.0 end as value
                    from
                        account_fiscal_code_history_line
                    where code_id = %s and period_id in (select id from account_period where fiscalyear_id = %s)"""%(code_id,fiscalyear))
        else:
            if apply == 'prev':
                # Obtiene el valor del periodo anterior
                cr.execute("""
                    select
                        case when sum(l.value) <> 0 then sum(l.value) else 0.0 end as value
                    from
                        account_fiscal_code_history_line as l
                        inner join account_period as p on l.period_id=p.id
                    where l.code_id = %s
                        and extract(year from p.date_start) = (select extract(year from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
                        and extract(month from p.date_start) = (select extract(month from (date_start - interval '1 month')) as Fecha from account_period where id = %s)
                        and p.special=False"""%(code_id,period_id,period_id))
            else:
                # Obtiene el valor del periodo actual sobre el historial
                cr.execute("""
                    select
                        case when sum(l.value) <> 0 then sum(l.value) else 0.0 end as value
                    from
                        account_fiscal_code_history_line as l
                        inner join account_period as p on l.period_id=p.id
                    where l.code_id = %s
                        and period_id = %s
                        and p.special=False"""%(code_id,period_id))
        amount = 0.0
        for value in cr.fetchall():
            amount = value[0]
            break
        #print "**************** amount **************** ", amount
        return amount
    
    def get_value_account_cumulative_conciliated(self, base, date, category_id, fiscalyear, apply_year=False, target_move='all', type_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal, identificando lo conciliado y lo no conciliado segun sea el caso
        """
        acc_move_line = self.pool.get('account.move.line')
        get_asset = ''
        line_ids = []
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        res = {
            'debit': 0.0,
            'credit': 0.0
        }
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el año fiscal anterior
            cr.execute("""
                select l.id 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id in
                    (select id from account_fiscalyear where extract(year from date_start) =
                    (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(get_asset,category_id,fiscalyear))
        else:
            cr.execute("""
                select l.id 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
        for credit, debit in cr.fetchall():
            line_ids.append(reg[0])
        
        # Recorre los movimientos y valida si son conciliados o no conciliados
        for move in acc_move_line.browse(line_ids):
            mcredit = 0.0
            mdebit = 0.0
            c_move_lines = []
            # Valida si tiene conciliaciones el movimientos y sobre que periodo se aplicaron
            if move.reconcile_id:
                if apply_year == True:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('period_id.fiscal_year_id','=',move.period_id.fiscalyear_id)])
                else:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('date','<=',date)])
            elif move.reconcile_partial_id:
                if apply_year == True:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('period_id.fiscal_year_id','=',move.period_id.fiscalyear_id)])
                else:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('date','<=',date)])
            
            # Obtiene el resultado de lo conciliado sobre el periodo
            mcredit += move.credit
            mdebit += move.debit
            for cline in acc_move_line.browse(c_move_lines):
                mcredit += cline.credit
                mdebit += cline.debit
            
            # Valida si se va a considerar movimientos conciliados o no conciliados
            if type_move == 'reconciled':
                # Valida si el movimiento aplica sobre el haber
                if move.debit == 0.0:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.credit <= mdebit:
                        res['credit'] += move.credit
                    else:
                        res['credit'] += mdebit
                # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
                else:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.debit <= mcredit:
                        res['debit'] += move.debit
                    else:
                        res['debit'] += mcredit
            elif type_move == 'not_reconciled':
                 # Valida si el movimiento aplica sobre el haber
                if move.debit == 0.0:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.credit <= mdebit:
                        res['credit'] += 0.0
                    else:
                        res['credit'] += move.credit - mdebit
                # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
                else:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.debit <= mcredit:
                        res['debit'] += 0.0
                    else:
                        res['debit'] += move.debit - mcredit 
        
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
    
    def get_value_account_period_conciliated(self, base, period_id, category_id, fiscalyear, apply_year=False, target_move='all', type_move='all', context=None):
        """
            Retorna el valor del periodo sobre los movimientos del rubro fiscal, identificando lo conciliado y lo no conciliado segun sea el caso
        """
        acc_move_line = self.pool.get('account.move.line')
        get_asset = ''
        line_ids = []
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        res = {
            'debit': 0.0,
            'credit': 0.0
        }
        # Valida si se va a aplicar por año
        if apply_year == True:
            cr.execute("""
                select l.id
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
        else:
            cr.execute("""
                select l.id 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.period_id = %s and r.category_id = %s """%(get_asset,period_id,category_id))
        for reg in cr.fetchall():
            line_ids.append(reg[0])
        
        # Recorre los movimientos y valida si son conciliados o no conciliados
        for move in acc_move_line.browse(line_ids):
            mcredit = 0.0
            mdebit = 0.0
            c_move_lines = []
            # Valida si tiene conciliaciones el movimientos y sobre que periodo se aplicaron
            if move.reconcile_id:
                if apply_year == True:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('period_id.fiscal_year_id','=',fiscalyear)])
                else:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_id','=',move.reconcile_id.id),('period_id','=',period_id)])
            elif move.reconcile_partial_id:
                if apply_year == True:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('period_id.fiscal_year_id','=',fiscalyear)])
                else:
                    c_move_lines = acc_move_line.search([('id','!=',move.id),('reconcile_partial_id','=',move.reconcile_partial_id.id),('period_id','=',period_id)])
            
            # Obtiene el resultado de lo conciliado sobre el periodo
            mcredit += move.credit
            mdebit += move.debit
            for cline in acc_move_line.browse(c_move_lines):
                mcredit += cline.credit
                mdebit += cline.debit
            
            # Valida si se va a considerar movimientos conciliados o no conciliados
            if type_move == 'reconciled':
                # Valida si el movimiento aplica sobre el haber
                if move.debit == 0.0:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.credit <= mdebit:
                        res['credit'] += move.credit
                    else:
                        res['credit'] += mdebit
                # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
                else:
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.debit <= mcredit:
                        res['debit'] += move.debit
                    else:
                        res['debit'] += mcredit
            elif type_move == 'not_reconciled':
                # Valida si el movimiento aplica sobre el haber
                if move.debit == 0.0:
                    #print "************* al haber ************ ", move.credit, " - ", mdebit
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.credit <= mdebit:
                        res['credit'] += 0.0
                    else:
                        res['credit'] += move.credit - mdebit
                # Si aplica sobre el debe valida que la suma del haber no rebase el resultado
                else:
                    #print "************* al debe ************ ", move.debit, " - ", mcredit
                    # Valida que la suma sobre el debe no rebase el resultado
                    if move.debit <= mcredit:
                        res['debit'] += 0.0
                    else:
                        res['debit'] += move.debit - mcredit
        
        # Obtiene el resultado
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
    
    def get_value_account_cumulative(self, base, date, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal
        """
        get_asset = ''
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        
        # Valida si se va a aplicar por año
        if apply_year == True:
            # Obtiene el año fiscal anterior
            cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id in
                    (select id from account_fiscalyear where extract(year from date_start) =
                    (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(get_asset,category_id,fiscalyear))
        else:
            cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
        for credit, debit in cr.fetchall():
            res = {
                'debit': debit,
                'credit': credit
            }
            break;
        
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
    
    def get_value_account_period(self, base, period_id, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor del periodo sobre los movimientos del rubro fiscal
        """
        get_asset = ''
        if target_move == 'posted':
            get_asset = " and m.state = 'posted'"
        # Valida si se va a aplicar por año
        if apply_year == True:
            cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
        else:
            cr.execute("""
                select
                    case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                    case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                from
                    account_move_line as l 
                    inner join account_account_category_rel as r on l.account_id=r.account_id
                    inner join account_move as m on m.id = l.move_id %s
                where l.period_id = %s and r.category_id = %s """%(get_asset,period_id,category_id))
        for credit, debit in cr.fetchall():
            res = {
                'debit': debit,
                'credit': credit
            }
            break;
        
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
    
    def get_value_account_cumulative_deduction(self, base, date, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal excluyendo movimientos donde aplican deducciones
        """
        # Obtiene la compañia
        company = self.pool.get('res.users').browse(uid).company_id
        amount = 0.0
        
        # Si la compañia es de titulo 2 obtiene los movimientos en base al proveedor (Titulo 4 solo deducciones)
        if company.partner_id.title == 'title_2':
            get_asset = ''
            if target_move == 'posted':
                get_asset = " and m.state = 'posted'"
            
            # Valida si se va a aplicar por año
            if apply_year == True:
                # Obtiene el año fiscal anterior
                cr.execute("""
                    select
                        case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                        case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                    from
                        account_move_line as l 
                        inner join account_account_category_rel as r on l.account_id=r.account_id
                        inner join account_move as m on m.id = l.move_id %s
                        inner join res_partner as p on p.id=l.partner_id
                        inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
                    where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id in
                        (select id from account_fiscalyear where extract(year from date_start) =
                        (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = %s)))"""%(get_asset,category_id,fiscalyear))
            else:
                cr.execute("""
                    select
                        case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                        case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                    from
                        account_move_line as l 
                        inner join account_account_category_rel as r on l.account_id=r.account_id
                        inner join account_move as m on m.id = l.move_id %s
                        inner join res_partner as p on p.id=l.partner_id
                        inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
                    where l.date < '%s' and r.category_id = %s  and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,date,category_id,fiscalyear))
            for credit, debit in cr.fetchall():
                res = {
                    'debit': debit,
                    'credit': credit
                }
                break;
            
            # Obtiene el monto segun aplique el caso
            amount = 0.0
            if base == 'debit':
                amount = res['debit']
            elif base == 'credit':
                amount = res['credit']
            elif base == 'dif':
                amount = res['debit'] - res['credit']
            else:
                amount = res['credit'] - res['debit']
            
        # Obtiene las deducciones del rubro fiscal
        if apply_year == True:
            cr.execute("""
                select sum(amount) as monto
                from account_fiscal_deduction
                where category_id = %s and period_id in (select id from account_period where fiscalyear_id in
                    (select id from account_fiscalyear where extract(year from date_start) =
                    (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = 1)))"""%(category_id,fiscalyear))
        else:
            cr.execute("""
                select sum(amount) as amount
                from account_fiscal_deduction
                where date <= '%s' and category_id = %s  and period_id in (select id from account_period where fiscalyear_id = %s)"""%(date,category_id,fiscalyear))
        for value in cr.fetchall():
            if value[0]:
                amount += value[0]
            break;
        return amount
    
    def get_value_account_period_deduction(self, base, period_id, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor del periodo sobre los movimientos del rubro fiscal aplicando las deducciones
        """
        # Obtiene la compañia
        company = self.pool.get('res.users').browse(uid).company_id
        amount = 0.0
        
        # Si la compañia es de titulo 2 obtiene los movimientos en base al proveedor (Titulo 4 solo deducciones)
        if company.partner_id.title == 'title_2':
            get_asset = ''
            if target_move == 'posted':
                get_asset = " and m.state = 'posted'"
            # Valida si se va a aplicar por año
            if apply_year == True:
                cr.execute("""
                    select
                        case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                        case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                    from
                        account_move_line as l 
                        inner join account_account_category_rel as r on l.account_id=r.account_id
                        inner join account_move as m on m.id = l.move_id %s
                        inner join res_partner as p on p.id=l.partner_id
                        inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
                    where r.category_id = %s and l.period_id in (select id from account_period where fiscalyear_id = %s)"""%(get_asset,category_id,fiscalyear))
            else:
                cr.execute("""
                    select
                        case when sum(l.credit) <> 0 then sum(l.credit) else 0.0 end as credit, 
                        case when sum(l.debit) <> 0 then sum(l.debit) else 0.0 end as debit 
                    from
                        account_move_line as l 
                        inner join account_account_category_rel as r on l.account_id=r.account_id
                        inner join account_move as m on m.id = l.move_id %s
                        inner join res_partner as p on p.id=l.partner_id
                        inner join regimen_fiscal as f on p.regimen_fiscal_id=f.id and (f.apply_deduction=False or (f.apply_deduction=True and f.category_id!=r.category_id))
                    where l.period_id = %s and r.category_id = %s """%(get_asset,period_id,category_id))
            for credit, debit in cr.fetchall():
                res = {
                    'debit': debit,
                    'credit': credit
                }
                break;
            
            if base == 'debit':
                amount = res['debit']
            elif base == 'credit':
                amount = res['credit']
            elif base == 'dif':
                amount = res['debit'] - res['credit']
            else:
                amount = res['credit'] - res['debit']
        
        # Obtiene las deducciones del rubro fiscal
        if apply_year == True:
            cr.execute("""
                select sum(amount) as monto
                from account_fiscal_deduction
                where category_id = %s and type='purchase' and fiscalyear_id=%s"""%(category_id,fiscalyear))
        else:
            cr.execute("""
                select sum(amount) as amount
                from account_fiscal_deduction
                where category_id = %s and type='purchase' and period_id=%s"""%(category_id,period_id))
        for value in cr.fetchall():
            if value[0]:
                amount += value[0]
            break;
        return amount
    
    def get_value_account_cumulative_cum_income(self, base, date, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor de los movimientos anteriores a la fecha sobre el rubro fiscal excluyendo movimientos donde aplican ingresos acumulados
        """
        amount = 0.0
        # Obtiene los ingresos acumulados del rubro fiscal
        if apply_year == True:
            cr.execute("""
                select sum(amount) as monto
                from account_fiscal_deduction
                where category_id = %s and type='sale' and period_id in (select id from account_period where fiscalyear_id in
                    (select id from account_fiscalyear where extract(year from date_start) =
                    (select extract(year from (date_start - interval '1 year')) as Fecha from account_fiscalyear where id = 1)))"""%(category_id,fiscalyear))
        else:
            cr.execute("""
                select sum(amount) as amount
                from account_fiscal_deduction
                where date < '%s' and type='sale' and category_id = %s  and period_id in (select id from account_period where fiscalyear_id = %s)"""%(date,category_id,fiscalyear))
        for value in cr.fetchall():
            if value[0]:
                amount += value[0]
            break;
        return amount
    
    def get_value_account_period_cum_income(self, base, period_id, category_id, fiscalyear, apply_year=False, target_move='all', context=None):
        """
            Retorna el valor del periodo sobre los movimientos del rubro fiscal aplicando las deducciones
        """
        amount = 0.0
        # Obtiene las deducciones del rubro fiscal
        if apply_year == True:
            cr.execute("""
                select sum(amount) as monto
                from account_fiscal_deduction
                where category_id = %s and fiscalyear_id=%s"""%(category_id,fiscalyear))
        else:
            cr.execute("""
                select sum(amount) as amount
                from account_fiscal_deduction
                where category_id = %s and period_id=%s"""%(category_id,period_id))
        for value in cr.fetchall():
            if value[0]:
                amount += value[0]
            break;
        return amount
    
    def _calculate_code_amount(self, amount, calculate_values, period_id, fiscalyear_id, context=None):
        """
            Aplica al monto las ecuaciones para el calculo del registro
        """
        # Obtiene el mes del periodo
        cr.execute(""" select extract(month from date_start) as Mes from account_period where id=%s"""%(period_id,))
        for value in cr.fetchall():
            month = float(value[0])
            break
        # Obtiene el año del ejercicio fiscal
        cr.execute(""" select extract(year from date_start) as Anio from account_fiscalyear where id=%s"""%(fiscalyear_id,))
        for value in cr.fetchall():
            year = float(value[0])
            break
        # Recorre los registros
        for cal in calculate_values:
            val = 0.0
            # Obtiene el valor a aplicar
            if cal.type == 'anio':
                val = year
            elif cal.type == 'per':
                val = month
            else:
                val = cal.value
            # Calcula el valor sobre el monto segun sea el caso
            if cal.factor == 'sum':
                amount += val
            elif cal.factor == 'res':
                amount -= val
            elif cal.factor == 'mul':
                amount = amount * val
            elif cal.factor == 'div' and val == 0:
                    amount = 0.0
            elif cal.factor == 'div':
                amount = amount / val
        # Regresa el valor del monto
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
    
    # def _get_value_condition(self, result, child_ids, date, period_id, fiscalyear, target_move='all', context=None):
    #     """
    #         Calcula el valor del codigo aplicando cada una de las condiciones al resultado
    #     """
    #     amount = 0.0
    #     apply_condition = False
    #     values = {}
    #     # Recorre los hijos del codigo
    #     for child in child_ids:
    #         amount = 0.0
    #         if child.if_value == True and period_id:
    #             # Valida que la condicion 
    #             if child.condition == 'if':
    #                 # Hace que deje la condicion por aplicar
    #                 apply_condition = True
    #             elif child.condition == 'else' and apply_condition == False:
    #                 continue
    #             # Revisa la condicion del codigo fiscal
    #             condition = self._check_code_condition(child.condition, result, child.operator, child.condition_value)
    #             if condition == False:
    #                 # Continua con la siguiente condicion
    #                 continue
    #             else:
    #                 # Se pone como aplicada la condicion
    #                 apply_condition = False
    #             # Revisa el tipo de codigo y obtiene el resultado
    #             if child.type_code == 'view':
    #                 res = self._get_value_account_view(child.id, date, period_id, fiscalyear, target_move, 'period')
    #                 # Obtiene el valor del monto
    #                 amount = res['amount']
    #                 # Aplica validacion sobre el resultado de la vista
    #                 if child.if_apply:
    #                     condition = self._check_code_condition('if', amount, child.operator, child.condition_value)
    #                     if condition:
    #                         amount = 0.0
    #                 # Agrega a la lista principal los valores
    #                 for val in res['values']:
    #                     values[val] = res['values'][val]
    #             elif child.type_code == 'acf_period':
    #                 # Valida si se aplican deducciones sobre el rubro fiscal
    #                 if child.reference.exclude_deduction:
    #                     amount = self.get_value_account_period_deduction(child.base, period_id, child.reference.id, fiscalyear, child.apply_year, target_move)
    #                 # Valida si se aplican ingresos acumulados sobre el rubro fiscal
    #                 if child.reference.exclude_cum_income:
    #                     amount = self.get_value_account_period_cum_income(child.base, period_id, child.reference.id, fiscalyear, child.apply_year, target_move)
    #                 else:
    #                     # Valida si los movimientos van sobre lo conciliado
    #                     if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
    #                         amount = self.get_value_account_period_conciliated(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move, child.type_move)
    #                     else:
    #                         amount = self.get_value_account_period(child.base, period_id, child.reference.id, fiscalyear, child.apply_year, target_move)
    #             elif child.type_code == 'acf_cumulative':
    #                 # Valida si se aplican deducciones sobre el rubro fiscal
    #                 if child.reference.exclude_deduction:
    #                     amount = self.get_value_account_cumulative_deduction(child.base, date, child.reference.id, fiscalyear, child.apply_year, target_move)
    #                 # Valida si se aplican ingresos acumulados sobre el rubro fiscal
    #                 if child.reference.exclude_cum_income:
    #                     amount = self.get_value_account_cumulative_cum_income(child.base, date, child.reference.id, fiscalyear, child.apply_year, target_move)
    #                 else:
    #                     # Valida si los movimientos van sobre lo conciliado
    #                     if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
    #                         amount = self.get_value_account_cumulative_conciliated(child.base, date, child.reference.id, fiscalyear, child.apply_year, target_move, child.type_move)
    #                     else:
    #                         amount = self.get_value_account_cumulative(child.base, date, child.reference.id, fiscalyear, child.apply_year, target_move)
    #             # Calculo para tabla isr
    #             elif child.type_code == 'code_isr':
    #                 code_amount = 0.0
    #                 # Obtiene el monto del codigo fiscal sobre el calculo
    #                 if values.get(child.reference.id, False):
    #                     code_amount = values.get(child.reference.id,False)['result']
    #                 # Obtiene el valor de la tabla isr
    #                 amount = self.get_value_code_isr(period_id, child.reference.id, code_amount, child.value_isr, apply_year)

    #             elif child.type_code == 'code_period':
    #                     amount = self.get_value_code_period(period_id, child.reference.id, fiscalyear, child.apply_year, child.apply, target_move)
    #             elif child.type_code == 'code_cumulative':
    #                 amount = self.get_value_code_cumulative(date, child.reference.id, fiscalyear, child.apply_year, target_move)
    #             elif child.type_code == 'frate':
    #                 if child.reference and child.reference.id:
    #                     amount = child.reference.result
                
    #             # Aplica el signo al resultado
    #             if child.type_code == 'view':
    #                 amount = (amount * child.sign)
                
    #             # Valida si debe aplicar algun calculo extra al codigo
    #             if child.compute and child.type_code != 'view':
    #                 amount = self._calculate_code_amount(amount, child.compute_ids, period_id, fiscalyear)
            
    #             #print "************* child name ************ ", child.name, " -  ", child.type_code
    #             if child.factor == 'sum':
    #                 #print "**************** amount sum ********** ", result, " + ", amount
    #                 result += amount
    #             elif child.factor == 'res':
    #                 #print "**************** amount res ********** ", result, " - ", amount
    #                 result -= amount
    #             elif child.factor == 'mul':
    #                 #print "**************** amount mul ********** ", result, " * ", amount
    #                 result = result * amount
    #             elif child.factor == 'div' and amount == 0:
    #                 result = 0.0
    #             elif child.factor == 'div':
    #                 #print "**************** amount div ********** ", result, " / ", amount
    #                 result = result / amount
    #             # No aplica nada si es nulo
    #         values[child.id] = amount
    #     #print "************ resultado condicion ************ ", result
    #     # Retorna los resultados
    #     return {
    #         'amount': result,
    #         'values': values
    #     }
    
    def _get_value_account_view(self, code_id, date, period_id, fiscalyear, target_move='all', is_year=False, type='period', context=None):
        """
            Calcula el valor del codigo de tipo vista y retorna sus ids y su valor
        """
        apply_condition = False
        count = 1
        amount = 0.0
        result = 0.0
        type_apply = type
        values = {}
        # Obtiene el codigo padre
        code = self.browse(code_id)
        # Recorre los hijos del codigo
        for child in code.child_ids:
            amount = 0.0
            if period_id:
                # Valida si el calculo es por mes o por año
                #if is_year == True:
                #    apply_year = True
                #else:
                apply_year = child.apply_year
                
                # Revisa el tipo de codigo y obtiene el resultado
                if child.type_code == 'view':
                    # Valida si el registro aplica por año
                    if apply_year == True and type_apply == 'period':
                        type_apply = 'year'
                    
                    res = self._get_value_account_view(child.id, date, period_id, fiscalyear, target_move, apply_year, type_apply)
                    #print "***************** resultado monto en vista ********** ", res['amount']
                    #print "***************** resultado valores en vista ********** ", res['values']
                    # Obtiene el valor del monto
                    amount = res['amount']
                    # Aplica validacion sobre el resultado de la vista
                    if child.if_apply:
                        condition = self._check_code_condition('if', amount, child.operator, child.condition_value)
                        if condition:
                            amount = 0.0
                    # Agrega a la lista principal los valores
                    for val in res['values']:
                        values[val] = {
                            'result': res['values'][val]['result'],
                            'type': res['values'][val]['type']
                        }
                elif child.type_code == 'acf_period':
                    print("************ calcula por periodo deduccion ************ ", child.reference.exclude_deduction)
                    # Valida si se aplican deducciones sobre el rubro fiscal
                    if child.reference.exclude_deduction:
                        print("************ calcula por periodo deduccion ************ ", child.reference.exclude_deduction)
                        amount = self.get_value_account_period_deduction(child.base, period_id, child.reference.id, fiscalyear, apply_year, target_move)
                    # Valida si se aplican ingresos acumulables sobre el rubro fiscal
                    if child.reference.exclude_cum_income:
                        amount = self.get_value_account_period_cum_income(child.base, period_id, child.reference.id, fiscalyear, apply_year, target_move)
                    else:
                        # Valida si los movimientos van sobre lo conciliado
                        if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
                            amount = self.get_value_account_period_conciliated(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move, child.type_move)
                        else:
                            amount = self.get_value_account_period(child.base, period_id, child.reference.id, fiscalyear, apply_year, target_move)
                elif child.type_code == 'acf_cumulative':
                    # Valida si se aplican deducciones sobre el rubro fiscal
                    if child.reference.exclude_deduction:
                        amount = self.get_value_account_cumulative_deduction(child.base, date, child.reference.id, fiscalyear, apply_year, target_move)
                    # Valida si se aplican ingresos acumulables sobre el rubro fiscal
                    if child.reference.exclude_cum_income:
                        amount = self.get_value_account_cumulative_cum_income(child.base, date, child.reference.id, fiscalyear, apply_year, target_move)
                    else:
                        # Valida si los movimientos van sobre lo conciliado
                        if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
                            amount = self.get_value_account_cumulative_conciliated(child.base, date, child.reference.id, fiscalyear, child.apply_year, target_move, child.type_move)
                        else:
                            amount = self.get_value_account_cumulative(child.base, date, child.reference.id, fiscalyear, apply_year, target_move)
                # Calculo para tabla isr
                elif child.type_code == 'code_isr':
                    code_amount = 0.0
                    # Obtiene el monto del codigo fiscal sobre el calculo
                    if values.get(child.reference.id, False):
                        code_amount = values.get(child.reference.id,False)['result']
                    # Obtiene el valor de la tabla isr
                    amount = self.get_value_code_isr(period_id, child.reference.id, code_amount, child.value_isr, apply_year)
                elif child.type_code == 'code_period':
                    amount = self.get_value_code_period(period_id, child.reference.id, fiscalyear, apply_year, child.apply, target_move)
                elif child.type_code == 'code_cumulative':
                    amount = self.get_value_code_cumulative(date, child.reference.id, fiscalyear, apply_year, target_move)
                elif child.type_code == 'frate':
                    if child.reference and child.reference.id:
                        #print "********monto frate *********** ", child.reference.result
                        amount = child.reference.result
                #print "************ amount - ", child.name, " ************** ", amount
                
                # Valida si tiene que aplicar alguna condicion sobre el valor ya calculado
                if child.if_apply == True and child.type_code != 'view':
                    #print "**************** child if_apply ******************** "
                    res = self._get_value_condition(amount, child.child_ids, date, period_id, fiscalyear, target_move)
                    # Obtiene el valor del monto
                    amount = res['amount']
                    #print "*************** res ************* ", res
                    # Agrega a la lista principal los valores
                    for val in res['values']:
                        values[val] = {
                            'result': res['values'][val],
                            'type': type_apply
                        }
                
                # Aplica el signo al resultado
                if child.type_code == 'view':
                    amount = (amount * child.sign)
                
                # Valida si debe aplicar algun calculo extra al codigo
                if child.compute and child.type_code != 'view':
                    amount = self._calculate_code_amount(amount, child.compute_ids, period_id, fiscalyear)
            
            values[child.id] = {
                'result': amount,
                'type': type_apply
            }
            
            # Valida si tiene que aplicar alguna condicion sobre el valor ya calculado
            if child.if_apply2 == True and child.parent_id:
                # Valida que la condicion aplique en el resultado 
                if child.condition2 == 'if':
                    # Hace que deje la condicion por aplicar
                    apply_condition2 = True
                elif child.condition2 == 'else' and apply_condition == False:
                    continue
                # Obtiene la condicion por la que se va a aplicar el calculo
                condition = child.condition2
                if child.condition_res2 == 'res':
                    condition_res = amount
                elif child.condition_res2 == 'cum':
                    condition_res = result
                elif child.condition_res2 == 'per':
                    condition_res = self._get_month_period(period_id)
                else:
                    condition_res = self._get_num_period_fiscalyear(fiscalyear)
                # Obtiene el operador y el valor por el que se va a comparar la condicion
                operator = child.operator2 
                condition_val = child.condition_value2
                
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
            
            # Calcula el valor sobre los hijos sin considerar los tipos vista
            if count == 1:
                count += 1
                result = values[child.id]['result']
            else:
                #print "************* child name ************ ", child.name, " -  ", child.type_code
                if child.factor == 'sum':
                    #print "**************** amount sum ********** ", result, " + ", amount
                    result += amount
                elif child.factor == 'res':
                    #print "**************** amount res ********** ", result, " - ", amount
                    result -= amount
                elif child.factor == 'mul':
                    #print "**************** amount mul ********** ", result, " * ", amount
                    result = result * amount
                elif child.factor == 'div' and amount == 0:
                    result = 0.0
                elif child.factor == 'div':
                    #print "**************** amount div ********** ", result, " / ", amount
                    result = result / amount
                # No aplica nada si es nulo
                
        # Actualiza el monto en la lista de resultados
        values[code.id] = {
            'result': result,
            'type': type_apply
        }
        #print "************** result view ********* ", result
        #print "************** values view ********* ", values
        return {
            'amount': result,
            'values': values
        }
    
    
    def _get_value_code(self):#, field_names, arg, context=None, query='', query_params=()):
        """
            Calcula el valor del codigo
        """
        #print "****************** Calcula valores **************"
        result = {}
        # Inicializa valores
        for record in self:
            record.result = 100.0
            #result[record.id] = {
            #    'result': 0.0,
            #    'type': 'period'
            #}
            #record.result = 0.0
            record.type = 'period'
            # Recorre los codigos de todos registros
            code_ids = self.search([('parent_id','=',False)])
            #print "******************** code ids **************** ", code_ids
            for code in code_ids:
                # Valida que el codigo contenga un periodo registrado
                if not code.period_id:
                    return result
                is_year = False
                type = 'period'
                # Valida si el proceso es anual
                if code.apply_year == True:
                    is_year = True
                if code.apply_year == True:
                    type = 'year'
                    
                # Recorre los hijos del codigo
                for child in code.child_ids:
                    amount = 0.0
                    if code.period_id:
                        # Valida si el calculo es por mes o por año
                        #if is_year == True:
                        #    apply_year = True
                        #else:
                        apply_year = child.apply_year
                        type_apply = type
                        
                        # Revisa el tipo de codigo y obtiene el resultado
                        if child.type_code == 'view':
                            if apply_year == True and type == 'period':
                                type_apply = 'year'
                            
                            res = self._get_value_account_view(child.id, code.period_id.date_start, code.period_id.id, code.period_id.fiscalyear_id.id, code.target_move, apply_year, type_apply)
                            # Obtiene el valor del monto
                            amount = res['amount']
                            # Aplica validacion sobre el resultado de la vista
                            if child.if_apply:
                                condition = self._check_code_condition('if', amount, child.operator, child.condition_value)
                                if condition:
                                    amount = 0.0
                            # Agrega a la lista principal los valores
                            for val in res['values']:
                                #result[val] = {
                                #    'result': res['values'][val]['result'],
                                #    'type': res['values'][val]['type']
                                #}
                                record.result = res['values'][val]['result']
                                record.type = res['values'][val]['type']

                        elif child.type_code == 'acf_period':
                            # Valida si se aplican deducciones sobre el rubro fiscal
                            if child.reference.exclude_deduction:
                                amount = self.get_value_account_period_deduction(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                            # Valida si se aplican ingresos acumulables sobre el rubro fiscal
                            elif child.reference.exclude_cum_income:
                                amount = self.get_value_account_period_cum_income(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                            else:
                                # Valida si los movimientos van sobre lo conciliado
                                if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
                                    amount = self.get_value_account_period_conciliated(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move, child.type_move)
                                else:
                                    amount = self.get_value_account_period(child.base, code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                        elif child.type_code == 'acf_cumulative':
                            # Valida si se aplican deducciones sobre el rubro fiscal
                            if child.reference.exclude_deduction:
                                amount = self.get_value_account_cumulative_deduction(child.base, code.period_id.date_start, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                            # Valida si se aplican deducciones sobre el rubro fiscal
                            elif child.reference.exclude_cum_income:
                                amount = self.get_value_account_cumulative_cum_income(child.base, code.period_id.date_start, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                            else:
                                # Valida si los movimientos van sobre lo conciliado
                                if child.type_move == 'reconciled' or child.type_move == 'not_reconciled':
                                    amount = self.get_value_account_cumulative_conciliated(child.base, code.period_id.date_start, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move, child.type_move)
                                else:
                                    amount = self.get_value_account_cumulative(child.base, code.period_id.date_start, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                        # Calculo para tabla isr
                        elif child.type_code == 'code_isr':
                            code_amount = 0.0
                            # Obtiene el monto del codigo fiscal sobre el calculo
                            if result.get(child.reference.id, False):
                                code_amount = result.get(child.reference.id,False)['result']
                            # Obtiene el valor de la tabla isr
                            amount = self.get_value_code_isr(code.period_id.id, child.reference.id, code_amount, child.value_isr, apply_year)
                        elif child.type_code == 'code_period':
                            amount = self.get_value_code_period(code.period_id.id, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, child.apply, code.target_move)
                        elif child.type_code == 'code_cumulative':
                            amount = self.get_value_code_cumulative(code.period_id.date_start, child.reference.id, code.period_id.fiscalyear_id.id, apply_year, code.target_move)
                        elif child.type_code == 'frate':
                            if child.reference and child.reference.id:
                                #print "********monto frate *********** ", child.reference.result
                                amount = child.reference.result

                        # Valida si tiene que aplicar alguna condicion sobre el valor ya calculado
                        if child.if_apply == True and child.type_code != 'view':
                            #print "**************** child if_apply ******************** "
                            res = self._get_value_condition(amount, child.child_ids, code.period_id.date_start, code.period_id.id, code.period_id.fiscalyear_id.id, code.target_move)
                            # Obtiene el valor del monto
                            amount = res['amount']
                            # Agrega a la lista principal los valores
                            for val in res['values']:
                                #result[val] = {
                                #    'result': res['values'][val],
                                #    'type': type_apply
                                #}
                                record.result = res['values'][val]
                                record.type = type_apply

                        # Aplica el signo al resultado
                        if child.type_code == 'view':
                            amount = (amount * child.sign)
                        
                        # Valida si debe aplicar algun calculo extra al codigo
                        if child.compute and child.type_code != 'view':
                            amount = self._calculate_code_amount(amount, child.compute_ids, code.period_id.id, code.period_id.fiscalyear_id.id)
                        #result[child.id] = {
                        #    'result': amount,
                        #    'type': type_apply
                        #}
                        child.result = amount
                        child.type = type_apply

            #print "************* result ************** ", result
        #return result
    

    name = fields.Char('Nombre', size=64, required=True)
    code = fields.Char('Codigo', size=64)
    info = fields.Text('Descripcion')
    parent_id = fields.Many2one('account.fiscal.code', string='Codigo Padre', index=True)#, ondelete='cascade')#index=True, 
    child_ids = fields.One2many('account.fiscal.code', 'parent_id', string='Codigos hijos')#, ondelete='cascade')
    type_code = fields.Selection([
                        ('view','Vista'),
                        ('acf_period','Rubro Fiscal'),
                        ('acf_cumulative','Rubro fiscal Acumulable'),
                        ('code_period','Codigo Fiscal'),
                        ('code_cumulative','Codigo fiscal Acumulable'),
                        ('code_isr','Tabla ISR (PF)'),
                        ('frate','Indice Fiscal')], 'Tipo Codigo', required=True, default='view')
    sequence = fields.Integer('Orden', help="Orden en el que se ejecutaran los calculos de codigos fiscales", default=0)
    sign = fields.Float('Coeficiente Padre', required=True, help="Indica el coheficiente que se utilizara cuando se consolide el codigo de este con el codigo dentro de su padre (Usualmente 1 o -1).", default=1)
    factor = fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division'),
                        ('none','Nulo')], 'Factor', default='sum')
    base = fields.Selection([
                        ('debit','Debe'),
                        ('credit','Haber'),
                        ('value','Valor'),
                        ('dif','Debe - Haber'),
                        ('dif2','Haber - Debe')], 'Calculo base', default='value')
    reference = fields.Reference(selection='_selection_target_model', string='Referencia', readonly=True, ondelete='restrict')
    code_year = fields.Boolean('Codigo Fiscal Anual')
    result = fields.Float(compute='_get_value_code', digits=(16,4), string='Monto', store=True, multi='getvalue')
    type = fields.Selection(compute='_get_value_code',  selection=[('period','Proceso Mensual'),
                ('year','Proceso Anual')],string='Tipo', store=True, multi='getvalue')
        
    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)
    fiscalyear = fields.Integer(string="Año Fiscal")

    apply_year = fields.Boolean('Obtener por año')
    target_move = fields.Selection([('posted', 'Todos los asientos asentados'),
                                        ('all', 'Todos los asientos'),
                                        ], 'Movimientos')
    compute_ids = fields.One2many('account.fiscal.code.compute', 'code_id', 'Calculos Extra', ondelete='cascade')
    compute = fields.Boolean('Agregar Calculos extra')
    apply = fields.Selection([
                        ('prev','Anterior'),
                        ('current','Actual')], 'Aplicar', default='current')
    is_year = fields.Boolean(related='parent_id.apply_year', string='Aplica por año', readonly=True)
        # Aplicar condiciones
    if_apply = fields.Boolean('Aplicar condicion sobre result. calculo')
    if_value = fields.Boolean('Si Valor?', default=False)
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
    condition_value = fields.Float('Valor de condicion', default=0.0)
        # Aplicar condiciones sobre acumulador
    if_apply2 = fields.Boolean('Aplicar condicion sobre acumulacion', default=False)
    condition2 = fields.Selection([
                        ('if','Si'),
                        ('else','Sino'),], 'Segunda Condicion', default='if')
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
                        ('<=','Menor o Igual'),], 'Segundo Operador', default='=')
    condition_value2 = fields.Float('Segundo valor de condicion', default=0.0)
        #'tax_code_id': fields.many2one('account.tax.code', 'Tipo de Impuestos', index=True, ondelete='restrict'),
    apply_balance = fields.Boolean('Aplica en Saldos Fiscales')
    type_move = fields.Selection([
                        ('reconciled','Conciliado'),
                        ('not_reconciled','No conciliado'),
                        ('all','Todo')], 'Tipo Movimiento')
    value_isr = fields.Selection([
                        ('limit_down','Limite Inferior'),
                        ('limit_top','Limite Superior'),
                        ('amount','Cuota Fija'),
                        ('percent','(%) S/EXC. L.I')], 'Valor Obtenido', default='amount')
    tag_ids = fields.Many2many('account.fiscal.tag', 'account_fiscal_tag_rel', 'code_id', string='Etiquetas', help="Optional tags you may want to assign for custom reporting")
    compute_type = fields.Selection([
        ('m','Mensual'),
        ('a','Año')], string="Tipo de calculo", default='m')
    account_ids = fields.Many2many('account.account', 'account_account_code_rel', 'code_id', 'account_id', string='Cuentas contables', help="Cuentas donde se aplica el rubro fiscal")     
    level = fields.Selection([
        ('0','0'),
        ('1','1'),
        ('2','2'),
        ('3','3'),
        ('4','4'),
        ('5','5'),
        ('6','6'),
        ('7','7'),
        ('8','8'),
        ('9','9'),], string="Nivel", default="0")

    @api.model
    def create(self, vals):
        code = super(AccountFiscalCode, self).create(vals)

        return code

    
    def write(self, vals):
        """
            Elimina las condiciones de los codigos fiscales si ya no aplican
        """
        #print "************** valores ************* ", vals
        # Valida que no haya codigos fiscales de tipo vista para eliminar los hijos
        code_obj = self.env['account.fiscal.code']
        print(code_obj)
        for code in self:
            code_ids = code_obj.search([('type_code','=','view')])
            if not code_ids:
                # Si ya no aplica la condicion elimina los hijos en donde aplica
                if vals.get('if_apply',True) == False:
                    vals['child_ids'] = [[6, 0, []]]
        
        # Funcion original de modificar
        super(AccountFiscalCode, self).write(vals)
        return True

    @api.model
    def _search(self, args, offset=0, limit=None, order=None, count=False, access_rights_uid=None):
        """ Override search() to always show inactive children when searching via ``child_of`` operator. The ORM will
        always call search() with a simple domain of the form [('parent_id', 'in', [ids])]. """
        # a special ``domain`` is set on the ``child_ids`` o2m to bypass this logic, as it uses similar domain expressions
        if len(args) == 1 and len(args[0]) == 3 and args[0][:2] == ('parent_id','in') \
                and args[0][2] != [False]:
            self = self.with_context(active_test=False)
        return super(AccountFiscalCode, self)._search(args, offset=offset, limit=limit, order=order,
                                            count=count, access_rights_uid=access_rights_uid)
    
    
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
    
    
    def action_add_code(self):
        """
            Ejecuta un wizard con los movimientos posibles a relacionar
        """
        # Obtiene la vista a cargar
        try:
            view_id = self.env['ir.ui.view'].search([('name', '=', 'wizard_account_fiscal_code_child_view')], limit=1).id
        except:
            view_id = False
        #view_id = self.env.ref('fiscal.wizard_account_fiscal_code_child_view').render(template_values)
        
        apply_year = False
        # Valida si el registro debe aplicar por año
        code = self
        if code.apply_year:
            apply_year = True
        
        return {
            'name':_("Codigo Fiscal"),
            'view_mode': 'form',
            'view_id': view_id,
            'view_type': 'form',
            'res_model': 'account.fiscal.code.child',
            'type': 'ir.actions.act_window',
            'nodestroy': True,
            'target': 'new',
            'domain': '[]',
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
    
    
    @api.depends('name')
    def name_get(self):
        """
            Nombre con el que se visualiza el documento desde otros documentos
        """
        res = []
        for record in self:
            name = record.code + ' - ' + record.name if record.code else record.name
            res += [(record.id, name)]
        return res

    #@api.model
    #def name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        #"""
        #Returns a list of tupples containing id, name, as internally it is called {def name_get}
        #result format: {[(id, name), (id, name), ...]}

        #@param cr: A database cursor
        #@param user: ID of the user currently logged in
        #@param name: name to search
        #@param args: other arguments
        #@param operator: default operator is 'ilike', it can be changed
        #@param context: context arguments, like lang, time zone
        #@param limit: Returns first 'n' ids of complete result, default is 80.

        #@return: Returns a list of tupples containing id and name
        #"""
        #args = args or []
        #ids = []
        #if name:
        #    ids = self.search([('code', operator, name)] + args, limit=limit)#, access_rights_uid=name_get_uid)
        #    if not ids:
        #        ids = self.search([('name', operator, name)] + args, limit=limit)#, access_rights_uid=name_get_uid)
        #else:
        #    ids = self.search(args, limit=limit)#, access_rights_uid=name_get_uid)
        #return self.name_get()

class AccountFiscalCodeCompute(models.Model):
    _name = 'account.fiscal.code.compute'
    _description = 'Account Fiscal Code Compute'
    _order = 'sequence'
    
    code_id = fields.Many2one('account.fiscal.code', 'Codigo', index=True, ondelete='cascade')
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
    
AccountFiscalCodeCompute()

# ---------------------------------------------------------
# Account fiscal code history - Historial Codigos Fiscales
# ---------------------------------------------------------

class AccountFiscalCodeHistory(models.Model):
    _name = 'account.fiscal.code.history'
    _description = 'Account Fiscal Code History'
    
    def _get_period_default(self):
        for rate in self:
            rate.period = str(date.today().month)

    name = fields.Char('Nombre', size=64)
    line_ids = fields.One2many('account.fiscal.code.history.line', 'history_id', 'Historial Codigos', ondelete='cascade')
    date = fields.Date('Fecha', default=fields.Date.today)
    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)
    fiscalyear_id = fields.Integer(string='Ejercicio Fiscal', store=True, readonly=True)
    target_move = fields.Selection([('posted', 'Todos los asientos asentados'),
                                        ('all', 'Todos los asientos'),
                                        ], 'Movimientos', required=True)
    type = fields.Selection([('period','Proceso Mensual'),('year','Proceso Anual')],'Tipo', required=True, default='period')
    cont = fields.Integer('Saldos aplicados', default=0.0)

AccountFiscalCodeHistory()

class AccountFiscalCodeHistoryline(models.Model):
    _name = 'account.fiscal.code.history.line'
    _description = 'Account Fiscal Code History Line'
    _order = "fiscalyear,period,sequence"
    # def update_history_values(self, history_id, context=None):
    #     """
    #         Recalcula los totales de los montos
    #     """
    #     code_obj = self.pool.get('account.fiscal.code')
    #     apply_condition = False
    #     count = 1
    #     result = 0.0
    #     #print "************** actualiza registro padre ************ ", history_id
        
    #     # Obtiene el codigo padre
    #     history = self.browse(history_id)
    #     # Recorre los hijos del codigo
    #     for child in history.child_ids:
    #         # Valida si tiene que aplicar alguna condicion sobre el valor ya calculado
    #         if child.if_apply2 == True and child.parent_id:
    #             # Valida que la condicion aplique en el resultado 
    #             if child.condition2 == 'if':
    #                 # Hace que deje la condicion por aplicar
    #                 apply_condition2 = True
    #             elif child.condition2 == 'else' and apply_condition == False:
    #                 continue
    #             # Obtiene la condicion por la que se va a aplicar el calculo
    #             condition = child.condition2
    #             if child.condition_res2 == 'res':
    #                 condition_res = child.value
    #             elif child.condition_res2 == 'cum':
    #                 condition_res = result
    #             elif child.condition_res2 == 'per':
    #                 condition_res = code_obj._get_month_period(period_id)
    #             else:
    #                 condition_res = code_obj._get_num_period_fiscalyear(fiscalyear)
    #             # Obtiene el operador y el valor por el que se va a comparar la condicion
    #             operator = child.operator2 
    #             condition_val = child.condition_value2
                
    #             # Realiza la validacion de campos
    #             condition = code_obj._check_code_condition(condition, condition_res, operator, condition_val)
    #             # Valida la condicion
    #             if condition == False:
    #                 # Continua con la siguiente condicion
    #                 continue
    #             else:
    #                 # Se pone como aplicada la condicion
    #                 apply_condition = False
    #         # Si no hay condicion continua con el proceso
    #         else:
    #             apply_condition = False
            
    #         # Calcula el valor sobre los hijos sin considerar los tipos vista
    #         if count == 1:
    #             count += 1
    #             result = child.value
    #         else:
    #             #print "************* child name ************ ", child.name, " -  ", child.type_code
    #             if child.factor == 'sum':
    #                 #print "**************** amount sum ********** ", result, " + ", child.value
    #                 result += child.value
    #             elif child.factor == 'res':
    #                 #print "**************** amount res ********** ", result, " - ", child.value
    #                 result -= child.value
    #             elif child.factor == 'mul':
    #                 #print "**************** amount mul ********** ", result, " * ", child.value
    #                 result = result * child.value
    #             elif child.factor == 'div' and child.value == 0:
    #                 result = 0.0
    #             elif child.factor == 'div':
    #                 #print "**************** amount div ********** ", result, " / ", child.value
    #                 result = result / child.value
    #             # No aplica nada si es nulo
        
    #     # Valida si aplica el resultado
    #     if history.if_apply:
    #         condition = code_obj._check_code_condition('if', result, history.operator, history.condition_value)
    #         if condition:
    #             result = 0.0
        
    #     #print "************ actualiza registro *************** ", history.id
        
    #     # Actualiza el valor del registro
    #     self.write([history.id], {'value': result})
        
    #     # Valida si hay algun otro registro padre
    #     if history.parent_id:
    #         self.update_history_values(history.parent_id.id)
    #     return True
    
    # def get_code_period(self, code_id, period_id, context=None):
    #     """
    #         Obtiene el valor del historial sobre el periodo
    #     """
    #     cr.execute("""
    #         select id
    #         from account_fiscal_code_history_line
    #         where code_id = %s and period_id = %s and apply_balance != True"""%(code_id,period_id))
    #     code_id = False
    #     for value in cr.fetchall():
    #         code_id = value[0]
    #         break
    #     return code_id
    
    # def get_code_fiscalyear(self, code_id, fiscalyear_id, context=None):
    #     """
    #         Obtiene el valor del historial sobre el ejercicio
    #     """
    #     cr.execute("""
    #         select id
    #         from account_fiscal_code_history_line
    #         where code_id = %s and fiscalyear_id = %s and apply_balance != True"""%(code_id,fiscalyear_id))
    #     code_id = False
    #     for value in cr.fetchall():
    #         code_id = value[0]
    #         break
    #     return code_id
    def _get_period_default(self):
        for rate in self:
            rate.period = str(date.today().month)
    
    history_id = fields.Many2one('account.fiscal.code.history', 'Historial', ondelete='cascade', required=True)
    code_id = fields.Many2one('account.fiscal.code', 'Codigo Fiscal', ondelete='set null')
    value = fields.Float('Monto', digits=(16,4), required=True)
    name = fields.Char('Nombre', size=128)
    code = fields.Char(related='code_id.code', size=64, string='Codigo', store=True, readonly=True)
    type_code = fields.Selection(related='code_id.type_code', selection=[
                        ('view','Vista'),
                        ('acf_period','Rubro Fiscal'),
                        ('code_period','Codigo Fiscal'),
                        ('acf_cumulative','Rubro fiscal Acumulable'),
                        ('code_cumulative','Codigo fiscal Acumulable'),
                        ('code_isr','Tabla ISR (PF)'),
                        ('frate','Indice Fiscal')], string='Codigo', store=True, readonly=True)
        #'sequence': fields.related('code_id', 'sequence', type='integer', string='Orden', store=True, readonly=True),
        #'factor': fields.related('code_id', 'factor', type='selection', selection=[
        #                ('sum','Suma'),
        #                ('res','Resta'),
        #                ('mul','Multiplicacion'),
        #                ('div','Division'),
        #                ('none','Nulo')], string='Factor', store=True, readonly=True),
    sequence = fields.Integer('Orden', help="Orden en el que se ejecutaran los calculos de codigos fiscales", default=0)
    factor = fields.Selection([
                        ('sum','Suma'),
                        ('res','Resta'),
                        ('mul','Multiplicacion'),
                        ('div','Division'),
                        ('none','Nulo')], 'Factor', default='sum')
        
    base = fields.Selection(related='code_id.base', selection=[
                        ('debit','Debe'),
                        ('credit','Haber'),
                        ('value','Valor'),
                        ('dif','Debe - Haber'),
                        ('dif2','Haber - Debe')], string='Base', store=True, readonly=True)
    sign = fields.Float(related='code_id.sign', string='Signo', store=True, readonly=True)
    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)
    #period_char = fields.Char(compute='_get_period_char', string='Periodo', size=2)
    fiscalyear = fields.Char(string='Ejercicio Fiscal')
    target_move = fields.Selection(related='history_id.target_move', selection=[
                        ('posted', 'Todos los asientos asentados'),
                        ('all', 'Todos los asientos')], string='Movimientos', store=True, readonly=True)
    type = fields.Selection(related='history_id.type', selection=[('period','Proceso Mensual'),('year','Proceso Anual')], string='Tipo', store=True, readonly=True)
    parent_id = fields.Many2one('account.fiscal.code.history.line', 'Codigo Padre', index=True, ondelete='cascade')
    child_ids = fields.One2many('account.fiscal.code.history.line', 'parent_id', 'Codigos hijos', ondelete='cascade')
    apply_balance = fields.Boolean('Aplicacion de saldo', default=False)
        
        # Aplicar condiciones
    if_apply = fields.Boolean(related='code_id.if_apply', string='Aplicar condicion sobre result. calculo', store=True)
    if_value = fields.Boolean(related='code_id.if_value', string='Condicion', store=True)
    condition = fields.Selection(related='code_id.condition', selection=[
                        ('if','Si'),
                        ('else','Sino'),], string='Condicion', store=True)
    operator = fields.Selection(related='code_id.operator', selection=[
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual'),], string='Operador', store=True)
    condition_value = fields.Float(related='code_id.condition_value', string='Valor', store=True)
        # Aplicar condiciones sobre acumulador
    if_apply2 = fields.Boolean(related='code_id.if_apply2', string='Aplicar condicion sobre acumulacion', store=True)
    condition2 = fields.Selection(related='code_id.condition2', selection=[
                        ('if','Si'),
                        ('else','Sino'),],string='Condicion', store=True)
    condition_res2 = fields.Selection(related='code_id.condition_res2', selection=[
                        ('res','Resultado'),
                        ('cum','Valor acumulado'),
                        ('per','No. Mes periodo'),
                        ('ejer','No. periodos ejercicio'),], string='condicion valor', store=True)
    operator2 = fields.Selection(related='code_id.operator2', selection=[
                        ('=','Igual'),
                        ('<>','Diferente'),
                        ('>','Mayor'),
                        ('>=','Mayor o Igual'),
                        ('<','Menor'),
                        ('<=','Menor o Igual'),],string='Operador', store=True)
    condition_value2 = fields.Float(related='code_id.condition_value2', string='Valor', store=True)
    
    
    
    @api.depends('name')
    def name_get(self):
        """
            Nombre con el que se visualiza el documento desde otros documentos
        """
        res = []
        for record in self:
            name = record.code + ' - ' + record.name if record.code else record.name
            res += [(record.id, name)]
        return res

    @api.model
    def name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
        """
        Returns a list of tupples containing id, name, as internally it is called {def name_get}
        result format: {[(id, name), (id, name), ...]}

        @param cr: A database cursor
        @param user: ID of the user currently logged in
        @param name: name to search
        @param args: other arguments
        @param operator: default operator is 'ilike', it can be changed
        @param context: context arguments, like lang, time zone
        @param limit: Returns first 'n' ids of complete result, default is 80.

        @return: Returns a list of tupples containing id and name
        """
        args = args or []
        ids = []
        if name:
            ids = self.search([('code', operator, name)] + args, limit=limit)#, access_rights_uid=name_get_uid)
            if not ids:
                ids = self.search([('name', operator, name)] + args, limit=limit)#, access_rights_uid=name_get_uid)
        else:
            ids = self.search(args, limit=limit)#, access_rights_uid=name_get_uid)
        return self.name_get()

class AccountAccount(models.Model):
    _inherit='account.account'

    code_id = fields.Many2many('account.fiscal.code', 'account_fiscal_code_rel', 'account_id', 'code_id', string='Codigos Fiscales', help="Rubros fiscales de la cuenta")
    