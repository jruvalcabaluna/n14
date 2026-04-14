# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name' : 'Aged receivable extended',
    'summary': 'View and create reports',
    'category': 'Accounting/Accounting',
    'description': """
Accounting Reports
==================
    """,
    'depends': ['account_reports'],
    'data': [
        'views/report_financial.xml',
        'views/assets.xml',
    ],
    'qweb': [
    ],
    'auto_install': True,
    'installable': True,
    'license': 'LGPL-3',
    'post_init_hook': 'set_periodicity_journal_on_companies',
}
