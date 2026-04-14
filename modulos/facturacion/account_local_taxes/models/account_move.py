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

import logging
import base64

from io import BytesIO
from datetime import date, datetime, timedelta
from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import DEFAULT_SERVER_TIME_FORMAT
from odoo.tools.xml_utils import _check_with_xsd
from lxml import etree

# CFDI_TEMPLATE_33 = 'account_local_taxes.local_taxes'#'l10n_mx_edi.cfdiv33'
# CFDI_XSLT_CADENA = 'account_local_taxes/data/%s/cadenaoriginal.xslt'
# CFDI_XSLT_CADENA_TFD = 'account_local_taxes/data/xslt/3.3/cadenaoriginal_TFD_1_1.xslt'
# # Mapped from original SAT state to l10n_mx_edi_sat_status selection value
# # https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl
# CFDI_SAT_QR_STATE = {
#     'No Encontrado': 'not_found',
#     'Cancelado': 'cancelled',
#     'Vigente': 'valid',
# }

_logger = logging.getLogger(__name__)

def create_list_html(array):
    '''Convert an array of string to a html list.
    :param array: A list of strings
    :return: an empty string if not array, an html list otherwise.
    '''
    if not array:
        return ''
    msg = ''
    for item in array:
        msg += '<li>' + item + '</li>'
    return '<ul>' + msg + '</ul>'

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    local = fields.Boolean('Impuesto local', default=False)

class AccountMove(models.Model):
    _inherit = 'account.move'

    local_taxes = fields.Boolean(string="Impuestos Locales", default=False)
    #tax_local_ids = fields.One2many('account.invoice.tax', 'invoice_id', string='Impuestos Retenidos Locales', 
    #    readonly=True, states={'draft': [('readonly', False)]}, domain=[('local','=',True)], copy=True)
    local_tax_id = fields.Many2one('account.tax', string="Impuesto")
    local_amount = fields.Float(string='Monto impuesto local', default=0.0)
    local_retenido = fields.Float(string="Total Retenido", default=0.0)
    local_trasladado = fields.Float(string="Total Traslado", default=0.0)

    # @api.model
    # def mx_cfdi_get_et_etree(self, cfdi):
    #     """Get the ComercioExterior node from the cfdi.
    #     :param cfdi: The cfdi as etree
    #     :return: the ComercioExterior node
    #     """
    #     if not hasattr(cfdi, 'Complemento'):
    #         return None

    #     attribute = 'implocal:ImpuestosLocales[1]'
    #     namespace = {'implocal': 'http://www.sat.gob.mx/implocal'}
    #     node = cfdi.Complemento.xpath(attribute, namespaces=namespace)
    #     return node[0] if node else None

    #@api.onchange('local_amount')
    #@api.multi
    #def onchange_local_amount(self):
    #    if self.local_amount > 0 and self.partner_id:
            
    #        params = self._context.get('params')
    #        if not params:
    #            invoice_id = self._origin.id
    #            raise UserError(_(invoice_id)) 
    #        else:
    #            invoice_id = params.get('id')
    # @api.model
    # def create(self, values):
    #     invoice_id = super(AccountInvoice, self).create(values)
    #     values = {
    #             'invoice_id': invoice_id.id,
    #             'local': True,
    #             'name': invoice_id.local_tax_id.name,
    #             'tax_id': invoice_id.local_tax_id.id,
    #             'account_id': invoice_id.local_tax_id.account_id.id,
    #             'amount': invoice_id.local_amount,
    #             'manual': True,
    #             'sequence': 1,
    #     }
    #     local_tax = self.env['account.move.tax'].create(values)
    #     return invoice_id

    @api.onchange('local_taxes')
    def onchange_local_taxes(self):
        if not self.local_taxes:
            self.local_tax_id = False
            self.local_amount = 0.0

    @api.onchange('local_tax_id')
    def onchange_local_tax_id(self):
        #self.local_tax_id = False
        if not self.local_tax_id:
            self.local_amount = 0.0
        else:
            self.local_amount = self.amount_total * (self.local_tax_id.amount / 100)



    @api.depends(
        'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual',
        'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual_currency',
        'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual',
        'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual_currency',
        'line_ids.debit',
        'line_ids.credit',
        'line_ids.currency_id',
        'line_ids.amount_currency',
        'line_ids.amount_residual',
        'line_ids.amount_residual_currency',
        'line_ids.payment_id.state',
        'line_ids.full_reconcile_id')
    def _compute_amount(self):
        for move in self:

            if move.payment_state == 'invoicing_legacy':
                # invoicing_legacy state is set via SQL when setting setting field
                # invoicing_switch_threshold (defined in account_accountant).
                # The only way of going out of this state is through this setting,
                # so we don't recompute it here.
                move.payment_state = move.payment_state
                continue

            total_untaxed = 0.0
            total_untaxed_currency = 0.0
            total_tax = 0.0
            total_tax_currency = 0.0
            total_to_pay = 0.0
            total_residual = 0.0
            total_residual_currency = 0.0
            total = 0.0
            total_currency = 0.0
            currencies = set()

            for line in move.line_ids:
                if line.currency_id and line in move._get_lines_onchange_currency():
                    currencies.add(line.currency_id)

                if move.is_invoice(include_receipts=True):
                    # === Invoices ===

                    if not line.exclude_from_invoice_tab:
                        # Untaxed amount.
                        total_untaxed += line.balance
                        total_untaxed_currency += line.amount_currency
                        total += line.balance
                        total_currency += line.amount_currency
                    elif line.tax_line_id:
                        # Tax amount.
                        total_tax += line.balance
                        total_tax_currency += line.amount_currency
                        total += line.balance
                        total_currency += line.amount_currency
                    elif line.account_id.user_type_id.type in ('receivable', 'payable'):
                        # Residual amount.
                        total_to_pay += line.balance
                        total_residual += line.amount_residual
                        total_residual_currency += line.amount_residual_currency
                else:
                    # === Miscellaneous journal entry ===
                    if line.debit:
                        total += line.balance
                        total_currency += line.amount_currency

            if move.move_type == 'entry' or move.is_outbound():
                sign = 1
            else:
                sign = -1
            move.amount_untaxed = sign * (total_untaxed_currency if len(currencies) == 1 else total_untaxed)
            move.amount_tax = sign * (total_tax_currency if len(currencies) == 1 else total_tax)
            move.amount_total = sign * (total_currency if len(currencies) == 1 else total)
            move.amount_residual = -sign * (total_residual_currency if len(currencies) == 1 else total_residual)
            move.amount_untaxed_signed = -total_untaxed
            move.amount_tax_signed = -total_tax
            move.amount_total_signed = abs(total) if move.move_type == 'entry' else -total
            move.amount_residual_signed = total_residual

            currency = len(currencies) == 1 and currencies.pop() or move.company_id.currency_id

            # Compute 'payment_state'.
            new_pmt_state = 'not_paid' if move.move_type != 'entry' else False

            if move.is_invoice(include_receipts=True) and move.state == 'posted':

                if currency.is_zero(move.amount_residual):
                    reconciled_payments = move._get_reconciled_payments()
                    if not reconciled_payments or all(payment.is_matched for payment in reconciled_payments):
                        new_pmt_state = 'paid'
                    else:
                        new_pmt_state = move._get_invoice_in_payment_state()
                elif currency.compare_amounts(total_to_pay, total_residual) != 0:
                    new_pmt_state = 'partial'

            if new_pmt_state == 'paid' and move.move_type in ('in_invoice', 'out_invoice', 'entry'):
                reverse_type = move.move_type == 'in_invoice' and 'in_refund' or move.move_type == 'out_invoice' and 'out_refund' or 'entry'
                reverse_moves = self.env['account.move'].search([('reversed_entry_id', '=', move.id), ('state', '=', 'posted'), ('move_type', '=', reverse_type)])

                # We only set 'reversed' state in cas of 1 to 1 full reconciliation with a reverse entry; otherwise, we use the regular 'paid' state
                reverse_moves_full_recs = reverse_moves.mapped('line_ids.full_reconcile_id')
                if reverse_moves_full_recs.mapped('reconciled_line_ids.move_id').filtered(lambda x: x not in (reverse_moves + reverse_moves_full_recs.mapped('exchange_move_id'))) == move:
                    new_pmt_state = 'reversed'

            move.payment_state = new_pmt_state

    def _inverse_amount_total(self):
        for move in self:
            if len(move.line_ids) != 2 or move.is_invoice(include_receipts=True):
                continue

            to_write = []

            amount_currency = abs(move.amount_total)
            balance = move.currency_id._convert(amount_currency, move.company_currency_id, move.company_id, move.date)

            for line in move.line_ids:
                if not line.currency_id.is_zero(balance - abs(line.balance)):
                    to_write.append((1, line.id, {
                        'debit': line.balance > 0.0 and balance or 0.0,
                        'credit': line.balance < 0.0 and balance or 0.0,
                        'amount_currency': line.balance > 0.0 and amount_currency or -amount_currency,
                    }))

            move.write({'line_ids': to_write})

    def action_post(self):
        self.action_compute_local_tax()
        return super().action_post()

    def action_compute_local_tax(self):
        for rec in self:
            if rec.local_tax_id:
                local_line = rec.line_ids.filtered(lambda r: r.local)
                if not local_line:
                    self.env['account.move.line'].sudo().with_context({'check_move_validity':False}).create({
                        'move_id': rec.id,
                        'exclude_from_invoice_tab': True,
                        'account_id': rec.local_tax_id.invoice_repartition_line_ids.filtered(lambda r: r.repartition_type == 'tax')[0].account_id.id,
                        'debit': rec.local_amount,
                        'credit': 0.0,
                        'name': rec.local_tax_id.name,
                        'local': True,
                        })
                    
                    line = rec.line_ids.filtered(lambda r: r.account_id.id == rec.partner_id.property_account_receivable_id.id)
                    if line:
                        line.sudo().with_context({'check_move_validity': False}).write({'debit': line.debit - rec.local_amount})
            
            if not rec.local_tax_id:
                local = False
                line = rec.line_ids.filtered(lambda r: r.local)
                
                if line:
                    line.sudo().with_context({'check_move_validity': False}).write({'debit': 0})
                    local = True
                       
                if local:
                    linep = rec.line_ids.filtered(lambda r: r.account_id.id == rec.partner_id.property_account_receivable_id.id)  
                    print(linep)  
                    if linep:
                        linep.sudo().with_context({'check_move_validity': False}).write({'debit': rec.amount_total})

                if line:
                    if line.debit == 0:
                        line.sudo().unlink()
                        
            return True

        #for tax in self.tax_line_ids:
        #    if tax_tax_id.local:
        #        tax.unlink()

    # def _l10n_mx_edi_create_cfdi(self):
    #     '''Creates and returns a dictionnary containing 'cfdi' if the cfdi is well created, 'error' otherwise.
    #     '''
    #     self.ensure_one()
    #     local_trasladado = 0
    #     local_retenido = 0
    #     for tax in self.tax_line_ids:
    #         if tax.local:
    #             local_retenido += tax.amount
    #     self.local_retenido = local_retenido

    #     qweb = self.env['ir.qweb']
    #     error_log = []
    #     company_id = self.company_id
    #     pac_name = company_id.l10n_mx_edi_pac
    #     values = self._l10n_mx_edi_create_cfdi_values()
    #     if self.local_taxes and self.local_retenido > 0:
    #         new_total = round(float(values.get('amount_total')) - self.local_retenido, 2)
    #         values.update({'amount_total': new_total}) 

    #     # -----------------------
    #     # Check the configuration
    #     # -----------------------
    #     # -Check certificate
    #     certificate_ids = company_id.l10n_mx_edi_certificate_ids
    #     certificate_id = certificate_ids.sudo().get_valid_certificate()
    #     if not certificate_id:
    #         error_log.append(_('No valid certificate found'))
        
    #     # -Check PAC
    #     if pac_name:
    #         pac_test_env = company_id.l10n_mx_edi_pac_test_env
    #         pac_username = company_id.l10n_mx_edi_pac_username
    #         pac_password = company_id.l10n_mx_edi_pac_password
    #         if not pac_test_env and not (pac_username and pac_password):
    #             error_log.append(_('No PAC credentials specified.'))
    #     else:
    #         error_log.append(_('No PAC specified.'))

    #     if error_log:
    #         return {'error': _('Please check your configuration: ') + create_list_html(error_log)}

    #     # -Compute date and time of the invoice
    #     time_invoice = datetime.strptime(self.l10n_mx_edi_time_invoice,
    #                                      DEFAULT_SERVER_TIME_FORMAT).time()
    #     # -----------------------
    #     # Create the EDI document
    #     # -----------------------
    #     version = self.l10n_mx_edi_get_pac_version()
        
    #     # -Compute certificate data
    #     values['date'] = datetime.combine(
    #         fields.Datetime.from_string(self.date_invoice), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')
    #     values['certificate_number'] = certificate_id.serial_number
    #     values['certificate'] = certificate_id.sudo().get_data()[0]

    #     # -Compute cfdi
    #     cfdi = qweb.render(CFDI_TEMPLATE_33, values=values)
        
    #     node_sello = 'Sello'
    #     attachment = self.env.ref('l10n_mx_edi.xsd_cached_cfdv33_xsd', False)
    #     #for invoice in self:
    #     #    for line in invoice.invoice_line_ids:
    #     #        if line.product_id.complemento:
    #     #            attachment = self.env.ref('l10n_mx_edi.xsd_cached_terceros11_xsd', False)
    #     #            break
    #     xsd_datas = base64.b64decode(attachment.datas) if attachment else b''
        
    #     # -Compute cadena
    #     tree = self.l10n_mx_edi_get_xml_etree(cfdi)
    #     cadena = self.l10n_mx_edi_generate_cadena(CFDI_XSLT_CADENA % version, tree)
    #     tree.attrib[node_sello] = certificate_id.sudo().get_encrypted_cadena(cadena)
        
    #     # Check with xsd
    #     if xsd_datas:
    #         try:
    #             with BytesIO(xsd_datas) as xsd:
    #                 _check_with_xsd(tree, xsd)
    #         except (IOError, ValueError):
    #             _logger.info(
    #                 _('The xsd file to validate the XML structure was not found'))
    #         except Exception as e:
    #             return {'error': (_('The cfdi generated is not valid') +
    #                                 create_list_html(str(e).split('\\n')))}
    #     #raise UserError(_(etree.tostring(tree, pretty_print=True, xml_declaration=True, encoding='UTF-8')))
    #     return {'cfdi': etree.tostring(tree, pretty_print=True, xml_declaration=True, encoding='UTF-8')}

    ############################# Modificar esta función de ser necesario #######################################

    # def mx_cfdi_create_taxes_cfdi_values(self):
    #     '''Create the taxes values to fill the CFDI template.
    #     '''
    #     self.ensure_one()
    #     values = {
    #         'total_withhold': 0,
    #         'total_transferred': 0,
    #         'withholding': [],
    #         'transferred': [],
    #         'total_retenido': 0,
    #         'total_trasladado': 0,
    #         'retenido': [],
    #         'trasladado': [],
    #     }
    #     taxes = {}
    #     taxes_local = {}
    #     for line in self.invoice_line_ids.filtered('price_subtotal'):
    #         price = line.price_unit * (1.0 - (line.discount or 0.0) / 100.0)
    #         tax_line = {tax['id']: tax for tax in line.invoice_line_tax_ids.compute_all(
    #             price, line.currency_id, line.quantity, line.product_id, line.partner_id)['taxes']}
    #         for tax in line.invoice_line_tax_ids.filtered(lambda r: r.l10n_l10n_mx_edi_tax_type != 'Exento'):
    #             if not tax.local:
    #                 tax_dict = tax_line.get(tax.id, {})
    #                 amount = round(abs(tax_dict.get(
    #                     'amount', tax.amount / 100 * float("%.2f" % line.price_subtotal))), 2)
    #                 rate = round(abs(tax.amount), 2)
    #                 if tax.amount not in taxes:
    #                     taxes.update({tax.amount: {
    #                         'name': (tax.tag_ids[0].name
    #                                  if tax.tag_ids else tax.name).upper(),
    #                         'amount': amount,
    #                         'rate': rate if tax.amount_type == 'fixed' else rate / 100.0,
    #                         'type': tax.l10n_l10n_mx_edi_tax_type,
    #                         'tax_amount': tax_dict.get('amount', tax.amount),
    #                         'local': tax.local,
    #                     }})
    #                 else:
    #                     taxes[tax.amount].update({
    #                         'amount': taxes[tax.amount]['amount'] + amount
    #                     })
    #                 if tax.amount >= 0:
    #                     values['total_transferred'] += amount
    #                 else:
    #                     values['total_withhold'] += amount

    #             if tax.local:
    #                 tax_dict = tax_line.get(tax.id, {})
    #                 amount = round(abs(tax_dict.get(
    #                     'amount', tax.amount / 100 * float("%.2f" % line.price_subtotal))), 2)
    #                 rate = round(abs(tax.amount), 2)
    #                 if tax.amount not in taxes_local:
    #                     taxes_local.update({tax.amount: {
    #                         'name': (tax.tag_ids[0].name
    #                                  if tax.tag_ids else tax.name).upper(),
    #                         'amount': amount,
    #                         'rate': rate if tax.amount_type == 'fixed' else rate / 100.0,
    #                         'type': tax.l10n_l10n_mx_edi_tax_type,
    #                         'tax_amount': tax_dict.get('amount', tax.amount),
    #                         'local': tax.local,
    #                     }})
    #                 else:
    #                     taxes_local[tax.amount].update({
    #                         'amount': taxes_local[tax.amount]['amount'] + amount
    #                     })
    #                 if tax.amount >= 0:
    #                     values['total_retenido'] += amount
    #                 else:
    #                     values['total_trasladado'] += amount

    #     values['transferred'] = [tax for tax in taxes.values() if tax['tax_amount'] >= 0]
    #     values['withholding'] = [tax for tax in taxes.values() if tax['tax_amount'] < 0]

    #     values['retenido'] = [tax for tax in taxes_local.values() if tax['tax_amount'] >= 0]
    #     values['trasladado'] = [tax for tax in taxes_local.values() if tax['tax_amount'] < 0]

    #     return values

    ##########################################################################################################

    # @api.onchange('invoice_line_ids')
    # def _onchange_invoice_line_ids(self):
    #     taxes_grouped = self.get_taxes_values()
    #     tax_lines = self.tax_line_ids.filtered('manual')
    #     for tax in taxes_grouped.values():
    #         if tax.get('tax_id'):
    #             tax.update({'local': True})
    #         tax_lines += tax_lines.new(tax)
    #     self.tax_line_ids = tax_lines
    #     return

    # def _l10n_mx_edi_post_sign_process(self, xml_signed, code=None, msg=None):
    #     '''Post process the results of the sign service.

    #     :param xml_signed: the xml signed datas codified in base64
    #     :param code: an eventual error code
    #     :param msg: an eventual error msg
    #     '''
    #     self.ensure_one()
    #     if xml_signed:
    #         # Post append addenda
    #         body_msg = _('The sign service has been called with success')
    #         # Update the pac status
    #         self.l10n_mx_edi_pac_status = 'signed'
    #         self.l10n_mx_edi_cfdi = xml_signed
    #         # Update the content of the attachment
    #         attachment_id = self.l10n_mx_edi_retrieve_last_attachment()
    #         #raise UserError(_(attachment_id))
    #         attachment_id.write({
    #             'datas': xml_signed,
    #             'mimetype': 'application/xml'
    #         })
    #         xml_signed = self.l10n_mx_edi_append_addenda(xml_signed)
    #         post_msg = [_('The content of the attachment has been updated')]
    #     else:
    #         body_msg = _('The sign service requested failed')
    #         post_msg = []
    #     if code:
    #         post_msg.extend([_('Code: ') + str(code)])
    #     if msg:
    #         post_msg.extend([_('Message: ') + msg])
    #     self.message_post(
    #         body=body_msg + create_list_html(post_msg),
    #         subtype='account.mt_invoice_validated')


    