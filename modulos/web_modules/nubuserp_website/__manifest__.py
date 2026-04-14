# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Website Nubus ERP',
    'version': '1.0',
    'category': 'Ecommerse',
    'summary': 'Sitio web Nubus ERP',
    'description': """
Sitio web Nubus ERP
========================
    """,
    'depends': [
        'website_sale',
    ],
    'data': [
        'views/template_view.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
