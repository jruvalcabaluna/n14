# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Reinicio de servicio',
    'version': '1.0',
    'category': 'System',
    'summary': 'Reinicio de servicio',
    'description': """
Reinicio de servicio
========================
    """,
    'depends': [
        'base',
    ],
    'data': [
        'views/restart_service_view.xml',
        'security/ir.model.access.csv',
    ],
    'demo': [
    ],
    'installable': True,
    'appication': True,
    'auto_install': False,
}
