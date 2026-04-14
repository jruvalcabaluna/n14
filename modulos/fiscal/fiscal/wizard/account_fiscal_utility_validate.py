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

from datetime import datetime
from odoo import fields, api, models
from odoo.tools.translate import _
from odoo.exceptions import UserError

class AccountFiscalUtilityValidate(models.TransientModel):
    """ Aplicar Perdida/Utilidad """
    _name = 'account.fiscal.utility.validate'
    _description = 'Aplicar Perdida/Utilidad'
    
    def onchange_fiscalyear_id(self, fiscalyear_id, remnant_before):
        """
            Actualiza la informacion de la perdida 
        """
        util_obj = self.env['account.fiscal.utility']
        # Obtiene el codigo fiscal del que se va a obtener la utilidad del ejercicio fiscal
        #code_id = util_obj.get_config_code_id(cr, uid, context=context)
        config = util_obj.with_context(self._context).get_config_utility()
        
        # Valida que este registrado el codigo fiscal en la configuracion
        if config['code_id'] == False or config['result_code_id'] == False or config['balance_code_id'] == False:
            raise UserError(_('Error Validacion', u'Para continuar con la aplicacion, debe tener completa la configuracion de Perdida/Utilidad Fiscal. Revisar en configuracion de Codigos Fiscales '))
        
        # Obtiene la utilidad del ejercicio fiscal
        utility = util_obj.with_context(self._context).get_value_code(config['code_id'], fiscalyear_id)
        result = util_obj.with_context(self._context).get_value_code(config['result_code_id'], fiscalyear_id)
        balance = util_obj.with_context(self._context).get_value_code(config['balance_code_id'], fiscalyear_id)
        balance2 = util_obj.with_context(self._context).get_value_code(config['balance_code_id2'], fiscalyear_id)
        lost = 0.0
        #print "******** utilidad ejercicio ********* ", utility
        #print "******** total ejercicio ********* ", result
        # Obtiene cuanto se va a aplicar de remanente y el total a pagar
        if utility < 0.0:
            # Pone total a pagar en cero y el remanente
            total = 0.0
            remnant = 0.0
            lost = utility * -1
            utility = 0.0
            balance = 0.0
        else:
            if remnant_before >= utility:
                remnant = utility
                total = 0.0
            else:
                total = utility - remnant_before
                remnant = remnant_before
            balance2 = 0.0
        
        values = {
            'utility': utility,
            'utility2': utility,
            'lost': lost,
            'balance': balance,
            'balance2': balance2,
            'remnant': remnant,
            'total': result,
            'code_id': config['code_id'],
            'result_code_id': config['result_code_id'],
            'balance_code_id': config['balance_code_id'],
            'balance_code_id2': config['balance_code_id2']
        }
        return {'value': values}
    
    def _get_period_default(self):
        for record in self:
            record.period = str(date.today().month)
    
    def action_utility_validate(self):
        """
            Valida la utilidad de los movimientos
        """
        util_obj = self.env['account.fiscal.utility']
        line_obj = self.env['account.fiscal.utility.line']
        fiscalyear_obj = self.env['account.fiscalyear']
        util_id = False
        
        # Recorre los registros
        for valid in self:
            # Obtiene el año del ejercicio fiscal
            year = fiscalyear_obj.with_context(self._context).get_year(valid.fiscalyear)
            
            # Valida que este registrado el codigo fiscal en la configuracion
            hist_ids = self.env['account.fiscal.code.history.line'].with_context(self._context).search([('code_id','=',valid.code_id.id),('fiscalyear','=',valid.fiscalyear)])
            #print "*********** historial ********* ", hist_ids, " code ", valid.code_id.id, " fy ", valid.fiscalyear_id.id
            if not hist_ids:
                raise UserError(_('Error Validacion', u'No se a guardado en el historial de codigos fiscales el Ejercicio %s. Para continuar calcular y guardar la utilidad fiscal del ejercicio en los codigos fiscales.'%(year,)))
            
            # Valida que haya registros del año anterior en las perdidas fiscales
            self._cr.execute("""
            select u.fiscalyear, l.fiscalyear_amortized
            from account_fiscal_utility as u
            left join account_fiscal_utility_line as l on u.id=l.utility_id and l.fiscalyear_amortized= %s
            where u.state = 'open' and l.fiscalyear_amortized is null and u.utility < 0 """%(year-1,))
            years = []
            for value in self._cr.fetchall():
                years.append(str(value[0]))
            #print "*********** years ******** ", years
            # Si hay ejercicios pendientes por aplicar el año anterior, se debe actualizar
            if years:
                fy = year-1
                vals = ", ".join(years)
                raise UserError(_('Error Validacion', u'El año "%s" no esta actualizado en los ejercicios "%s". Debe actualizar los ejercicios para continuar'%(fy, vals,)))
            
            # Busca que no se encuentre otro documento para el mismo ejercicio fiscal 
            util_ids = util_obj.with_context(self._context).search([('state','in',['open','close']),('fiscalyear', '=', year)])
            # Valida si encontro documentos para ese ejercicio fiscal
            if util_ids:
                raise UserError(_('Error Validacion', 'El documento de Perdida Fiscal con el periodo %s ya fue cerrado.'%(year)))
            
            # Actualiza la perdida fiscal en los ejercicios
            util_id = util_obj.with_context(self._context).update_utility(year, valid.fiscalyear, valid.close)
            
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
            'res_id' : util_id, # id of the object to which to redirected
        }
    
    def _get_year(self):
        for record in self:
            record.fiscalyear = int(datetime.now().year)

    def _get_remnant_before(self):
        """
            Obtiene el remanente disponible
        """
        remnant = self.env['account.fiscal.utility'].with_context(self._context).get_remnant()
        return remnant

    fiscalyear = fields.Integer(compute='_get_year', string='Ejercicio Fiscal', index=True, required=True)
    utility = fields.Float(string='Utilidad', digits=(16,4), help="Utilidad o perdida registrada sobre el ejercicio fiscal", default=0.0)
    utility2 = fields.Float(string='Utilidad', digits=(16,4), readonly=True, help="Utilidad registrada sobre el ejercicio fiscal")
    lost = fields.Float(string='Perdida', digits=(16,4), help="Perdida registrada sobre el ejercicio fiscal")
    balance = fields.Float(string='Saldo', digits=(16,4), help="Saldo registrado sobre el ejercicio")
    balance2 = fields.Float(string='Saldo', digits=(16,4), help="Saldo registrado sobre el ejercicio por pagos provisionales")
    remnant_before = fields.Float(string='Remanente Anterior', digits=(16,4), readonly=True, help="Remanente Disponible para utililzar", default=_get_remnant_before)
    remnant = fields.Float(string='Remanente Aplicado', digits=(16,4), readonly=True, help="Remanente utilizado sobre el ejercicio fiscal")
    total = fields.Float(string='Total a Pagar en el Ejercicio fiscal', digits=(16,4), readonly=True, help="Total a pagar sobre el Ejercicio Fiscal", default=0.0)
    close = fields.Boolean(string='Cerrar Ejercicio', help="Si pone como cerrado el ejercicio ya no podra reemplazar el resultado")
    code_id = fields.Many2one('account.fiscal.code', string='Codigo Fiscal Utilidad')
    result_code_id = fields.Many2one('account.fiscal.code', string='Codigo Fiscal Total a pagar')
    balance_code_id = fields.Many2one('account.fiscal.code', string='Codigo Fiscal Saldo fiscal')
    balance_code_id2 = fields.Many2one('account.fiscal.code', string='Codigo Fiscal Saldo fiscal')
    


AccountFiscalUtilityValidate()

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
