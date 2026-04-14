# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Modelo factura electronica',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Caracteristicas extras para la factura electronica',
    'description': """
Caracteristicas extras para la realizacion de la factura electronica
========================
    """,
    'depends': [
        'mx_cfdi',
    ],
    'data': [
        'views/catalogo_colonia_view.xml',
        'views/account_move_view.xml',
        'security/ir.model.access.csv',
        #'data/catalogo.colonia.csv'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
