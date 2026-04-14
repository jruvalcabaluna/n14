
# -*- encoding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Calidad',
    'version': '1.0',
    'category': 'Manufacturing/Quality',
    'sequence': 50,
    'summary': 'Modulo base para calidad',
    'depends': ['stock'],
    'description': """
Calidad
===============
* Modulo base para calidad
""",
    'data': [
        'security/calidad.xml',
        'security/ir.model.access.csv',
        'data/calidad_data.xml',
        'views/calidad_views.xml',
    ],
    'qweb': [
        'static/src/xml/widget_template.xml',
    ],
    'demo': [],
    'application': False,
}
