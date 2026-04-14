# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2013 Akkadian - http://www.akkadian.com.mx/
#    All Rights Reserved.
#    info Akkadian
############################################################################
#    Coded by: 
#              Roberto Ivan Serrano Saldaña (riss_600@hotmail.com)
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

import logging
from datetime import datetime
from dateutil.relativedelta import relativedelta
from operator import itemgetter
import time

from odoo import SUPERUSER_ID
from odoo import api, fields, models
from odoo.tools.translate import _
from odoo.tools.float_utils import float_round

import odoo.addons.decimal_precision as dp


# ---------------------------------------------------------
# Account tax - Documentos para Impuestos
# ---------------------------------------------------------

class AccountTax(models.Model):
    _inherit = 'account.tax'
    
    base = fields.Float(compute='_base_year', string="Base del Año")
    base_period = fields.Float(compute='_base_period', string="Base del Periodo")
    apply_balance = fields.Boolean('Aplica en Saldos Fiscales')
    visible = fields.Boolean('Mostrar en reporte')
    suma = fields.Float(compute='_sum_year', string="Year Sum")
