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

from odoo import tools, api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from datetime import date

class AccountFiscalINPC(models.Model):
    _name = 'account.fiscal.inpc'
    _description = 'Account Fiscal INPC'
    _order = "id desc"
    

    def _get_period_default(self):
        for inpc in self:
            inpc.period = str(date.today().month)

        #'name': fields.char('Codigo', size=64, required=True),

    name = fields.Char(size=64, string='Codigo')
    period = fields.Selection([
        ('1','Enero'), ('2','Febrero'), ('3','Marzo'),
        ('4','Abril'), ('5','Mayo'), ('6','Junio'),
        ('7','Julio'), ('8','Agosto'), ('9','Septiembre'),
        ('10','Octubre'), ('11','Noviembre'), ('12','Diciembre'),
        ],'Periodo', default=_get_period_default)
    #period_char = fields.Char(compute='_get_period_char', string='Periodo', size=2)
    fiscalyear = fields.Char(string='Ejercicio Fiscal')

    value = fields.Float('Valor', digits=(16,12), default=0.0)

    _sql_constraints = [
        ('name_unique', 'UNIQUE(name)', 'No se pueden dar de alta INPC con periodos repetidos')
    ]
    
    
    @api.constrains('fiscalyear')
    def _check_fiscalyear(self):
        for inpc in self:
            if len(str(inpc.fiscalyear)) < 4:
                raise ValidationError(_('El ejercicio fiscal debe contener 4 digitos'))
            return True
    
    
    @api.constrains('period')
    def _check_period(self):
        for inpc in self:
            if int(inpc.period) < 0 or int(inpc.period) > 12:
                raise ValidationError(_('El periodo es incorrecto'))
            return True

    @api.onchange('period')
    def onchange_period(self):
        if self.period:
            self.fiscalyear = date.today().year
            self.name += str(self.period) + str(self.fiscalyear)

    
    def get_inpc_name(self):
        for inpc in self:
            inpc.period = str(date.today().month)
            inpc.fiscalyear = str(date.today().year)
            if int(date.today().month) < 10:
                inpc.name = '0'+str(date.today().month) + '/' + str(date.today().year)
            else:
                inpc.name = str(date.today().month) + '/' + str(date.today().year)

        return True

    
    def get_inpc_value(self, period, fiscalyear):
        """
            Obtiene el inpc del periodo
        """
        result = 0.0
        self._cr.execute("""
            select
                value
            from
                account_fiscal_inpc
            where 
                period = %s)
                and fiscalyear =  %s)"""%(period,fiscalyear))
        for value in self._cr.fetchall():
            result = value[0]
            break
        return result
    
    
    def get_inpc_month_value(self, month, year):
        """
            Obtiene el inpc del periodo por el año y el ejercicio
        """
        result = 0.0
        self._cr.execute("""
            select
                value
            from
                account_fiscal_inpc
            where 
                period = %s and fiscalyear = %s"""%(month, year))
        for value in self._cr.fetchall():
            result = value[0]
            break
        return result
    
    
    def get_inpc_to_date(self, date):
        """
            Obtiene el inpc id del inpc por una fecha
        """
        result = False
        self._cr.execute("""
            select
                id
            from
                account_fiscal_inpc
            where 
                name = to_char(date('%s'), 'mm/YYYY')
            limit 1 """%(date))
        for value in self._cr.fetchall():
            result = value[0]
            break
        return result
    
    
    def get_inpc(self, month, year):
        """
            Obtiene el inpc id del inpc por el año y el ejercicio
        """
        result = False
        self._cr.execute("""
            select
                id
            from
                account_fiscal_inpc
            where 
                period = %s and fiscalyear = %s"""%(month, year))
        for value in self._cr.fetchall():
            result = value[0]
            break
        return result
    
    
    def get_value(self, inpc_id):
        """
            Obtiene el valor del inpc por medio de su id
        """
        result = 0.0
        if not inpc_id:
            return result
        self._cr.execute("""
            select
                value
            from
                account_fiscal_inpc
            where 
                id = %s"""%(inpc_id))
        for value in self._cr.fetchall():
            result = value[0]
            break
        return result
    
    
    @api.depends('name')
    def name_get(self):
        """
            Nombre con el que se visualiza el documento desde otros documentos
        """
        res = []
        for record in self:
            name = str(record.period)
            name = '0' + name if len(name) == 1 else name 
            name = name + '/' + str(record.fiscalyear)
            res += [(record.id, name)]
        return res
        

class AccountFiscalInpcReport(models.Model):
    _name = "account.fiscal.inpc.report.view"
    _description = "Reporte resultados INPC"
    _auto = False
    
    fiscalyear = fields.Char('Ejercicio Fiscal')
    value_01 = fields.Float('Enero', digits=(16,12))
    value_02 = fields.Float('Febrero', digits=(16,12))
    value_03 = fields.Float('Marzo', digits=(16,12))
    value_04 = fields.Float('Abril', digits=(16,12))
    value_05 = fields.Float('Mayo', digits=(16,12))
    value_06 = fields.Float('Junio', digits=(16,12))
    value_07 = fields.Float('Julio', digits=(16,12))
    value_08 = fields.Float('Agosto', digits=(16,12))
    value_09 = fields.Float('Septiembre', digits=(16,12))
    value_10 = fields.Float('Octubre', digits=(16,12))
    value_11 = fields.Float('Noviembre', digits=(16,12))
    value_12 = fields.Float('Diciembre', digits=(16,12))
    
    @api.model
    def init(self):
        tools.drop_view_if_exists(self._cr, 'account_fiscal_inpc_report_view')
        tools.drop_view_if_exists(self._cr, 'account_fiscal_inpc_report_base_view')
        self._cr.execute("""
            -- Obtencion tabla de INPC
            
            CREATE OR REPLACE view account_fiscal_inpc_report_base_view as

            select 
            row_number() over() as id,
            i.fiscalyear,    
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='1') as value_01,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='2') as value_02,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='3') as value_03,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='4') as value_04,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='5') as value_05,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='6') as value_06,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='7') as value_07,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='8') as value_08,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='9') as value_09,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='10') as value_10,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='11') as value_11,
            (select value from account_fiscal_inpc as p where p.fiscalyear=i.fiscalyear and period='12') as value_12

            from account_fiscal_inpc as i
            group by i.fiscalyear
            order by i.fiscalyear;

            CREATE OR REPLACE view account_fiscal_inpc_report_view as
            select 
            id, 
            fiscalyear,
            (case when value_01 is null then 0.0 else value_01 end) as value_01,
            (case when value_02 is null then 0.0 else value_02 end) as value_02,
            (case when value_03 is null then 0.0 else value_03 end) as value_03,
            (case when value_04 is null then 0.0 else value_04 end) as value_04,
            (case when value_05 is null then 0.0 else value_05 end) as value_05,
            (case when value_06 is null then 0.0 else value_06 end) as value_06,
            (case when value_07 is null then 0.0 else value_07 end) as value_07,
            (case when value_08 is null then 0.0 else value_08 end) as value_08,
            (case when value_09 is null then 0.0 else value_09 end) as value_09,
            (case when value_10 is null then 0.0 else value_10 end) as value_10,
            (case when value_11 is null then 0.0 else value_11 end) as value_11,
            (case when value_12 is null then 0.0 else value_12 end) as value_12
        
            from account_fiscal_inpc_report_base_view;
        """)