# -*- encoding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Control de claidad',
    'version': '1.0',
    'category': 'Manufacturing/Quality',
    'sequence': 120,
    'summary': 'Control de calidad',
    'depends': ['calidad'],
    'description': """
Control de calidad
=================
* Control de calidad para los productos """,
    'data': [
        'data/control_calidad_data.xml',
        'views/calidad_templates.xml',
        'views/calidad_views.xml',
        'views/stock_picking_views.xml',
    ],
    'demo': [
    ],
    'application': True,
}
