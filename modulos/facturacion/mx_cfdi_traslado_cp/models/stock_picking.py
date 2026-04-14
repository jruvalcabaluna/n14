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
# -*- coding: utf-8 -*-

import base64
from itertools import groupby
import re
import logging
import ssl
from datetime import datetime, date, timedelta
import datetime as dt
from dateutil.relativedelta import relativedelta
from io import BytesIO
import requests
from pytz import timezone
from werkzeug.urls import url_quote
from os.path import join

from xml.etree.ElementTree import fromstring as fs
from suds.client import Client
from lxml import etree, objectify
from lxml.objectify import fromstring

from odoo import _, api, fields, models, tools, SUPERUSER_ID
from odoo.tools.xml_utils import _check_with_xsd
from odoo.tools import DEFAULT_SERVER_TIME_FORMAT
from odoo.tools import float_round
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_repr

import random
import string

try:
    from OpenSSL import crypto
except ImportError:
    _logger.warning('OpenSSL library not found. If you plan to use mx_cfdi, please install the library from https://pypi.python.org/pypi/pyOpenSSL')


#CFDI_XSLT_CADENA = 'mx_cfdi_traslado_cp/data/cadenaoriginal.xslt'
#CFDI_XSLT_CADENA_TFD = 'mx_cfdi_traslado_cp/data/cadenaoriginal_TFD_1_1.xslt'
CFDI_XSLT_CADENA = 'mx_cfdi/data/3.3/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD = 'mx_cfdi/data/xslt/3.3/cadenaoriginal_TFD_1_1.xslt'
# Mapped from original SAT state to mx_cfdi_sat_status selection value
# https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl
CFDI_SAT_QR_STATE = {
    'No Encontrado': 'not_found',
    'Cancelado': 'cancelled',
    'Vigente': 'valid',
}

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

def str_to_datetime(dt_str, tz=timezone('America/Mexico_City')):
    return tz.localize(fields.Datetime.from_string(dt_str))

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    #################### Nodo carta porte #######################
    country_id = fields.Many2one('res.country', 'Pais origen/destino')
    serie = fields.Char('Serie')
    folio = fields.Char('Folio')
    mx_cfdi_amount = fields.Float('Monto', default=0.0)
    mx_cfdi_customer_rfc = fields.Char()
    mx_cfdi_supplier_rfc = fields.Char()

    #################### Nodo ubicaciones ########################
    ubicacion_ids = fields.One2many('translado.ubicaciones','move_id',string="Ubicaciones")

    ##################### Nodo autotransporte, Maritimo, Aereo, Ferroviario #####################
        ############### General ###############################
    permsct = fields.Many2one('permiso.sct','Permiso SCT')
    numpermsct = fields.Char('N° permiso SCT')
    
        ############### Identificacion vehicular ##############
    cvehicular = fields.Many2one('config.autoparte', 'Configuración vehicular')
    placavm = fields.Char('Placa vm')
    amvm = fields.Integer('Año modelo vm')
    
        ############### Maritimo ###############################
    tipoemb = fields.Selection([
        ('B01','Abastecedor'),
        ('B02','Barcaza'),
        ('B03','Granelero'),
        ('B04','Porta Contenedor'),
        ('B05','Draga'),
        ('B06','Pesquero'),
        ('B07','Carga General'),
        ('B08','Quimiqueros'),
        ('B09','Transbordadores'),
        ('B10','Carga RoRo'),
        ('B11','Investigación'),
        ('B12','Tanquero'),
        ('B13','Gasero'),
        ('B14','Remolcador'),
        ('B15','Extraordinaria especialización')],'Tipo embarcación')#TipoEmbarcacion
    matricula = fields.Char('Matricula')
    omi = fields.Char('Numero OMI')
    embyear = fields.Integer('Año embarcación')
    nomemb = fields.Char('Embarcación', help="Nombre de la embarcación")
    nacemb = fields.Many2one('res.country', string="Nacionalidad", help="Nacionalidad embarcación")
    arqueo = fields.Float('Unidad arqueo',help="Unidades de arqueo bruto")
    tipocarga = fields.Selection([
        ('CGS','Carga General Suelta'),
        ('CGC','Carga General Contenerizada'),
        ('GMN','Gran Mineral'),
        ('GAG','Granel Agrícola'),
        ('OFL','Otros Fluidos'),
        ('PYD','Petróleo y Derivados')], 'Tipo carga')
    itc = fields.Char('ITC',help="Número certificado ITC")
    eslora = fields.Float('Eslora')
    manga = fields.Float('Manga')
    calado = fields.Float('Calado')
    linanav = fields.Char('Linea naviera')
    an_name = fields.Char('Agente naviero',help="Nombre agente naviero")
    numautnav = fields.Many2one('auto.naviera', string="N° autorización", help='Número autorización naviero') 
    numviaje = fields.Char('N° viaje')
    numconemb = fields.Char('N° conocimiento',help="Número de conocimiento de embarque")
    contenedor_ids = fields.One2many('transporte.contenedor','move_id','Contenedor')
    
        ############### Aereo ###############################
    numguia = fields.Char('N° guia')
    lcontrato = fields.Char('Lugar contrato', help="Atributo opcional para registrar el lugar, entidad, región, localidad o análogo, donde se celebró el contrato para realizar el traslado de los bienes y/o mercancías.")
    codetrans = fields.Many2one('transportista.aereo','Codigo transportista')
    embarcador_id = fields.Many2one('res.partner', 'Embarcador')

        ############### Ferroviario ###############################
    tiposervicio = fields.Selection([
        ('TS01','Carros ferroviarios'),
        ('TS02','Carros ferroviarios intermodal'),
        ('TS03','Tren unitario de carros ferroviarios'),
        ('TS04','Tren unitario intermodal')], string="Tipo de servicio")
    tipotrafico = fields.Selection([
        ('TT01','Tráfico local'),
        ('TT02','Tráfico interlineal remitido'),
        ('TT03','Tráfico interlineal recibido'),
        ('TT04','Tráfico interlineal en tránsito')], string="Tipo de trafico")
    derecho_ids = fields.One2many('derechos.paso','move_id','Derecho de paso')
    carro_ids = fields.One2many('transporte.carro','move_id','Carro')

        ############### Seguros ##############
    aseguradora = fields.Char('Aseguradora')#AseguraRespCivil=""
    poliza_seguro = fields.Char('N° poliza')#PolizaRespCivil=""
    aseguradora_ma = fields.Char('Aseguradora MA')#AseguraMedAmbiente=""
    poliza_ma = fields.Char('N° poliza MA')#PolizaMedAmbiente=""
    aseguradora_carga = fields.Char('Aseguradora carga')#AseguraCarga=""
    poliza_carga = fields.Char('N° poliza carga')#PolizaCarga=""
    prima_seguro = fields.Float('Prima de seguro')#PrimaSeguro=""
        ############### Remolques ##############
    remolque_ids = fields.One2many('transporte.remolque','move_id','Remolques')


    #################### Nodo figura transporte ########################
    tf_ids = fields.One2many('tipo.figuras','move_id','Tipos de figura')
    operator_id = fields.Many2one('res.partner', string="Operador")

    ##################### Concepto #####################
    product_fleet_id = fields.Many2one('product.template', string="Servicio")
    fleet_name = fields.Char('Descripción')
    fleet_uom_id = fields.Many2one('uom.uom', string="Unidad")
    fleet_qty = fields.Float('Cantidad', default=0.0)
    fleet_price = fields.Float('Precio', default=0.0)

    
    cfdi_traslado = fields.Boolean('Carta porte')
    declared_value = fields.Float('Valor declarado (MN)')
    order_number = fields.Char('Número de orden')
    product_description = fields.Char('Descripción de la mercancia')
    traslado_date = fields.Date('Fecha de certificación')
    traslado_time = fields.Char('Hora de certificación')
    traslado_cert = fields.Char('Número de certificado')
    #traslado_uuid = fields.Char('Folio fiscal traslado')
    traslado_sat_cert = fields.Char('Número de certificado SAT')
    delivery_date = fields.Date('Fecha o plazo estimado de entrega')
    estimate_weight = fields.Char('Peso')
    estimate_meters = fields.Char('Metros cubicos')
    estimate_liters = fields.Char('Litros')
    dangerous_material = fields.Selection([('si','Si'),('no','No')],'Material o residuo peligroso')
    indemnization = fields.Float('Indemnización')
    traslado_comment = fields.Text('Observaciones')
    traslado_sequence_id = fields.Many2one('ir.sequence', string='Secuencia traslado')
    currency_id = fields.Many2one('res.currency', 'Moneda')

    ########### CFDI TRASLADO #############
    mx_cfdi_traslado_pac_status = fields.Selection(
        selection=[
            ('retry', 'Reintentar'),
            ('to_sign', 'Para Timbrar'),
            ('signed', 'Timbrada'),
            ('to_cancel', 'A Cancelar'),
            ('cancelled', 'Cancelada')
        ],
        string='Estado PAC',
        help='Refers to the status of the invoice inside the PAC.',
        readonly=True,
        copy=False)
    traslado_state = fields.Selection([
        ('draft','Borrador'),
        ('done','Realizado')], string="Estado", default="draft")
    mx_cfdi_traslado_uuid = fields.Char(string='Folio fiscal traslado', copy=False, readonly=True,
        help='Folio in electronic invoice, is returned by SAT when send to stamp.',
        compute='_compute_cfdi_values')
    mx_cfdi_traslado = fields.Binary(string='Contenido cfdi traslado', copy=False, readonly=True,
        help='The cfdi xml content encoded in base64.',
        compute='_compute_cfdi_values')
    mx_cfdi_traslado_name = fields.Char(string='Nombre CFDI traslado', copy=False, readonly=True,
        help='The attachment name of the CFDI.')
    mx_cfdi_traslado_journal_id = fields.Many2one('account.journal', string="Diario de traslado")
    
    mx_cfdi_uso_traslado = fields.Char(default='G01')
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte", default="01")
    transporte_internacional = fields.Selection([
        ('Si','Si'),
        ('No','No')], string="Internacional", default="No")
    departure_date = fields.Datetime(string="Fecha y hora de salida")
    in_out_merc = fields.Selection([('Entrada','Entrada'),('Salida','Salida')], string="Entrada o salida de mercancia")
    totaldist_rec = fields.Float(string="Total distancia recorrida", default=0.0)

    ########## MERCANCIAS ############
    peso_total = fields.Float('Peso neto total', default=0.0)
    total_merc = fields.Integer('Numero total de mercancias', default=0)
    pbruto_total = fields.Float('Peso bruto total', default=0)
    unidad_peso = fields.Many2one('product.unspsc.code',string='Unidad de peso')
    cargo_tasacion = fields.Float(string='Cargo por tasacion')
    comprobante = fields.Selection([
        ('I','Ingreso'),
        ('T','Traslado')], string="Tipo de comprobante", default="T")
    ptype = fields.Selection(related="picking_type_id.code", string='Tipo de transferencia')
    mx_cfdi_usage = fields.Selection(
        selection=[
            ('G01', 'Adquisición de mercancias.'),
            ('G02', 'Devoluciones, descuentos o bonificaciones.'),
            ('G03', 'Gastos en general.'),
            ('I01', 'Construcciones.'),
            ('I02', 'Mobiliario y equipo de oficina por inversiones.'),
            ('I03', 'Equipo de transporte.'),
            ('I04', 'Equpo de cómputo y accesorios.'),
            ('I05', 'Dados, troqueles, moldes, matrices y herramiental.'),
            ('I06', 'Comunicaciones telefónicas.'),
            ('I07', 'Comunicaciones satelitales.'),
            ('I08', 'Otra maquinaria y equipo.'),
            ('D01', 'Honorarios médicos, dentales y gastos hospitalarios.'),
            ('D02', 'Gastos médicos por incapacidad o discapacidad.'),
            ('D03', 'Gastos funerarios.'),
            ('D04', 'Donaciones.'),
            ('D05', 'Intereses reales efectivamente pagados por créditos hipotecarios (casa habitación).'),
            ('D06', 'Contribuciones voluntarias al SAR.'),
            ('D07', 'Primas por seguros de gastos médicos.'),
            ('D08', 'Gastos de transportación escolar obligatoria.'),
            ('D09', 'Depósitos en cuentas para el ahorro, primas que tengan como base planes de pensiones.'),
            ('D10', 'Pagos por servicios educativos (Colegiatura).'),
            ('P01', 'Por definir.'),
        ],
        string="Uso de CFDI",
        default='P01',
        help="Used in CFDI 3.3 to express the key to the usage that will gives the receiver to this invoice. This "
             "value is defined by the customer.\nNote: It is not cause for cancellation if the key set is not the usage "
             "that will give the receiver of the document.")
    
    # ==== Other fields ====
    mx_cfdi_payment_method_id = fields.Many2one('mx_cfdi.payment.method',
        string="Forma de pago",
        help="Indicates the way the invoice was/will be paid, where the options could be: "
             "Cash, Nominal Check, Credit Card, etc. Leave empty if unkown and the XML will show 'Unidentified'.",
        default=lambda self: self.env.ref('mx_cfdi.payment_method_otros', raise_if_not_found=False))

    mx_cfdi_payment_policy = fields.Selection(string='Metodo de pago',
        selection=[('PPD', 'PPD'), ('PUE', 'PUE')])

    invoice_date = fields.Date(string='Fecha de comprobante', default=fields.Date.today)

    mx_cfdi_post_time = fields.Datetime(
        string="Hora de publicación", readonly=True, copy=False,
        help="Keep empty to use the current México central time")

    # @api.onchange('move_ids_without_package')
    # def onchange_traslado_lines(self):
    #     for rec in self:
    #         peso_total = 0.0
    #         unidad_peso = False
    #         rec.total_merc = len(rec.move_ids_without_package)
    #         for line in rec.move_ids_without_package:
    #             peso_total += line.peso_neto
    #             unidad_peso = line.product_uom.unspsc_code_id.id

    #         rec.peso_total = peso_total
    #         rec.unidad_peso = unidad_peso

    @api.onchange('ubicacion_ids')
    def onchange_ubicacion(self):
        dist = 0.0
        for rec in self:
            for ubi in rec.ubicacion_ids:
                dist += ubi.dist_rec
        rec.totaldist_rec = dist    

    @api.onchange('move_ids_without_package')
    def onchange_mercancias(self):
        self.total_merc = len(self.move_ids_without_package)
        peso_total = 0
        unidad_peso = False
        for line in self.move_ids_without_package:
            peso_total += line.pesokg
            unidad_peso = line.product_uom.unspsc_code_id.id
        self.peso_total = peso_total
        self.unidad_peso = unidad_peso

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        self.currency_id = self.env['res.currency'].sudo().search([('name','=','MXN')]).id

    def _compute_cfdi_values(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        for move in self:
            cfdi_infos = move._mx_cfdi_decode_cfdi()

            move.mx_cfdi_traslado_uuid = cfdi_infos.get('uuid')
            move.mx_cfdi_supplier_rfc = cfdi_infos.get('supplier_rfc')
            move.mx_cfdi_customer_rfc = cfdi_infos.get('customer_rfc')
            move.mx_cfdi_amount = cfdi_infos.get('amount_total')

    @api.model
    def mx_cfdi_traslado_get_xml_etree(self, cfdi=None):
        '''Get an objectified tree representing the cfdi.
        If the cfdi is not specified, retrieve it from the attachment.

        :param cfdi: The cfdi as string
        :return: An objectified tree
        '''
        #TODO helper which is not of too much help and should be removed
        self.ensure_one()
        if cfdi is None and self.mx_cfdi_traslado:
            cfdi = base64.decodestring(self.mx_cfdi_traslado)

        print("*********** CFDI a regresar **************")
        print(cfdi)
        print("*********** CFDI a regresar fromstring **************")
        print(fromstring(cfdi))
        
        return fromstring(cfdi) if cfdi else None

    @api.onchange('cfdi_traslado')
    def onchange_cfdi_traslado(self):
        if not self.mx_cfdi_traslado_journal_id:
            traslado_journal_id = self.env['account.journal'].search([('name','=','CFDI Traslado')], order="id", limit=1)
            #sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
            #if sequence_id:
            #    self.traslado_sequence_id = sequence_id.id
            #else:

            
            if traslado_journal_id:
                self.mx_cfdi_traslado_journal_id =  traslado_journal_id.id
            else:
                traslado_journal_id = self.env['account.journal'].sudo().create({
                    'name': 'CFDI Traslado',
                    'code': 'CFDIT',
                    'type': 'general'})

                self.mx_cfdi_traslado_journal_id = traslado_journal_id.id

            fleet_id = self.env['product.template'].search([('is_fleet','=',True)])
            if not bool(fleet_id):
                categ_uom_id = self.env['uom.category'].search([('name','=','Servicio')])
                if not bool(categ_uom_id):
                    categ_uom_id = self.env['uom.category'].sudo().create({
                        'name': 'Servicio'
                        })
                uom_id = self.env['uom.uom'].search([('name','=','Servicio')])
                if not bool(uom_id):   
                    ucode_id = self.env['product.unspsc.code'].search([('code','=','E48')])
                    uom_id = self.env['uom.uom'].sudo().create({
                        'name': 'Servicio',
                        'category_id': categ_uom_id.id,
                        'unspsc_code_id': ucode_id.id
                        })
                code_id = self.env['product.unspsc.code'].search([('code','=','78141501')])
                fleet_id = self.env['product.template'].sudo().create({
                    'name': 'Flete',
                    'is_fleet': True,
                    'type': 'service',
                    'uom_id': uom_id.id,
                    'uom_po_id': uom_id.id,
                    'unspsc_code_id': code_id.id
                    })

            self.product_fleet_id = fleet_id.id
            self.fleet_uom_id = fleet_id.uom_id.id
            self.fleet_qty = 1.0
            self.fleet_price = 1.0
            self.fleet_name = fleet_id.name

    @api.onchange('product_fleet_id')
    def onchange_product_fleet_id(self):
        try:
            self.fleet_uom_id = self.product_fleet_id.uom_id.id
        except:
            pass

    @api.onchange('placavm')
    def onchange_placavm(self):
        try:
            if len(self.placavm) < 5 or len(self.placavm) > 7:
                raise UserError(_('Atención\nLa placa VM del apartado identificación vehicular debe tener un rango entre 5 y 7 caracteres'))
        except:
            pass
            
    def button_generate_cfdi_traslado(self):
        ori_ids = []
        des_ids = []
        for rec in self:
            ###################### Validaciones CFDI Traslado ####################
            rec.sudo().write({'mx_cfdi_customer_rfc': rec.partner_id.vat,'mx_cfdi_supplier_rfc': rec.company_id.partner_id.vat})
            if not rec.mx_cfdi_payment_method_id:
                raise UserError(_('Atención\n Se debe colocar la forma de pago del cfdi de traslado'))
            if not rec.mx_cfdi_usage:
                raise UserError(_('Atención\n Se debe colocar el uso del cfdi de traslado'))
            if not rec.mx_cfdi_payment_policy:
                raise UserError(_('Atención\n Se debe colocar el metodo de pago del cfdi de traslado'))
            ###################### Validaciones ubicacion ########################
            if rec.cfdi_traslado:
                for ubi in rec.ubicacion_ids:
                    if ubi.tipo_ubicacion == 'Origen':
                        if ubi.mx_cfdi_traslado_tipo_estacion == '01':
                            ori_ids.append(ubi.id)
                    elif ubi.tipo_ubicacion == 'Destino':
                        des_ids.append(ubi.id)

                ###################### Validaciones mercancias ########################
                if rec.peso_total == 0.0:
                    raise UserError(_('Atención\nEl peso total debe ser mayor a 0'))

                if not rec.unidad_peso:
                    raise UserError(_('Atención\nSe debe agregar la unidad de peso de la pestaña mercancias'))

                for line in rec.move_ids_without_package:
                    #if len(line.cantidad_ids) < 1:
                    #    raise UserError(_('Atención\nSe debe agregar la cantidad transportada de la mercancia'))

                    if len(line.guia_ids) > 0:
                        for guia in line.guia_ids:
                            if len(guia.name) < 10 or len(guia.name) > 30:
                                raise UserError(_('Atención\nEl numero de guia debe contener entre 10 y 30 digitos'))

                ####################  Validaciones autotransporte #####################
                if rec.tipo_transporte == '01':
                    if len(str(rec.amvm)) < 4 or len(str(rec.amvm)) > 4:
                        raise UserError(_('Atención\nEl año del modelo de la identificación vehicular debe ser de 4 digitos'))

                    if len(rec.poliza_seguro) < 3:
                        raise UserError(_('Atención\nEl numero de poliza debe contener al menos 3 caracteres'))

                    #if len(rec.remolque_ids) < 1:
                    #    raise UserError(_('Atención\nSe debe agregar al menos 1 remolque, en la seccion remolques del apartado autotransporte'))
                
                    #for remolque in rec.remolque_ids:
                    #    if len(remolque.name) < 5 or len(remolque.name) > 7:
                    #        raise UserError(_('Atención\nLa longitud de la placa del remolque debe ser entre 5 y 7 caracteres'))

                ####################  Validaciones maritimo ##################### 
                if rec.tipo_transporte == '02':
                    if len(rec.matricula) < 6:
                        raise UserError(_('Atención\nLa matricula debe contener un minimo de 6 caracteres'))
                    if len(rec.omi) < 10:
                        raise UserError(_('Atención\nEl numero omi debe contener un minimo de 10 caracteres'))
                    if rec.omi[:3] != 'IMO':
                        print(rec.omi[:3])
                        raise UserError(_('Atención\nEl numero omi debe comenzar con IMO seguido de 7 digitos'))
                    if len(rec.itc) < 3:
                        raise UserError(_('Atención\nEl numero itc debe contener un minimo de 3 caracteres'))

                    if len(rec.contenedor_ids) < 1:
                        raise UserError(_('Atención\nSe debe agregar al menos 1 contenedor'))

                    for contenedor in rec.contenedor_ids:
                        if len(contenedor.name) < 11 or len(contenedor.name) > 15:
                            raise UserError(_('Atención\nLa matricula del contenedor debe tener entre 11 y 15 caracteres'))  

                ####################  Validaciones aereo ##################### 
                if rec.tipo_transporte == '03':
                    if len(rec.numguia) < 12 or len(rec.numguia) > 15:
                        raise UserError(_('Atención\nEl numero de guia debe contener entre 12 y 15 caracteres'))

                ####################  Validaciones aereo ##################### 
                if rec.tipo_transporte == '04':
                    if len(rec.derecho_ids) < 1:
                        raise UserError(_('Atención\nSe debe agregar al menos 1 derecho de paso'))

                    if len(rec.carro_ids) < 1:
                        raise UserError(_('Atención\nSe debe agregar al menos 1 carro'))

                    for carro in rec.carro_ids:
                        if len(carro.contenedor_ids) < 1:
                            raise UserError(_('Atención\nSe debe agregar al menos 1 contenedor'))

                        if len(carro.matcarro) < 6 or len(carro.matcarro) > 15:
                            raise UserError(_('Atención\nEl numero de matricula debe contener entre 6 y 15 caracteres'))

                        if len(carro.guiacarro) < 1 or len(carro.guiacarro) > 15:
                            raise UserError(_('Atención\nEl numero de guia debe contener entre 1 y 15 caracteres'))


                ####################  Validaciones figuratransporte #####################     
                if len(rec.tf_ids) < 1:
                    raise UserError(_('Atención\nSe debe agregar al menos 1 figura transporte'))

            if rec.cfdi_traslado:
                if len(ori_ids) > 0 and rec.cfdi_traslado:
                    pass
                else:
                    raise UserError(_('Atención\nFalta la ubicación de origen'))

                if len(des_ids) > 0 and rec.cfdi_traslado:
                    pass
                else:
                    raise UserError(_('Atención\nFalta una ubicación de destino'))

        cfdi = self._mx_cfdi_traslado_retry()

        #for rec in self:
        #    if rec.mx_cfdi_traslado_pac_status == 'signed':
        #        rec.write({'traslado_state': 'done', 'state': 'posted'})

        return True

    
    def mx_cfdi_traslado_update_pac_status(self):
        '''Synchronize both systems: Odoo & PAC if the invoices need to be signed or cancelled.
        '''
        for record in self:
            if record.mx_cfdi_pac_status in ('to_sign', 'retry'):
                record._mx_cfdi_traslado_retry()
            elif record.mx_cfdi_pac_status == 'to_cancel':
                record._mx_cfdi_traslado_cancel()

    
    def _mx_cfdi_traslado_retry(self):
        '''Try to generate the cfdi attachment and then, sign it.
        '''
        #version = self.mx_cfdi_get_pac_version()
        aformat = self.env['account.edi.format']
        for inv in self:
            #sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
            #if sequence_id:
            #    sequence_id.next_by_id()#self.env['ir.sequence'].next_by_code(inv.mx_cfdi_traslado_journal_id.sequence_id.code)
            #else:

            cfdi_values = aformat._mx_cfdi_create_cfdi_traslado(inv)
            print("****************** cfdi_values 249 *************")
            print(cfdi_values)
            #raise UserError(_(cfdi_values))
            error = cfdi_values.pop('error', None)
            cfdi = cfdi_values.pop('cfdi_str', None)

            if 'errors' in cfdi_values:
                raise UserError(_(cfdi_values))
            print(cfdi)
            #raise UserError(_(cfdi))
            if error:
                # cfdi failed to be generated
                inv.mx_cfdi_traslado_pac_status = 'retry'
                #inv.message_post(body=error, subtype='account.mt_invoice_validated')
                continue
            # cfdi has been successfully generated
            inv.mx_cfdi_traslado_pac_status = 'to_sign'
            filename = ('%s-%s-Traslado-%s.xml' % (
                str(inv.name).split('/')[0]+'/'+str(inv.name).split('/')[1], str(inv.name).split('/')[-1], '3.3')).replace('/', '')#version.replace('.', '-')
            ctx = self.env.context.copy()
            ctx.pop('default_type', False)
            inv.mx_cfdi_traslado_name = filename

            attachment_id = self.env['ir.attachment'].with_context(ctx).create({
                'name': filename,
                'res_id': inv.id,
                'res_model': inv._name,
                'datas': base64.encodebytes(cfdi),
                #'datas_fname': filename,
                'description': 'Mexican invoice',
                })
            inv.message_post(
                body=_('CFDI document generated (may be not signed)'),
                attachment_ids=[attachment_id.id],)
                #subtype='account.mt_invoice_validated')
            inv._mx_cfdi_traslado_sign(base64.encodebytes(cfdi))

    ################################### Inicio de timbrado ###############################

    def _mx_cfdi_traslado_sign(self, cfdi):
        '''Call the sign service with records that can be signed.
        '''
        pick = self
        edi = self.env['account.edi.format']
        records = self.search([
            ('mx_cfdi_traslado_pac_status', 'not in', ['sent', 'to_cancel', 'cancelled']),
            ('id', 'in', self.ids)])

        if pick.company_id.mx_cfdi_pac == 'solfact':
            pac_info = edi._mx_cfdi_traslado_solfact_info()
            edi._mx_cfdi_traslado_solfact_sign(pac_info, cfdi)

        elif pick.company_id.mx_cfdi_pac == 'sw':
            pac_info = edi._mx_cfdi_get_sw_credentials(pick)
            #raise UserError(_(pac_info))
            cfdi = edi._mx_cfdi_cp_sw_sign(pick, pac_info, cfdi)
            
            
            body_msg = ''
            post_msg = []
            if 'errors' in str(cfdi):
                body_msg = _('The sign service requested failed')
                post_msg.extend([_('Msg: ') + str(cfdi.get('errors'))])
                
            self.message_post(
            body=body_msg + create_list_html(post_msg),)
        #records._mx_cfdi_call_service('sign')


    # @api.model
    # def mx_cfdi_traslado_retrieve_attachments(self):
    #     '''Retrieve all the cfdi attachments generated for this invoice.

    #     :return: An ir.attachment recordset
    #     '''
    #     self.ensure_one()
    #     if not self.mx_cfdi_traslado_name:
    #         return []
    #     domain = [
    #         ('res_id', '=', self.id),
    #         ('res_model', '=', self._name),
    #         ('name', '=', self.mx_cfdi_traslado_name)]
    #     return self.env['ir.attachment'].search(domain)

    # @api.model
    # def mx_cfdi_traslado_retrieve_last_attachment(self):
    #     attachment_ids = self.mx_cfdi_traslado_retrieve_attachments()
    #     return attachment_ids and attachment_ids[0] or None

    # @api.model
    # def mx_cfdi_get_xml_etree(self, cfdi=None):
    #     '''Get an objectified tree representing the cfdi.
    #     If the cfdi is not specified, retrieve it from the attachment.

    #     :param cfdi: The cfdi as string
    #     :return: An objectified tree
    #     '''
    #     #TODO helper which is not of too much help and should be removed
    #     self.ensure_one()
    #     if cfdi is None and self.mx_cfdi_traslado_uuid:
    #         cfdi = base64.decodestring(self.mx_cfdi_traslado_uuid)
    #         print(cfdi)
    #     print("************* formstring 403 ************")
    #     if cfdi:
    #         print(fromstring(cfdi))
    #     return fromstring(cfdi) if cfdi else None

    # @api.model
    # def _get_mx_traslado_cfdi_cadena(self):
    #     self.ensure_one()
    #     #get the xslt path
    #     xslt_path = CFDI_XSLT_CADENA_TFD
    #     #get the cfdi as eTree
    #     cfdi = base64.decodestring(self.mx_cfdi_cfdi)
    #     cfdi = self.mx_cfdi_get_xml_etree(cfdi)
    #     cfdi = self.mx_cfdi_get_tfd_etree(cfdi)
    #     #raise UserError(_(cfdi))
    #     #return the cadena
    #     return self.mx_cfdi_traslado_generate_cadena(xslt_path, cfdi)


    # @api.model
    # def mx_cfdi_traslado_generate_cadena(self, xslt_path, cfdi_as_tree):
    #     '''Generate the cadena of the cfdi based on an xslt file.
    #     The cadena is the sequence of data formed with the information contained within the cfdi.
    #     This can be encoded with the certificate to create the digital seal.
    #     Since the cadena is generated with the invoice data, any change in it will be noticed resulting in a different
    #     cadena and so, ensure the invoice has not been modified.

    #     :param xslt_path: The path to the xslt file.
    #     :param cfdi_as_tree: The cfdi converted as a tree
    #     :return: A string computed with the invoice data called the cadena
    #     '''
    #     print("************ cfdi_as_tree ****************")
    #     xslt_root = etree.parse(tools.file_open(xslt_path))
    #     return str(etree.XSLT(xslt_root)(cfdi_as_tree))

    def _mx_cfdi_create_cfdi_values(self):
        '''Create the values to fill the CFDI template.
        '''
        self.ensure_one()
        rec = self
        precision_digits = self.currency_id.mx_cfdi_decimal_places
        if precision_digits is False:
            raise UserError(_(
                "The SAT does not provide information for the currency %s.\n"
                "You must get manually a key from the PAC to confirm the "
                "currency rate is accurate enough."), self.currency_id)
        partner_id = self.partner_id
        if self.partner_id.type != 'invoice':
            partner_id = self.partner_id.commercial_partner_id
        values = {
            'record': self,
            'currency_name': self.currency_id.name,
            'supplier': self.company_id.partner_id.commercial_partner_id,
            'issued': self.company_id.partner_id,
            'customer': partner_id,
            'fiscal_position': self.company_id.partner_id.property_account_position_id,
            'payment_method': self.mx_cfdi_payment_method_id.code,
            'use_cfdi': self.mx_cfdi_usage,
            'conditions': self.mx_cfdi_payment_policy,
        }

        #sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
        values.update({'serie': str(rec.name).split('/')[0]+'/'+str(rec.name).split('/')[1], 'folio':str(rec.name).split('/')[-1]})
        self.write({'serie': str(rec.name).split('/')[0]+'/'+str(rec.name).split('/')[1], 'folio':str(rec.name).split('/')[-1]})
        ctx = dict(company_id=self.company_id.id, date=self.invoice_date)
        mxn = self.env.ref('base.MXN').with_context(ctx)
        invoice_currency = self.currency_id.with_context(ctx)
        values['rate'] = ('%.6f' % (
            invoice_currency._convert(1, mxn, self.company_id, self.invoice_date or fields.Date.today(), round=False))) if self.currency_id.name != 'MXN' else False

        values['document_type'] = 'traslado'#'ingreso' if self.type == 'out_invoice' else 'egreso'
        values['payment_policy'] = 'PUE'#self._mx_cfdi_get_payment_policy()
        domicile = self.company_id
        values['domicile'] = '%s %s, %s' % (
                domicile.city,
                domicile.state_id.name,
                domicile.country_id.name,
        )

        values['decimal_precision'] = precision_digits
        subtotal_wo_discount = 0.00#lambda l: float_round(
            #l.price_subtotal / (1 - l.discount/100) if l.discount != 100 else
            #l.price_unit * l.quantity, int(precision_digits))
        values['subtotal_wo_discount'] = subtotal_wo_discount
        get_discount = 0.00#lambda l, d: ('%.*f' % (
            #int(d), subtotal_wo_discount(l) - l.price_subtotal)) if l.discount else False
        values['total_discount'] = get_discount
        total_discount = 0.00#sum([float(get_discount(p, precision_digits)) for p in self.move_ids_without_package])
        values['amount_untaxed'] = '0.00'#'%.*f' % (
            #precision_digits, sum([subtotal_wo_discount(p) for p in self.move_ids_without_package]))
        values['amount_discount'] = '0.00'#'%.*f' % (precision_digits, total_discount) if total_discount else None

        values['taxes'] = []#self._mx_cfdi_create_taxes_cfdi_values()
        values['amount_total'] = '0.00'#'%0.*f' % (precision_digits,
            #float(values['amount_untaxed']) - float(values['amount_discount'] or 0) + (
            #    values['taxes']['total_transferred'] or 0) - (values['taxes']['total_withhold'] or 0))

        values['tax_name'] = lambda t: {'ISR': '001', 'IVA': '002', 'IEPS': '003'}.get(
            t, False)

        #if self.mx_cfdi_partner_bank_id:
        #    digits = [s for s in self.mx_cfdi_partner_bank_id.acc_number if s.isdigit()]
        #    acc_4number = ''.join(digits)[-4:]
        #    values['account_4num'] = acc_4number if len(acc_4number) == 4 else None
        #else:
        values['account_4num'] = None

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

        values['format_string'] = _format_string_cfdi

        def _format_float_cfdi(amount, precision):
            if amount is None or amount is False:
                return None
            return '%.*f' % (precision, amount)

        values['format_float'] = _format_float_cfdi
        values['issued_address'] = self.company_id#self._get_mx_cfdi_issued_address()

        return values

    @api.model
    def _mx_cfdi_get_serie_and_folio(self, move):
        rec = self
        #sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
        #name_numbers = list(re.finditer('\d+', move.name))
        serie_number = str(rec.name).split('/')[0]+'/'+str(rec.name).split('/')[1]#sequence_id.prefix#move.name[:name_numbers[-1].start()]
        folio_number = str(rec.name).split('/')[-1]#sequence_id.number_next_actual#name_numbers[-1].group().lstrip('0')
        self.write({'serie': serie_number, 'folio': folio_number})
        return {
            'serie_number': serie_number,
            'folio_number': folio_number,
        }

    

    def _get_mx_cfdi_signed_edi_document(self):
        self.ensure_one()

        cfdi_3_3_edi = self.env.ref('mx_cfdi.edi_cfdi_3_3')
        return self.edi_document_ids.filtered(lambda document: document.edi_format_id == cfdi_3_3_edi and document.attachment_id)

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
            signed_edi = self.env['ir.attachment'].search([('name','like','%.xml'),('res_model','=','stock.picking'),('res_id','=',self.id)], order="id desc", limit=1)
            #signed_edi = self._get_mx_cfdi_signed_edi_document() .attachment_id
            if signed_edi:
                cfdi_data = base64.decodebytes(signed_edi.with_context(bin_size=False).datas)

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
        }

    # def _mx_cfdi_decode_cfdi(self, cfdi_data=None):
    #     ''' Helper to extract relevant data from the CFDI to be used, for example, when printing the invoice.
    #     :param cfdi_data:   The optional cfdi data.
    #     :return:            A python dictionary.
    #     '''
    #     self.ensure_one()

    #     def get_node(cfdi_node, attribute, namespaces):
    #         if hasattr(cfdi_node, 'Complemento'):
    #             node = cfdi_node.Complemento.xpath(attribute, namespaces=namespaces)
    #             return node[0] if node else None
    #         else:
    #             return None

    #     def get_cadena(cfdi_node, template):
    #         print("****************** Cadena ****************")
    #         print(template)
    #         print(cfdi_node)
    #         print(cfdi_node.text)
    #         if cfdi_node is None:
    #             print("**************** None *******************")
    #             return None
    #         cadena_root = etree.parse(tools.file_open(template))
    #         print("***************** cadena root ***************")
    #         print(cadena_root)
    #         return str(etree.XSLT(cadena_root)(cfdi_node))

    #     # Find a signed cfdi.
    #     if not cfdi_data:
    #         signed_edi = self._get_mx_cfdi_signed_edi_document()
    #         if signed_edi:
    #             cfdi_data = base64.decodebytes(signed_edi.attachment_id.with_context(bin_size=False).datas)

    #     # Nothing to decode.
    #     if not cfdi_data:
    #         return {}

    #     #print(cfdi_data)

    #     #cfdi_data = "".join([s for s in cfdi_data.decode('UTF-8').strip().splitlines(True) if s.strip()])
    #     cfdi_node = fromstring(cfdi_data)#.decode('UTF-8'))
        
    #     #if cfdi_node == None:
    #     #    print('Entro a None')
    #     #    cfdi_node = fs(cfdi_data)
    #     #print(len(cfdi_node))
    #     #if len(cfdi_node):
    #         #emisor = 
    #     #    print('Entro a False')
    #     #    cfdi_node = fs(cfdi_data)
    #         #for child in cfdi_node:
    #         #    print(child.tag)
    #         #    if 'Emisor' in tag:

    #         #raise UserError(_(cfdi_node.tag))

    #     print('CFDI NODE: '+str(cfdi_node))
    #     tfd_node = get_node(
    #         cfdi_node,
    #         'tfd:TimbreFiscalDigital[1]',
    #         {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'},
    #     )

    #     vals = {
    #         'uuid': ({} if tfd_node is None else tfd_node).get('UUID'),
    #         'supplier_rfc': cfdi_node.Emisor.get('Rfc', cfdi_node.Emisor.get('rfc')),
    #         'customer_rfc': cfdi_node.Receptor.get('Rfc', cfdi_node.Receptor.get('rfc')),
    #         'amount_total': cfdi_node.get('Total', cfdi_node.get('total')),
    #         'cfdi_node': cfdi_node,
    #         'usage': cfdi_node.Receptor.get('UsoCFDI'),
    #         'payment_method': cfdi_node.get('formaDePago', cfdi_node.get('MetodoPago')),
    #         'bank_account': cfdi_node.get('NumCtaPago'),
    #         'sello': cfdi_node.get('sello', cfdi_node.get('Sello', 'No identificado')),
    #         'sello_sat': tfd_node is not None and tfd_node.get('selloSAT', tfd_node.get('SelloSAT', 'No identificado')),
    #         'cadena': get_cadena(cfdi_node, CFDI_XSLT_CADENA),
    #         'certificate_number': cfdi_node.get('noCertificado', cfdi_node.get('NoCertificado')),
    #         'certificate_sat_number': tfd_node is not None and tfd_node.get('NoCertificadoSAT'),
    #         'serie':str(self.name).split('/')[0]+'/'+str(self.name).split('/')[1],
    #         'folio':str(self.name).split('/')[-1],
    #         'expedition': cfdi_node.get('LugarExpedicion'),
    #         'fiscal_regime': cfdi_node.Emisor.get('RegimenFiscal', ''),
    #         'emission_date_str': cfdi_node.get('fecha', cfdi_node.get('Fecha', '')).replace('T', ' '),
    #         'stamp_date': tfd_node is not None and tfd_node.get('FechaTimbrado', '').replace('T', ' '),
    #     }

    #     if self.cfdi_traslado:
    #         carta_porte_node = get_node(
    #             cfdi_node,
    #             'cartaporte20:CartaPorte',
    #             {'cartaporte20': 'http://www.sat.gob.mx/CartaPorte20'},
    #         ) or {}

    #         vals.update({
    #             'carta_porte_node': carta_porte_node,
    #             'carta_porte_transp_internac': carta_porte_node.get('TranspInternac', ''),
    #             'carta_porte_entrada_salida': carta_porte_node.get('EntradaSalidaMerc', ''),
    #             'carta_porte_pais_orde': carta_porte_node.get('PaisOrigenDestino', ''),
    #             'carta_porte_via_ensa': carta_porte_node.get('ViaEntradaSalida', ''),
    #             'carta_porte_total_dist': carta_porte_node.get('TotalDistRec'),
    #         })
        
    #     return vals

    # def _mx_cfdi_decode_cfdi_1(self, cfdi_data=None):
    #     # OVERRIDE

    #     def get_node(cfdi_node, attribute, namespaces):
    #         if hasattr(cfdi_node, 'Complemento'):
    #             node = cfdi_node.Complemento.xpath(attribute, namespaces=namespaces)
    #             return node[0] if node else None
    #         else:
    #             return None
        
    #     def get_cadena(cfdi_node, template):
    #         if cfdi_node is None:
    #             return None
    #         cadena_root = etree.parse(tools.file_open(template))
    #         return str(etree.XSLT(cadena_root)(cfdi_node))

    #     # Find a signed cfdi.
    #     if not cfdi_data:
    #         signed_edi = self._get_mx_cfdi_signed_edi_document()
    #         if signed_edi:
    #             cfdi_data = base64.decodebytes(signed_edi.attachment_id.with_context(bin_size=False).datas)

    #     # Nothing to decode.
    #     if not cfdi_data:
    #         return {}
    #     #print(isinstance(cfdi_data, str))
    #     #print(fromstring(cfdi_data.encode('UTF-8')))
    #     #print(str(cfdi_data))
    #     #print(bytes(cfdi_data.encode('UTF-8')))
        
    #     cfdi_node = fromstring(cfdi_data)
    #     print("************ cfdi_data y cfdi_node *****************")
    #     print(cfdi_data)
    #     print(cfdi_node)
    #     print("****************************************************")
    #     tfd_node = get_node(
    #         cfdi_node,
    #         'tfd:TimbreFiscalDigital[1]',
    #         {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'},
    #     )

    #     vals = {
    #         'uuid': ({} if tfd_node is None else tfd_node).get('UUID'),
    #         'supplier_rfc': cfdi_node.Emisor.get('Rfc', cfdi_node.Emisor.get('rfc')),
    #         'customer_rfc': cfdi_node.Receptor.get('Rfc', cfdi_node.Receptor.get('rfc')),
    #         'amount_total': cfdi_node.get('Total', cfdi_node.get('total')),
    #         'cfdi_node': cfdi_node,
    #         'usage': cfdi_node.Receptor.get('UsoCFDI'),
    #         'payment_method': cfdi_node.get('formaDePago', cfdi_node.get('MetodoPago')),
    #         'bank_account': cfdi_node.get('NumCtaPago'),
    #         'sello': cfdi_node.get('sello', cfdi_node.get('Sello', 'No identificado')),
    #         'sello_sat': tfd_node is not None and tfd_node.get('selloSAT', tfd_node.get('SelloSAT', 'No identificado')),
    #         'cadena': get_cadena(cfdi_node, CFDI_XSLT_CADENA),
    #         'certificate_number': cfdi_node.get('noCertificado', cfdi_node.get('NoCertificado')),
    #         'certificate_sat_number': tfd_node is not None and tfd_node.get('NoCertificadoSAT'),
    #         'serie':str(self.name).split('/')[0]+'/'+str(self.name).split('/')[1],
    #         'folio':str(self.name).split('/')[-1],
    #         'expedition': cfdi_node.get('LugarExpedicion'),
    #         'fiscal_regime': cfdi_node.Emisor.get('RegimenFiscal', ''),
    #         'emission_date_str': cfdi_node.get('fecha', cfdi_node.get('Fecha', '')).replace('T', ' '),
    #         'stamp_date': tfd_node is not None and tfd_node.get('FechaTimbrado', '').replace('T', ' '),
    #     }

    #     if vals.get('cfdi_node') is None:
    #         return vals

    #     cfdi_node = vals['cfdi_node']

    #     if self.cfdi_traslado:
    #         carta_porte_node = get_node(
    #             cfdi_node,
    #             'cartaporte20:CartaPorte',
    #             {'cartaporte20': 'http://www.sat.gob.mx/CartaPorte20'},
    #         ) or {}

    #         vals.update({
    #             'carta_porte_node': carta_porte_node,
    #             'carta_porte_transp_internac': carta_porte_node.get('TranspInternac', ''),
    #             'carta_porte_entrada_salida': carta_porte_node.get('EntradaSalidaMerc', ''),
    #             'carta_porte_pais_orde': carta_porte_node.get('PaisOrigenDestino', ''),
    #             'carta_porte_via_ensa': carta_porte_node.get('ViaEntradaSalida', ''),
    #             'carta_porte_total_dist': carta_porte_node.get('TotalDistRec'),
    #         })

    #     return vals


class StockMove(models.Model):
    _inherit = 'stock.move'

    #product_sat_id = fields.Many2one('product.unspsc.code', string="Bienes transportados")#BienesTransp
    #stcc_id = fields.Many2one('catalogo.stcc', string="Clave STCC")#ClaveSTCC
    #uom_sat_id = fields.Many2one('product.unspsc.code', string="Clave unidad")#ClaveUnidad
    
    cfdi_traslado = fields.Boolean(related="picking_id.cfdi_traslado",string='CFDI de traslado')
    material_peligroso = fields.Selection([
        ('Si','Si'),
        ('No','No')],string='Material peligroso')#MaterialPeligroso
    material_id = fields.Many2one('catalogo.material',string="Material")#CveMaterialPeligroso
    dimensiones = fields.Char('Dimensiones')
    embalaje = fields.Selection([
        ('si','Si'),
        ('no','No')],string='Embalaje')
    descemb = fields.Char('Descripción embalaje')
    pesokg = fields.Float('Peso en kg', default=10)
    uuid_comext = fields.Char('UUID comercio exterior')

    pedimento_ids = fields.One2many('carta.pedimento','line_id', 'Pedimentos')
    guia_ids = fields.One2many('guia.identificacion','line_id', 'Guias de identificación')
    cantidad_ids = fields.One2many('cantidad.transporta','line_id','Cantidades transportadas')
    detalle_id = fields.Many2one('detalle.mercancia','Detalle')

    unidad_peso = fields.Many2one('product.unspsc.code', domain=[('applies_to','=','uom')])
    peso_bruto = fields.Float('Peso bruto')
    peso_neto = fields.Float('Peso neto')
    peso_tara = fields.Float('Peso tara')
    num_piezas = fields.Integer('Numero de piezas')
    currency_id2 = fields.Many2one('res.currency', 'Moneda')
    currency_id = fields.Many2one('res.currency', 'Moneda', default=33)
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte")
    origen = fields.Char(default="OR123456")
    destino = fields.Char(default="DE123456")
    price_unit = fields.Float(default=1.0)
    sat_code_digit = fields.Char('Digito sat')

    @api.onchange('product_id')
    def onchange_translado_product(self):
        for line in self:
            if line.picking_id.cfdi_traslado:
                line.price_unit = 1
                if line.product_id.unspsc_code_id:
                    line.sat_code_digit = line.product_id.unspsc_code_id.code[-1]
            line.currency_id2 = self.product_id.currency_id.id

    @api.onchange('peso_bruto', 'peso_neto')
    def onchange_qty(self):
        if self.peso_bruto > 0:
            self.peso_tara = self.peso_bruto 
            if self.peso_neto > 0:
                self.peso_tara = self.peso_bruto - self.peso_neto



class ResPartner(models.Model):
    _inherit = 'res.partner'

    country_id = fields.Many2one('res.country', required=True, default=156)
    mx_cfdi_colony = fields.Many2one('catalogo.colonia')
    #transportista = fields.Boolean('Transportista')

class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def _load_xsd_files(self, url):
        print("****************************************** url "+str(url)+"********************************")
        fname = url.split('/')[-1]
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
        except requests.exceptions.HTTPError:
            logging.getLogger(__name__).info(
                'I cannot connect with the given URL.')
            return ''
        try:
            res = objectify.fromstring(response.content)
        except etree.XMLSyntaxError as e:
            logging.getLogger(__name__).info(
                'You are trying to load an invalid xsd file.\n%s', e)
            return ''
        namespace = {'xs': 'http://www.w3.org/2001/XMLSchema'}
        if fname == 'cfdv33.xsd':
            # This is the xsd root
            res = self._load_xsd_complements(res)
        sub_urls = res.xpath('//xs:import', namespaces=namespace)
        for s_url in sub_urls:
            s_url_catch = self._load_xsd_files(s_url.get('schemaLocation'))
            s_url.attrib['schemaLocation'] = url_quote(s_url_catch)
        try:
            xsd_string = etree.tostring(res, pretty_print=True)
        except etree.XMLSyntaxError:
            logging.getLogger(__name__).info('XSD file downloaded is not valid')
            return ''
        if not xsd_string:
            logging.getLogger(__name__).info('XSD file downloaded is empty')
            return ''
        env = api.Environment(self._cr, SUPERUSER_ID, {})
        xsd_fname = 'xsd_cached_%s' % fname.replace('.', '_')
        attachment = env.ref('mx_cfdi.%s' % xsd_fname, False)
        filestore = tools.config.filestore(self._cr.dbname)
        if attachment:
            return join(filestore, attachment.store_fname)
        attachment = env['ir.attachment'].create({
            'name': xsd_fname,
            'datas': base64.encodebytes(xsd_string),
        })
        # Forcing the triggering of the store_fname
        attachment._inverse_datas()
        self._cr.execute(
            """INSERT INTO ir_model_data
            (name, res_id, module, model, noupdate)
            VALUES (%s, %s, 'mx_cfdi', 'ir.attachment', true)""", (
                xsd_fname, attachment.id))
        return join(filestore, attachment.store_fname)

    @api.model
    def _load_xsd_complements(self, content):
        print("*********************** Complementos **************************")
        complements = [
            ['http://www.sat.gob.mx/servicioparcialconstruccion',
             'http://www.sat.gob.mx/sitio_internet/cfd/servicioparcialconstruccion/servicioparcialconstruccion.xsd'],
            ['http://www.sat.gob.mx/EstadoDeCuentaCombustible',
             'http://www.sat.gob.mx/sitio_internet/cfd/EstadoDeCuentaCombustible/ecc12.xsd'],
            ['http://www.sat.gob.mx/donat',
             'http://www.sat.gob.mx/sitio_internet/cfd/donat/donat11.xsd'],
            ['http://www.sat.gob.mx/divisas',
             'http://www.sat.gob.mx/sitio_internet/cfd/divisas/Divisas.xsd'],
            ['http://www.sat.gob.mx/implocal',
             'http://www.sat.gob.mx/sitio_internet/cfd/implocal/implocal.xsd'],
            ['http://www.sat.gob.mx/leyendasFiscales',
             'http://www.sat.gob.mx/sitio_internet/cfd/leyendasFiscales/leyendasFisc.xsd'],
            ['http://www.sat.gob.mx/pfic',
             'http://www.sat.gob.mx/sitio_internet/cfd/pfic/pfic.xsd'],
            ['http://www.sat.gob.mx/TuristaPasajeroExtranjero',
             'http://www.sat.gob.mx/sitio_internet/cfd/TuristaPasajeroExtranjero/TuristaPasajeroExtranjero.xsd'],
            ['http://www.sat.gob.mx/detallista',
             'http://www.sat.gob.mx/sitio_internet/cfd/detallista/detallista.xsd'],
            ['http://www.sat.gob.mx/registrofiscal',
             'http://www.sat.gob.mx/sitio_internet/cfd/cfdiregistrofiscal/cfdiregistrofiscal.xsd'],
            ['http://www.sat.gob.mx/nomina12',
             'http://www.sat.gob.mx/sitio_internet/cfd/nomina/nomina12.xsd'],
            ['http://www.sat.gob.mx/pagoenespecie',
             'http://www.sat.gob.mx/sitio_internet/cfd/pagoenespecie/pagoenespecie.xsd'],
            ['http://www.sat.gob.mx/valesdedespensa',
             'http://www.sat.gob.mx/sitio_internet/cfd/valesdedespensa/valesdedespensa.xsd'],
            ['http://www.sat.gob.mx/consumodecombustibles',
             'http://www.sat.gob.mx/sitio_internet/cfd/consumodecombustibles/consumodecombustibles.xsd'],
            ['http://www.sat.gob.mx/aerolineas',
             'http://www.sat.gob.mx/sitio_internet/cfd/aerolineas/aerolineas.xsd'],
            ['http://www.sat.gob.mx/notariospublicos',
             'http://www.sat.gob.mx/sitio_internet/cfd/notariospublicos/notariospublicos.xsd'],
            ['http://www.sat.gob.mx/vehiculousado',
             'http://www.sat.gob.mx/sitio_internet/cfd/vehiculousado/vehiculousado.xsd'],
            ['http://www.sat.gob.mx/renovacionysustitucionvehiculos',
             'http://www.sat.gob.mx/sitio_internet/cfd/renovacionysustitucionvehiculos/renovacionysustitucionvehiculos.xsd'],
            ['http://www.sat.gob.mx/certificadodestruccion',
             'http://www.sat.gob.mx/sitio_internet/cfd/certificadodestruccion/certificadodedestruccion.xsd'],
            ['http://www.sat.gob.mx/arteantiguedades',
             'http://www.sat.gob.mx/sitio_internet/cfd/arteantiguedades/obrasarteantiguedades.xsd'],
            ['http://www.sat.gob.mx/ComercioExterior11',
             'http://www.sat.gob.mx/sitio_internet/cfd/ComercioExterior11/ComercioExterior11.xsd'],
            ['http://www.sat.gob.mx/Pagos',
             'http://www.sat.gob.mx/sitio_internet/cfd/Pagos/Pagos10.xsd'],
            ['http://www.sat.gob.mx/iedu',
             'http://www.sat.gob.mx/sitio_internet/cfd/iedu/iedu.xsd'],
            ['http://www.sat.gob.mx/ventavehiculos',
             'http://www.sat.gob.mx/sitio_internet/cfd/ventavehiculos/ventavehiculos11.xsd'],
            ['http://www.sat.gob.mx/terceros',
             'http://www.sat.gob.mx/sitio_internet/cfd/terceros/terceros11.xsd'],
            ['http://www.sat.gob.mx/spei',
             'http://www.sat.gob.mx/sitio_internet/cfd/spei/spei.xsd'],
            ['http://www.sat.gob.mx/ine',
             'http://www.sat.gob.mx/sitio_internet/cfd/ine/INE11.xsd'],
            ['http://www.sat.gob.mx/acreditamiento',
             'http://www.sat.gob.mx/sitio_internet/cfd/acreditamiento/AcreditamientoIEPS10.xsd'],
            ['http://www.sat.gob.mx/TimbreFiscalDigital',
             'http://www.sat.gob.mx/sitio_internet/cfd/TimbreFiscalDigital/TimbreFiscalDigitalv11.xsd'],
            ['http://www.sat.gob.mx/CartaPorte',
             'http://www.sat.gob.mx/sitio_internet/cfd/CartaPorte/CartaPorte20.xsd'],
        ]
        for complement in complements:
            xsd = {'namespace': complement[0], 'schemaLocation': complement[1]}
            node = etree.Element('{http://www.w3.org/2001/XMLSchema}import', xsd)
            content.insert(0, node)
        return content

class CartaPedimento(models.Model):
    _name = 'carta.pedimento'
    _description = 'Pedimentos'

    name = fields.Char('Pedimento', required=True)
    line_id = fields.Many2one('stock.move', 'Linea de mercancia')

class GuiaIdentificacion(models.Model):
    _name = 'guia.identificacion'
    _description = 'Guias de identificación'

    name = fields.Char('Numero de guia', required=True)#Identificacion
    desc_guia = fields.Char('Descripción', required=True)#dentificacion
    peso_guia = fields.Char('Peso', required=True)#GuiaIdentificacion
    line_id = fields.Many2one('stock.move', 'Linea de mercancia')

class CantidadTransporta(models.Model):
    _name = 'cantidad.transporta'
    _description = 'Cantidad transportada'

    name = fields.Char()
    qty = fields.Float('Cantidad', required=True)
    origen = fields.Char('ID origen', required=True)
    destino = fields.Char('ID destino', required=True)
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario')], string='Transporte')
    line_id = fields.Many2one('stock.move', 'Linea de mercancia')

    @api.onchange('qty')
    def onchange_qty(self):
        self.name = ''
        if self.qty > 0:
            self.name = str(self.qty)
        else:
            self.name = ''

class DetalleMercancia(models.Model):
    _name = 'detalle.mercancia'
    _description = 'Detalle de la mercancia'

    name = fields.Char()
    unidad_peso = fields.Many2one('product.unspsc.code', required=True, domain=[('applies_to','=','uom')])
    peso_bruto = fields.Float('Peso bruto', required=True)
    peso_neto = fields.Float('Peso neto', required=True)
    peso_tara = fields.Float('Peso tara', required=True)
    num_piezas = fields.Integer('Numero de piezas')
    line_id = fields.Many2one('stock.move', 'Linea de mercancia')

    @api.onchange('unidad_peso', 'peso_bruto', 'peso_neto', 'num_piezas')
    def onchange_qty(self):
        self.name = ''
        if self.peso_bruto > 0:
            self.peso_tara = self.peso_bruto 
            if self.peso_neto > 0:
                self.peso_tara -= self.peso_neto

        if self.unidad_peso:
            self.name = 'peso bruto: ' + str(self.peso_bruto) + ' peso_neto: ' + str(self.peso_neto) + ' peso_tara: ' + str(self.peso_tara) + ' numero de piezas: ' + str(self.num_piezas) + ' unidad: ' + str(self.unidad_peso.name)
        else:
            self.name = ''

class PermisoSCT(models.Model):
    _name = 'permiso.sct'
    _description = 'Permiso SCT'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class ConfigAutoparte(models.Model):
    _name = 'config.autoparte'
    _description = 'Configuración autopartes'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class TransporteRemolque(models.Model):
    _name = 'transporte.remolque'
    _description = 'Remolques'

    subtipo_id = fields.Many2one('tipo.remolque','Subtipo remolque')
    name = fields.Char('Placa')
    move_id = fields.Many2one('stock.picking','Carta')

class TipoRemolque(models.Model):
    _name = 'tipo.remolque'
    _description = 'Tipo de remolques'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class TransporteContenedor(models.Model):
    _name = 'transporte.contenedor'
    _description = 'Contenedores'

    precinto = fields.Char('N° sello/precinto')
    name = fields.Char('Matricula')
    tipo = fields.Selection([
        ('CM001','Contenedores refrigerados de 20FT'),
        ('CM002','Contenedores refrigerados de 40FT'),
        ('CM003','Contenedores estándar de 8FT'),
        ('CM004','Contenedores estándar de 10FT'),
        ('CM005','Contenedores estándar de 20FT'),
        ('CM006','Contenedores estándar de 40FT'),
        ('CM007','Contenedores Open Side'),
        ('CM008','Contenedor Isotanque'),
        ('CM009','Contenedor flat racks')],'Tipo')
    tipo2 = fields.Selection([
        ('TC01',"20' Contenedor de 6.1 Mts de longitud"),
        ('TC02',"40' Contenedor de 12.2 Mts de longitud"),
        ('TC03',"45' Contenedor de 13.7 Mts de longitud"),
        ('TC04',"48' Contenedor de 14.6 Mts de longitud"),
        ('TC05',"53' Contenedor de 16.1 Mts de longitud")],'Tipo contenedor')

    move_id = fields.Many2one('stock.picking','Carta')
    carro_id = fields.Many2one('transporte.carro','Carro')
    pesoc = fields.Float('Peso contenedor vacío')
    pesomerc = fields.Float('Peso neto mercancía')

class AutoNaviera(models.Model):
    _name = 'auto.naviera'
    _description = 'N° autorización naviera'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')
    start_date = fields.Date('Inicio')
    end_date = fields.Date('Fin')

class TransportistaAereo(models.Model):
    _name = 'transportista.aereo'
    _description = 'Transportista aereo'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')
    region = fields.Char('Nacionalidad')
    oaci = fields.Char('Designador OACI')

class DerechosPaso(models.Model):
    _name = 'derechos.paso'
    _description = 'Derechos de paso'

    tipoderecho = fields.Many2one('derecho.paso', 'Tipo derecho de paso')
    kilometrajef = fields.Float('Kilometraje pagado')
    move_id = fields.Many2one('stock.picking','Carta')

class DerechoPaso(models.Model):
    _name = 'derecho.paso'
    _description = 'Derecho de paso'

    code = fields.Char('Clave')
    name = fields.Char('Derecho de paso')
    entre = fields.Char('Entre')
    hasta = fields.Char('Hasta')
    otorec = fields.Selection([
        ('Otorga','Otorga'),
        ('Recibe','Recibe')],string="Otorga/Recibe")
    concesionario = fields.Char('Concesionario')

class TransporteCarro(models.Model):
    _name = 'transporte.carro'
    _description = 'Carros'

    tipocarro = fields.Selection([
        ('TC01','Furgón'),
        ('TC02','Góndola'),
        ('TC03','Tolva'),
        ('TC04','Tanque'),
        ('TC05','Plataforma Intermodal'),
        ('TC06','Plataforma de Uso General'), 
        ('TC07','Plataforma Automotriz'),
        ('TC08','Locomotora'),
        ('TC09','Carro Especial'),
        ('TC10','Pasajeros'),
        ('TC11','Mantenimiento de Vía')], 'Tipo carro')
    matcarro = fields.Char('Matrícula')
    guiacarro = fields.Char('Guía')
    tncarro = fields.Float('Toneladas netas carro')
    contenedor_ids = fields.One2many('transporte.contenedor','carro_id','Contenedor')
    move_id = fields.Many2one('stock.picking','Carta')

class TipoFiguras(models.Model):
    _name = 'tipo.figuras'
    _description = 'Tipos de figura'

    operator_id = fields.Many2one('res.partner','Operador')
    tipofigura = fields.Selection([
        ('01','Operador'),
        ('02','Propietario'),
        ('03','Arrendador'),
        ('04','Notificado')], 'Tipo')
    parte = fields.Selection([
        ('PT01','Camión unitario'),
        ('PT02','Camión'),
        ('PT03','Tractocamión'),
        ('PT04','Remolque'),
        ('PT05','Semirremolque'),
        ('PT06','Vehículo ligero de carga'),
        ('PT07','Grúa'),
        ('PT08','Aeronave'),
        ('PT09','Barco o buque'),
        ('PT10','Carro o vagón'),
        ('PT11','Contenedor'),
        ('PT12','Locomotora')],'Parte transporte')
    rfcfigura = fields.Char('RFC')
    numlic = fields.Char('N° licencia')
    name = fields.Char('Nombre')
    vatf = fields.Char('N° tributario')#NumRegIdTribFigura
    country_id = fields.Many2one('res.country', 'Residencia fiscal')#Figura
    country_code =  fields.Char('Codigo de pais')
    pt_ids = fields.One2many('partes.transporte','tipo_id','Partes transporte')
    move_id = fields.Many2one('stock.picking','Carta')

    @api.onchange('operator_id')
    def onchange_operator(self):
        self.country_code = ''
        if self.operator_id.country_id:
            self.country_id = self.operator_id.country_id.id
            self.country_code = self.operator_id.country_id.code
            self.tipofigura = self.operator_id.tipofigura
            self.parte = self.operator_id.parte
            self.numlic = self.operator_id.numlic

    @api.onchange('country_id')
    def onchange_country(self):
        self.country_code = ''
        if self.country_id:
            self.country_code = self.country_id.code

class TipoFigura(models.Model):
    _name = 'tipo.figura'
    _description = 'Tipo de figura'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class PartesTransporte(models.Model):
    _name = 'partes.transporte'
    _description = 'Partes transporte'

    parte = fields.Selection([
        ('PT01','Camión unitario'),
        ('PT02','Camión'),
        ('PT03','Tractocamión'),
        ('PT04','Remolque'),
        ('PT05','Semirremolque'),
        ('PT06','Vehículo ligero de carga'),
        ('PT07','Grúa'),
        ('PT08','Aeronave'),
        ('PT09','Barco o buque'),
        ('PT10','Carro o vagón'),
        ('PT11','Contenedor'),
        ('PT12','Locomotora')],'Parte transporte')#pt_id = fields.Many2one('parte.transporte','Parte transporte')
    dom_id = fields.Many2one('res.partner','Domicilio')
    tipo_id = fields.Many2one('tipo.figuras','Tipo de figura')

class ParteTransporte(models.Model):
    _name = 'parte.transporte'
    _description = 'Parte transporte'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class TransladoUbicaciones(models.Model):
    _name = 'translado.ubicaciones'
    _description = 'Ubicaciones'

    move_id = fields.Many2one('stock.picking',string='Traslado')
    partner_id = fields.Many2one('res.partner',string="Contacto")
    num_estacion = fields.Many2one('catalogo.estaciones',string='Estaciones')
    nom_estacion = fields.Char(string='Nombre de la estación')
    nacional = fields.Boolean('Remitente nacional', default=False)
    mx_cfdi_traslado_tipo_estacion = fields.Selection([
        ('01','01 - Origen nacional'),
        ('02','02 - Intermedia'),
        ('03','03 - Destino final nacional')], string="Tipo estación") 
    navegacion_trafico = fields.Selection([
        ('Altura','Altura'),
        ('Cabotaje','Cabotaje')], string="Navegacion trafico")
    dist_rec =  fields.Float(string="Distancia recorrida")
    tipo_ubicacion = fields.Selection([
        ('Origen','Origen'),
        ('Destino','Destino')], string="Tipo ubicación")
    departure_date = fields.Datetime(string='Fecha de salida/llegada')
    departure_str = fields.Char(string="Hora salida/salida")
    #deplan_str = fields.Char(string="Fecha y hora salida/llegada")
    #landing_date = fields.Datetime(string='Fecha de llegada')
    #landing_str = fields.Char(string="Hora llegada")
    reference = fields.Char('Referencia')
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte", required=True, default="01")

    @api.onchange('departure_date')
    def onchange_departure(self):
        for rec in self:
            if not bool(rec.departure_date):
                rec.departure_str = ''
            else:
                rec.departure_str = rec.departure_date.strftime("%Y-%m-%dT%H:%M:%S")

    #@api.onchange('landing_date')
    #def onchange_landing(self):
    #    for rec in self:
    #        if not bool(rec.landing_date):
    #            rec.landing_str = ''
    #        else:
    #            rec.landing_str = rec.landing_date.strftime("%Y-%m-%dT%H:%M:%S")

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        if self.partner_id.country_id.code == 'MX':
            self.nacional = True
        else:
            self.nacional = False

    @api.onchange('tipo_ubicacion')
    def onchange_tipo_ubicacion(self):
        for rec in self:
            print(rec.tipo_ubicacion)
            if rec.tipo_ubicacion == 'Origen':
                rec.mx_cfdi_traslado_tipo_estacion = '01'
            else:
                rec.mx_cfdi_traslado_tipo_estacion = False

class CatalogoEstaciones(models.Model):
    _name = 'catalogo.estaciones'
    _description = 'Estaciones'

    name = fields.Char(string="Estacion")
    code = fields.Char(string="Clave identificación")
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario')], string="Tipo de transporte", required=True)
    iata = fields.Char(string="Designador IATA")
    linea_ferrea = fields.Char(string="Línea férrea")
    country_id = fields.Many2one('res.country','Nacionalidad')

class CatalogoColonia(models.Model):
    _name = 'catalogo.colonia'
    _description = 'Colonias'

    name = fields.Char('Colonia')
    code = fields.Char('Codigo')
    cp = fields.Char('Codigo postal')

class CatalogoMaterial(models.Model):
    _name = 'catalogo.material'
    _description = 'Materiales peligrosos'

    name = fields.Char('Material')
    code = fields.Char('Codigo')
    clase = fields.Char('Clase')
    peligro = fields.Char('Peligro secundario')
    tecname = fields.Char('Nombre tecnico')

class CatalogoSTCC(models.Model):
    _name = 'catalogo.stcc'
    _description = 'Catalogo STCC'

    name = fields.Char('Descripción')
    code = fields.Char('Codigo')

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    is_fleet = fields.Boolean('Es un flete')

class Certificate(models.Model):
    _inherit = 'mx_cfdi.certificate'

    def get_encrypted_cadena(self, cadena):
        '''Encrypt the cadena using the private key.
        '''
        self.ensure_one()
        key_pem = self.get_pem_key(self.key, self.password)
        private_key = crypto.load_privatekey(crypto.FILETYPE_PEM, key_pem)
        encrypt = 'sha256WithRSAEncryption'
        cadena_crypted = crypto.sign(private_key, cadena, encrypt)

        return base64.b64encode(cadena_crypted)