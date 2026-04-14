

from odoo import _, api, fields, models, tools, SUPERUSER_ID

class CatalogoCP(models.Model):
    _name = 'catalogo.cp'
    _description = 'Código carta porte'

    code = fields.Char('Código')
    name = fields.Char('Descripción')
    similar_desc = fields.Char('Palabras similares')
    mp =  fields.Char('Material peligroso')

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    cp_sat_code_id = fields.Many2one('catalogo.cp', 'Codigo carta porte')

    @api.onchange('unspsc_code_id')
    def onchange_unspsc_cp(self):
        if self.unspsc_code_id:
            sat_id = self.unspsc_code_id.code
            if self.unspsc_code_id.code == '01010101':
                sat_id = self.unspsc_code_id.name[1:]
            print(sat_id)
            code = self.env['catalogo.cp'].sudo().search([('code','=',sat_id)])
            if code:
                self.cp_sat_code_id = code.id
            else:
                self.cp_sat_code_id = False

    def action_set_cp(self):
        product_ids = self.env['product.template'].sudo().search([])
        for product in product_ids:
            if product.unspsc_code_id:
                code = self.env['catalogo.cp'].sudo().search([('code','=',product.unspsc_code_id.code)])
                if code:
                    product.sudo().write({'cp_sat_code_id': code.id})
                else:
                    product.sudo().write({'cp_sat_code_id': False})

class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.onchange('unspsc_code_id')
    def onchange_unspsc_cp(self):
        if self.unspsc_code_id:
            sat_id = self.unspsc_code_id.code
            if self.unspsc_code_id.code == '01010101':
                code = self.env['catalogo.cp'].sudo().search([('code','=',sat_id)])
                if not bool(code):
                    sat_id = self.unspsc_code_id.code[1:]
            print(sat_id)
            code = self.env['catalogo.cp'].sudo().search([('code','=',sat_id)])
            if code:
                self.cp_sat_code_id = code.id
            else:
                self.cp_sat_code_id = False

    def action_set_cp(self):
        product_ids = self.env['product.product'].sudo().search([])
        for product in product_ids:
            if product.unspsc_code_id:
                sat_id = product.unspsc_code_id.name
                if product.unspsc_code_id.name == '01010101':
                    sat_id = product.unspsc_code_id.name[1:]

                code = self.env['catalogo.cp'].sudo().search([('name','=',sat_id)])
                if code:
                    product.sudo().write({'cp_sat_code_id': code.id})
                else:
                    product.sudo().write({'cp_sat_code_id': False})

class MercanciaLine(models.Model):
    _name = 'mercancia.line'
    _description = 'Mercancias'

    use_cp = fields.Boolean('Usar carta porte')
    name = fields.Text(string='Descripción', required=True)
    uom_id = fields.Many2one('uom.uom', string='Unidad de producto',
        ondelete='set null', index=True)
    company_id = fields.Many2one('res.company', string='Company',
        related='invoice_id.company_id', store=True, readonly=True, related_sudo=False)
    product_id = fields.Many2one('product.product', string='Mercancia',
        ondelete='restrict', index=True)
    quantity = fields.Float(string='Quantity', digits='Product Unit of Measure',
        required=True, default=1)
    material_peligroso = fields.Selection([
        ('Sí','Sí'),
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
    currency_id = fields.Many2one('res.currency', 'Moneda')
    tipo_transporte = fields.Selection([
        ('01','Autotransporte'),
        ('02','Maritimo'),
        ('03','Aereo'),
        ('04','Ferroviario'),], string="Tipo de transporte")
    sat_code_digit = fields.Char()
    invoice_id = fields.Many2one('account.move','Factura')
    picking_id = fields.Many2one('stock.picking','Poliza')
    price_unit = fields.Float(string='Unit Price', required=True, digits='Product Price', default=1.0)

    @api.onchange('product_id')
    def onchange_translado_product(self):
        for line in self:
            line.price_unit = 1
            line.pesokg = 1
            line.currency_id = 33
            if line.product_id:
                line.name = line.product_id.name
                line.uom_id = line.product_id.uom_id.id
                if line.product_id.weight > 0:
                    line.pesokg = line.product_id.weight

            if line.product_id.unspsc_code_id:
                line.sat_code_digit = line.product_id.cp_sat_code_id.mp
            else:
                line.sat_code_digit = ''

    @api.onchange('peso_bruto', 'peso_neto')
    def onchange_qty(self):
        if self.peso_bruto > 0:
            self.peso_tara = self.peso_bruto 
            if self.peso_neto > 0:
                self.peso_tara -= self.peso_neto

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
    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')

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

    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')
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
    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')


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
    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')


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
    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')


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
    invoice_id = fields.Many2one('account.move','Factura')
    picking_id = fields.Many2one('stock.picking','Picking')

class ParteTransporte(models.Model):
    _name = 'parte.transporte'
    _description = 'Parte transporte'

    code = fields.Char('Clave')
    name = fields.Char('Descripción')

class TransladoUbicaciones(models.Model):
    _name = 'translado.ubicaciones'
    _description = 'Ubicaciones'

    pick_id = fields.Many2one('stock.picking','Picking')
    move_id = fields.Many2one('account.move','Factura')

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
