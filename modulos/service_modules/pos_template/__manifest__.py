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
    'name': 'Ticket punto de venta',
    'version': '0.1',
    'category': 'Point of sale',
    'summary': 'Ticket punto de venta',
    'description': """
Plantilla para el ticket punto de venta
    """,
    'depends': [
        'base',
        'point_of_sale',
    ],
    'data': [
        
    ],
    'demo': [
    ],
    'qweb':[
        'views/template_view.xml',
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}