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


import odoo.addons.decimal_precision as dp
import base64
from decimal import Decimal

from datetime import datetime
from odoo.tools import DEFAULT_SERVER_TIME_FORMAT

from odoo import fields, models, api, _
from odoo.exceptions import UserError

try:
    from OpenSSL import crypto
except ImportError:
    _logger.warning('OpenSSL library not found. If you plan to use mx_cfdi, please install the library from https://pypi.python.org/pypi/pyOpenSSL')


class AccountInvoice(models.Model):
    _inherit = 'account.move'
    
    use_cp = fields.Boolean('Usar carta porte')

    #################### Nodo carta porte #######################
    country_id = fields.Many2one('res.country', 'Pais origen/destino')
    in_out_merc = fields.Selection([('Entrada','Entrada'),('Salida','Salida')], string="Entrada o salida de mercancia")
    transporte_internacional = fields.Selection([
        ('Si','Si'),
        ('No','No')], string="Internacional", default="No")

    #################### Nodo ubicaciones ########################
    totaldist_rec = fields.Float(string="Total distancia recorrida", default=0.0)
    ubicacion_ids = fields.One2many('translado.ubicaciones','move_id',string="Ubicaciones")

    #################### Nodo mercancias #########################
    mercancia_ids = fields.One2many('mercancia.line','invoice_id',string='Mercancias')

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
    numlic = fields.Char('N° licencia')
    #pt_ids = fields.One2many('partes.transporte','invoice_id','Partes transporte')
    
    peso_total = fields.Float('Peso neto total', default=0.0)
    total_merc = fields.Integer('Numero total de mercancias', default=0)
    pbruto_total = fields.Float('Peso bruto total', default=0)
    unidad_peso = fields.Many2one('product.unspsc.code',string='Unidad de peso')
    cargo_tasacion = fields.Float(string='Cargo por tasacion')
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte", default="01")

    def action_process_edi_web_services(self):
        if self.use_cp:
            mp_ids = []
            totalpeso = 0.0
            for mercancia in self.mercancia_ids:
                mp_id = self.env['catalogo.cp'].sudo().search([('code','=',mercancia.product_id.unspsc_code_id.code)])
                print("*********************************** mp_id *************************************")
                print(mp_id)
                print(mp_id.mp)
                if mp_id:
                    if mp_id.mp in ['1','0,1']:
                        if not mercancia.material_peligroso:
                            mp_ids.append(mercancia.product_id.name)
                        mercancia.sat_code_digit = mp_id.mp
                        mercancia.sudo().write({'material_peligroso': 'No','sat_code_digit': mp_id.mp})

                totalpeso += round(mercancia.pesokg, 2)
 
            if len(mp_ids) > 0:
                print('Los siguiente productos estan clasificados como material peligroso y no estan señalados como tal: \n'+str(mp_ids))

            self.write({'pbruto_total': totalpeso, 'peso_total': totalpeso})

        return super().action_process_edi_web_services()

    def action_set_sat_code(self):
        for inv in self:
            for mercancia in inv.mercancia_ids:
                try:
                    mp_id = self.env['catalogo.cp'].sudo().search([('code','=',mercancia.x_sat_code.code)])
                    print("*********************************** mp_id *************************************")
                    print(mp_id)
                    print(mp_id.mp)
                    if mp_id:
                        if mp_id.mp in ['1','0,1']:
                            print("************************* Si es material peligroso ********************************************")
                            #if not mercancia.material_peligroso:
                            #    mp_ids.append(mercancia.product_id.name)
                            mercancia.sat_code_digit = mp_id.mp
                            mercancia.material_peligroso = 'No'
                            mercancia.sudo().write({'sat_code_digit': mp_id.mp, 'material_peligroso': 'No'})
                except Exception as e:
                    print(e)
                pass


    def action_post(self):
        if self.use_cp:
            mp_ids = []
            totalpeso = 0.0
            for mercancia in self.mercancia_ids:
                mp_id = self.env['catalogo.cp'].sudo().search([('code','=',mercancia.product_id.unspsc_code_id.code)])
                print("****************************** mp id ******************************")
                print(mp_id)
                if mp_id:
                    if mp_id.mp in ['1','0,1']:
                        if not mercancia.material_peligroso:
                            mp_ids.append(mercancia.product_id.name)
                        print("********************************** mp ********************************")
                        print(mp_id.mp)
                        mercancia.sat_code_digit = mp_id.mp
                        mercancia.sudo().write({'material_peligroso': 'No','sat_code_digit': mp_id.mp})

                totalpeso += mercancia.pesokg

            if len(mp_ids) > 0:
                #raise UserError(_('Los siguiente productos estan clasificados como material peligroso y no estan señalados como tal: \n'+str(mp_ids)))
                print('Los siguiente productos estan clasificados como material peligroso y no estan señalados como tal: \n'+str(mp_ids))

            self.write({'pbruto_total': totalpeso, 'peso_total': totalpeso})

            ub_ids = []
            dist_rec = 0.0
            for ub in self.ubicacion_ids:
                dist_rec += ub.dist_rec
            
                if ub.tipo_ubicacion not in ub_ids:
                    ub_ids.append(ub.tipo_ubicacion)

            self.write({'totaldist_rec': dist_rec})

            if 'Origen' not in ub_ids:
                raise UserError(_('Se debe colocar al menos una ubigación tipo Origen'))


            if 'Destino' not in ub_ids:
                raise UserError(_('Se debe colocar al menos una ubigación tipo Destino'))

        return super().action_post()

    @api.onchange('ubicacion_ids')
    def onchange_ubicacion(self):
        dist = 0.0
        print("onchange_ubicacion")
        for rec in self:
            print(rec)
            for ubi in rec.ubicacion_ids:
                print(ubi)
                dist += ubi.dist_rec
                print(dist)
        rec.totaldist_rec = dist 

    @api.onchange('mercancia_ids')
    def onchange_mercancias(self):
        if self.use_cp and not self.unidad_peso:
            raise UserError(_('Para agregar la mercancia, primero hay que agregar la unidad de peso'))

        self.total_merc = len(self.mercancia_ids)
        ptotal = 0.0
        for mercancia in self.mercancia_ids:
            ptotal += mercancia.pesokg

        self.pbruto_total = ptotal
        self.peso_total = ptotal

    @api.model
    def mx_cfdi_get_et_etree(self, cfdi):
        """Get the ComercioExterior node from the cfdi.
        :param cfdi: The cfdi as etree
        :return: the ComercioExterior node
        """
        if not hasattr(cfdi, 'Complemento'):
            return None

        attribute = 'cartaporte20:CartaPorte[1]'
        namespace = {'cartaporte20':'http://www.sat.gob.mx/CartaPorte20'}
        node = cfdi.Complemento.xpath(attribute, namespaces=namespace)
        return node[0] if node else None

    @api.onchange('use_cp')
    def onchange_use_cp(self):
        self.amvm = 2000

class AccountInvoiceLine(models.Model):
    _inherit = 'account.move.line'
    
    use_cp = fields.Boolean('Usar carta porte')
    material_peligroso = fields.Selection([
        ('Si','Si'),
        ('No','No')],string='Material peligroso')#MaterialPeligroso
    material_id = fields.Many2one('catalogo.material',string="Material")#CveMaterialPeligroso
    dimensiones = fields.Char('Dimensiones')
    embalaje = fields.Selection([
        ('si','Si'),
        ('no','No')],string='Embalaje')
    descemb = fields.Char('Descripción embalaje')
    pesokg = fields.Float('Peso en kg')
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
    currency_id2 = fields.Many2one('res.currency', 'Moneda2')
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte")
    sat_code_digit = fields.Char()

    # @api.onchange('product_id')
    # def onchange_translado_product(self):
    #     for line in self:
    #         if line.invoice_id.use_cp:
    #             line.price_unit = 1
    #             line.account_id = line.product_id.categ_id.property_account_income_categ_id.id

    #         if line.product_id.mx_cfdi_code_sat_id:
    #             line.sat_code_digit = line.product_id.mx_cfdi_code_sat_id.code[-1]

    @api.onchange('peso_bruto', 'peso_neto')
    def onchange_qty(self):
        if self.peso_bruto > 0:
            self.peso_tara = self.peso_bruto 
            if self.peso_neto > 0:
                self.peso_tara -= self.peso_neto