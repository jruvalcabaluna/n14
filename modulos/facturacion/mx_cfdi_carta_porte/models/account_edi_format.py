# -*- coding: utf-8 -*-
from odoo import api, models, fields, tools, _
from odoo.tools.xml_utils import _check_with_xsd

import logging
import re
import base64
import json
import requests
import random
import string

from lxml import etree
from lxml.objectify import fromstring
from datetime import datetime
from io import BytesIO
from zeep import Client
from zeep.transports import Transport
from json.decoder import JSONDecodeError
from odoo.exceptions import UserError
from odoo.tools import DEFAULT_SERVER_TIME_FORMAT
from pytz import timezone

_logger = logging.getLogger(__name__)

CFDI_TEMPLATE_33 = 'mx_cfdi_carta_porte.cfdiv33t'

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

    def _mx_cfdi_create_cfdi_traslado(self, invoice):
        ''' Create the CFDI attachment for the invoice passed as parameter.

        :param move:    An account.move record.
        :return:        A dictionary with one of the following key:
        * cfdi_str:     A string of the unsigned cfdi of the invoice.
        * error:        An error if the cfdi was not successfuly generated.
        '''

        # == CFDI values ==
        cfdi_values = self._mx_cfdi_get_invoice_cfdi_traslado_values(invoice)
        partner = invoice.company_id.partner_id.commercial_partner_id
            # northwest area
        if partner.state_id.code == 'BCN':
            tz = timezone('America/Tijuana')
            # Southeast area
        elif partner.state_id.code == 'ROO':
            tz = timezone('America/Cancun')
            # Pacific area
        elif partner.state_id.code in ('BCS', 'CHH', 'SIN', 'NAY'):
            tz = timezone('America/Chihuahua')
            # Sonora
        elif partner.state_id.code in ('SON',):
            tz = timezone('America/Hermosillo')
            # By default, takes the central area timezone
        else:
            tz = timezone('America/Mexico_City')

            # Check the TZ should be forced for the current journal
        #tz_force = self.env['ir.config_parameter'].sudo().get_param(
        #    'mx_cfdi_tz_%s' % invoice.journal_id.id, default=None)
        #if tz_force:
        #    tz = timezone(tz_force)

        datetime_mx_tz = datetime.now(tz)
        time_str = datetime_mx_tz.strftime("%H:%M:%S")
        time_invoice = datetime.strptime(time_str,
                                        DEFAULT_SERVER_TIME_FORMAT).time()
        cfdi_values['date'] = datetime.combine(
            fields.Datetime.from_string(invoice.invoice_date), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')

        # == Generate the CFDI ==
        cfdi = self.env.ref('mx_cfdi_carta_porte.cfdiv33t')._render(cfdi_values)
        print(cfdi)
        cfdi = "".join([s for s in cfdi.decode('UTF-8').strip().splitlines(True) if s.strip()])
        print(cfdi)
        decoded_cfdi_values = invoice._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        cfdi_cadena_crypted = cfdi_values['certificate'].sudo().get_encrypted_cadena(decoded_cfdi_values['cadena'])
        decoded_cfdi_values['cfdi_node'].attrib['Sello'] = cfdi_cadena_crypted

        # == Optional check using the XSD ==
        xsd_attachment = self.env.ref('mx_cfdi.xsd_cached_cfdv33_xsd', False)
        xsd_datas = base64.b64decode(xsd_attachment.datas) if xsd_attachment else None

        if xsd_datas:
            try:
                with BytesIO(xsd_datas) as xsd:
                    _check_with_xsd(decoded_cfdi_values['cfdi_node'], xsd)
            except (IOError, ValueError):
                _logger.info(_('The xsd file to validate the XML structure was not found'))
            except Exception as e:
                return {'errors': str(e).split('\\n')}

        return {
            'cfdi_str': etree.tostring(decoded_cfdi_values['cfdi_node'], pretty_print=True, xml_declaration=True, encoding='UTF-8'),
        }

    def _mx_cfdi_get_invoice_cfdi_traslado_values(self, invoice):
        ''' Doesn't check if the config is correct so you need to call _mx_cfdi_check_config first.

        :param invoice:
        :return:
        '''

        cfdi_values = {
            **self._mx_cfdi_get_common_cfdi_traslado_values(invoice),
            'document_type': 'T',
            'currency_name': invoice.currency_id.name,
            'payment_method_code': (invoice.mx_cfdi_payment_method_id.code or '').replace('NA', '99'),
            'payment_policy': invoice.mx_cfdi_payment_policy,
        }

        # ==== Invoice Values ====
        print("*************** CFDI Values 677 ********************")
        print(cfdi_values)
        print("************************************************ 677")
        invoice_lines = invoice.move_ids_without_package#.filtered(lambda inv: not inv.display_type)

        if invoice.currency_id == invoice.company_id.currency_id:
            cfdi_values['currency_conversion_rate'] = None
        else:
            sign = 1 #if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
            total_amount_currency = 0.0#sign * invoice.amount_total
            total_balance = 0.0#invoice.amount_total_signed
            cfdi_values['currency_conversion_rate'] = 0.0#total_balance / total_amount_currency

        #if invoice.partner_bank_id:
        #    digits = [s for s in invoice.partner_bank_id.acc_number if s.isdigit()]
        #    acc_4number = ''.join(digits)[-4:]
        #    cfdi_values['account_4num'] = acc_4number if len(acc_4number) == 4 else None
        #else:
        cfdi_values['account_4num'] = None

        if cfdi_values['customer'].country_id.mx_cfdi_code != 'MEX' and cfdi_values['customer_rfc'] not in ('XEXX010101000', 'XAXX010101000'):
            cfdi_values['customer_fiscal_residence'] = cfdi_values['customer'].country_id.mx_cfdi_code
        else:
            cfdi_values['customer_fiscal_residence'] = None

        # ==== Invoice lines ====

        cfdi_values['invoice_line_values'] = []
        for line in invoice_lines:
            cfdi_values['invoice_line_values'].append(self._mx_cfdi_get_invoice_line_cfdi_values_traslado(invoice, line))

        # ==== Totals ====

        cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_discount'] for vals in cfdi_values['invoice_line_values'])
        cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])

        # ==== Taxes ====

        # cfdi_values['tax_details_transferred'] = {}
        # cfdi_values['tax_details_withholding'] = {}
        # for vals in cfdi_values['invoice_line_values']:
        #     for tax_res in vals['tax_details_transferred']:
        #         cfdi_values['tax_details_transferred'].setdefault(tax_res['tax'], {
        #             'tax': tax_res['tax'],
        #             'tax_type': tax_res['tax_type'],
        #             'tax_amount': tax_res['tax_amount'],
        #             'tax_name': tax_res['tax_name'],
        #             'total': 0.0,
        #         })
        #         cfdi_values['tax_details_transferred'][tax_res['tax']]['total'] += tax_res['total']
        #     for tax_res in vals['tax_details_withholding']:
        #         cfdi_values['tax_details_withholding'].setdefault(tax_res['tax'], {
        #             'tax': tax_res['tax'],
        #             'tax_type': tax_res['tax_type'],
        #             'tax_amount': tax_res['tax_amount'],
        #             'tax_name': tax_res['tax_name'],
        #             'total': 0.0,
        #         })
        #         cfdi_values['tax_details_withholding'][tax_res['tax']]['total'] += tax_res['total']

        # cfdi_values['tax_details_transferred'] = list(cfdi_values['tax_details_transferred'].values())
        # cfdi_values['tax_details_withholding'] = list(cfdi_values['tax_details_withholding'].values())
        # cfdi_values['total_tax_details_transferred'] = sum(vals['total'] for vals in cfdi_values['tax_details_transferred'])
        # cfdi_values['total_tax_details_withholding'] = sum(vals['total'] for vals in cfdi_values['tax_details_withholding'])
        print("************* CFDI Values final ***************************************************************************")
        print(cfdi_values)
        print("************* CFDI Values final ***************************************************************************")
        return cfdi_values

    def _mx_cfdi_get_common_cfdi_traslado_values(self, move):
        ''' Generic values to generate a cfdi for a journal entry.
        :param move:    The account.move record to which generate the CFDI.
        :return:        A python dictionary.
        '''

        def _format_string_cfdi(text, size=100):
            """Replace from text received the characters that are not found in the
            regex. This regex is taken from SAT documentation
            https://goo.gl/C9sKH6
            text: Text to remove extra characters
            size: Cut the string in size len
            Ex. 'Product ABC (small size)' - 'Product ABC small size'"""
            if not text:
                return None
            text = text.replace('|', ' ')
            return text.strip()[:size]

        def _format_float_cfdi(amount, precision):
            if amount is None or amount is False:
                return None
            return '%.*f' % (precision, amount)

        company = move.company_id
        certificate = company.mx_cfdi_certificate_ids.sudo().get_valid_certificate()
        currency_precision = move.currency_id.mx_cfdi_decimal_places

        customer = move.partner_id #if move.partner_receipt_id.type == 'invoice' else move.partner_receipt_id.commercial_partner_id
        supplier = move.company_id.partner_id.commercial_partner_id

        if not customer:
            customer_rfc = False
        #elif customer.country_id and customer.country_id.code != 'MX':
        #    customer_rfc = 'XEXX010101000'
        elif customer.vat:
            customer_rfc = customer.vat.strip()
        #elif customer.country_id.code in (False, 'MX'):
        #    customer_rfc = 'XAXX010101000'
        #else:
        #    customer_rfc = 'XEXX010101000'
        print(customer_rfc)
        #if move.mx_cfdi_origin:
        #    origin_type, origin_uuids = move._mx_cfdi_read_cfdi_origin(move.mx_cfdi_origin)
        #else:
        origin_type = None
        origin_uuids = []

        move.write({'mx_cfdi_post_time': datetime.now()})
        print("********** Customer ************")
        print(customer)
        print(customer_rfc)
        print("********************************")
        return {
            **self._mx_cfdi_get_serie_and_folio(move),
            'certificate': certificate,
            'certificate_number': certificate.serial_number,
            'certificate_key': certificate.sudo().get_data()[0],
            'record': move,
            'cfdi_date': move.mx_cfdi_post_time.strftime('%Y-%m-%dT%H:%M:%S'),
            'supplier': supplier,
            'customer': customer,
            'customer_rfc': customer_rfc,
            'issued_address': move.company_id,#move._get_mx_cfdi_issued_address(),
            'currency_precision': currency_precision,
            'origin_type': origin_type,
            'origin_uuids': origin_uuids,
            'format_string': _format_string_cfdi,
            'format_float': _format_float_cfdi,
        }

    def _mx_cfdi_get_invoice_line_cfdi_values_traslado(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====

        cfdi_values['price_unit_wo_discount'] = 0.0#line.price_unit * (1 - 0)#(line.discount / 100.0))
        cfdi_values['total_wo_discount'] = 0.0#invoice.currency_id.round(line.price_unit * line.quantity_done)
        cfdi_values['discount_amount'] = 0.0#invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_unit)#subtotal)
        cfdi_values['price_subtotal_unit'] = 0.0#invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity_done)

        # ==== Taxes ====

        #tax_details = line.tax_ids.compute_all(
        #    cfdi_values['price_unit_wo_discount'],
        #    currency=line.currency_id,
        #    quantity=line.quantity_done,
        #    product=line.product_id,
        #    partner=line.partner_id,
        #    is_refund=invoice.move_type in ('out_refund', 'in_refund'),
        #)

        #cfdi_values['tax_details'] = {}
        #for tax_res in tax_details['taxes']:
        #    tax = self.env['account.tax'].browse(tax_res['id'])

        #    if tax.l10n_mx_tax_type == 'Exento':
        #        continue

        #    tax_rep_field = 'invoice_repartition_line_ids' if invoice.move_type == 'out_invoice' else 'refund_repartition_line_ids'
        #    tags = tax[tax_rep_field].tag_ids
        #    tax_name = {'ISR': '001', 'IVA': '002', 'IEPS': '003'}.get(tags.name) if len(tags) == 1 else None

        #    cfdi_values['tax_details'].setdefault(tax, {
        #        'tax': tax,
        #        'base': tax_res['base'],
        #        'tax_type': tax.l10n_mx_tax_type,
        #        'tax_amount': tax.amount / 100.0,
        #        'tax_name': tax_name,
        #        'total': 0.0,
        #    })

        #    cfdi_values['tax_details'][tax]['total'] += tax_res['amount']

        #cfdi_values['tax_details'] = list(cfdi_values['tax_details'].values())
        #cfdi_values['tax_details_transferred'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] >= 0.0]
        #cfdi_values['tax_details_withholding'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] < 0.0]

        return cfdi_values

    # def _mx_cfdi_create_cfdi_traslado(self, inv):
    #     '''Creates and returns a dictionnary containing 'cfdi' if the cfdi is well created, 'error' otherwise.
    #     '''
    #     #self.ensure_one()
    #     qweb = self.env['ir.qweb']
    #     error_log = []
    #     company_id = inv.company_id
    #     pac_name = company_id.mx_cfdi_pac
    #     values = inv._mx_cfdi_create_cfdi_values()
        
    #     # -----------------------
    #     # Check the configuration
    #     # -----------------------
    #     # -Check certificate
    #     certificate_ids = company_id.mx_cfdi_certificate_ids
    #     certificate_id = certificate_ids.sudo().get_valid_certificate()
    #     if not certificate_id:
    #         error_log.append(_('No valid certificate found'))

    #     # -Check PAC
    #     if pac_name:
    #         pac_test_env = company_id.mx_cfdi_pac_test_env
    #         pac_username = company_id.mx_cfdi_pac_username
    #         pac_password = company_id.mx_cfdi_pac_password
    #         if not pac_test_env and not (pac_username and pac_password):
    #             error_log.append(_('No PAC credentials specified.'))
    #     else:
    #         error_log.append(_('No PAC specified.'))

    #     if error_log:
    #         return {'error': _('Please check your configuration: ') + create_list_html(error_log)}

    #     # -Compute date and time of the invoice
    #     time_invoice = datetime.strptime(str(datetime.now().hour)+':'+str(datetime.now().minute)+':'+str(datetime.now().second),
    #                                      DEFAULT_SERVER_TIME_FORMAT).time()
    #     # -----------------------
    #     # Create the EDI document
    #     # -----------------------
    #     #version = self.mx_cfdi_get_pac_version()

    #     # -Compute certificate data

    #     values['date'] = datetime.combine(
    #         fields.Datetime.from_string(inv.invoice_date), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')
    #     values['certificate_number'] = certificate_id.serial_number
    #     values['certificate'] = certificate_id.sudo().get_data()[0]

    #     # -Compute cfdi
    #     cfdi_values = inv._mx_cfdi_get_invoice_cfdi_traslado_values()
    #     cfdi_values['date'] = datetime.combine(
    #         fields.Datetime.from_string(inv.invoice_date), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')
    #     print(cfdi_values)
    #     cfdi_values['serie'] = str(inv.name).split('/')[0]+'/'+str(inv.name).split('/')[1]#sequence_id.prefix#move.name[:name_numbers[-1].start()]
    #     cfdi_values['folio'] = str(inv.name).split('/')[-1]
    #     cfdi = self.env.ref(CFDI_TEMPLATE_33)._render(cfdi_values)
    #     decoded_cfdi_values = inv._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        
    #     cfdi_cadena_crypted = cfdi_values['certificate'].sudo().get_encrypted_cadena(decoded_cfdi_values['cadena'])
    #     decoded_cfdi_values['cfdi_node'].attrib['Sello'] = cfdi_cadena_crypted
    #     #raise UserError(_(decoded_cfdi_values))
    #     # == Optional check using the XSD ==
    #     xsd_attachment = self.env.ref('mx_cfdi.xsd_cached_cfdv33_xsd', False)
    #     xsd_datas = base64.b64decode(xsd_attachment.datas) if xsd_attachment else None

    #     if xsd_datas:
    #         try:
    #             with BytesIO(xsd_datas) as xsd:
    #                 _check_with_xsd(decoded_cfdi_values['cfdi_node'], xsd)
    #         except (IOError, ValueError):
    #             _logger.info(_('The xsd file to validate the XML structure was not found'))
    #         except Exception as e:
    #             return {'errors': str(e).split('\\n')}

    #     return {
    #         'cfdi_str': etree.tostring(decoded_cfdi_values['cfdi_node'], pretty_print=True, xml_declaration=True, encoding='UTF-8'),
    #     }
        # -Compute cadena
        # print('************** CFDI **************')
        # print(cfdi.decode('UTF-8'))
        # tree = self.mx_cfdi_get_xml_etree(cfdi.decode('UTF-8'))#self.mx_cfdi_traslado_get_xml_etree(cfdi.decode('UTF-8'))
        # print('************** TREE **************')
        # print(fromstring(cfdi))
        # print(fromstring(cfdi.decode('UTF-8')))
        # print(fromstring(str(cfdi.decode('UTF-8'))))
        # print(tree)
        # cadena = self.mx_cfdi_traslado_generate_cadena(CFDI_XSLT_CADENA, tree)
        # tree.attrib[node_sello] = certificate_id.sudo().get_encrypted_cadena(cadena)
        # print(cadena)
        # #print(xsd_datas)
        # # Check with xsd
        # if xsd_datas:
        #     try:
        #         with BytesIO(xsd_datas) as xsd:
        #             _check_with_xsd(tree, xsd)
        #     except (IOError, ValueError):
        #         _logger.info(
        #             _('The xsd file to validate the XML structure was not found'))
        #     except Exception as e:
        #         return {'error': (_('The cfdi generated is not valid') +
        #                             create_list_html(str(e).split('\\n')))}
        
        # return {'cfdi': etree.tostring(tree, pretty_print=True, xml_declaration=True, encoding='UTF-8')}


    @api.model
    def _mx_cfdi_traslado_solfact_info(self, pick):
        test = pick.company_id.mx_cfdi_pac_test_env
        username = pick.company_id.mx_cfdi_pac_username
        password = pick.company_id.mx_cfdi_pac_password
        url = 'https://testing.solucionfactible.com/ws/services/Timbrado?wsdl'\
            if test else 'https://solucionfactible.com/ws/services/Timbrado?wsdl'
        return {
            'url': url,
            'multi': False,  # TODO: implement multi
            'username': 'testing@solucionfactible.com' if test else username,
            'password': 'timbrado.SF.16672' if test else password,
        }

    
    def _mx_cfdi_traslado_solfact_sign(self, pac_info, cfdi=None):
        '''SIGN for Solucion Factible.
        '''
        url = pac_info['url']
        username = pac_info['username']
        password = pac_info['password']
        for inv in self:
            if cfdi is None:
                cfdi = inv.mx_cfdi_traslado.decode('UTF-8')
            cfdi = cfdi.decode('UTF-8')
            print("*************** CFDI a timbrar ************")
            print(cfdi)
            #raise UserError(_(cfdi))
            try:
                client = Client(url, timeout=20)
                response = client.service.timbrar(username, password, cfdi, False)
            except Exception as e:
                inv.mx_cfdi_log_error(str(e))
                continue
            res = response.resultados
            msg = getattr(res[0] if res else response, 'mensaje', None)
            code = getattr(res[0] if res else response, 'status', None)
            xml_signed = getattr(res[0] if res else response, 'cfdiTimbrado', None)
            inv._mx_cfdi_traslado_post_sign_process(
                xml_signed.encode('utf-8') if xml_signed else None, code, msg)

    
    def _mx_cfdi_traslado_post_sign_process(self, xml_signed, code=None, msg=None):
        '''Post process the results of the sign service.

        :param xml_signed: the xml signed datas codified in base64
        :param code: an eventual error code
        :param msg: an eventual error msg
        '''
        self.ensure_one()

        if xml_signed:
            # Post append addenda
            body_msg = _('The sign service has been called with success')
            # Update the pac status
            #self.edi_state = 'sent'
            self.mx_cfdi_traslado_pac_status = 'signed'
            #self.mx_cfdi_cfdi = xml_signed
            # Update the content of the attachment
            attachment_id = self.mx_cfdi_traslado_retrieve_last_attachment()
            
            attachment_id.write({
                'datas': xml_signed,
                'mimetype': 'application/xml'
            })
            #xml_signed = self.mx_cfdi_append_addenda(xml_signed)
            post_msg = [_('The content of the attachment has been updated')]
        else:
            body_msg = _('The sign service requested failed')
            post_msg = []
        if code:
            post_msg.extend([_('Code: ') + str(code)])
        if msg:
            post_msg.extend([_('Message: ') + msg])
        self.message_post(
            body=body_msg + create_list_html(post_msg),)
            #subtype='account.mt_invoice_validated')

    def _mx_cfdi_solfact_cancel(self, move, credentials, cfdi):
        uuids = [move.mx_cfdi_cfdi_uuid]
        certificates = move.company_id.mx_cfdi_certificate_ids
        certificate = certificates.sudo().get_valid_certificate()
        cer_pem = certificate.get_pem_cer(certificate.content)
        key_pem = certificate.get_pem_key(certificate.key, certificate.password)
        key_password = certificate.password

        try:
            transport = Transport(timeout=20)
            client = Client(credentials['url'], transport=transport)
            response = client.service.cancelar(
                credentials['username'], credentials['password'], uuids, cer_pem, key_pem, key_password)
        except Exception as e:
            return {
                'errors': [_("The Solucion Factible service failed to cancel with the following error: %s", str(e))],
            }

        res = response.resultados
        code = getattr(res[0], 'statusUUID', None) if res else getattr(response, 'status', None)
        cancelled = code in ('201', '202')  # cancelled or previously cancelled
        # no show code and response message if cancel was success
        msg = '' if cancelled else getattr(res[0] if res else response, 'mensaje', None)
        code = '' if cancelled else code

        errors = []
        if code:
            errors.append(_("Code : %s") % code)
        if msg:
            errors.append(_("Message : %s") % msg)
        if errors:
            return {'errors': errors}

        return {'success': True}

    def _mx_cfdi_solfact_sign_invoice(self, invoice, credentials, cfdi):
        return self._mx_cfdi_solfact_sign(invoice, credentials, cfdi)

    def _mx_cfdi_solfact_cancel_invoice(self, invoice, credentials, cfdi):
        return self._mx_cfdi_solfact_cancel(invoice, credentials, cfdi)

    def _mx_cfdi_solfact_sign_payment(self, move, credentials, cfdi):
        return self._mx_cfdi_solfact_sign(move, credentials, cfdi)

    def _mx_cfdi_solfact_cancel_payment(self, move, credentials, cfdi):
        return self._mx_cfdi_solfact_cancel(move, credentials, cfdi)

    def _mx_cfdi_get_sw_token(self, credentials):
        if credentials['password'] and not credentials['username']:
            # token is configured directly instead of user/password
            return {
                'token': credentials['password'].strip(),
            }

        try:
            headers = {
                'user': credentials['username'],
                'password': credentials['password'],
                'Cache-Control': "no-cache"
            }
            response = requests.post(credentials['login_url'], headers=headers)
            response.raise_for_status()
            response_json = response.json()
            return {
                'token': response_json['data']['token'],
            }
        except (requests.exceptions.RequestException, KeyError, TypeError) as req_e:
            return {
                'errors': [str(req_e)],
            }

    def _mx_cfdi_get_sw_credentials(self, pick):
        if pick.company_id.mx_cfdi_pac_test_env:
            credentials = {
                'username': pick.company_id.mx_cfdi_pac_username,#'demo',
                'password': pick.company_id.mx_cfdi_pac_password,#'123456789',
                'login_url': 'https://services.test.sw.com.mx/security/authenticate',
                'sign_url': 'https://services.test.sw.com.mx/cfdi33/stamp/v3/b64',
                'cancel_url': 'https://services.test.sw.com.mx/cfdi33/cancel/csd',
            }
        else:
            if not pick.company_id.mx_cfdi_pac_username or not pick.company_id.mx_cfdi_pac_password:
                return {
                    'errors': [_("The username and/or password are missing.")]
                }

            credentials = {
                'username': pick.company_id.mx_cfdi_pac_username,
                'password': pick.company_id.mx_cfdi_pac_password,
                'login_url': 'https://services.sw.com.mx/security/authenticate',
                'sign_url': 'https://services.sw.com.mx/cfdi33/stamp/v3/b64',
                'cancel_url': 'https://services.sw.com.mx/cfdi33/cancel/csd',
            }

        # Retrieve a valid token.
        credentials.update(self._mx_cfdi_get_sw_token(credentials))

        return credentials

    def _mx_cfdi_sw_call(self, url, headers, payload=None):
        try:
            response = requests.post(url, data=payload, headers=headers,
                                     verify=True, timeout=50)#20)
        except requests.exceptions.RequestException as req_e:
            return {'status': 'error', 'message': str(req_e)}
        msg = ""
        try:
            response.raise_for_status()
        except requests.exceptions.HTTPError as res_e:
            msg = str(res_e)
        try:
            response_json = response.json()
        except JSONDecodeError:
            # If it is not possible get json then
            # use response exception message
            return {'status': 'error', 'message': msg}
        if (response_json['status'] == 'error' and
                response_json['message'].startswith('307')):
            # XML signed previously
            cfdi = base64.encodebytes(
                response_json['messageDetail'].encode('UTF-8'))
            cfdi = cfdi.decode('UTF-8')
            response_json['data'] = {'cfdi': cfdi}
            # We do not need an error message if XML signed was
            # retrieved then cleaning them
            response_json.update({
                'message': None,
                'messageDetail': None,
                'status': 'success',
            })
        return response_json

    def _mx_cfdi_cp_sw_sign(self, move, credentials, cfdi):
        #print(" ************** PAC INFO y CFDI ******************")
        #print(cfdi)
        cfdi = base64.b64decode(cfdi)
        cfdi_b64 = base64.encodebytes(cfdi).decode('UTF-8')
        #raise username(_(cfdi))
        print(cfdi_b64)
        print(credentials)
        print("**********************************************")
        random_values = [random.choice(string.ascii_letters + string.digits) for n in range(30)]
        boundary = ''.join(random_values)
        payload = """--%(boundary)s
Content-Type: text/xml
Content-Transfer-Encoding: binary
Content-Disposition: form-data; name="xml"; filename="xml"

%(cfdi_b64)s
--%(boundary)s--
""" % {'boundary': boundary, 'cfdi_b64': cfdi_b64}
        payload = payload.replace('\n', '\r\n').encode('UTF-8')

        headers = {
            'Authorization': "bearer " + credentials['token'],
            'Content-Type': ('multipart/form-data; '
                             'boundary="%s"') % boundary,
        }

        response_json = self._mx_cfdi_sw_call(credentials['sign_url'], headers, payload=payload)

        try:
            cfdi_signed = response_json['data']['cfdi']
        except (KeyError, TypeError):
            cfdi_signed = None
        
        if cfdi_signed:
            for child in etree.fromstring(base64.b64decode(cfdi_signed)):
                if 'Complemento' in child.tag:
                    for ch in child:
                        if 'TimbreFiscalDigital' in ch.tag:
                            uuid = ch.attrib['UUID']

            res = {
                'cfdi_signed': cfdi_signed.encode('UTF-8'),
                'cfdi_encoding': 'base64',
            }
            move.sudo().write({'mx_cfdi_traslado_pac_status': 'signed', 
                'mx_cfdi_traslado_uuid': uuid})
            # == Create the attachment ==
            cfdi_attachment = self._create_cfdi_attachment_traslado(move, res['cfdi_signed'])
            #test_mode = False
            #edi_result = super()._post_invoice_edi(move, test_mode=test_mode)
            #edi_result[move] = {'attachment': cfdi_attachment}

            # == Chatter ==
            move.with_context(no_new_invoice=True).message_post(
                body=_("El CFDI fue creado satisfactoriamente y firmado por el SAT."),
                attachment_ids=cfdi_attachment.ids,
            )
            return True
        else:
            code = response_json.get('message')
            msg = response_json.get('messageDetail')
            errors = []
            if code:
                errors.append(_("Code : %s") % code)
            if msg:
                errors.append(_("Message : %s") % msg)

            return {'errors': errors}

    def _create_cfdi_attachment_traslado(self, invoice, data):
        cfdi_filename = ('%s-MX-Invoice-3.3.xml' % (invoice.name)).replace('/', '')
        return self.env['ir.attachment'].create({
            'name': cfdi_filename,
            'res_id': invoice.id,
            'res_model': invoice._name,
            'type': 'binary',
            'datas': data,
            'mimetype': 'application/xml',
            'description': _('Mexican invoice CFDI generated for the %s document.') % invoice.name,
        })

    def _mx_cfdi_cp_sw_cancel(self, move, credentials, cfdi):
        headers = {
            'Authorization': "bearer " + credentials['token'],
            'Content-Type': "application/json"
        }
        certificates = move.company_id.mx_cfdi_certificate_ids
        certificate = certificates.sudo().get_valid_certificate()

        cfdi_infos = move._mx_cfdi_decode_cfdi(cfdi_data=cfdi)

        payload = json.dumps({
            'rfc': cfdi_infos['supplier_rfc'],
            'b64Cer': certificate.content.decode('UTF-8'),
            'b64Key': certificate.key.decode('UTF-8'),
            'password': certificate.password,
            'uuid': cfdi_infos['uuid'],
        })
        response_json = self._mx_cfdi_sw_call(credentials['cancel_url'], headers, payload=payload.encode('UTF-8'))

        cancelled = response_json['status'] == 'success'
        if cancelled:
            return {
                'success': cancelled
            }

        code = response_json.get('message')
        msg = response_json.get('messageDetail')
        errors = []
        if code:
            errors.append(_("Code : %s") % code)
        if msg:
            errors.append(_("Message : %s") % msg)
        return {'errors': errors}

    def _mx_cfdi_sw_sign_invoice(self, invoice, credentials, cfdi):
        return self._mx_cfdi_sw_sign(invoice, credentials, cfdi)

    def _mx_cfdi_sw_cancel_invoice(self, invoice, credentials, cfdi):
        return self._mx_cfdi_sw_cancel(invoice, credentials, cfdi)

    def _mx_cfdi_sw_sign_payment(self, move, credentials, cfdi):
        return self._mx_cfdi_sw_sign(move, credentials, cfdi)

    def _mx_cfdi_sw_cancel_payment(self, move, credentials, cfdi):
        return self._mx_cfdi_sw_cancel(move, credentials, cfdi)

    ###################################### Fin de timbrado #########################