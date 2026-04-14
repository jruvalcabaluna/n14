# -*- coding: utf-8 -*-

{
    'name': 'Distribucion de Pagos',
    'category': 'accounting',
    'author': 'Preciseways',
    'website': 'https://www.nubuserp.com',
    'summary': 'Distribuye los pagos en distintas facturas y notas de credito',
    'depends': ['account','payment','mx_cfdi'],
    'data': [#'wizard/payment_distribution_view.xml',
            'views/account_payment_view.xml'
    ],
    'application': True,
    "images":['static/description/banner.png'],
}
