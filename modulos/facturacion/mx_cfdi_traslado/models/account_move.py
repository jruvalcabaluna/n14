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

CFDI_TEMPLATE_33 = 'mx_cfdi_traslado.cfdiv33t'
#CFDI_TEMPLATE_33_1 = 'mx_cfdi.cfdiv33'
CFDI_XSLT_CADENA = 'mx_cfdi_traslado/data/cadenaoriginal.xslt'
CFDI_XSLT_CADENA_TFD = 'mx_cfdi_traslado/data/cadenaoriginal_TFD_1_1.xslt'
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

class AccountMove(models.Model):
    _inherit = 'account.move'


    #expense_description = fields.Char('Descripcipon de gastos de transformación')
    #fleet_description = fields.Char('Observaciones')
    #partner_transport_id = fields.Many2one('res.partner','Transportista')
    #partner_receipt_id = fields.Many2one('res.partner','Remitente')
    #ton_cuote = fields.Float('Cuota tonelada')
    #partner_fleet_id = fields.Many2one('res.partner','Transportista')
    #################### Nodo carta porte #######################
    country_id = fields.Many2one('res.country', 'Pais origen/destino')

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

    ##################### Concepto #####################
    product_fleet_id = fields.Many2one('product.template', string="Servicio")
    fleet_name = fields.Char('Descripción')
    fleet_uom_id = fields.Many2one('uom.uom', string="Unidad")
    fleet_qty = fields.Float('Cantidad', default=0.0)
    fleet_price = fields.Float('Precio', default=0.0)

    
    cfdi_traslado = fields.Boolean('CFDI de traslado')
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
        compute='_compute_cfdi_traslado_values')
    mx_cfdi_traslado = fields.Binary(string='Contenido cfdi traslado', copy=False, readonly=True,
        help='The cfdi xml content encoded in base64.',
        compute='_compute_cfdi_traslado_values')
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

    @api.onchange('invoice_line_ids')
    def onchange_traslado_lines(self):
        for rec in self:
            if not rec.unidad_peso and rec.cfdi_traslado:
                raise UserError(_('Alerta\n Se debe definir la unidad de peso antes de agregar la mercancía'))
            pbruto_total = 0.0
            pneto_total = 0.0
            rec.total_merc = len(rec.invoice_line_ids)
            for line in rec.invoice_line_ids:
                pbruto_total += line.pesokg
                pneto_total += line.peso_neto
            rec.pbruto_total = pbruto_total
            rec.peso_total = pneto_total

    @api.onchange('ubicacion_ids')
    def onchange_ubicacion(self):
        dist = 0.0
        for rec in self:
            for ubi in rec.ubicacion_ids:
                dist += ubi.dist_rec
        rec.totaldist_rec = dist    

    @api.onchange('invoice_line_ids')
    def onchange_mercancias(self):
        self.total_merc = len(self.invoice_line_ids)
        peso_total = 0
        for line in self.invoice_line_ids:
            peso_total += line.peso_neto
        self.peso_total = peso_total

    @api.model_create_multi
    def create(self, vals):
        move = super(AccountMove, self).create(vals)
        #if move:
        #    move.sudo().write({'cfdi_traslado': True})

        return move

    @api.depends('mx_cfdi_traslado_name')
    def _compute_cfdi_traslado_values(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        for inv in self:
            try:
                attachment_id = inv.mx_cfdi_retrieve_last_attachment()
                if not attachment_id:
                    continue
                # At this moment, the attachment contains the file size in its 'datas' field because
                # to save some memory, the attachment will store its data on the physical disk.
                # To avoid this problem, we read the 'datas' directly on the disk.
                datas = attachment_id._file_read(attachment_id.store_fname)
                print("*********** CFDI TRASLADO **********")
                print(datas)
                inv.mx_cfdi_traslado = datas
                tree = inv.mx_cfdi_traslado_get_xml_etree(base64.decodestring(datas))
                # if already signed, extract uuid
                tfd_node = inv.mx_cfdi_get_tfd_etree(tree)
                if tfd_node is not None:
                    inv.mx_cfdi_traslado_uuid = tfd_node.get('UUID')
            except:
                inv.mx_cfdi_traslado_uuid = ''
                inv.mx_cfdi_traslado = False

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
            sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
            if sequence_id:
                self.traslado_sequence_id = sequence_id.id
            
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

    def action_post(self):
        if self.cfdi_traslado:
            self.button_generate_cfdi_traslado()
        else:
            return super(AccountMove, self).action_post()
            
    def button_generate_cfdi_traslado(self):
        ori_ids = []
        des_ids = []
        for rec in self:
            ###################### Validaciones ubicacion ########################
            if rec.cfdi_traslado:
                for ubi in rec.ubicacion_ids:
                    if ubi.tipo_ubicacion == 'Origen':
                        if ubi.mx_cfdi_traslado_tipo_estacion == '01':
                            ori_ids.append(ubi.id)
                    elif ubi.tipo_ubicacion == 'Destino':
                        des_ids.append(ubi.id)

                ###################### Validaciones mercancias ########################
                if rec.pbruto_total == 0.0:
                    raise UserError(_('Atención\nEl peso bruto total debe ser mayor a 0'))

                if not rec.unidad_peso:
                    raise UserError(_('Atención\nSe debe agregar la unidad de peso de la pestaña mercancias'))

                for line in rec.invoice_line_ids:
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

                    if len(rec.remolque_ids) < 1:
                        raise UserError(_('Atención\nSe debe agregar al menos 1 remolque, en la seccion remolques del apartado autotransporte'))
                
                    for remolque in rec.remolque_ids:
                        if len(remolque.name) < 5 or len(remolque.name) > 7:
                            raise UserError(_('Atención\nLa longitud de la placa del remolque debe ser entre 5 y 7 caracteres'))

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

            if len(ori_ids) > 0 and rec.cfdi_traslado:
                pass
            else:
                raise UserError(_('Atención\nFalta la ubicación de origen'))

            if len(des_ids) > 0 and rec.cfdi_traslado:
                pass
            else:
                raise UserError(_('Atención\nFalta una ubicación de destino'))

        cfdi = self._mx_cfdi_traslado_retry()
        for rec in self:
            if rec.mx_cfdi_traslado_pac_status == 'signed':
                rec.write({'traslado_state': 'done', 'state': 'posted'})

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
        for inv in self:
            sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
            sequence_id.next_by_id()#self.env['ir.sequence'].next_by_code(inv.mx_cfdi_traslado_journal_id.sequence_id.code)
            cfdi_values = inv._mx_cfdi_create_cfdi_traslado()
            print("****************** cfdi_values 249 *************")
            print(cfdi_values)
            #raise UserError(_(cfdi_values))
            error = cfdi_values.pop('error', None)
            cfdi = cfdi_values.pop('cfdi_str', None)
            if 'errors' in cfdi_values:
                raise UserError(_(cfdi_values))
            #raise UserError(_(cfdi))
            if error:
                # cfdi failed to be generated
                inv.mx_cfdi_traslado_pac_status = 'retry'
                #inv.message_post(body=error, subtype='account.mt_invoice_validated')
                continue
            # cfdi has been successfully generated
            inv.mx_cfdi_traslado_pac_status = 'to_sign'
            filename = ('%s-%s-Traslado-%s.xml' % (
                inv.mx_cfdi_traslado_journal_id.code, sequence_id.number_next_actual, '3.3')).replace('/', '')#version.replace('.', '-')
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
        records = self.search([
            ('edi_state', 'not in', ['sent', 'to_cancel', 'cancelled']),
            ('id', 'in', self.ids)])

        if self.company_id.mx_cfdi_pac == 'solfact':
            pac_info = self._mx_cfdi_traslado_solfact_info()
            self._mx_cfdi_traslado_solfact_sign(pac_info, cfdi)

        elif self.company_id.mx_cfdi_pac == 'sw':
            pac_info = self._mx_cfdi_get_sw_credentials()
            raise UserError(_(pac_info))
            self._mx_cfdi_sw_sign(pac_info, cfdi)
        #records._mx_cfdi_call_service('sign')

    @api.model
    def _mx_cfdi_traslado_solfact_info(self):
        test = self.company_id.mx_cfdi_pac_test_env
        username = self.company_id.mx_cfdi_pac_username
        password = self.company_id.mx_cfdi_pac_password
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
            self.edi_state = 'sent'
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

    def _mx_cfdi_get_sw_credentials(self):
        if self.company_id.mx_cfdi_pac_test_env:
            credentials = {
                'username': 'demo',
                'password': '123456789',
                'login_url': 'https://services.test.sw.com.mx/security/authenticate',
                'sign_url': 'https://services.test.sw.com.mx/cfdi33/stamp/v3/b64',
                'cancel_url': 'https://services.test.sw.com.mx/cfdi33/cancel/csd',
            }
        else:
            if not self.company_id.mx_cfdi_pac_username or not self.company_id.mx_cfdi_pac_password:
                return {
                    'errors': [_("The username and/or password are missing.")]
                }

            credentials = {
                'username': self.company_id.mx_cfdi_pac_username,
                'password': self.company_id.mx_cfdi_pac_password,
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

    def _mx_cfdi_sw_sign(self, credentials, cfdi):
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

    @api.model
    def mx_cfdi_traslado_retrieve_attachments(self):
        '''Retrieve all the cfdi attachments generated for this invoice.

        :return: An ir.attachment recordset
        '''
        self.ensure_one()
        if not self.mx_cfdi_traslado_name:
            return []
        domain = [
            ('res_id', '=', self.id),
            ('res_model', '=', self._name),
            ('name', '=', self.mx_cfdi_traslado_name)]
        return self.env['ir.attachment'].search(domain)

    @api.model
    def mx_cfdi_traslado_retrieve_last_attachment(self):
        attachment_ids = self.mx_cfdi_traslado_retrieve_attachments()
        return attachment_ids and attachment_ids[0] or None

    @api.model
    def mx_cfdi_get_xml_etree(self, cfdi=None):
        '''Get an objectified tree representing the cfdi.
        If the cfdi is not specified, retrieve it from the attachment.

        :param cfdi: The cfdi as string
        :return: An objectified tree
        '''
        #TODO helper which is not of too much help and should be removed
        self.ensure_one()
        if cfdi is None and self.mx_cfdi_traslado_uuid:
            cfdi = base64.decodestring(self.mx_cfdi_traslado_uuid)
            print(cfdi)
        print("************* formstring 403 ************")
        if cfdi:
            print(fromstring(cfdi))
        return fromstring(cfdi) if cfdi else None

    @api.model
    def _get_mx_traslado_cfdi_cadena(self):
        self.ensure_one()
        #get the xslt path
        xslt_path = CFDI_XSLT_CADENA_TFD
        #get the cfdi as eTree
        cfdi = base64.decodestring(self.mx_cfdi_cfdi)
        cfdi = self.mx_cfdi_get_xml_etree(cfdi)
        cfdi = self.mx_cfdi_get_tfd_etree(cfdi)
        raise UserError(_(cfdi))
        #return the cadena
        return self.mx_cfdi_traslado_generate_cadena(xslt_path, cfdi)


    @api.model
    def mx_cfdi_traslado_generate_cadena(self, xslt_path, cfdi_as_tree):
        '''Generate the cadena of the cfdi based on an xslt file.
        The cadena is the sequence of data formed with the information contained within the cfdi.
        This can be encoded with the certificate to create the digital seal.
        Since the cadena is generated with the invoice data, any change in it will be noticed resulting in a different
        cadena and so, ensure the invoice has not been modified.

        :param xslt_path: The path to the xslt file.
        :param cfdi_as_tree: The cfdi converted as a tree
        :return: A string computed with the invoice data called the cadena
        '''
        print("************ cfdi_as_tree ****************")
        xslt_root = etree.parse(tools.file_open(xslt_path))
        return str(etree.XSLT(xslt_root)(cfdi_as_tree))

    def _mx_cfdi_create_cfdi_values(self):
        '''Create the values to fill the CFDI template.
        '''
        self.ensure_one()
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
            'issued': self.journal_id.l10n_mx_address_issued_id,
            'customer': partner_id,
            'fiscal_position': self.company_id.partner_id.property_account_position_id,
            'payment_method': self.mx_cfdi_payment_method_id.code,
            'use_cfdi': self.mx_cfdi_usage,
            'conditions': self._get_string_cfdi(
                self.invoice_payment_term_id.name, 1000) if self.invoice_payment_term_id else False,
        }

        sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
        values.update({'serie': sequence_id.prefix, 'folio':sequence_id.number_next_actual})
        ctx = dict(company_id=self.company_id.id, date=self.invoice_date)
        mxn = self.env.ref('base.MXN').with_context(ctx)
        invoice_currency = self.currency_id.with_context(ctx)
        values['rate'] = ('%.6f' % (
            invoice_currency._convert(1, mxn, self.company_id, self.invoice_date or fields.Date.today(), round=False))) if self.currency_id.name != 'MXN' else False

        values['document_type'] = 'traslado'#'ingreso' if self.type == 'out_invoice' else 'egreso'
        values['payment_policy'] = 'PUE'#self._mx_cfdi_get_payment_policy()
        domicile = self.journal_id.l10n_mx_address_issued_id or self.company_id
        values['domicile'] = '%s %s, %s' % (
                domicile.city,
                domicile.state_id.name,
                domicile.country_id.name,
        )

        values['decimal_precision'] = precision_digits
        subtotal_wo_discount = lambda l: float_round(
            l.price_subtotal / (1 - l.discount/100) if l.discount != 100 else
            l.price_unit * l.quantity, int(precision_digits))
        values['subtotal_wo_discount'] = subtotal_wo_discount
        get_discount = lambda l, d: ('%.*f' % (
            int(d), subtotal_wo_discount(l) - l.price_subtotal)) if l.discount else False
        values['total_discount'] = get_discount
        total_discount = sum([float(get_discount(p, precision_digits)) for p in self.invoice_line_ids])
        values['amount_untaxed'] = '%.*f' % (
            precision_digits, sum([subtotal_wo_discount(p) for p in self.invoice_line_ids]))
        values['amount_discount'] = '%.*f' % (precision_digits, total_discount) if total_discount else None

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
        values['issued_address'] = self._get_mx_cfdi_issued_address()

        return values

    @api.model
    def _mx_cfdi_get_serie_and_folio(self, move):
        sequence_id = self.env['ir.sequence'].search([('name','=','Traslado')], order="id desc", limit=1)
        #name_numbers = list(re.finditer('\d+', move.name))
        serie_number = sequence_id.prefix#move.name[:name_numbers[-1].start()]
        folio_number = sequence_id.number_next_actual#name_numbers[-1].group().lstrip('0')
        return {
            'serie_number': serie_number,
            'folio_number': folio_number,
        }

    def _mx_cfdi_get_invoice_line_cfdi_values(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====

        cfdi_values['price_unit_wo_discount'] = line.price_unit * (1 - (line.discount / 100.0))
        cfdi_values['total_wo_discount'] = invoice.currency_id.round(line.price_unit * line.quantity)
        cfdi_values['discount_amount'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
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
        if move.mx_cfdi_origin:
            origin_type, origin_uuids = move._mx_cfdi_read_cfdi_origin(move.mx_cfdi_origin)
        else:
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
            'issued_address': move._get_mx_cfdi_issued_address(),
            'currency_precision': currency_precision,
            'origin_type': origin_type,
            'origin_uuids': origin_uuids,
            'format_string': _format_string_cfdi,
            'format_float': _format_float_cfdi,
        }

    def _mx_cfdi_get_invoice_cfdi_traslado_values(self):
        ''' Doesn't check if the config is correct so you need to call _mx_cfdi_check_config first.

        :param invoice:
        :return:
        '''
        invoice = self
        cfdi_values = {
            **self._mx_cfdi_get_common_cfdi_traslado_values(invoice),
            'document_type': 'I' if invoice.move_type == 'out_invoice' else 'E',
            'currency_name': invoice.currency_id.name,
            'payment_method_code': (invoice.mx_cfdi_payment_method_id.code or '').replace('NA', '99'),
            'payment_policy': invoice.mx_cfdi_payment_policy,
        }

        # ==== Invoice Values ====
        print("*************** CFDI Values 677 ********************")
        print(cfdi_values)
        print("************************************************ 677")
        invoice_lines = invoice.invoice_line_ids.filtered(lambda inv: not inv.display_type)

        if invoice.currency_id == invoice.company_currency_id:
            cfdi_values['currency_conversion_rate'] = None
        else:
            sign = 1 if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
            total_amount_currency = sign * invoice.amount_total
            total_balance = invoice.amount_total_signed
            cfdi_values['currency_conversion_rate'] = total_balance / total_amount_currency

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

        # ==== Totals ====

        cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_discount'] for vals in cfdi_values['invoice_line_values'])
        cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])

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
                })
                cfdi_values['tax_details_transferred'][tax_res['tax']]['total'] += tax_res['total']
            for tax_res in vals['tax_details_withholding']:
                cfdi_values['tax_details_withholding'].setdefault(tax_res['tax'], {
                    'tax': tax_res['tax'],
                    'tax_type': tax_res['tax_type'],
                    'tax_amount': tax_res['tax_amount'],
                    'tax_name': tax_res['tax_name'],
                    'total': 0.0,
                })
                cfdi_values['tax_details_withholding'][tax_res['tax']]['total'] += tax_res['total']

        cfdi_values['tax_details_transferred'] = list(cfdi_values['tax_details_transferred'].values())
        cfdi_values['tax_details_withholding'] = list(cfdi_values['tax_details_withholding'].values())
        cfdi_values['total_tax_details_transferred'] = sum(vals['total'] for vals in cfdi_values['tax_details_transferred'])
        cfdi_values['total_tax_details_withholding'] = sum(vals['total'] for vals in cfdi_values['tax_details_withholding'])
        print("************* CFDI Values final ***************************************************************************")
        print(cfdi_values)
        print("************* CFDI Values final ***************************************************************************")
        return cfdi_values

    def _mx_cfdi_decode_cfdi(self, cfdi_data=None):
        # OVERRIDE

        def get_node(cfdi_node, attribute, namespaces):
            if hasattr(cfdi_node, 'Complemento'):
                node = cfdi_node.Complemento.xpath(attribute, namespaces=namespaces)
                return node[0] if node else None
            else:
                return None

        vals = super()._mx_cfdi_decode_cfdi(cfdi_data=cfdi_data)

        if vals.get('cfdi_node') is None:
            return vals

        cfdi_node = vals['cfdi_node']

        carta_porte_node = get_node(
            cfdi_node,
            'cartaporte20:CartaPorte',
            {'cartaporte20': 'http://www.sat.gob.mx/CartaPorte20'},
        ) or {}

        vals.update({
            'carta_porte_node': carta_porte_node,
            'carta_porte_transp_internac': carta_porte_node.get('TranspInternac', ''),
            'carta_porte_entrada_salida': carta_porte_node.get('EntradaSalidaMerc', ''),
            'carta_porte_pais_orde': carta_porte_node.get('PaisOrigenDestino', ''),
            'carta_porte_via_ensa': carta_porte_node.get('ViaEntradaSalida', ''),
            'carta_porte_total_dist': carta_porte_node.get('TotalDistRec'),
        })

        return vals

    def _mx_cfdi_create_cfdi_traslado(self):
        '''Creates and returns a dictionnary containing 'cfdi' if the cfdi is well created, 'error' otherwise.
        '''
        self.ensure_one()
        qweb = self.env['ir.qweb']
        error_log = []
        company_id = self.company_id
        pac_name = company_id.mx_cfdi_pac
        values = self._mx_cfdi_create_cfdi_values()
        
        # -----------------------
        # Check the configuration
        # -----------------------
        # -Check certificate
        certificate_ids = company_id.mx_cfdi_certificate_ids
        certificate_id = certificate_ids.sudo().get_valid_certificate()
        if not certificate_id:
            error_log.append(_('No valid certificate found'))

        # -Check PAC
        if pac_name:
            pac_test_env = company_id.mx_cfdi_pac_test_env
            pac_username = company_id.mx_cfdi_pac_username
            pac_password = company_id.mx_cfdi_pac_password
            if not pac_test_env and not (pac_username and pac_password):
                error_log.append(_('No PAC credentials specified.'))
        else:
            error_log.append(_('No PAC specified.'))

        if error_log:
            return {'error': _('Please check your configuration: ') + create_list_html(error_log)}

        # -Compute date and time of the invoice
        time_invoice = datetime.strptime(str(datetime.now().hour)+':'+str(datetime.now().minute)+':'+str(datetime.now().second),
                                         DEFAULT_SERVER_TIME_FORMAT).time()
        # -----------------------
        # Create the EDI document
        # -----------------------
        #version = self.mx_cfdi_get_pac_version()

        # -Compute certificate data

        values['date'] = datetime.combine(
            fields.Datetime.from_string(self.invoice_date), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')
        values['certificate_number'] = certificate_id.serial_number
        values['certificate'] = certificate_id.sudo().get_data()[0]

        # -Compute cfdi
        cfdi_values = self._mx_cfdi_get_invoice_cfdi_traslado_values()
        cfdi_values['date'] = datetime.combine(
            fields.Datetime.from_string(self.invoice_date), time_invoice).strftime('%Y-%m-%dT%H:%M:%S')
        print(cfdi_values)
        cfdi = self.env.ref('mx_cfdi_traslado.cfdiv33t')._render(cfdi_values)#qweb._render(CFDI_TEMPLATE_33, values=values)
        print(cfdi)
        #raise UserError(_(cfdi))
        #cfdi_1 = qweb._render(CFDI_TEMPLATE_33_1, values=values)
        #node_sello = 'Sello'
        #attachment = self.env.ref('mx_cfdi.xsd_cached_cfdv33_xsd', False)
        #xsd_datas = base64.b64decode(attachment.datas) if attachment else b''

        decoded_cfdi_values = self._mx_cfdi_decode_cfdi(cfdi_data=cfdi.decode('UTF-8'))
        print(values['certificate'])
        cfdi_cadena_crypted = cfdi_values['certificate'].sudo().get_encrypted_cadena(decoded_cfdi_values['cadena'])
        decoded_cfdi_values['cfdi_node'].attrib['Sello'] = cfdi_cadena_crypted
        #raise UserError(_(decoded_cfdi_values))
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

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    #product_sat_id = fields.Many2one('product.unspsc.code', string="Bienes transportados")#BienesTransp
    #stcc_id = fields.Many2one('catalogo.stcc', string="Clave STCC")#ClaveSTCC
    #uom_sat_id = fields.Many2one('product.unspsc.code', string="Clave unidad")#ClaveUnidad
    
    cfdi_traslado = fields.Boolean(related="move_id.cfdi_traslado",string='CFDI de traslado')
    material_peligroso = fields.Selection([
        ('si','Si'),
        ('no','No')],string='Material peligroso')#MaterialPeligroso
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
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte")
    origen = fields.Char(default="OR123456")
    destino = fields.Char(default="DE123456")

    @api.onchange('product_id')
    def onchange_translado_product(self):
        for line in self:
            print(line.move_id.mx_cfdi_traslado)
            if line.move_id.cfdi_traslado:
                line.price_unit = 1
                line.account_id = line.product_id.categ_id.property_account_income_categ_id.id
            line.currency_id = self.product_id.currency_id.id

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
    line_id = fields.Many2one('account.move.line', 'Linea de mercancia')

class GuiaIdentificacion(models.Model):
    _name = 'guia.identificacion'
    _description = 'Guias de identificación'

    name = fields.Char('Numero de guia', required=True)#Identificacion
    desc_guia = fields.Char('Descripción', required=True)#dentificacion
    peso_guia = fields.Char('Peso', required=True)#GuiaIdentificacion
    line_id = fields.Many2one('account.move.line', 'Linea de mercancia')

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
    line_id = fields.Many2one('account.move.line', 'Linea de mercancia')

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
    line_id = fields.Many2one('account.move.line', 'Linea de mercancia')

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
    move_id = fields.Many2one('account.move','Carta')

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

    move_id = fields.Many2one('account.move','Carta')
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
    move_id = fields.Many2one('account.move','Carta')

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
    move_id = fields.Many2one('account.move','Carta')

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
    move_id = fields.Many2one('account.move','Carta')

    @api.onchange('operator_id')
    def onchange_operator(self):
        self.country_code = ''
        if self.operator_id.country_id:
            self.country_id = self.operator_id.country_id.id
            self.country_code = self.operator_id.country_id.code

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

    move_id = fields.Many2one('account.move',string='Traslado')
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