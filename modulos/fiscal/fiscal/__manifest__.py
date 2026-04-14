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
    'name': 'Contabilidad Fiscal para México',
    'version': '0.1',
    'category': 'Accounting',
    'summary': 'Reportes Fiscales para México',
    'description': """
Reporte Fiscal para Mexico
========================
Este modulo nos entrega una serie de configuraciones y reportes que cumplen la funcion
de entregarnos reportes de informacion fiscal para las empresas
    """,
    'depends': [
        'account',
        'om_account_asset',
        'account_reports',
        'mx_cfdi_hr_payroll',
        #'account_cancel',
        #'base_vat',
        #'base_address_extended',
        #'document',
        #'base_address_city',
        #'mx_cfdi',
    ],
    'data': [
        'views/account_fiscal_utility_view.xml',
        'views/account_fiscal_utility_validate_view.xml',
        'views/account_fiscal_balance_view.xml',
        'views/account_fiscal_deduction_view.xml',
        'views/account_fiscal_code_view.xml',
        'views/account_fiscal_code_chart_view.xml',
        'views/account_fiscal_code_child_view.xml',
        'views/account_fiscal_rate_view.xml',
        'views/account_fiscal_statement_view.xml',
        'views/account_fiscal_rate_child_view.xml',
        'views/account_fiscal_table_view.xml',
        'views/category_view.xml',
        'views/inpc_view.xml',
        'views/isr_view.xml',
        'views/res_config_view.xml',
        'views/account_fiscal_menu.xml',
        'security/res.groups.csv',
        'data/account.fiscal.inpc.csv',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
    'application': True,
}