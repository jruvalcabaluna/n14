
from odoo import api, models, fields, _

class ProductPublicCategory(models.Model):
	_inherit = 'product.public.category'

	category_type = fields.Selection([
		('c','Cursos'),
		('p','Productos')])