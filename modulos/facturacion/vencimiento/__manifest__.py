# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Dias de vencimiento',
    'version': '1.4',
    'category': 'Accounting/Localizations/EDI',
    'summary': 'Cfdi 4.0',
    'description': """
Diferencia de Dias
===========================
Actualización que permite el calculo correcto de los dias de vencimiento
    """,
    'depends': [
        'account'
    ],
    'data': [
        'views/account_move_view.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
