
from odoo import api, models, fields

class ProductTemplate(models.Model):
	_inherit = 'product.template'

	predial = fields.Boolean(string="Predial")
	numero_predial = fields.Char(string="Número predial")