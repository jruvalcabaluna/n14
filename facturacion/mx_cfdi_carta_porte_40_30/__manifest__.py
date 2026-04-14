# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Carta porte y cfdi de traslado',
    'version': '3.0',
    'category': 'Invoicing',
    'summary': 'Caracteristicas extras para cfdi de traslado 3.0',
    'description': """
Caracteristicas extras para la realizacion del cfdi de traslado 3.0
========================
    """,
    'depends': [
        'fleet','mx_cfdi_carta_porte_40',
    ],
    'data': [
        'views/account_move_view.xml',
        'views/carta_porte_view.xml',
        'views/fleet_vehicle_view.xml',
        'data/4.0/cfdi.xml',
        #'data/cfdi.xml',
        'security/ir.model.access.csv'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
