# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Secuencia personalizada',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Caracteristicas para personalizar la secuencia',
    'description': """
Caracteristicas extras para personalizar la secuencia
========================
    """,
    'depends': [
        'base',
        'account',
        'mx_cfdi_upgrade',
    ],
    #'external_dependencies' : {
    #    'python' : ['OpenSSL'],
    #},
    'data': [
        'views/account_journal_view.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
