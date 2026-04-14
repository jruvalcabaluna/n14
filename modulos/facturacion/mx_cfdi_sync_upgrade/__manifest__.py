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
{
    'name': 'Estatus documentos digitales',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Estatus documentos digitales',
    'description': """
Estatus documentos digitales
========================
Nos brinda las herramientas para validar el estado de un documento digital.
    """,
    'depends': [
        'base',
        'mx_cfdi',
        'mx_cfdi_sat_sync'
    ],
    'external_dependencies' : {
        'python' : ['OpenSSL'],
    },
    'data': [
        'views/attachment_view.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
