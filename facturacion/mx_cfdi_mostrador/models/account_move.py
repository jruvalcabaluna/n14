
import base64
import re

from lxml import etree
from io import BytesIO
from datetime import datetime

from odoo import api, models, fields, _
from odoo.exceptions import UserError
from odoo.tools.xml_utils import _check_with_xsd

class AccountMove(models.Model):
    _inherit = 'account.move'

    mostrador = fields.Boolean('Mostrador')
    mostrador_name = fields.Char('Nombre mostrador', default='Mostrador')

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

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
                eformat = 'CFDI (3.3)'


        if eformat == 'CFDI (4.0)':
            cfdi = self.env.ref('mx_cfdi_mostrador.cfdiv4_mostrador')._render(cfdi_values)
        elif eformat == 'CFDI (3.3)':
            cfdi = self.env.ref('mx_cfdi_mostrador.cfdiv33_mostrador')._render(cfdi_values)
        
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
            xsd_attachment = self.env.ref('mx_cfdi.xsd_cached_cfdv33_xsd', False)
        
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