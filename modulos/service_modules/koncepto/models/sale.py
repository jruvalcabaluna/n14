
from odoo import api, models, fields

class SaleOrder(models.Model):
	_inherit = 'sale.order'

	consignacion = fields.Boolean('Es consignación')

	@api.onchange('consignacion')
	def onchange_consignacion(self):
		warehouse_id = self.env['stock.warehouse'].sudo().search([('name','=','Consignacion')])
		if not warehouse_id:
			warehouse_id = self.env['stock.warehouse'].sudo().create(
				{'name': 'Consignacion',
				'code': 'CS',})
		self.warehouse_id = warehouse_id.id

class SaleOrderLine(models.Model):
	_inherit = 'sale.order.line'

	copias = fields.Char('Copias')
	tintas = fields.Selection(
		[('CMYK','CMYK'),
		('Pantone','Pantone')], 'Tintas')
	papel = fields.Char('Papel')
	size = fields.Char('Tamaño final')
	barniz = fields.Selection(
		[('A','Ninguno',),
		('B','Barniz Maq.'),
		('C','Plastificado'),
		('D','UV Brillante'),
		('E','UV Mate')], 'Barniz')
	terminado = fields.Selection(
		[('A','Ninguno'),
		('B','Suaje',),
		('C','Doblez',),
		('D','Pegado',),
		('E','Engrapado',),
		('F','Corte')], 'Terminado')
	tinta_tipo = fields.Char('Tipo de tinta')