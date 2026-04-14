# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

{
    'name': 'Contacto en mensajes',
    'summary': 'Contacto en mensajes',
    'sequence': '9000',
    'category': 'Mail',
    'description': """
Es modulo nos agrega la funcionalidad para agregar en el log
todos los eventos relacionados con un contacto""",
    'depends': ['base','web', 'mail'],
    'data': [
        'views/res_partner_view.xml'
    ],
    'qweb': [
    ],
}
