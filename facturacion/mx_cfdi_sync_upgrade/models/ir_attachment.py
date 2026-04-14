
import base64
from itertools import groupby
import re
import logging
from datetime import datetime
from dateutil.relativedelta import relativedelta
from io import BytesIO
import requests
from pytz import timezone

from lxml import etree
from lxml.objectify import fromstring
from suds.client import Client

from odoo import _, api, fields, models, tools
from odoo.tools.xml_utils import _check_with_xsd
from odoo.tools import DEFAULT_SERVER_TIME_FORMAT
from odoo.tools import float_round
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_repr


#BOM_UTF8U = BOM_UTF8.decode('UTF-8')

CFDI_SAT_QR_STATE = {
    'No Encontrado': 'not_found',
    'Cancelado': 'cancelled',
    'Vigente': 'valid',
}

_logger = logging.getLogger(__name__)

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    
    mx_cfdi_sat_status = fields.Selection(
        selection=[
            ('none', 'Estado no Definido'),
            ('undefined', 'No Sincronizado Aun'),
            ('not_found', 'No Encontrado'),
            ('cancelled', 'Cancelado'),
            ('valid', 'Válido'),
        ],
        string='Estado SAT',
        help='Refers to the status of the invoice inside the SAT system.',
        readonly=True,
        copy=False,
        required=True,
        track_visibility='onchange',
        default='undefined')

    def mx_cfdi_update_sat_status(self):
        '''Synchronize both systems: Odoo & SAT to make sure the invoice is valid.
        '''
        url = 'https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl'
        headers = {'SOAPAction': 'http://tempuri.org/IConsultaCFDIService/Consulta', 'Content-Type': 'text/xml; charset=utf-8'}
        template = """<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope xmlns:ns0="http://tempuri.org/" xmlns:ns1="http://schemas.xmlsoap.org/soap/envelope/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">
   <SOAP-ENV:Header/>
   <ns1:Body>
      <ns0:Consulta>
         <ns0:expresionImpresa>${data}</ns0:expresionImpresa>
      </ns0:Consulta>
   </ns1:Body>
</SOAP-ENV:Envelope>"""
        namespace = {'a': 'http://schemas.datacontract.org/2004/07/Sat.Cfdi.Negocio.ConsultaCfdi.Servicio'}
        for inv in self:
            rfc_company = inv.company_id.partner_id.vat
            print('*************************** Type *************************')
            print(inv.cfdi_type)
            print('*************************** RFC compa}ny *************************')
            print(rfc_company)
            if inv.cfdi_type in ['SI','SE','SP','SN','ST']:
                supplier_rfc = inv.rfc_tercero
                customer_rfc = rfc_company
            elif inv.cfdi_type in ['I','E','P','N','T']:
                supplier_rfc = rfc_company
                customer_rfc = inv.rfc_tercero

            total = float_repr(inv.cfdi_total,
                               precision_digits=inv.company_id.currency_id.decimal_places)

            uuid = inv.cfdi_uuid
            print('*************************** UUID *************************')
            params = '?re=%s&amp;rr=%s&amp;tt=%s&amp;id=%s' % (
                tools.html_escape(tools.html_escape(supplier_rfc or '')),
                tools.html_escape(tools.html_escape(customer_rfc or '')),
                total or 0.0, uuid or '')
            print('*************************** params *************************')
            print(params)
            soap_env = template.format(data=params)
            try:
                soap_xml = requests.post(url, data=soap_env, headers=headers)
                response = fromstring(soap_xml.text)
                status = response.xpath(
                    '//a:Estado', namespaces=namespace)
                print('*************************** soap *************************')
                print(soap_xml)
                print('*************************** response *************************')
                print(response)
                print('*************************** status *************************')
                print(status)
            except Exception as e:
                #inv.mx_cfdi_log_error(str(e))
                print('*************************** Exception *************************')
                print(e)
                continue
            inv.mx_cfdi_sat_status = CFDI_SAT_QR_STATE.get(
                status[0] if status else '', 'none')


class IrAttachmentSat(models.TransientModel):
    _name = 'ir.attachment.sat'
    _description = 'Actualizar estatus del sat'

    def mx_cfdi_update_sat_status(self):
        '''Synchronize both systems: Odoo & SAT to make sure the invoice is valid.
        '''
        url = 'https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl'
        headers = {'SOAPAction': 'http://tempuri.org/IConsultaCFDIService/Consulta', 'Content-Type': 'text/xml; charset=utf-8'}
        template = """<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope xmlns:ns0="http://tempuri.org/" xmlns:ns1="http://schemas.xmlsoap.org/soap/envelope/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">
   <SOAP-ENV:Header/>
   <ns1:Body>
      <ns0:Consulta>
         <ns0:expresionImpresa>${data}</ns0:expresionImpresa>
      </ns0:Consulta>
   </ns1:Body>
</SOAP-ENV:Envelope>"""
        namespace = {'a': 'http://schemas.datacontract.org/2004/07/Sat.Cfdi.Negocio.ConsultaCfdi.Servicio'}
        ctx = self._context.copy()
        active_ids = ctx.get('active_ids')
        model = ctx.get('active_model','')
        if model=='ir.attachment' and active_ids:
            attachments = self.env[model].browse(active_ids)
            for inv in attachments:
                rfc_company = inv.company_id.partner_id.vat
                print('*************************** Type *************************')
                print(inv.cfdi_type)
                print('*************************** RFC compa}ny *************************')
                print(rfc_company)
                if inv.cfdi_type in ['SI','SE','SP','SN','ST']:
                    supplier_rfc = inv.rfc_tercero
                    customer_rfc = rfc_company
                elif inv.cfdi_type in ['I','E','P','N','T']:
                    supplier_rfc = rfc_company
                    customer_rfc = inv.rfc_tercero

                total = float_repr(inv.cfdi_total,
                                   precision_digits=inv.company_id.currency_id.decimal_places)

                uuid = inv.cfdi_uuid
                print('*************************** UUID *************************')
                params = '?re=%s&amp;rr=%s&amp;tt=%s&amp;id=%s' % (
                    tools.html_escape(tools.html_escape(supplier_rfc or '')),
                    tools.html_escape(tools.html_escape(customer_rfc or '')),
                    total or 0.0, uuid or '')
                print('*************************** params *************************')
                print(params)
                soap_env = template.format(data=params)
                try:
                    soap_xml = requests.post(url, data=soap_env, headers=headers)
                    response = fromstring(soap_xml.text)
                    status = response.xpath(
                        '//a:Estado', namespaces=namespace)
                    print('*************************** soap *************************')
                    print(soap_xml)
                    print('*************************** response *************************')
                    print(response)
                    print('*************************** status *************************')
                    print(status)
                except Exception as e:
                    #inv.mx_cfdi_log_error(str(e))
                    print('*************************** Exception *************************')
                    print(e)
                    continue
                inv.mx_cfdi_sat_status = CFDI_SAT_QR_STATE.get(
                    status[0] if status else '', 'none')