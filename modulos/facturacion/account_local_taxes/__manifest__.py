# -*- coding: utf-8 -*-

{
    'name': 'Local Taxes',
    'version': '1.0',
    'author': 'jruvalcaba.luna@hotmail.com',
    'category': 'Accounting',
    'license': 'AGPL-3',
    'sequence': 2,
    'summary': """Impuestos Locales.""",
    'description': """
    
    Impuestos locales
    ============
    Realiza acciones para la anexion de los impuestos locales en el xml de la factura.

    """,
    'images': [],
    'depends': [
        'base',
        'account',
        'mx_cfdi_4',
    ],
    'data': [
        'views/account_tax_view.xml',
        'views/account_move_view.xml',
        'data/impuestos_locales.xml',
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
