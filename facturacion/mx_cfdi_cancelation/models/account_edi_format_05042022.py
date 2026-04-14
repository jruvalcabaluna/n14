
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

_logger = logging.getLogger(__name__)


CFDI_XSLT_CADENA = 'mx_cfdi/data/3.3/cadenaoriginal.xslt'

# class AccountEdiCancelation(models.TransientModel):
#     _name = 'account.edi.cancelation'
#     _description = 'Cancelación'

#     motivo_cancelacion = fields.Selection([
#         ('01','Comprobante emitido con errores con relación'),
#         ('02','Comprobante emitido con errores sin relación'),
#         ('03','No se llevó a cabo la operación'),
#         ('04','Operación nominativa relacionada con una factura global')],string='Motivo de cancelación')
#     mx_cfdi_uuid_replacement = fields.Char('UUID que sustituye')
#     move_id = fields.Many2one('account.move', string='Factura')

#     def action_cancel(self):
#         if not self.motivo_cancelacion:
#             raise UserError(_('!Atención\nSe debe poner el motivo de cancelación'))
#         print("*********** Factura **************")
#         print(self.move_id.name)
#         print(self.motivo_cancelacion)
#         self.move_id.sudo().write({'motivo_cancelacion': self.motivo_cancelacion})
#         return self.move_id.sudo().button_cancel_posted_moves()

class AccountMove(models.Model):
    _inherit = 'account.move'

    motivo_cancelacion = fields.Selection([
        ('01','01 - Comprobante emitido con errores con relación'),
        ('02','02 - Comprobante emitido con errores sin relación'),
        ('03','03 - No se llevó a cabo la operación'),
        ('04','04 - Operación nominativa relacionada con una factura global')],string='Motivo de cancelación')
    mx_cfdi_uuid_replacement = fields.Char('UUID que sustituye')

    # def button_cancelation(self):
    #     cancel_wizard = self.env['account.edi.cancelation'].sudo().create({'move_id': self.id})
        
    #     return {
    #             'view_type': 'form',
    #             'view_mode': 'form',
    #             'res_model': 'account.edi.cancelation',
    #             'res_id': cancel_wizard.id,
    #             'type': 'ir.actions.act_window',
    #             'target': 'new',
    #         }
    def button_cancel_posted_moves(self):
        if not self.motivo_cancelacion and self.move_type in ['out_invoice','out_refund']:
            raise UserError(_('Para cancelar primero se debe poner el motivo de cancelación'))
        return super().button_cancel_posted_moves()

    def _mx_cfdi_decode_cfdi(self, cfdi_data=None):
        ''' Helper to extract relevant data from the CFDI to be used, for example, when printing the invoice.
        :param cfdi_data:   The optional cfdi data.
        :return:            A python dictionary.
        '''
        self.ensure_one()

        def get_node(cfdi_node, attribute, namespaces):
            if hasattr(cfdi_node, 'Complemento'):
                node = cfdi_node.Complemento.xpath(attribute, namespaces=namespaces)
                return node[0] if node else None
            else:
                return None

        def get_cadena(cfdi_node, template):
            if cfdi_node is None:
                return None
            cadena_root = etree.parse(tools.file_open(template))
            return str(etree.XSLT(cadena_root)(cfdi_node))

        # Find a signed cfdi.
        if not cfdi_data:
            signed_edi = self._get_mx_cfdi_signed_edi_document()
            if signed_edi:
                cfdi_data = base64.decodebytes(signed_edi.attachment_id.with_context(bin_size=False).datas)

        # Nothing to decode.
        if not cfdi_data:
            return {}

        cfdi_node = fromstring(cfdi_data)
        tfd_node = get_node(
            cfdi_node,
            'tfd:TimbreFiscalDigital[1]',
            {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'},
        )

        return {
            'uuid': ({} if tfd_node is None else tfd_node).get('UUID'),
            'supplier_rfc': cfdi_node.Emisor.get('Rfc', cfdi_node.Emisor.get('rfc')),
            'customer_rfc': cfdi_node.Receptor.get('Rfc', cfdi_node.Receptor.get('rfc')),
            'amount_total': cfdi_node.get('Total', cfdi_node.get('total')),
            'cfdi_node': cfdi_node,
            'usage': cfdi_node.Receptor.get('UsoCFDI'),
            'payment_method': cfdi_node.get('formaDePago', cfdi_node.get('MetodoPago')),
            'bank_account': cfdi_node.get('NumCtaPago'),
            'sello': cfdi_node.get('sello', cfdi_node.get('Sello', 'No identificado')),
            'sello_sat': tfd_node is not None and tfd_node.get('selloSAT', tfd_node.get('SelloSAT', 'No identificado')),
            'cadena': get_cadena(cfdi_node, CFDI_XSLT_CADENA),
            'certificate_number': cfdi_node.get('noCertificado', cfdi_node.get('NoCertificado')),
            'certificate_sat_number': tfd_node is not None and tfd_node.get('NoCertificadoSAT'),
            'expedition': cfdi_node.get('LugarExpedicion'),
            'fiscal_regime': cfdi_node.Emisor.get('RegimenFiscal', ''),
            'emission_date_str': cfdi_node.get('fecha', cfdi_node.get('Fecha', '')).replace('T', ' '),
            'stamp_date': tfd_node is not None and tfd_node.get('FechaTimbrado', '').replace('T', ' '),
            'motivo_cancelacion': self.motivo_cancelacion,
            'mx_cfdi_uuid_replacement': self.mx_cfdi_uuid_replacement,
        }

    def button_cancel_cfdi(self):
        for record in self:
            edi = self.env['account.edi.format']
            cfdi_infos = {
                'uuid': record.mx_cfdi_cfdi_uuid,
                'supplier_rfc': record.company_id.partner_id.vat,
                'motivo_cancelacion': record.motivo_cancelacion,
                'mx_cfdi_uuid_replacement': record.mx_cfdi_uuid_replacement,
            }
            pac_info = edi._mx_cfdi_get_sw_credentials(record)
            edi._mx_cfdi_sw_cancel_cfdi(record, pac_info, cfdi_infos)

class AccountPayment(models.Model):
    _inherit = 'account.payment'    

    motivo_cancelacion = fields.Selection([
        ('01','01 - Comprobante emitido con errores con relación'),
        ('02','02 - Comprobante emitido con errores sin relación'),
        ('03','03 - No se llevó a cabo la operación'),
        ('04','04 - Operación nominativa relacionada con una factura global')],string='Motivo de cancelación')
    mx_cfdi_uuid_replacement = fields.Char('UUID que sustituye')

    # def action_draft(self):
    #     if not self.motivo_cancelacion and self.payment_type == 'inbound':
    #         raise UserError(_('Para cancelar primero se debe poner el motivo de cancelación'))

    #     return super().action_draft()

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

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

        # Retrieve a valid token
        credentials.update(self._mx_cfdi_get_sw_token(credentials))

        return credentials

    def _mx_cfdi_sw_call(self, url, headers, payload=None):
        print("************* URL *********************************"+str(url))
        print("************* HEADER *********************************"+str(headers))
        print("************* PAYLOAD *********************************"+str(payload))
        try:
            response = requests.post(url, data=payload, headers=headers,
                                     verify=True, timeout=20)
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

    def _mx_cfdi_sw_sign(self, move, credentials, cfdi):
        print(credentials)
        cfdi_b64 = base64.encodebytes(cfdi).decode('UTF-8')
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
            return {
                'cfdi_signed': cfdi_signed.encode('UTF-8'),
                'cfdi_encoding': 'base64',
            }
        else:
            code = response_json.get('message')
            msg = response_json.get('messageDetail')
            errors = []
            if code:
                errors.append(_("Code : %s") % code)
            if msg:
                errors.append(_("Message : %s") % msg)
            return {'errors': errors}

    def _mx_cfdi_sw_cancel(self, move, credentials, cfdi):
        print(credentials)
        headers = {
            'Authorization': "bearer " + credentials['token'],
            'Content-Type': "application/json"
        }
        certificates = move.company_id.mx_cfdi_certificate_ids
        certificate = certificates.sudo().get_valid_certificate()

        cfdi_infos = move._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        #print(cfdi_infos)
        #print(cfdi_infos['motivo_cancelacion'])
        try:
            if cfdi_infos['mx_cfdi_uuid_replacement']:
                payload = json.dumps({
                    'uuid': cfdi_infos['uuid'],
                    'password': certificate.password,
                    'rfc': cfdi_infos['supplier_rfc'],
                    'motivo': cfdi_infos['motivo_cancelacion'],
                    'mx_cfdi_uuid_replacement': cfdi_infos['mx_cfdi_uuid_replacement'],
                    'b64Cer': certificate.content.decode('UTF-8'),
                    'b64Key': certificate.key.decode('UTF-8'),
                })
            else:
                payload = json.dumps({
                    'uuid': cfdi_infos['uuid'],
                    'password': certificate.password,
                    'rfc': cfdi_infos['supplier_rfc'],
                    'motivo': cfdi_infos['motivo_cancelacion'],
                    'b64Cer': certificate.content.decode('UTF-8'),
                    'b64Key': certificate.key.decode('UTF-8'),
                })
        except Exception as e:
            if move.mx_cfdi_uuid_replacement:
                payload = json.dumps({
                    'uuid': cfdi_infos['uuid'],
                    'password': certificate.password,
                    'rfc': cfdi_infos['supplier_rfc'],
                    'motivo': move.motivo_cancelacion,
                    'mx_cfdi_uuid_replacement': move.mx_cfdi_uuid_replacement,
                    'b64Cer': certificate.content.decode('UTF-8'),
                    'b64Key': certificate.key.decode('UTF-8'),
                })
            else:
                payload = json.dumps({
                    'uuid': cfdi_infos['uuid'],
                    'password': certificate.password,
                    'rfc': cfdi_infos['supplier_rfc'],
                    'motivo': move.motivo_cancelacion,
                    'b64Cer': certificate.content.decode('UTF-8'),
                    'b64Key': certificate.key.decode('UTF-8'),
                })


        print(credentials)
        print(headers)
        print(payload)
        response_json = self._mx_cfdi_sw_call(credentials['cancel_url'], headers, payload=payload.encode('UTF-8'))
        print(response_json)
        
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

    def _mx_cfdi_sw_cancel_cfdi(self, move, credentials, cfdi_infos):
        print(credentials)
        headers = {
            'Authorization': "bearer " + credentials['token'],
            'Content-Type': "application/json"
        }
        certificates = move.company_id.mx_cfdi_certificate_ids
        certificate = certificates.sudo().get_valid_certificate()

        #cfdi_infos = move._mx_cfdi_decode_cfdi(cfdi_data=cfdi)
        print(cfdi_infos)
        print(cfdi_infos['motivo_cancelacion'])
        if cfdi_infos['mx_cfdi_uuid_replacement']:
            payload = json.dumps({
                'uuid': cfdi_infos['uuid'],
                'password': certificate.password,
                'rfc': cfdi_infos['supplier_rfc'],
                'motivo': cfdi_infos['motivo_cancelacion'],
                'mx_cfdi_uuid_replacement': cfdi_infos['mx_cfdi_uuid_replacement'],
                'b64Cer': certificate.content.decode('UTF-8'),
                'b64Key': certificate.key.decode('UTF-8'),
            })
        else:
            payload = json.dumps({
                'uuid': cfdi_infos['uuid'],
                'password': certificate.password,
                'rfc': cfdi_infos['supplier_rfc'],
                'motivo': cfdi_infos['motivo_cancelacion'],
                'b64Cer': certificate.content.decode('UTF-8'),
                'b64Key': certificate.key.decode('UTF-8'),
            })

        print(credentials)
        print(headers)
        print(payload)
        response_json = self._mx_cfdi_sw_call(credentials['cancel_url'], headers, payload=payload.encode('UTF-8'))
        print(response_json)
        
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

    def _mx_cfdi_solfact_cancel(self, move, credentials, cfdi):
        uuids = [move.mx_cfdi_cfdi_uuid+'|'+move.motivo_cancelacion]
        certificates = move.company_id.mx_cfdi_certificate_ids
        certificate = certificates.sudo().get_valid_certificate()
        cer_pem = certificate.get_pem_cer(certificate.content)
        key_pem = certificate.get_pem_key(certificate.key, certificate.password)
        key_password = certificate.password
        motivo = move.motivo_cancelacion
        print(uuids)
        print(motivo)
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