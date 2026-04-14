# -*- coding: utf-8 -*-

{
    'name': 'Distribucion de Notas de credito',
    'category': 'accounting',
    'author': 'Nubuserp',
    'website': 'https://www.nubuserp.com',
    'summary': 'Distribuye las notas de credito en distintas facturas',
    'depends': ['account','account_edi','mx_cfdi'],
    'data': [#'wizard/move_distribution_view.xml',
            'views/account_move_view.xml',
            'security/ir.model.access.csv'
    ],
    'application': True,
    "images":['static/description/banner.png'],
}
