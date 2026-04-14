# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools.float_utils import float_repr

import base64
import requests

from lxml import etree
from lxml.objectify import fromstring
from pytz import timezone
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta

CFDI_XSLT_CADENA = 'mx_cfdi_4/data/4.0/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD = 'mx_cfdi_4/data/xslt/4.0/cadenaoriginal_TFD_1_1.xslt'

CFDI_XSLT_CADENA_3 = 'mx_cfdi/data/3.3/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD_3 = 'mx_cfdi/data/xslt/3.3/cadenaoriginal_TFD_1_1.xslt'

class AccountAccount(models.Model):
    _inherit = 'account.account'

    active = fields.Boolean('Activo', default=True)

class AccountMove(models.Model):
    _inherit = 'account.move'

    # Cambios para la generación del cfdi 4.0#
    #          Campos comprobante            #
    exportacion = fields.Selection([
        ('01', 'No aplica'),
        ('02', 'Definitiva'),
        ('03', 'Temporal')], string="Exportación", required=True, default='01')
    confirmacion_pac = fields.Char(string="Confirmación PAC")

    #          Campos información global     #
    factura_global = fields.Boolean('Factura global')
    periodo_global = fields.Selection([
        ('01', 'Diario'),
        ('02', 'Semanal'),
        ('03', 'Quincenal'),
        ('04', 'Mensual'),
        ('05', 'Bimestral')], string="Periodicidad")
    mes_global = fields.Selection([
        ('01', 'Enero'),
        ('02', 'Febrero'),
        ('03', 'Marzo'),
        ('04', 'Abril'),
        ('05', 'Mayo'),
        ('06', 'Junio'),
        ('07', 'Julio'),
        ('08', 'Agosto'),
        ('09', 'Septiembre'),
        ('10', 'Octubre'),
        ('11', 'Noviembre'),
        ('12', 'Diciembre'),
        ('13', 'Enero-Febrero'),
        ('14', 'Marzo-Abril'),
        ('15', 'Mayo-Junio'),
        ('16', 'Julio-Agosto'),
        ('17', 'Septiembre-Octubre'),
        ('18', 'Noviembre-Diciembre')])
    anio_global = fields.Integer('Año', default=2021)
    mx_cfdi_usage = fields.Selection(
        selection=[
        ('G01', 'Adquisición de mercancías.'),
        ('G02', 'Devoluciones, descuentos o bonificaciones.'),
        ('G03', 'Gastos en general.'),
        ('I01', 'Construcciones.'),
        ('I02', 'Mobiliario y equipo de oficina por inversiones.'),
        ('I03', 'Equipo de transporte.'),
        ('I04', 'Equipo de computo y accesorios.'),
        ('I05', 'Dados, troqueles, moldes, matrices y herramental.'),
        ('I06', 'Comunicaciones telefónicas.'),
        ('I07', 'Comunicaciones satelitales.'),
        ('I08', 'Otra maquinaria y equipo.'),
        ('D01', 'Honorarios médicos, dentales y gastos hospitalarios.'),
        ('D02', 'Gastos médicos por incapacidad o discapacidad.'),
        ('D03', 'Gastos funerales.'),
        ('D04', 'Donativos.'),
        ('D05', 'Intereses reales efectivamente pagados por créditos hipotecarios (casa habitación).'),
        ('D06', 'Aportaciones voluntarias al SAR.'),
        ('D07', 'Primas por seguros de gastos médicos.'),
        ('D08', 'Gastos de transportación escolar obligatoria.'),
        ('D09', 'Depósitos en cuentas para el ahorro, primas que tengan como base planes de pensiones.'),
        ('D10', 'Pagos por servicios educativos (colegiaturas).'),
        ('S01', 'Sin efectos fiscales.  '),
        ('CP01', 'Pagos'),
        ('CN01', 'Nómina'),
        ('P01', 'Por definir')],
        string="Uso de CFDI",
        default='G03',
        help="Usado en el CFDI 4.0 para expresar el codigo del uso que le dara el receptor a el CFDI. Este dato "
             "es definido por el cliente.\nNota: No es motivo de cancelación si el uso no es el que le daran al cfdi.")

    def _mx_cfdi_decode_cfdi(self, cfdi_data=None):
        ''' Helper to extract relevant data from the CFDI to be used, for example, when printing the invoice.
        :param cfdi_data:   The optional cfdi data.
        :return:            A python dictionary.
        '''
        self.ensure_one()
        if self.move_type in ['in_invoice','in_refund','in_receipt']:
            return {}
        if self.state == 'draft':
            return {}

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
        print("******************************* cadena *******************************")
        print(cadena)

        vals = {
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
        try:
            if self.need_external_trade:
                external_trade_node = get_node(
                    cfdi_node,
                    'cce11:ComercioExterior[1]',
                    {'cce11': 'http://www.sat.gob.mx/ComercioExterior11'},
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

    def action_compute_cfdi_values(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        for move in self:
            cfdi_infos = move._mx_cfdi_decode_cfdi()
            print(cfdi_infos)
            move.mx_cfdi_cfdi_uuid = cfdi_infos.get('uuid')
            move.mx_cfdi_cfdi_supplier_rfc = cfdi_infos.get('supplier_rfc')
            move.mx_cfdi_cfdi_customer_rfc = cfdi_infos.get('customer_rfc')
            move.mx_cfdi_cfdi_amount = cfdi_infos.get('amount_total')

    def _get_mx_cfdi_signed_edi_document(self):
        self.ensure_one()

        cfdi_3_3_edi = self.env.ref('mx_cfdi.edi_cfdi_3_3')
        cfdi_4_4_edi = self.env.ref('mx_cfdi_4.edi_cfdi_4_0')
        return self.edi_document_ids.filtered(lambda document: document.edi_format_id in [cfdi_3_3_edi, cfdi_4_4_edi] and document.attachment_id)

    @api.onchange('partner_id')
    def onchange_partner_4(self):
        if self.partner_id.property_account_position_id:
            if self.partner_id.property_account_position_id.code == '616':
                self.mx_cfdi_usage = 'S01'

class AccountPayment(models.Model):
    _inherit = 'account.payment'


    def _get_tax_detail(self):
        # ********* variables para descripción de impuestos en pagos *****************#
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
        # ******************************************#
        for invoice in self.reconciled_invoice_ids:

            objimp = '02'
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

        return {
            'base16': totalbase16,
            'total16': totalamt16,
            'base0': totalbase0,
        }
