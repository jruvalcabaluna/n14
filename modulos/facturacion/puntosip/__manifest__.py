# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.


{
    'name': 'Punto SIP',
    'version': '1.0',
    'category': 'Web',
    'sequence': 131,
    'summary': 'Ajustes para plataforma Punto SIP',
    'website': 'https://www.nubuserp.com',
    'description': """
Ajustes necesarios para el funcionamiento de la plataforma Punto SIP
---------------------------------------------------------------------

""",
    'depends': ['web','contacts','base_setup','digest'],#'website_enterprise', 
    'data': [
        #'data/calendario_web_data.xml',
        'views/puntosip_menuitem.xml',
        'views/partner_view.xml',
        #'views/calendar_appointment_views.xml',
        #'views/calendario_web_templates.xml',
        #'security/calendario_web_security.xml',
        #'security/res.groups.csv',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
    'license': 'AGPL-3',
}
