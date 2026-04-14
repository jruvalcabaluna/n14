# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Complemento electrónico a cuenta de terceros',
    'version': '1.0',
    'category': 'EDI',
    'summary': 'Complemento a cuenta de terceros',
    'description': """
Complemento electrónico a cuenta de terceros
========================
    """,
    'depends': [
        'base', 'mx_cfdi_4'
    ],
    'data': [
        #'views/account_move_third_view.xml',
        'data/cfdi.xml',
        'report/account_move_third_report.xml',
        'views/product_product_view.xml',
        #'security/ir.model.access.csv',
    ],
    'demo': [
    ],
    'installable': True,
    'appication': True,
    'auto_install': False,
}
