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

class AccountAssetAsset(models.Model):
    _inherit = 'account.asset.asset'
        
    state = fields.Selection([('draft','Borrador'),('open','En ejecucion'),('close','Cerrado'),('sold','Vendido'),('drop','Baja')], string='Estado', required=True, copy=False, default='draft',
                                  help="Indica el estado en el que se encuentra el activo, es estado 'En ejecucion' nos permite aplicar una depreciacion sobre el activo.")
    
    sale_date = fields.Date(string='fecha de Venta')

    
    def get_value_fiscal(self, asset_id, fiscalyear):
        """
            Obtiene el Costo fiscal de un activo en el año especificado
        """
        # Inicializa variables
        line_depr = self.env['account.asset.depreciation.line']
        inpc_obj = self.env['account.fiscal.inpc']
        year = 0.0
        month = 0.0
        dep_period = 0.0
        amount = 0.0
        nex_dep = 0.0
        sale_period = 0.0
        depreciation_date = False
        date_init = False
        inpc_val1 = 0.0
        inpc_val2 = 0.0
        result = 0
        mdv = 1.0
        
        # Obtiene la informaicon del activo
        asset = self.browse(asset_id)
        
        #print "***************************** year period *********** ", year_period
        
        # Revisa cual es la ultima depreciacion por aplicar sobre el año
        self.env.cr.execute("""
            select
                to_char(d.depreciation_date, 'yyyy'), to_char(d.depreciation_date, 'MM'), to_char(d.depreciation_date, 'yyyyMM'), d.remaining_value, 
                (select count(c.id) from account_asset_depreciation_line as c where c.depreciation_date > d.depreciation_date and c.asset_id=d.asset_id) as depreciation,
                case when to_char(a.sale_date, 'yyyyMM')!='' then to_char(a.sale_date, 'yyyyMM') else '0' end, a.depreciation_date,
                (select sum(amount) from account_asset_depreciation_line as dl where extract(year from d.depreciation_date)= extract(year from dl.depreciation_date) and dl.asset_id=d.asset_id) as amount 
            from
                account_asset_depreciation_line as d
                inner join account_asset_asset as a on a.id=d.asset_id
            where
                d.asset_id = %s and extract(year from d.depreciation_date) <= %s
            order by
                d.depreciation_date desc
            limit 1"""%(asset_id, fiscalyear))

        for value in self.env.cr.fetchall():
            year = int(value[0])
            month = int(value[1])
            dep_period = int(value[2])
            next_dep = int(value[4])
            sale_period = int(value[5])
            depreciation_date = value[6]
            amount = value[7]
            break
        
        #print "********** amount ******************* ", amount
        #print "*********** year period ************* ", year_period
        #print "************** mdv ************* ", asset.mdv
        val = asset.purchase_value - asset.salvage_value
        
        # Valida si el activo tiene aplicado un mdv
        if asset.mdv != 0:
            if val > asset.mdv:
                #print "************** purchase_value - salvage_value ************* ", asset.purchase_value, " - ", asset.salvage_value
                if val == 0:
                    # Pone el valor proporcional como cero
                    mdv = 0
                else:
                    # Obtiene el valor proporcional aplicado para el mdv
                    mdv = (asset.mdv/val)
                #print "*********** amount propor ********* ", amount, " * ", mdv 
                # Actualiza el valor del monto
                amount = amount * mdv
                
        #print "*************** amount ************ ", amount
        # Valida si el activo proviene del remanente de una venta
        if depreciation_date:
            # Obtencion del inpc de la compra del articulo
            inpc_id = inpc_obj.get_inpc_to_date(depreciation_date)
            inpc_val2 = inpc_obj.get_value(inpc_id)
            date_init = str(depreciation_date)
        else:
            # Obtiene el inpc del periodo donde inicio la depreciacion del activo
            self.env.cr.execute("""
                select
                    i.value, d.depreciation_date
                from
                    account_asset_depreciation_line as d
                    left join account_fiscal_inpc as i on to_char(d.depreciation_date, 'mm/yyyy')=i.name
                where
                    d.asset_id = %s and d.move_check= True
                order by
                    d.depreciation_date asc
                limit 1"""%(asset_id))
            for value in self.env.cr.fetchall():
                inpc_val2 = value[0]
                date_init = str(value[1])
                break
        
        #print "************** date init ********** ", date_init
        #print "************** inpc_val2 ********** ", inpc_val2
        
        year_init = 0
        month_init = 1
        
        # Obtiene el mes y el año de la fecha
        if date_init:
            init = date_init.split('-')
            year_init = int(init[0])
            month_init = int(init[1])
        #print "************** period ************ ",month_init,'/',year_init
        #print "************** period ************ ",year,' > ',year_init
        
        # Valida si el activo proviene de un año anterior a la venta
        if year > year_init:
            # Si el mes es 1 toma el valor del inpc de diciembre del año anterior
            if month == 1:
                year_period = year -1
                month_period = 12
            # Si el mes es impar le resta 1
            elif month%2 != 0:
                month_period = month - 1
                month_period = month_period / 2
                year_period = year
            # Divide entre 2 el mes
            else: 
                month_period = month / 2
                year_period = year
        else:
            # Valida el mes del calculo considerando la fecha de compra
            month_period = month - month_init + 1
            #print "************** month period *********** ", month, " - ", month_init, " + 1 = ", month_period
            # Si el mes es igual a 1 su valor lo deja en 1
            if month_period == 1:
                month_period = 1
            # Si el mes es impar le resta 1
            elif month_period%2 != 0:
                month_period = month_period - 1
                month_period = month_period / 2
            # Divide entre 2 el mes
            else: 
                month_period = month_period / 2
            # Toma el mes de compra como punto de partida
            month_period = month_period + month_init - 1
            year_period = year
        #print "************** inpc apply val1 ************ ",month_period,'/',year_period
        # Obtiene el inpc
        self.env.cr.execute("""
            select
                i.value 
            from
                account_fiscal_inpc as i
            where
                i.period = %s and i.fiscalyear = %s
            limit 1"""%(month_period, year_period))
        inpc_val = 0.0
        for value in self.env.cr.fetchall():
            inpc_val1 = value[0]
            break
        
        #print "************** inpc_val1 ********** ", inpc_val1
        #print "************** inpc_val2 ********** ", inpc_val2
        
        update_factor = 0.0
        # Revisa que exista el inpc sobre el periodo
        if inpc_val2:
            # Obtiene el factor de actualizacion
            update_factor = (inpc_val1/inpc_val2)
        
        # Si el factor de actualizacion es cero lo pasa a 1
        if update_factor == 0.0:
            update_factor = 1
        
        # Obtiene el resultado en base al valor fiscal
        result = amount * update_factor
        
        #print "************* result ************* ", amount, " * ", update_factor, " = ", result
        #print "************************************************************"
        return result