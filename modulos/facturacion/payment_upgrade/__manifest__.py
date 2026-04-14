# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Actualización en modulo de pagos',
    'category': 'Accounting',
    'summary': 'Actualización en pagos',
    'version': '1.0',
    'description': """ 
        Agrega nuevas funcionalidades para el modulo y proceso de pagos:
        * Forzar la generación de complemento de pago
    """,
    'depends': ['mx_cfdi'],
    'data': [
        'views/account_payment_view.xml',
        #'security/ir.model.access.csv',
        ],
    'qweb': [],
    'auto_install': True,
    'license': 'AGPL-3',
}
