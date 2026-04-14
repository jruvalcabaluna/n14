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

from odoo import models, api, fields

class account_cfdi_download(models.Model):
    _name = "account.cfdi.download"
    _description = "Descarga Automatica Masiva"

    last_cfdi_fetch_date = fields.Datetime("Última sincronización")
    company_id = fields.Many2one('res.company', string='Company', required=True,
        default=lambda self: self.env['res.company']._company_default_get('account.account'))

    @api.onchange('last_cfdi_fetch_date')
    def onchange_last_cfdi_fetch_date(self):
        #self.company_id.write({'last_cfdi_fetch_date': self.last_cfdi_fetch_date})
        
        for rec in self:
            for company in rec.company_id:
                company.last_cfdi_fetch_date = rec.last_cfdi_fetch_date

    def import_sat_invoice(self):
        self.company_id.last_cfdi_fetch_date = self.last_cfdi_fetch_date
        self.company_id.download_cfdi_invoices()
        return True