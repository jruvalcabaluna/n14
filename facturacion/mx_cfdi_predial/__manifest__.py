# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2024 Nubuserp - https://www.nubuserp.com
#    All Rights Reserved.
#    info KLG Publicidad
#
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

{
    'name' : 'Predial',
    'version' : '1.0',
    'summary': 'FE 4.0 Predial',
    'sequence': 10,
    'description': """
Predial
====================
Modulo para nubuserp que agrega el atributo numero de predial al timbrado de factura.
    """,
    'category': 'EDI',
    'website': 'https://nubuserp.com/',
    'depends' : ['mx_cfdi_4'],
    'data': [
        'views/product_view.xml',
        'views/templates.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
