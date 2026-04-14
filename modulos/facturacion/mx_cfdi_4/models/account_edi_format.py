
import base64
import re
import math
import decimal

from lxml import etree
from io import BytesIO
from datetime import datetime, timedelta
import datetime as dt
from pytz import timezone

from odoo import api, models, fields, _
from odoo.exceptions import UserError
from odoo.tools.xml_utils import _check_with_xsd

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

    def _mx_cfdi_get_sw_credentials(self, move):
        if move.company_id.mx_cfdi_pac_test_env:
            credentials = {
                'username': move.company_id.mx_cfdi_pac_username,#'demo',
                'password': move.company_id.mx_cfdi_pac_password,#'123456789',
                'login_url': 'https://services.test.sw.com.mx/security/authenticate',
                'sign_url': 'https://services.test.sw.com.mx/cfdi33/stamp/v3/b64',
                'cancel_url': 'https://services.test.sw.com.mx/cfdi33/cancel/csd',
            }
        else:
            if not move.company_id.mx_cfdi_pac_username or not move.company_id.mx_cfdi_pac_password:
                return {
                    'errors': [_("The username and/or password are missing.")]
                }

            credentials = {
                'username': move.company_id.mx_cfdi_pac_username,
                'password': move.company_id.mx_cfdi_pac_password,
                'login_url': 'https://services.sw.com.mx/security/authenticate',
                'sign_url': 'https://services.sw.com.mx/cfdi33/stamp/v3/b64',
                'cancel_url': 'https://services.sw.com.mx/cfdi33/cancel/csd',
            }

        # Retrieve a valid token.
        credentials.update(self._mx_cfdi_get_sw_token(credentials))

        return credentials

    def _mx_cfdi_export_invoice_cfdi(self, invoice):
        ''' Create the CFDI attachment for the invoice passed as parameter.

        :param move:    An account.move record.
        :return:        A dictionary with one of the following key:
        * cfdi_str:     A string of the unsigned cfdi of the invoice.
        * error:        An error if the cfdi was not successfuly generated.
        '''
        print("***************************** MX CFDI 4.0 export invoice ********************")
        # == CFDI values ==
        cfdi_values = self._mx_cfdi_get_invoice_cfdi_values(invoice)

        # == Generate the CFDI ==
        eformat = False
        for edi_format in invoice.journal_id.edi_format_ids:
            if edi_format.name == 'CFDI (4.0)':
                eformat = 'CFDI (4.0)'
            elif edi_format.name == 'CFDI (3.3)':
                eformat = 'CFDI (4.0)'


        if eformat == 'CFDI (4.0)':
            cfdi = self.env.ref('mx_cfdi_4.cfdiv4')._render(cfdi_values)
        elif eformat == 'CFDI (3.3)':
            cfdi = self.env.ref('mx_cfdi_4.cfdiv4')._render(cfdi_values)
        
        print("******************************************* mx cfdi 4.0 **********************")
        print(cfdi)
        decoded_cfdi_values = invoice._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        cfdi_cadena_crypted = cfdi_values['certificate'].sudo().get_encrypted_cadena(decoded_cfdi_values['cadena'])
        decoded_cfdi_values['cfdi_node'].attrib['Sello'] = cfdi_cadena_crypted

        # == Optional check using the XSD ==
        print(eformat)
        if eformat == 'CFDI (4.0)':
            xsd_attachment = self.env.ref('mx_cfdi_4.xsd_cached_cfdv40_xsd', False)
        elif eformat == 'CFDI (3.3)':
            xsd_attachment = self.env.ref('mx_cfdi_4.xsd_cached_cfdv40_xsd', False)
        
        xsd_datas = base64.b64decode(xsd_attachment.datas) if xsd_attachment else None

        if xsd_datas:
            try:
                with BytesIO(xsd_datas) as xsd:
                    _check_with_xsd(decoded_cfdi_values['cfdi_node'], xsd)
            except (IOError, ValueError):
                _logger.info(_('El archivo xsd para la validación de la estructura del XML no fue encontrado'))
            except Exception as e:
                return {'errors': str(e).split('\\n')}

        return {
            'cfdi_str': etree.tostring(decoded_cfdi_values['cfdi_node'], pretty_print=True, xml_declaration=True, encoding='UTF-8'),
        }

    def _needs_web_services(self):
        # OVERRIDE
        return self.code == 'cfdi_4_0' or super()._needs_web_services()

    def _is_compatible_with_journal(self, journal):
        # OVERRIDE
        self.ensure_one()
        if self.code != 'cfdi_4_0':
            if self.code != 'cfdi_3_3':
                return super()._is_compatible_with_journal(journal)
        return journal.type == 'sale' and journal.country_code == 'MX'

    def _is_required_for_invoice(self, invoice):
        # OVERRIDE
        self.ensure_one()
        if self.code != 'cfdi_4_0':
            if self.code != 'cfdi_3_3':
                return super()._is_required_for_invoice(invoice)

        # Determine on which invoices the Mexican CFDI must be generated.
        return invoice.move_type in ('out_invoice', 'out_refund') and invoice.country_code == 'MX'

    def _is_required_for_payment(self, move):
        # OVERRIDE
        self.ensure_one()
        if self.code != 'cfdi_4_0':
            if self.code != 'cfdi_3_3':
                return super()._is_required_for_payment(move)

        # Determine on which invoices the Mexican CFDI must be generated.
        if move.country_code != 'MX':
            return False

        if (move.payment_id or move.statement_line_id).mx_cfdi_force_generate_cfdi:
            return True

        reconciled_invoices = move._get_reconciled_invoices()
        return 'PPD' in reconciled_invoices.mapped('mx_cfdi_payment_policy')

    def _post_invoice_edi(self, invoices, test_mode=False):
        # OVERRIDE
        edi_result = super()._post_invoice_edi(invoices, test_mode=test_mode)
        if self.code != 'cfdi_4_0':
            return edi_result
        print("************************** Invoices *********************************")
        print(invoices)

        for invoice in invoices:

            # == Check the configuration ==
            errors = self._mx_cfdi_check_configuration(invoice)
            print("************************* errors ****************************** %s"%(errors))
            if errors:
                edi_result[invoice] = {
                    'error': self._mx_cfdi_format_error_message(_("Configuracion invalida:"), errors),
                }
                invoice.with_context(no_new_invoice=True).message_post(
                    body=_("Configuracion invalida: %s"%(errors)))
                raise UserError(_("Configuracion invalida: %s"%(errors)))
                #continue

            # == Generate the CFDI ==
            res = self._mx_cfdi_export_invoice_cfdi(invoice)
            print("************************* res ****************************** %s"%(res))
            if res.get('errors'):
                edi_result[invoice] = {
                    'error': self._mx_cfdi_format_error_message(_("Hubo un fallo durante la generación del CFDI:"), res['errors']),
                }
                invoice.with_context(no_new_invoice=True).message_post(
                    body=_("Hubo un fallo durante la generación del CFDI: %s"%(res['errors'])))
                raise UserError(_("Hubo un fallo durante la generación del CFDI: %s"%(res['errors'])))
                #continue
            cfdi_str = res['cfdi_str']
            print("************************* cfdi_str 4.0 ****************************** %s"%(cfdi_str))
            # == Call the web-service ==
            if test_mode:
                res['cfdi_signed'] = res['cfdi_str']
                res['cfdi_encoding'] = 'str'
            else:
                pac_name = invoice.company_id.mx_cfdi_pac

                credentials = getattr(self, '_mx_cfdi_get_%s_credentials' % pac_name)(invoice)
                if credentials.get('errors'):
                    edi_result[invoice] = {
                        'error': self._mx_cfdi_format_error_message(_("Error al autenticarse con el PAC:"), credentials['errors']),
                        'attachment': self._create_cfdi_attachment(invoice, base64.encodebytes(cfdi_str)),
                    }
                    invoice.with_context(no_new_invoice=True).message_post(
                        body=_("Error al autenticarse con el PAC: %s"%(credentials.get['errors'])))
                    raise UserError(_("Error al autenticarse con el PAC: %s"%(credentials.get['errors'])))
                    #continue

                print("************************* invoice ****************************** %s"%(invoice))
                print("************************* credentials ****************************** %s"%(credentials))

                res = getattr(self, '_mx_cfdi_%s_sign_invoice' % pac_name)(invoice, credentials, res['cfdi_str'])
                if res.get('errors'):
                    edi_result[invoice] = {
                        'error': self._mx_cfdi_format_error_message(_("El PAC fallo al timbrar el CFDI:"), res['errors']),
                        'attachment': self._create_cfdi_attachment(invoice, base64.encodebytes(cfdi_str)),
                    }
                    invoice.with_context(no_new_invoice=True).message_post(
                        body=_("El PAC fallo al timbrar el CFDI: %s" % res['errors']))
                    raise UserError(_("El PAC fallo al timbrar el CFDI:%s"%(res['errors'])))
                    #continue
            
            addenda = invoice.partner_id.mx_cfdi_addenda or invoice.partner_id.commercial_partner_id.mx_cfdi_addenda
            if addenda:
                if res['cfdi_encoding'] == 'base64':
                    res.update({
                        'cfdi_signed': base64.decodebytes(res['cfdi_signed']),
                        'cfdi_encoding': 'str',
                    })
                res['cfdi_signed'] = self._mx_cfdi_cfdi_append_addenda(invoice, res['cfdi_signed'], addenda)
            print(res)
            if 'cfdi_encoding' in res:
                if res['cfdi_encoding'] == 'str':
                    res.update({
                        'cfdi_signed': base64.encodebytes(res['cfdi_signed']),
                        'cfdi_encoding': 'base64',
                    })
            else:
                if res['cfdi_encoding'] == 'str':
                    res.update({
                        'cfdi_signed': base64.encodebytes(res['cfdi_signed']),
                        'cfdi_encoding': 'base64',
                    })
            

            # == Create the attachment ==
            cfdi_attachment = self._create_cfdi_attachment(invoice, res['cfdi_signed'])
            edi_result[invoice] = {'attachment': cfdi_attachment}

            # == Chatter ==
            invoice.with_context(no_new_invoice=True).message_post(
                body=_("El CFDI fue creado satisfactoriamente y firmado por el SAT."),
                attachment_ids=cfdi_attachment.ids,
            )
        return edi_result

    def _cancel_invoice_edi(self, invoices, test_mode=False):
        # OVERRIDE
        edi_result = super()._cancel_invoice_edi(invoices, test_mode=test_mode)
        if self.code != 'cfdi_4_0':
            return edi_result

        for invoice in invoices:

            # == Check the configuration ==
            errors = self._mx_cfdi_check_configuration(invoice)
            if errors:
                edi_result[invoice] = {'error': self._mx_cfdi_format_error_message(_("Configuración invalida:"), errors)}
                continue

            # == Call the web-service ==
            if test_mode:
                res = {'success': True}
            else:
                pac_name = invoice.company_id.mx_cfdi_pac

                credentials = getattr(self, '_mx_cfdi_get_%s_credentials' % pac_name)(invoice)
                if credentials.get('errors'):
                    edi_result[invoice] = {'error': self._mx_cfdi_format_error_message(_("Error de autenticación con el PAC:"), credentials['errors'])}
                    continue

                signed_edi = invoice._get_mx_cfdi_signed_edi_document()
                if signed_edi:
                    cfdi_data = base64.decodebytes(signed_edi.attachment_id[-1].with_context(bin_size=False).datas)
                    print(cfdi_data)    
                res = getattr(self, '_mx_cfdi_%s_cancel_invoice' % pac_name)(invoice, credentials, cfdi_data)
                if res.get('errors'):
                    edi_result[invoice] = {'error': self._mx_cfdi_format_error_message(_("El PAC fallo al cancelar el CFDI:"), res['errors'])}
                    continue

            edi_result[invoice] = res

            # == Chatter ==
            invoice.with_context(no_new_invoice=True).message_post(
                body=_("El CFDI ha sido cancelado correctamente."),
                subtype_xmlid='account.mt_invoice_validated',
            )

        return edi_result

    def _post_payment_edi(self, payments, test_mode=False):
        # OVERRIDE
        self.ensure_one()
        edi_result = super()._post_payment_edi(payments, test_mode=test_mode)

        if self.code != 'cfdi_4_0':
            return edi_result

        for move in payments:

            # == Check the configuration ==
            errors = self._mx_cfdi_check_configuration(move)
            if errors:
                edi_result[move] = {
                    'error': self._mx_cfdi_format_error_message(_("Configuración invalida:"), errors),
                }
                continue

            # == Generate the CFDI ==
            res = self._mx_cfdi_export_payment_cfdi(move)
            if res.get('errors'):
                edi_result[move] = {
                    'error': self._mx_cfdi_format_error_message(_("Error durante la generación del CFDI:"), res['errors']),
                }
                continue
            cfdi_str = res['cfdi_str']

            # == Call the web-service ==
            if test_mode:
                res['cfdi_signed'] = res['cfdi_str']
                res['cfdi_encoding'] = 'str'
            else:
                pac_name = move.company_id.mx_cfdi_pac

                credentials = getattr(self, '_mx_cfdi_get_%s_credentials' % pac_name)(move)
                if credentials.get('errors'):
                    edi_result[move] = {
                        'error': self._mx_cfdi_format_error_message(_("Error de autenticación con el PAC:"), credentials['errors']),
                        'attachment': self._create_payment_cfdi_attachment(move, base64.encodebytes(cfdi_str)),
                    }
                    continue

                res = getattr(self, '_mx_cfdi_%s_sign_payment' % pac_name)(move, credentials, res['cfdi_str'])
                if res.get('errors'):
                    edi_result[move] = {
                        'error': self._mx_cfdi_format_error_message(_("El PAC fallo al timbrar el CFDI:"), res['errors']),
                        'attachment': self._create_payment_cfdi_attachment(move, base64.encodebytes(cfdi_str)),
                    }
                    continue

            # == Create the attachment ==
            cfdi_signed = res['cfdi_signed'] if res['cfdi_encoding'] == 'base64' else base64.encodebytes(res['cfdi_signed'])
            cfdi_attachment = self._create_payment_cfdi_attachment(move, cfdi_signed)
            edi_result[move] = {'attachment': cfdi_attachment}

            # == Chatter ==
            message = _("El CFDI ha sido timbrado correctamente.")
            move.message_post(body=message, attachment_ids=cfdi_attachment.ids)
            if move.payment_id:
                move.payment_id.message_post(body=message, attachment_ids=cfdi_attachment.ids)

        return edi_result

    def _cancel_payment_edi(self, moves, test_mode=False):
        # OVERRIDE
        edi_result = super()._cancel_payment_edi(moves, test_mode=test_mode)
        if self.code != 'cfdi_4_0':
            return edi_result

        for move in moves:

            # == Check the configuration ==
            errors = self._mx_cfdi_check_configuration(move)
            if errors:
                edi_result[move] = {'error': self._mx_cfdi_format_error_message(_("Configuración invalida:"), errors)}
                continue

            # == Call the web-service ==
            if test_mode:
                res = {'success': True}
            else:
                pac_name = move.company_id.mx_cfdi_pac

                credentials = getattr(self, '_mx_cfdi_get_%s_credentials' % pac_name)(move)
                if credentials.get('errors'):
                    edi_result[move] = {'error': self._mx_cfdi_format_error_message(_("Error en autenticación con el PAC:"), credentials['errors'])}
                    continue

                signed_edi = move._get_mx_cfdi_signed_edi_document()
                if signed_edi:
                    cfdi_data = base64.decodebytes(signed_edi.attachment_id.with_context(bin_size=False).datas)
                res = getattr(self, '_mx_cfdi_%s_cancel_payment' % pac_name)(move, credentials, cfdi_data)
                if res.get('errors'):
                    edi_result[move] = {'error': self._mx_cfdi_format_error_message(_("El PAC fallo al cancelar el CFDI:"), res['errors'])}
                    continue

            edi_result[move] = res

            # == Chatter ==
            message = _("El CFDI se ha cancelado de forma exitosa.")
            move.message_post(body=message)
            if move.payment_id:
                move.payment_id.message_post(body=message)

        return edi_result

    def _create_cfdi_attachment(self, invoice, data):
        for edi_format in invoice.journal_id.edi_format_ids:
            print(edi_format.name)
            if edi_format.name == 'CFDI (4.0)':
                cfdi_filename = ('%s-%s-Factura-4.0.xml' % (invoice.journal_id.code, invoice.payment_reference)).replace('/', '')
            elif edi_format.name == 'CFDI (3.3)':
                cfdi_filename = ('%s-%s-Factura-3.3.xml' % (invoice.journal_id.code, invoice.payment_reference)).replace('/', '')
        
        print("************************************* attachment move **********************************")
        return self.env['ir.attachment'].create({
            'name': cfdi_filename,
            'res_id': invoice.id,
            'res_model': invoice._name,
            'type': 'binary',
            'datas': data,
            'mimetype': 'application/xml',
            'description': _('Factura %s.') % invoice.name,
        })

    def _mx_cfdi_export_payment_cfdi(self, move):
        ''' Create the CFDI attachment for the journal entry passed as parameter being a payment used to pay some
        invoices.

        :param move:    An account.move record.
        :return:        A dictionary with one of the following key:
        * cfdi_str:     A string of the unsigned cfdi of the invoice.
        * error:        An error if the cfdi was not successfuly generated.
        '''
        print("*********************** MX CFDI 4.0 payment ***********************")
        invoice_vals_list = []
        # *************************** variables para descripción de impuestos en pagos *************************************************#
        totalamt0 = 0.0#
        totalbase0 = 0.0#
        totalamt8 = 0.0#
        totalbase8 = 0.0#
        totalamt16 = 0.0#
        totalbase16 = 0.0#
        totalretiva = 0.0
        totalretisr = 0.0
        totalretieps = 0.0
        totalbaseivaexento = 0.0
        # ******************************************************************************************************************************#
        objimp = '02'
        print("******************************* move %s"%move)
        for partial, amount, invoice_line in move._get_reconciled_invoices_partials():
            #print("******************************* partial %s, amount %s, inovice_line %s"%partial, amount, invoice_line)
            invoice = invoice_line.move_id

            if not invoice.mx_cfdi_cfdi_request:
                continue

            amt16 = 0.0
            base16 = 0.0
            amt0 = 0.0
            base0 = 0.0
            amt8 = 0.0
            base8 = 0.0
            iva16 = False

            for line in invoice.invoice_line_ids:
                if line.product_id:
                    objimp = line.product_id.objeto_impuesto
                    if line.product_id.objeto_impuesto == '02':
                        break
            for amountbg in invoice.amount_by_group:
                if '16%' in str(amountbg):
                    amt16 = float(amountbg[1])
                    base16 = float(amountbg[2])
                    iva16 = True
                    totalamt16 += float(amountbg[1])
                    totalbase16 += float(amountbg[2])
                    print(amt16)
                    print(base16)
                    print(amountbg)

                if '0%' in str(amountbg):
                    totalamt0 += float(amountbg[1])
                    totalbase0 += float(amountbg[2])

                if '8%' in str(amountbg):
                    totalamt8 += float(amountbg[1])
                    totalbase8 += float(amountbg[2])

                if 'RET IVA' in str(amountbg).upper():
                    totalretiva += float(amountbg[1])

                if 'RET ISR' in str(amountbg).upper():
                    totalretisr += float(amountbg[1])

                if 'IEPS' in str(amountbg).upper():
                    totalretieps += float(amountbg[1])

                if 'EXENTO' in str(amountbg).upper():
                    totalbaseivaexento += float(amountbg[2])

            
            invoice_vals_list.append({
                'invoice': invoice,
                'objeto_impuesto': objimp,
                'amount16': amt16,
                'base16': base16,
                'iva16': iva16,
                'amount0': amt0,
                'base0': base0,
                'amount8': amt8,
                'base8': base8,
                'exchange_rate': round(invoice.amount_total / abs(invoice.amount_total_signed), 6),#'exchange_rate': invoice.amount_total / abs(invoice.amount_total_signed),
                'payment_policy': invoice.mx_cfdi_payment_policy,
                'number_of_payments': len(invoice._get_reconciled_payments()) + len(invoice._get_reconciled_statement_lines()),
                'amount_paid': amount,
                **self._mx_cfdi_get_serie_and_folio(invoice),
            })

        mxn_currency = self.env["res.currency"].search([('name', '=', 'MXN')], limit=1)
        if move.currency_id == mxn_currency:
            rate_payment_curr_mxn = None
        elif move.currency_id == invoice.currency_id:
            rate_payment_curr_mxn = None
        else:
            rate_payment_curr_mxn = move.currency_id._convert(1.0, mxn_currency, move.company_id, move.date, round=False)

        payment_method_code = move.mx_cfdi_payment_method_id.code
        is_payment_code_emitter_ok = payment_method_code in ('02', '03', '04', '05', '06', '28', '29', '99')
        is_payment_code_receiver_ok = payment_method_code in ('02', '03', '04', '05', '28', '29', '99')
        is_payment_code_bank_ok = payment_method_code in ('02', '03', '04', '28', '29', '99')

        partner_bank = move.partner_bank_id.bank_id
        if partner_bank.country and partner_bank.country.code != 'MX':
            partner_bank_vat = 'XEXX010101000'
        else:  # if no partner_bank (e.g. cash payment), partner_bank_vat is not set.
            partner_bank_vat = partner_bank.mx_cfdi_vat

        payment_account_ord = re.sub(r'\s+', '', move.partner_bank_id.acc_number or '') or None
        payment_account_receiver = re.sub(r'\s+', '', move.journal_id.bank_account_id.acc_number or '') or None

        receivable_lines = move.line_ids.filtered(lambda line: line.account_internal_type == 'receivable')
        currencies = receivable_lines.mapped('currency_id')
        amount = abs(sum(receivable_lines.mapped('amount_currency')) if len(currencies) == 1 else sum(receivable_lines.mapped('balance')))

        cfdi_values = {
            **self._mx_cfdi_get_common_cfdi_values(move),
            'totalamt16': totalamt16,
            'totalbase16': totalbase16,
            'totalamt0': totalamt0,
            'totalbase0': totalbase0,
            'totalamt8': totalamt8,
            'totalbase8': totalbase8,
            'totalretiva': totalretiva,
            'totalretisr': totalretisr,
            'totalretieps': totalretieps,
            'totalbaseivaexento': totalbaseivaexento,
            'objimp': objimp,
            'invoice_vals_list': invoice_vals_list,
            'currency': currencies[0] if len(currencies) == 1 else move.currency_id,
            'amount': amount,
            'rate_payment_curr_mxn': rate_payment_curr_mxn,
            'emitter_vat_ord': is_payment_code_emitter_ok and partner_bank_vat,
            'bank_vat_ord': is_payment_code_bank_ok and partner_bank.name,
            'payment_account_ord': is_payment_code_emitter_ok and payment_account_ord,
            'receiver_vat_ord': is_payment_code_receiver_ok and move.journal_id.bank_account_id.bank_id.mx_cfdi_vat,
            'payment_account_receiver': is_payment_code_receiver_ok and payment_account_receiver,
        }
        
        partner = move.company_id.partner_id.commercial_partner_id
        now = datetime.now()
        current_date = now.strftime('%Y-%m-%dT%H:%M:%S')
            # northwest area
        if partner.state_id.code == 'BCN':
            tz = timezone('America/Tijuana')
            # Southeast area
        elif partner.state_id.code == 'ROO':
            tz = timezone('America/Cancun')
            # Pacific area
        elif partner.state_id.code in ('BCS', 'CHH', 'SIN', 'NAY'):
            tz = timezone('America/Chihuahua')
            now = (datetime.now() - timedelta(hours=7))
            current_date = now.strftime('%Y-%m-%dT%H:%M:%S')
            # Sonora
        elif partner.state_id.code in ('SON',):
            tz = timezone('America/Hermosillo')
            # By default, takes the central area timezone
        else:
            tz = timezone('America/Mexico_City')
            now = (datetime.now() - timedelta(hours=6))
            current_date = now.strftime('%Y-%m-%dT%H:%M:%S')

        print("*************************************** current date payment mx cfdi 4 %s"%current_date)
        cfdi_values['mx_cfdi_post_time'] = current_date#datetime.now(tz)
        cfdi_values['cfdi_date'] = current_date#datetime.now(tz)
        
        cfdi_payment_datetime = datetime.combine(fields.Datetime.from_string(move.date), datetime.strptime('12:00:00', '%H:%M:%S').time())
        cfdi_values['cfdi_payment_date'] = cfdi_payment_datetime.strftime('%Y-%m-%dT%H:%M:%S')

        if cfdi_values['customer'].country_id.mx_cfdi_code != 'MEX':
            cfdi_values['customer_fiscal_residence'] = cfdi_values['customer'].country_id.mx_cfdi_code
        else:
            cfdi_values['customer_fiscal_residence'] = None

        print("***************** Payment ***************************")
        print(move.payment_id)
        print(move.payment_id.edi_document_ids)
        print(move.edi_document_ids)
        edi_document_ids = move.edi_document_ids
        if move.payment_id:
            if move.payment_id.edi_document_ids:
                edi_document_ids = move.payment_id.edi_document_ids

        for edi_format in edi_document_ids:
            print("Account edi format mx cfdi 4 %s"%edi_format.edi_format_id.name)
            if edi_format.edi_format_id.name == 'CFDI (4.0)':
                cfdi = self.env.ref('mx_cfdi_4.payment20')._render(cfdi_values)
            elif edi_format.edi_format_id.name == 'CFDI (3.3)':
                cfdi = self.env.ref('mx_cfdi_4.payment20')._render(cfdi_values)
            print("************************* cfdi *********************")
            print(cfdi)
            #raise UserError(_(cfdi))

        decoded_cfdi_values = move._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        cfdi_cadena_crypted = cfdi_values['certificate'].sudo().get_encrypted_cadena(decoded_cfdi_values['cadena'])
        decoded_cfdi_values['cfdi_node'].attrib['Sello'] = cfdi_cadena_crypted

        return {
            'cfdi_str': etree.tostring(decoded_cfdi_values['cfdi_node'], pretty_print=True, xml_declaration=True, encoding='UTF-8'),
        }

    def _create_payment_cfdi_attachment(self, move, datas):
        cfdi_filename = False
        for edi_format in move.journal_id.edi_format_ids:
            if edi_format.name == 'CFDI (4.0)':
                cfdi_filename = ('%s.xml' % (move.name)).replace('/', '')
            elif edi_format.name == 'CFDI (3.3)':
                cfdi_filename = ('%s.xml' % (move.name)).replace('/', '')
        if not cfdi_filename:
            edi_document_ids = move.edi_document_ids
            if move.payment_id:
                if move.payment_id.edi_document_ids:
                    edi_document_ids = move.payment_id.edi_document_ids
            for edi_format in edi_document_ids:
                if edi_format.edi_format_id.name == 'CFDI (4.0)':
                    cfdi_filename = ('%s.xml' % (move.name)).replace('/', '')
                elif edi_format.edi_format_id.name == 'CFDI (3.3)':
                    cfdi_filename = ('%s.xml' % (move.name)).replace('/', '')
        print("************************************* attachment payment **********************************")
        return self.env['ir.attachment'].create({
                'name': cfdi_filename,
                'res_id': move.id,
                'res_model': move._name,
                'type': 'binary',
                'datas': datas,
                'mimetype': 'application/xml',
                'description': _('Complemento de pago %s.') % move.name,
            })

    # -------------------------------------------------------------------------
    # CFDI Generation: Invoices
    # -------------------------------------------------------------------------

    def _mx_cfdi_get_invoice_line_cfdi_values(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====

        cfdi_values['price_unit_wo_discount'] = line.price_unit * (1 - (line.discount / 100.0))
        cfdi_values['total_wo_discount'] = round(line.price_unit * line.quantity, invoice.currency_id.decimal_places)#invoice.currency_id.round(line.price_unit * line.quantity)
        print("**************************** total wo discount ************************************")
        print(invoice.currency_id.round(line.price_unit * line.quantity))
        print(cfdi_values['total_wo_discount'])
        print("***********************************************************************************")
        cfdi_values['discount_amount'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
        #if line.product_id.mx_cfdi_tariff_fraction_id:
        #    if line.product_id.mx_cfdi_tariff_fraction_id.code == '9801000100' and cfdi_values['discount_amount'] == 0:
        #        cfdi_values['discount_amount'] = round(line.price_unit * line.quantity, invoice.currency_id.decimal_places)
        
        cfdi_values['price_subtotal_unit'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity)
        
        # ==== Taxes ====

        tax_details = line.tax_ids.compute_all(
            cfdi_values['price_unit_wo_discount'],
            currency=line.currency_id,
            quantity=line.quantity,
            product=line.product_id,
            partner=line.partner_id,
            is_refund=invoice.move_type in ('out_refund', 'in_refund'),
        )

        cfdi_values['tax_details'] = {}
        for tax_res in tax_details['taxes']:
            tax = self.env['account.tax'].browse(tax_res['id'])

            if tax.l10n_mx_tax_type == 'Exento':
                continue

            tax_rep_field = 'invoice_repartition_line_ids' if invoice.move_type == 'out_invoice' else 'refund_repartition_line_ids'
            tags = tax[tax_rep_field].tag_ids
            tax_name = {'ISR': '001', 'IVA': '002', 'IEPS': '003'}.get(tags.name) if len(tags) == 1 else None

            precision = invoice.currency_id.decimal_places#self.env['decimal.precision'].precision_get('Product Price')
            print("*********************** tax res *******************")
            print(round(tax_res['amount'], precision))
            print(tax_res['base']*(tax.amount/100))
            print(round(tax_res['base']*(tax.amount/100), precision))
            tax_res['amount'] = round(tax_res['base']*(tax.amount/100), precision)
            print("***************************************************")
             
            cfdi_values['tax_details'].setdefault(tax, {
                'tax': tax,
                'base': tax_res['base'],
                'tax_type': tax.l10n_mx_tax_type,
                'tax_amount': tax.amount / 100.0,
                'tax_name': tax_name,
                'total': 0.0,
            })

            cfdi_values['tax_details'][tax]['total'] += tax_res['amount']

        cfdi_values['tax_details'] = list(cfdi_values['tax_details'].values())
        cfdi_values['tax_details_transferred'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] >= 0.0]
        cfdi_values['tax_details_withholding'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] < 0.0]

        

        return cfdi_values

    def _round_up(n, number, decimals=2):
        multiplier = 10 ** decimals
        return math.ceil(number * multiplier) / multiplier


    def _mx_cfdi_get_invoice_cfdi_values(self, invoice):
        ''' Doesn't check if the config is correct so you need to call _mx_cfdi_check_config first.

        :param invoice:
        :return:
        '''

        cfdi_values = {
            **self._mx_cfdi_get_common_cfdi_values(invoice),
            'document_type': 'I' if invoice.move_type == 'out_invoice' else 'E',
            'currency_name': invoice.currency_id.name,
            'payment_method_code': (invoice.mx_cfdi_payment_method_id.code or '').replace('NA', '99'),
            'payment_policy': invoice.mx_cfdi_payment_policy,
        }
        
        partner = invoice.company_id.partner_id.commercial_partner_id
        current_date= datetime.now()
            # northwest area
        if partner.state_id.code == 'BCN':
            tz = timezone('America/Tijuana')
            # Southeast area
        elif partner.state_id.code == 'ROO':
            tz = timezone('America/Cancun')
            # Pacific area
        elif partner.state_id.code in ('BCS', 'CHH', 'SIN', 'NAY'):
            tz = timezone('America/Chihuahua')
            now = (datetime.now() - timedelta(hours=7))
            current_date = now.strftime('%Y-%m-%dT%H:%M:%S')
            # Sonora
        elif partner.state_id.code in ('SON',):
            tz = timezone('America/Hermosillo')
            # By default, takes the central area timezone
        else:
            tz = timezone('America/Mexico_City')
            now = (datetime.now() - timedelta(hours=6))
            current_date = now.strftime('%Y-%m-%dT%H:%M:%S')
            #current_date=  str(datetime.strptime(now, '%Y-%m-%dT%H:%M:%S'))#.strftime('%Y-%m-%dT%H:%M:%S')

        print("************************* current date mx cfdi 4 %s"%current_date)

        cfdi_values['mx_cfdi_post_time'] = current_date
        #cfdi_values['mx_cfdi_post_time'] = cfdi_values['mx_cfdi_post_time'].strftime('%Y-%m-%dT%H:%M:%S')
        cfdi_values['cfdi_date'] = current_date#cfdi_values['mx_cfdi_post_time'].strftime('%Y-%m-%dT%H:%M:%S')
        # ==== Invoice Values ====

        invoice_lines = invoice.invoice_line_ids.filtered(lambda inv: not inv.display_type)

        if invoice.currency_id == invoice.company_currency_id:
            cfdi_values['currency_conversion_rate'] = None
        else:
            sign = 1 if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
            total_amount_currency = sign * invoice.amount_total
            total_balance = invoice.amount_total_signed
            try:
                cfdi_values['currency_conversion_rate'] = total_balance / total_amount_currency
            except:
                cfdi_values['currency_conversion_rate'] = 1
                
        if invoice.partner_bank_id:
            digits = [s for s in invoice.partner_bank_id.acc_number if s.isdigit()]
            acc_4number = ''.join(digits)[-4:]
            cfdi_values['account_4num'] = acc_4number if len(acc_4number) == 4 else None
        else:
            cfdi_values['account_4num'] = None

        if cfdi_values['customer'].country_id.mx_cfdi_code != 'MEX' and cfdi_values['customer_rfc'] not in ('XEXX010101000', 'XAXX010101000'):
            cfdi_values['customer_fiscal_residence'] = cfdi_values['customer'].country_id.mx_cfdi_code
        else:
            cfdi_values['customer_fiscal_residence'] = None

        # ==== Invoice lines ====

        cfdi_values['invoice_line_values'] = []
        for line in invoice_lines:
            cfdi_values['invoice_line_values'].append(self._mx_cfdi_get_invoice_line_cfdi_values(invoice, line))
        #raise UserError(_(cfdi_values))
        # ==== Totals ====

        cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_discount'] for vals in cfdi_values['invoice_line_values'])#, 2) +.01
        print("******************************** total amount untaxed wo discount 4.0 ***************************************")
        print(cfdi_values['total_amount_untaxed_wo_discount'])
        # Lineas de cambio para koncepto #
        # if not float(cfdi_values['total_amount_untaxed_wo_discount'].is_integer()):
        #     d = decimal.Decimal(str(cfdi_values['total_amount_untaxed_wo_discount']))
        #     decimals = abs(d.as_tuple().exponent)
        #     print(decimals)
        #     if decimals > 2: 
        #         if int(str(cfdi_values['total_amount_untaxed_wo_discount'])[-1]) > 4:
        #             #cfdi_values['total_amount_untaxed_wo_discount'] = round(cfdi_values['total_amount_untaxed_wo_discount'], 2)

        #             cfdi_values['total_amount_untaxed_wo_discount'] = self._round_up(cfdi_values['total_amount_untaxed_wo_discount'])
            
        #     #cfdi_values['total_amount_untaxed_wo_discount'] = round(cfdi_values['total_amount_untaxed_wo_discount'], 2)
        # #raise UserError(_('No'))
        # print("*********************************************************************************************************")
        cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])
        #raise UserError(_(cfdi_values))
        # ==== Taxes ====

        cfdi_values['tax_details_transferred'] = {}
        cfdi_values['tax_details_withholding'] = {}
        for vals in cfdi_values['invoice_line_values']:
            for tax_res in vals['tax_details_transferred']:
                cfdi_values['tax_details_transferred'].setdefault(tax_res['tax'], {
                    'tax': tax_res['tax'],
                    'tax_type': tax_res['tax_type'],
                    'tax_amount': tax_res['tax_amount'],
                    'tax_name': tax_res['tax_name'],
                    'total': 0.0,
                    'base': 0.0
                })
                cfdi_values['tax_details_transferred'][tax_res['tax']]['total'] += tax_res['total']
                cfdi_values['tax_details_transferred'][tax_res['tax']]['base'] += tax_res['base']#+= tax_res['base']
                print("********************* base %s, total transferred %s **************"%(tax_res['base'],tax_res['total']))
            for tax_res in vals['tax_details_withholding']:
                cfdi_values['tax_details_withholding'].setdefault(tax_res['tax'], {
                    'tax': tax_res['tax'],
                    'tax_type': tax_res['tax_type'],
                    'tax_amount': tax_res['tax_amount'],
                    'tax_name': tax_res['tax_name'],
                    'total': 0.0,
                })
                cfdi_values['tax_details_withholding'][tax_res['tax']]['total'] += tax_res['total']
        #raise UserError(_(cfdi_values))
        cfdi_values['tax_details_transferred'] = list(cfdi_values['tax_details_transferred'].values())
        cfdi_values['tax_details_withholding'] = list(cfdi_values['tax_details_withholding'].values())
        cfdi_values['total_tax_details_transferred'] = sum(vals['total'] for vals in cfdi_values['tax_details_transferred'])
        cfdi_values['total_tax_details_withholding'] = sum(vals['total'] for vals in cfdi_values['tax_details_withholding'])
        print("***************************** cfdi values mx cfdi v4 *******************************")
        print(cfdi_values)

        # External Trade
        customer = cfdi_values['customer']
        try:
            if invoice.mx_cfdi_external_trade:
                mxn = self.env["res.currency"].search([('name', '=', 'MXN')], limit=1)
                usd = self.env["res.currency"].search([('name', '=', 'USD')], limit=1)
                print(mxn)
                print(usd)
                if customer.country_id in self.env.ref('base.europe').country_ids:
                    cfdi_values['ext_trade_num_exp'] = invoice.company_id.mx_cfdi_num_exporter
                else:
                    cfdi_values['ext_trade_num_exp'] = None

                cfdi_values['ext_trade_rate_usd_mxn'] = usd._convert(1.0, mxn, invoice.company_id, invoice.date)
                
                invoice_lines_gb_products = {}
                for line_vals in cfdi_values['invoice_line_values']:
                    invoice_lines_gb_products.setdefault(line_vals['line'].product_id, [])
                    invoice_lines_gb_products[line_vals['line'].product_id].append(line_vals)

                ext_trade_total_price_subtotal_usd = 0.0
                ext_trade_goods_details = []
                for product, line_vals_list in invoice_lines_gb_products.items():
                    price_unit_usd = invoice.currency_id._convert(
                        sum(line_vals['line'].mx_cfdi_price_unit_umt for line_vals in line_vals_list),
                        usd,
                        invoice.company_id,
                        invoice.date,
                    )

                    line_total_usd = invoice.currency_id._convert(
                        sum(line_vals['total_wo_discount'] for line_vals in line_vals_list),
                        usd,
                        invoice.company_id,
                        invoice.date,
                    )
                    ext_trade_total_price_subtotal_usd += line_total_usd

                    ext_trade_goods_details.append({
                        'product': product,
                        'quantity_aduana': sum(line_vals['line'].mx_cfdi_qty_umt for line_vals in line_vals_list),
                        'price_unit_usd': price_unit_usd,
                        'line_total_usd': line_total_usd,
                    })

                # Override 'customer_fiscal_residence' in case of external trade.
                if customer.country_id.mx_cfdi_code != 'MEX':
                    customer_fiscal_residence = customer.country_id.mx_cfdi_code
                else:
                    customer_fiscal_residence = None

                cfdi_values.update({
                    'ext_trade_goods_details': ext_trade_goods_details,
                    'ext_trade_total_price_subtotal_usd': ext_trade_total_price_subtotal_usd,
                    'ext_trade_delivery_partner': self.env['res.partner'].browse(invoice._get_invoice_delivery_partner_id()),
                    'ext_trade_customer_reg_trib': customer.mx_cfdi_curp,

                    'customer_fiscal_residence': customer_fiscal_residence,
                })
        except:
            pass
            
        return cfdi_values