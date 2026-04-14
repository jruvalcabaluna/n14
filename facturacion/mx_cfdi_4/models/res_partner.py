
from odoo import api, models, fields

class ResPartner(models.Model):
	_inherit = 'res.partner'


	zip = fields.Char(required=True)
	property_account_position_id = fields.Many2one(required=True)
	mx_cfdi_payment_method_id = fields.Many2one('mx_cfdi.payment.method',
		string='Forma de Pago',
		help='Indica la forma en que fue/sera pagada la factura.',
		default=lambda self: self.env.ref('mx_cfdi.payment_method_otros',
										  raise_if_not_found=False))
	mx_cfdi_usage = fields.Selection([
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
	], 'Uso CFDI', default='G03',
		help='Used in CFDI 4.0 to express the key to the usage that will '
		'gives the receiver to this invoice. This value is defined by the '
		'customer. \nNote: It is not cause for cancellation if the key set is '
		'not the usage that will give the receiver of the document.')

	@api.onchange('vat')
	def onchange_vat_cfdi(self):
		if self.vat == 'XAXX010101000':
			fiscal_position = self.env['account.fiscal.position'].sudo().search([('code','=','616')])
			if fiscal_position:
				self.property_account_position_id = fiscal_position.id

class AccountFiscalPosition(models.Model):
	_inherit = 'account.fiscal.position'

	code = fields.Char('Código')