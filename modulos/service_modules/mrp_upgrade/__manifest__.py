# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'MRP upgrade',
    'version': '1.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': 'Mejoras del modulo fabricación',
    'description': """
Mejora al modulo fabricación
==========================

* Analisis de costo
""",
    'website': 'https://www.nubuserp.com/',
    'depends': ['mrp_account'],
    'data': [
        'views/mrp_act_view.xml',
        'views/reporte_costo.xml',
        'views/mrp_plantilla.xml'
    ],
    'demo': [],
    'installable': True,
    'auto_install': True,
}
