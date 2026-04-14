
# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools.float_utils import float_repr

import base64
import requests
import string, random

from lxml import etree
from lxml.objectify import fromstring
from pytz import timezone
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

CFDI_XSLT_CADENA = 'mx_cfdi_carta_porte_40_30/data/4.0/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD = 'mx_cfdi_4/data/xslt/4.0/cadenaoriginal_TFD_1_1.xslt'

CFDI_XSLT_CADENA_3 = 'mx_cfdi/data/3.3/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD_3 = 'mx_cfdi/data/xslt/3.3/cadenaoriginal_TFD_1_1.xslt'

class AccountMove(models.Model):
    _inherit = 'account.move'

    # Campos nuevos Carta Porte 3.0 #

    # Cabecera (Sección Carta Porte) #
    idccp = fields.Char(string="IdCCP", compute="_get_idccp", store=True)
    regimen_aduanero = fields.Many2one('regimen.aduanero', string="Regimen Aduanero")
    registro_istmo = fields.Boolean(string='Registro ISTMO')
    ubicacion_polo_origen = fields.Many2one('registro.istmo', string="Ubicación origen")
    ubicacion_polo_destino = fields.Many2one('registro.istmo', string="Ubicación destino")


    # Pedimento #

    tipo_documento = fields.Many2one('documentacion.aduanera', string="Tipo de documento")
    num_pedimento = fields.Char(string="Numero de pedimento")
    ident_docaduanero = fields.Char(string="Folio documento aduanero")
    rfc_impo = fields.Many2one('res.partner', string="Importador de los bienes")

    # Autotransporte #
    # - Identificación Vehicular - #

    peso_brutovehicular = fields.Float(string='Peso bruto vehicular', required=True)

    # Maritimo #

    puntal = fields.Float(string="Puntal")
    permiso_tempnavegacion = fields.Char(string="Permiso temporal de navegacion")

    # Aereo #

    peso_total = fields.Float(required=True)
    logistic = fields.Boolean('Logistica', help='Inversa/Recolección/Devolución')

    @api.depends('use_cp')
    def _get_idccp(self):
        for rec in self:
            print("******************* idccp %s"%rec.idccp)
            print("******************* idccp bool %s"%bool(rec.idccp))
            if not bool(rec.idccp):
                idccp = 'CCC'
                idccp += ''.join(random.choice(string.digits) for _ in range(5))#string.ascii_uppercase + string.ascii_lowercase + 
                idccp += '-'+''.join(random.choice(string.digits) for _ in range(4))#string.ascii_uppercase + string.ascii_lowercase + 
                idccp += '-'+''.join(random.choice(string.digits) for _ in range(4))#string.ascii_uppercase + string.ascii_lowercase + 
                idccp += '-'+''.join(random.choice(string.digits) for _ in range(4))#string.ascii_uppercase + string.ascii_lowercase + 
                idccp += '-'+''.join(random.choice(string.digits) for _ in range(12))#string.ascii_uppercase + string.ascii_lowercase + 
                rec.idccp = idccp

    @api.onchange('use_cp')
    def onchange_idccp(self):
        for rec in self:
            rec._get_idccp()

    @api.onchange('numlic')
    def onchange_numlic(self):
        for rec in self:
            if rec.numlic:
                if len(rec.numlic) < 6:
                    raise UserError(_('Atención el folio de licencia debe contener al menos 6 caracteres'))

    # --------------------------------- Flotilla ---------------------------------- #

    vehicle_id = fields.Many2one('fleet.vehicle','Vehiculo')

    @api.onchange('vehicle_id')
    def onchange_vehicle(self):
        for rec in self:
            # Configuración vehicular #
            if rec.vehicle_id.permsct:
                rec.permsct = rec.vehicle_id.permsct.id
            if rec.vehicle_id.numpermsct:
                rec.numpermsct = rec.vehicle_id.numpermsct          
            if rec.vehicle_id.cvehicular:
                rec.cvehicular = rec.vehicle_id.cvehicular.id
            # Seguro #      
            if rec.vehicle_id.aseguradora:
                rec.aseguradora = rec.vehicle_id.aseguradora        
            if rec.vehicle_id.poliza_seguro:
                rec.poliza_seguro = rec.vehicle_id.poliza_seguro
            # Remolques #
            if rec.vehicle_id.remolque_ids:
                rec.remolque_ids = rec.vehicle_id.remolque_ids
            # Operador #    
            if rec.vehicle_id.license_plate:
                rec.placavm = rec.vehicle_id.license_plate
            if rec.vehicle_id.model_year:
                rec.amvm = rec.vehicle_id.model_year
            if rec.vehicle_id.driver_id:
                rec.operator_id = rec.vehicle_id.driver_id.id
            if rec.vehicle_id.future_driver_id:
                rec.numlic = rec.vehicle_id.future_driver_id.name
            if rec.vehicle_id.tipofigura:
                rec.tipofigura = rec.vehicle_id.tipofigura
            if rec.vehicle_id.parte:
                rec.parte = rec.vehicle_id.parte
                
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
                try:
                    cfdi_data = base64.decodebytes(signed_edi.attachment_id.with_context(bin_size=False).datas)
                except Exception as e:
                    print("*************************** error en adjuntos *************************")
                    print(e)
                    cfdi_data = base64.decodebytes(signed_edi.attachment_id[-1].with_context(bin_size=False).datas)

        # Nothing to decode.
        if not cfdi_data:
            print("********************** Nada que decodificar ************************")
            return {}

        cfdi_node = fromstring(cfdi_data)
        
        tfd_node = get_node(
            cfdi_node,
            'tfd:TimbreFiscalDigital[1]',
            {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'},
        )

        cfdi_3_3_edi = self.env.ref('mx_cfdi_4.edi_cfdi_4_0')
        cfdi_v = ''
        try:
            for formato in self.edi_document_ids:
                print("**************************** formato ****************************")
                print(formato.edi_format_id.name)
                cfdi_v = formato.edi_format_id.name

        except:
            pass

        try:
            print("******************tfd_node******************")
            print(tfd_node.get('UUID'))
        except:
            pass

        try:
            for formato in self.journal_id.edi_format_ids:
                print("**************************** formato ****************************")
                print(formato.name)
                cfdi_v = formato.edi_format_id.name
        except:
            pass
            
        if cfdi_v == 'CFDI (3.3)':
            print("********************************** 3.3 ******************************")
            cadena = get_cadena(cfdi_node, CFDI_XSLT_CADENA)
        else:
            print("********************************** 4.0 ***************************")
            cadena = get_cadena(cfdi_node, CFDI_XSLT_CADENA)
        print(f"******************************* cadena {cadena} xslt {CFDI_XSLT_CADENA}*******************************")
        
        #curr_rate = round(1/self.move_id.tc, 6)
        vals = {
            #'curr_rate': curr_rate,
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
            'cadena': cadena,#get_cadena(cfdi_node, CFDI_XSLT_CADENA),
            'certificate_number': cfdi_node.get('noCertificado', cfdi_node.get('NoCertificado')),
            'certificate_sat_number': tfd_node is not None and tfd_node.get('NoCertificadoSAT'),
            'expedition': cfdi_node.get('LugarExpedicion'),
            'fiscal_regime': cfdi_node.Emisor.get('RegimenFiscal', ''),
            'emission_date_str': cfdi_node.get('fecha', cfdi_node.get('Fecha', '')).replace('T', ' '),
            'stamp_date': tfd_node is not None and tfd_node.get('FechaTimbrado', '').replace('T', ' '),
        }
        print(f" * vals * {vals}")
        try:
            if self.need_external_trade:
                external_trade_node = get_node(
                    cfdi_node,
                    'cce20:ComercioExterior[1]',
                    {'cce20': 'http://www.sat.gob.mx/ComercioExterior20'},
                ) or {}

                vals.update({
                    'ext_trade_node': external_trade_node,
                    'ext_trade_certificate_key': external_trade_node.get('ClaveDePedimento', ''),
                    'ext_trade_certificate_source': external_trade_node.get('CertificadoOrigen', '').replace('0', 'No').replace('1', 'Si'),
                    'ext_trade_nb_certificate_origin': external_trade_node.get('CertificadoOrigen', ''),
                    'ext_trade_certificate_origin': external_trade_node.get('NumCertificadoOrigen', ''),
                    'ext_trade_operation_type': external_trade_node.get('TipoOperacion', '').replace('2', 'Exportación'),
                    'ext_trade_subdivision': external_trade_node.get('Subdivision', ''),
                    'ext_trade_nb_reliable_exporter': external_trade_node.get('NumeroExportadorConfiable', ''),
                    'ext_trade_incoterm': external_trade_node.get('Incoterm', ''),
                    'ext_trade_rate_usd': external_trade_node.get('TipoCambioUSD', ''),
                    'ext_trade_total_usd': external_trade_node.get('TotalUSD', ''),
                })
        except:
            pass
        return vals