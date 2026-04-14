# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Alerta de certificado digital',
    'version': '1.1',
    'category': 'Accounting/Localizations/EDI',
    'summary': 'Cfdi 4.0',
    'description': """
Certificado sello digital
===========================
Alerta sobre la proximidad de caducidad del sello digital.
    """,
    'depends': [
        'mx_cfdi_4'
    ],
    'data': [
        'views/mx_cfdi_certificate_view.xml',
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': True,
    'license': 'OEEL-1',
}
