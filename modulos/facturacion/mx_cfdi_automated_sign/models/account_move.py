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
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#

import base64
import requests
from datetime import date, datetime, timedelta
from odoo import _, api, fields, models, tools
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_repr

from lxml.objectify import fromstring
#def create_list_html(array):
#    '''Convert an array of string to a html list.
#    :param array: A list of strings
#    :return: an empty string if not array, an html list otherwise.
#    '''
#    if not array:
#        return ''
#    msg = ''
#    for item in array:
#        msg += '<li>' + item + '</li>'
#    return '<ul>' + msg + '</ul>'

class AccountMove(models.Model):
    _inherit = 'account.move'

    #def action_post(self):
    #    post = super().action_post()
    #    print("****************** post ********************")
        #if post:
        #    print(post.uuid_ext)
        #    if post.move_type == 'out_invoice':
        #        post.action_process_edi_web_services()
            
    #    return post

    #def post(self):
    #    post = super().post()
    #    print("****************** post ********************")
    #    if post:
    #        print(post.uuid_ext)
    #        if post.move_type == 'out_invoice':
    #            post.action_process_edi_web_services()
            
    #    return post

    def _post(self, soft=True):
        post = super()._post(soft=True)
        if post:
            for p in post:
                if p.move_type == 'out_invoice':
                    p.action_process_edi_web_services()
                    break
                if p.move_type == 'out_refund':
                    p.action_process_edi_web_services()
                    break
            
        return post