
from odoo import api, models, fields

class ProductTemplate(models.Model):
	_inherit = 'product.template'

	cuaderno = fields.Boolean('Es un cuaderno', tracking=True)
	tunion = fields.Char('Union', tracking=True)
	tipo_rayado = fields.Char('Tipo de rayado', tracking=True)
	color = fields.Char('Color', tracking=True)
	formato = fields.Char('Formato', tracking=True)
	numero_hojas = fields.Char('N° hojas', tracking=True)