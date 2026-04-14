# -*- coding: utf-8 -*-
#################################################################################
# Author      : Jose Ruvalcaba. (<jruvalcaba.luna@hotmail.com>)
# All Rights Reserved.
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
#
#
# You should have received a copy of the License along with this program.
# If not, see <jruvalcaba.luna@hotmail.com>
#################################################################################
{
    'name': 'Koncepto',
    'version': '1.0',
    'category': 'Custom',
    'summary': 'Este modulo nos brinda caracteristicas custom para la empresa koncepto. No instalar en otras bases',
    'website': '',
    'author': 'Jose Ruvalcaba.',
    'images': [],
    'description': "Koncepto",
    'depends': ['base','product','sale','sale_management'],
    "data": [
        'views/product_view.xml',
        'views/sale_view.xml',
        ],
    'demo': [],
    'qweb': [],
    'installable': True,
    'application': True,
}
