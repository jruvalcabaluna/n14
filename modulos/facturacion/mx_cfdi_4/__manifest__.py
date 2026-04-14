# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Facturacion 4.0',
    'version': '0.4',
    'category': 'Accounting/Localizations/EDI',
    'summary': 'Cfdi 4.0',
    'description': """
Facturacion Electronica 4.0
===========================
Actualización que permite el timbrado en su versión 4.0
    """,
    'depends': [
        'mx_cfdi', 'mx_cfdi_cancelation'
    ],
    'external_dependencies': {
        'python': ['pyOpenSSL'],
    },
    'data': [
        'views/account_move_view.xml',
        'views/product_view.xml',
        'views/account_fiscal_position_view.xml',
        'views/account_edi_data.xml',
        'views/partner_view.xml',
        'data/4.0/cfdi.xml',
        'data/account.fiscal.position.csv',
        'data/ir.ui.view.csv',
        #'security/ir.model.access.csv',
        #'security/mx_cfdi_certificate.xml',

        #'data/3.3/cfdi.xml',
        #'data/3.3/payment10.xml',
        #'data/account_edi_data.xml',
        #'data/mx_cfdi_payment_method_data.xml',
        #'data/ir_cron.xml',
        #'data/res_partner_data.xml',
        #'data/res_country_data.xml',
        #'data/res_currency_data.xml',

        #'views/account_bank_statement_view.xml',
        #'views/account_journal_view.xml',
        #'views/account_move_view.xml',
        #'views/account_payment_view.xml',
        #'views/account_payment_register_views.xml',
        #'views/account_tax_view.xml',
        #'views/ir_ui_view.xml',
        #'views/mx_cfdi_certificate_view.xml',
        #'views/mx_cfdi_payment_method_view.xml',
        #"views/mx_cfdi_report_invoice.xml",
        #"views/mx_cfdi_report_payment.xml",
        #'views/res_partner_view.xml',
        #'views/res_bank_view.xml',
        #'views/res_company_view.xml',
        #'views/res_config_settings_view.xml',
        #'views/res_country_view.xml',
    ],
    'demo': [
        #'demo/demo_cfdi.xml',
        #'demo/demo_addenda.xml',
    ],
    #'post_init_hook': 'post_init_hook',
    'installable': True,
    'auto_install': True,
    'license': 'OEEL-1',
}
