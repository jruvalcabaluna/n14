
from odoo import api, models, fields, _


class MercanciaLine(models.Model):
	_inherit = 'mercancia.line'
	
	# 	- Mercancias Medicamentos -	  #
	medicina = fields.Boolean(string="Es medicamento?")
	sector_cofepris = fields.Many2one('sector.cofepris', string="Sector COFEPRIS")
	nombre_ingredienteactivo = fields.Char(string="Nombre ingrediente activo")
	nombre_quimico = fields.Char(string="Nombre quimico")
	denominacion_genericaprod = fields.Char(string="Denominacion generica")
	denominacion_distintivaprod = fields.Char(string="Denominacion distintiva")
	fabricante = fields.Char(string="Fabricante")
	fecha_caducidad = fields.Date(string="Fecha de caducidad")
	lote_medicamento = fields.Char(string="Lote de medicamento")
	forma_farmaceutica = fields.Many2one('forma.farmaceutica', string="Forma farmaceutica")
	condiciones_esptransp = fields.Many2one('condiciones.especiales', string="Condiciones especiales de transporte")
	registro_sanitariofolioautorizacion = fields.Char(string="Registro sanitario")
	permiso_importacion = fields.Char(string="Permiso de importacion")
	folio_impovucem = fields.Char(string="Folio de importacion VUCEM")
	numcas = fields.Char(string="Numero Chemical Abstracts Service")
	razon_socialempimp = fields.Char(string="Nombre o razón social de la empresa importadora")
	numregsanplag_cofepris = fields.Char(string="Nuúmero de registro sanitario para plaguicidas")
	datos_fabricante = fields.Char(string="Nombre o razón social de la empresa que produce")
	datos_formulador = fields.Char(string="Nombre o razón social de la empresa que formula")
	datos_maquilador = fields.Char(string="Nombre o razón social de la empresa que maquila")
	uso_autorizado = fields.Char(string="Uso autorizado del plaguicida")

	# Sección Mercancias #
	logistica = fields.Selection([
		('I','Inversa '),
		('R','Recoleccion'),
		('D','Devolucion')], string="Logistica Inversa/Recoleccion/Devolucion")

	logistic = fields.Boolean('Logistica', help='Inversa/Recolección/Devolución')

class RegimenAduanero(models.Model):
	_name = 'regimen.aduanero'
	_description = 'Regimen Aduanero'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")
	impoexp = fields.Selection([
		('E','Entrada'),
		('S','Salida'),
		('ES','Entrada/Salida')], string="Importacion/Exportacion")

class RegistroIstmo(models.Model):
	_name = 'registro.istmo'
	_description = 'Registro ISTMO'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")

class SectorCofepris(models.Model):
	_name = 'sector.cofepris'
	_description = 'Sector COFEPRIS'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")

class FormaFarmaceutica(models.Model):
	_name = 'forma.farmaceutica'
	_description = 'Forma Farmaceutica'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")

class CondicionesEspeciales(models.Model):
	_name = 'condiciones.especiales'
	_description = 'Condiciones Especiales'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")

class DocumentacionAduanera(models.Model):
	_name = 'documentacion.aduanera'
	_description = 'Documentacion aduanera'

	code = fields.Char(string="Codigo")
	name = fields.Char(string="Nombre")

class TransporteContenedor(models.Model):
	_inherit = 'transporte.contenedor'

	idccp_relacionado = fields.Char(string="ID CP Relacionado")
	placa_vmccp = fields.Char(string="Placa VMCCP")
	fecha_certificacionccp = fields.Datetime(string="Fecha y hora de certificación CP")