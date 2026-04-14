# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Cancelación de tickets POS',
    'version': '1.0',
    'category': 'Sales/Point of Sale',
    'sequence': 6,
    'summary': 'Cancelación de tickets',
    'description': """

Función para cancelar tickets en el punto de venta

""",
    'depends': ["base",
                "account",
                "point_of_sale", 
                "sale",],
    'data': [
        'views/pos_order_view.xml',
    ],
    'qweb': [
    ],
    'installable': True,
}
