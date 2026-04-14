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
from datetime import date
from odoo import _, api, fields, models
from odoo.exceptions import UserError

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

    @api.model
    def _get_default_invoice_date(self):
        return fields.Date.context_today(self) if self._context.get('default_move_type', 'entry') in self.get_purchase_types(include_receipts=True) else False

    @api.depends('partner_id')
    def _compute_cfdi_values_v1(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        self.ensure_one()
        try:
            for move in self:
                if len(self.mx_cfdi_uuid) == 32:
                    move.mx_cfdi_cfdi_uuid = move.mx_cfdi_uuid#tfd_node.get('UUID')
        except Exception as e1:
            print(e1)
            try:
                for move in self._origin:
                    if len(self.mx_cfdi_uuid) == 32:
                        move.mx_cfdi_cfdi_uuid = move.mx_cfdi_uuid#tfd_node.get('UUID')
            except Exception as e2:
                print(e2)
                pass

    active = fields.Boolean(string="Archivar", default=True)

    invoice_date = fields.Date(string='Invoice/Bill Date', 
        readonly=True, states={'draft': [('readonly', False)], 'posted': [('readonly', False)]}, index=True, copy=False,
        default=_get_default_invoice_date)

    uuid_ext = fields.Boolean(string="Usar UUID externo", default=False,)
    
    mx_cfdi_uuid = fields.Char(string="UUID", store=True, )

    uuid_compute = fields.Boolean(string="Usar UUID externo", default=False,)
        #compute='_compute_cfdi_values_v1')

    #mx_cfdi_cfdi_certificate_id = fields.Many2one('mx_cfdi.certificate',
    #    string='Certificate', copy=False, 
    #    help='The certificate used during the generation of the cfdi.',
    #    compute='_compute_cfdi_values')

    mx_cfdi_cfdi_uuid = fields.Char(string='Folio Fiscal', copy=False, readonly=True,
        help='Folio in electronic invoice, is returned by SAT when send to stamp.',
        compute='_compute_cfdi_values')


    @api.depends('edi_document_ids','uuid_ext')#
    def _compute_cfdi_values(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        for move in self:

            if move.uuid_ext:
                if len(self.mx_cfdi_uuid) == 32:
                    move.mx_cfdi_cfdi_uuid = move.mx_cfdi_uuid
            
            else:
                cfdi_infos = move._mx_cfdi_decode_cfdi()
                
                move.mx_cfdi_cfdi_uuid = cfdi_infos.get('uuid')
                move.mx_cfdi_cfdi_supplier_rfc = cfdi_infos.get('supplier_rfc')
                move.mx_cfdi_cfdi_customer_rfc = cfdi_infos.get('customer_rfc')
                move.mx_cfdi_cfdi_amount = cfdi_infos.get('amount_total')

    def action_post(self):
        post = super().action_post()
        print(post)
        if post:
            print(post.uuid_ext)
            if post.uuid_ext:
                if len(post.mx_cfdi_uuid) == 32:
                    post.mx_cfdi_cfdi_uuid = post.mx_cfdi_uuid
                    post.write({'mx_cfdi_cfdi_uuid': post.mx_cfdi_uuid})

        return post

    def _post(self, soft=True):
        # OVERRIDE
        # Set the electronic document to be posted and post immediately for synchronous formats.
        posted = super()._post(soft=soft)
        if not posted.journal_id.timbrar:
            posted.edi_state = False
            posted.edi_web_services_to_process = False

            for edi in posted.edi_document_ids:
                edi.unlink()    

        return posted

    @api.onchange('mx_cfdi_uuid')
    def onchange_mx_cfdi_uuid(self):
        if self.mx_cfdi_uuid:
            if len(self.mx_cfdi_uuid) == 32:
                self.mx_cfdi_cfdi_uuid = self.mx_cfdi_uuid

    @api.onchange('partner_id', 'company_id')
    def _onchange_partner_id(self):
        '''Set the payment bank account on the invoice as the first of the selected partner.
        '''
        if self.partner_id:
            res = super(AccountMove, self)._onchange_partner_id()
            if self.partner_id.mx_cfdi_payment_method_id:
                self.mx_cfdi_payment_method_id = self.partner_id.mx_cfdi_payment_method_id
            if self.partner_id.mx_cfdi_usage:
                self.mx_cfdi_usage = self.partner_id.mx_cfdi_usage
                
            return res

    #@api.onchange('invoice_time')
    #def _onchange_invoice_time(self):
    #    '''Set the payment bank account on the invoice as the first of the selected partner.
    #    '''
    #    time = str(self.invoice_time) + ':59:59'
    #    self.mx_cfdi_time_invoice = time

    #@api.multi
    #def toggle_active(self):
    #    for invoice in self:
    #        if not invoice.active:
    #            invoice.active = True
    #        else:
    #            invoice.active = False

    #@api.multi
    #def _mx_cfdi_retry(self):
    #    '''Try to generate the cfdi attachment and then, sign it.
    #    '''
    #    inv = self
    #    if not inv.journal_id.timbrar:
    #        return False
    #    version = self.mx_cfdi_get_pac_version()
    #    for inv in self:
    #        cfdi_values = inv._mx_cfdi_create_cfdi()
    #        error = cfdi_values.pop('error', None)
    #        cfdi = cfdi_values.pop('cfdi', None)
    #        if error:
                # cfdi failed to be generated
    #            inv.mx_cfdi_pac_status = 'retry'
    #            inv.message_post(body=error, subtype='account.mt_invoice_validated')
    #            continue
            # cfdi has been successfully generated
    #        inv.mx_cfdi_pac_status = 'to_sign'
    #        filename = ('%s-%s-MX-Invoice-%s.xml' % (
    #            inv.journal_id.code, inv.number, version.replace('.', '-'))).replace('/', '')
    #        ctx = self.env.context.copy()
    #        ctx.pop('default_type', False)
    #        inv.mx_cfdi_cfdi_name = filename
    #        attachment_id = self.env['ir.attachment'].with_context(ctx).create({
    #            'name': filename,
    #            'res_id': inv.id,
    #            'res_model': inv._name,
    #            'datas': base64.encodestring(cfdi),
    #            'datas_fname': filename,
    #            'description': 'Mexican invoice',
    #            })
    #        inv.message_post(
    #            body=_('CFDI document generated (may be not signed)'),
    #            attachment_ids=[attachment_id.id],
    #            subtype='account.mt_invoice_validated')
    #        inv._mx_cfdi_sign()


    #@api.multi
    #@api.depends('mx_cfdi_cfdi_name')
    #def _compute_cfdi_values(self):
    #    '''Fill the invoice fields from the cfdi values.
    #    '''
    #    res = super(AccountInvoice, self)._compute_cfdi_values()
    #    for inv in self:
    #        certificate = self.env['mx_cfdi.certificate'].sudo().search([],limit=1, order='id desc')
    #        for certificate in inv.company_id.mx_cfdi_certificate_ids:
    #            inv.mx_cfdi_cfdi_certificate_id = certificate.id
    #        if res is None and inv.uuid_ext:
    #            inv.mx_cfdi_cfdi_uuid = inv.mx_cfdi_uuid
        #return res
