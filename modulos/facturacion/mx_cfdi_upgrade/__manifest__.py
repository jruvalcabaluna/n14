# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'FE Upgrade',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Caracteristicas extras para FE',
    'description': """
Caracteristicas extras para la realizacion de FE
========================
    """,
    'depends': [
        'account',
        'mx_cfdi',
    ],
    'data': [
        'views/account_move_view.xml',
        'views/account_journal_view.xml',
        'views/partner_view.xml',
        'wizard/account_move_edi_wizard.xml'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
