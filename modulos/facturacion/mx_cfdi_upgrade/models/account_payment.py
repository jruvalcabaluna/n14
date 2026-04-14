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

from odoo import _, api, fields, models
from odoo.exceptions import UserError

#from . import account_invoice

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def action_post(self):
        post = super().action_post()
        print(post)
        #raise UserError(_(post))
        
        return post

    def action_mx_cfdi_force_generate_cfdi(self):
        edi = super().action_mx_cfdi_force_generate_cfdi()
        if not edi:
            print('no edi')
            self.move_id.action_process_edi_web_services()
            self.mx_cfdi_force_generate_cfdi = True
            self.move_id._update_payments_edi_documents()
            for inv in self.reconciled_invoice_ids:
                print(inv)
        print(edi)
        #raise UserError(_(edi))
        return edi
    # @api.multi
    # def mx_cfdi_update_pac_status(self):
    #     """Synchronize both systems: Odoo & PAC if the invoices need to be
    #     signed or cancelled."""
    #     # TODO - Duplicated
    #     for record in self:
    #         if record.mx_cfdi_pac_status == 'to_sign':
    #             record._mx_cfdi_sign()
    #         elif record.mx_cfdi_pac_status == 'to_cancel':
    #             record._mx_cfdi_cancel()
    #         elif record.mx_cfdi_pac_status == 'retry':
    #             record._mx_cfdi_retry()
    #         elif self.journal_id.timbrar and record.mx_cfdi_pac_status == 'none' and record.has_invoices:
    #             record._mx_cfdi_retry()

    # @api.multi
    # def mx_cfdi_is_required(self):
    #     self.ensure_one()
        
    #     required = (
    #         self.payment_type == 'inbound' and
    #         self.company_id.country_id == self.env.ref('base.mx') and
    #         not self.invoice_ids.filtered(lambda i: i.type != 'out_invoice'))

    #     messages = []
    #     if not self.journal_id.timbrar:
    #         return False
            
    #     if not required:
    #         return required

    #     if self.invoice_ids and False in self.invoice_ids.mapped('mx_cfdi_cfdi_uuid') and not self.invoice_ids.filtered(
    #             lambda i: i._mx_cfdi_get_payment_policy() == 'PUE'):             
    #         raise UserError(_(
    #             'Some of the invoices that will be paid with this record '
    #             'are not signed, and the UUID is required to indicate '
    #             'the invoices that are paid with this CFDI'))
        
    #     if not self.invoice_ids:
    #         messages.append(_(
    #             '<b>This payment <b>has not</b> invoices related.'
    #             '</b><br/><br/>'
    #             'Which actions can you take?\n'
    #             '<ul>'
    #             '<ol>If this is an payment advance, you need to create a new '
    #             'invoice with a product that will represent the payment in '
    #             'advance and reconcile such invoice with this payment. For '
    #             'more information please read '
    #             '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Caso_uso_Anticipo.pdf">'
    #             'this SAT reference.</a></ol>'
    #             '<ol>If you already have the invoices that are paid make the '
    #             'payment matching of them.</ol>'
    #             '</ul>'
    #             '<p>If you follow this steps once you finish them and the '
    #             'paid amount is bellow the sum of invoices the payment '
    #             'will be automatically signed'
    #             '</p>'))

    #     if self.invoice_ids and not self.invoice_ids.filtered(
    #             lambda i: i._mx_cfdi_get_payment_policy() == 'PPD'):
    #         messages.append(_(
    #             '<b>The invoices related with this payment have the payment '
    #             'method as <b>PUE</b>.'
    #             '</b><br/><br/>'
    #             'When an invoice has the payment method <b>PUE</b> do not '
    #             'requires generate a payment complement. For more information '
    #             'please read '
    #             '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Guia_comple_pagos.pdf">'
    #             'this SAT reference.</a>, Pag. 3. Or read the '
    #             '<a href="https://www.odoo.com/documentation/user/11.0/es/accounting/localizations/mexico.html#payments-just-available-for-cfdi-3-3">'
    #             'Odoo documentation</a> to know how to indicate the payment '
    #             'method in the invoice CFDI.'
    #             ))

    #     if self.journal_id.timbrar and self.mx_cfdi_pac_status == 'none' and self.has_invoices:
    #         messages = []
    #         if self.reconciled_invoice_ids and False in self.reconciled_invoice_ids.mapped('mx_cfdi_cfdi_uuid') and not self.reconciled_invoice_ids.filtered(
    #             lambda i: i._mx_cfdi_get_payment_policy() == 'PUE'):             
    #             raise UserError(_(
    #                 'Some of the invoices that will be paid with this record '
    #                 'are not signed, and the UUID is required to indicate '
    #                 'the invoices that are paid with this CFDI'))
                
    #         if not self.reconciled_invoice_ids:
                
    #             messages.append(_(
    #                 '<b>This payment <b>has not</b> invoices related.'
    #                 '</b><br/><br/>'
    #                 'Which actions can you take?\n'
    #                 '<ul>'
    #                 '<ol>If this is an payment advance, you need to create a new '
    #                 'invoice with a product that will represent the payment in '
    #                 'advance and reconcile such invoice with this payment. For '
    #                 'more information please read '
    #                 '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Caso_uso_Anticipo.pdf">'
    #                 'this SAT reference.</a></ol>'
    #                 '<ol>If you already have the invoices that are paid make the '
    #                 'payment matching of them.</ol>'
    #                 '</ul>'
    #                 '<p>If you follow this steps once you finish them and the '
    #                 'paid amount is bellow the sum of invoices the payment '
    #                 'will be automatically signed'
    #                 '</p>'))

    #         if self.reconciled_invoice_ids and not self.reconciled_invoice_ids.filtered(
    #                 lambda i: i._mx_cfdi_get_payment_policy() == 'PPD'):
                
    #             messages.append(_(
    #                 '<b>The invoices related with this payment have the payment '
    #                 'method as <b>PUE</b>.'
    #                 '</b><br/><br/>'
    #                 'When an invoice has the payment method <b>PUE</b> do not '
    #                 'requires generate a payment complement. For more information '
    #                 'please read '
    #                 '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Guia_comple_pagos.pdf">'
    #                 'this SAT reference.</a>, Pag. 3. Or read the '
    #                 '<a href="https://www.odoo.com/documentation/user/11.0/es/accounting/localizations/mexico.html#payments-just-available-for-cfdi-3-3">'
    #                 'Odoo documentation</a> to know how to indicate the payment '
    #                 'method in the invoice CFDI.'
    #                 ))
        
    #     if messages:
    #         self.message_post(body=account_invoice.create_list_html(messages))
    #         return False
    #     return required