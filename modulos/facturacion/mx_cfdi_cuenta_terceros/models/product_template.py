
from odoo import api, models, fields, _


class ProductTemplate(models.Model):
	_inherit = 'product.template'

	use_in_xml = fields.Boolean('Usar en xml', default=False)
	third_account = fields.Boolean('A cuenta de terceros', default=False)

class ProductProduct(models.Model):
	_inherit = 'product.product'

	use_in_xml = fields.Boolean('Usar en xml', default=False)
	third_account = fields.Boolean('A cuenta de terceros', default=False)