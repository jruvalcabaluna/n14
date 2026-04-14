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

from odoo import _, api, fields, models
from odoo.exceptions import UserError

class ResPartner(models.Model):
    _inherit = 'res.partner'

    mx_cfdi_payment_method_id = fields.Many2one('mx_cfdi.payment.method',
        string='Forma de Pago',
        help='Indica la forma en que fue/sera pagada la factura.',
        default=lambda self: self.env.ref('mx_cfdi.payment_method_otros',
                                          raise_if_not_found=False))
    mx_cfdi_usage = fields.Selection([
        ('G01', 'Adquisicion de Mercancia'),
        ('G02', 'Devoluciones, Descuentos o Bonificaciones'),
        ('G03', 'Gastos Generales'),
        ('I01', 'Construcciones'),
        ('I02', 'Mobiliario y equipo de Oficina por inversiones'),
        ('I03', 'Equipo de Transporte'),
        ('I04', 'Equipo de Computo y Accessorios'),
        ('I05', 'Dados, troqueles, moldes, matrices y herramental'),
        ('I06', 'Comunicaciones Telefonicas'),
        ('I07', 'Comunicaciones Satelitales'),
        ('I08', 'Otra maquinaria y equipo'),
        ('D01', 'Honorarios Medicos, dentales y gastos hospitalarios.'),
        ('D02', 'Gastos Medicos por incapacidad o discapacidad'),
        ('D03', 'Gastos Funerarios'),
        ('D04', 'Donativos'),
        ('D05', 'Intereses reales efectivamente pagados por creditos hipotecarios (casa habitacion)'),
        ('D06', 'Aportaciones Voluntarias al SAR'),
        ('D07', 'Prima por seguro Medico'),
        ('D08', 'Gastos de transportacion escolar obligatoria'),
        ('D09', 'Depositos en cuentas para el ahorro, primas que tengan como base planes de pensiones.'),
        ('D10', 'Pagos por servicios educativos (Colegiaturas)'),
        ('P01', 'Por Definir'),
    ], 'Uso CFDI', default='P01',
        help='Used in CFDI 3.3 to express the key to the usage that will '
        'gives the receiver to this invoice. This value is defined by the '
        'customer. \nNote: It is not cause for cancellation if the key set is '
        'not the usage that will give the receiver of the document.')