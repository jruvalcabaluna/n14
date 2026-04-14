# -*- coding: utf-8 -*-

{
    'name': 'Factura de mostrador',
    'version': '1.0',
    'author': 'jruvalcaba.luna@hotmail.com',
    'category': 'Accounting',
    'license': 'AGPL-3',
    'sequence': 2,
    'summary': """Factura de mostrador.""",
    'description': """
    
    Factura mostrador
    ============
    Fiscalmente crea un xml a mostrador y contablemente a un cliente.

    """,
    'images': [],
    'depends': [
        'base',
        'account',
        'mx_cfdi_4',
    ],
    'data': [
        'views/account_move_view.xml',
        'data/cfdi.xml',
        ],
    'qweb': [],
    'demo': [],
    'test': [],
    'css': [],
    'js': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
