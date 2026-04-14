# -*- coding: utf-8 -*-

{
    'name': 'Control de cobranza',
    'version': '1.0',
    'author': 'jruvalcaba.luna@hotmail.com',
    'category': 'Web',
    'license': 'AGPL-3',
    'sequence': 2,
    'summary': """Control de cobranza""",
    'description': """
    
    Control de cobranza
    ============
    Tipo de usuario y estado de bases de datos.

    """,
    'images': [],
    'depends':  ['base','account'],
    'data': [
        'views/res_company_view.xml',
        'views/res_users_view.xml'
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
