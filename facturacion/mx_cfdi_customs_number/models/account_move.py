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

import base64
import requests
from datetime import date, datetime, timedelta
from odoo import _, api, fields, models, tools
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_repr

from lxml.objectify import fromstring

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.model_create_multi
    def create(self, vals_list):
        lines = []
        
        try:
            for line in vals_list[0].get('invoice_line_ids'):
                try:
                    print(line[2])
                    if line[2].get('mx_cfdi_customs_number'):
                        lines.append(line[2])
                except:
                    pass
        except:
            pass
        
        invoice = super().create(vals_list)
        if len(lines) > 0:
            for l in invoice.invoice_line_ids:
                print(l.mx_cfdi_customs_number)
                for line in lines:
                    if l.product_id.id == line.get('product_id'):
                        l.sudo().write({'mx_cfdi_customs_number': line.get('mx_cfdi_customs_number')})
                        break

        return invoice


    