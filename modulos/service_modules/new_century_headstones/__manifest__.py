# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2013 Nubus ERP - http://www.nubuserp.com/
#    All Rights Reserved.
#    info Nubus ERP
############################################################################
#    Coded by: 
#             Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
############################################################################
{
    'name': 'New century headstones',
    'version': '0.1',
    'category': 'Mnufacturing',
    'summary': 'New century headstones',
    'description': """
New century headstones
========================
Actualización para new century headstones
    """,
    'depends': [
        'base',
        'mrp',
        'acs_webcam',
        #'sale',
    ],
    'data': [
        'views/mrp_view.xml',
        #'views/sale_view.xml',
        'security/ir.model.access.csv',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}