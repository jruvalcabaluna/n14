# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Cancelación reforma 2022',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Cancelación',
    'description': """
Caracteristicas extras para la cancelación del timbrado
========================
    """,
    'depends': [
        'mx_cfdi',
    ],
    'data': [
        'views/account_move.xml',
        #'security/ir.model.access.csv',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
