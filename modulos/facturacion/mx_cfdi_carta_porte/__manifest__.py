# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
{
    'name': 'Carta porte y cfdi de traslado',
    'version': '1.0',
    'category': 'Invoicing',
    'summary': 'Caracteristicas extras para cfdi de traslado',
    'description': """
Caracteristicas extras para la realizacion del cfdi de traslado
========================
    """,
    'depends': [
        'account',
        'stock',
        'mx_cfdi_extended',
    ],
    'data': [
        'views/stock_picking_view.xml',
        'views/account_move_view.xml',
        'views/res_partner_view.xml',
        'views/carta_porte_view.xml',
        'data/cfdi.xml',
        'data/catalogo.cp.csv',
        'data/catalogo.material.csv',
        'data/catalogo.estaciones.csv',
        'data/catalogo.colonia.csv',
        'data/permiso.sct.csv',
        #'data/config.vehicular.csv',
        'data/config.autoparte.csv',
        'data/tipo.remolque.csv',
        'data/auto.naviera.csv',
        'data/transportista.aereo.csv',
        'data/derecho.paso.csv',
        'report/carta_porte.xml',
        'security/ir.model.access.csv'
    ],
    'demo': [
    ],
    'installable': True,
    'auto_install': False,
}
