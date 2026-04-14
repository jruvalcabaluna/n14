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
# -*- coding: utf-8 -*-


from odoo import _, api, fields, models

class ResPartner(models.Model):
    _inherit = 'res.partner'

    #street2 = fields.Many2one('catalogo.colonia')

    @api.onchange('zip')
    def onchange_cp(self):
        cp = self.zip
        colony_id = self.env['catalogo.colonia'].search([('cp','=',cp)])
        if colony_id:
            country_id = self.env['res.country'].search([('code','=','MX')])
            self.country_id = country_id.id
        else:
            self.country_id = False

class CatalogoColonia(models.Model):
    _name = 'catalogo.colonia'
    _description = 'Colonias'

    name = fields.Char('Colonia')
    code = fields.Char('Codigo')
    cp = fields.Char('CP')