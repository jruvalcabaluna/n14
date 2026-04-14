# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    "name": "Odoo Mexican Localization Reports for Closing",
    "summary": """
        Allow to generate the trial balance for the closing entry.

        Colloquially known as "Month 13"
    """,
    "version": "0.1",
    "author": "Vauxoo",
    "category": "Accounting/Localizations/Reporting",
    "website": "http://www.vauxoo.com",
    "license": "OEEL-1",
    "depends": [
        "mx_cfdi_reports",
    ],
    "demo": [
    ],
    "data": [
        "data/mx_cfdi_reports_closing_data.xml",
        "views/account_view.xml",
    ],
    "installable": True,
    "auto_install": True,
}
