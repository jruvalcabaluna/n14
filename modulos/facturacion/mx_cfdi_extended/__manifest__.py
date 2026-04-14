# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'EDI for Mexico (Advanced Features)',
    'version': '0.1',
    'category': 'Hidden',
    'description': """""",
    'depends': ['mx_cfdi'],
    'data': [
        'security/ir.model.access.csv',

        'data/3.3/cfdi.xml',
        'data/product_data.xml',
        'data/uom_uom_data.xml',
        'data/res_partner_data.xml',

        'views/mx_cfdi_tariff_fraction_view.xml',
        'views/account_journal_view.xml',
        'views/account_move_view.xml',
        'views/product_template_view.xml',
        'views/uom_uom_view.xml',
        'views/res_company_view.xml',
        'views/res_config_settings_view.xml',
        'views/res_partner_view.xml',
        'views/report_invoice.xml',
    ],
    'installable': True,
    'auto_install': False,
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
}
