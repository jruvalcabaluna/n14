
from odoo import api, models, fields

class ProductTemplate(models.Model):
	_inherit = 'product.template'

	objeto_impuesto = fields.Selection([
		('01','No es objeto de impuesto'),
		('02','Si es objeto de impuesto'),
		('03','Sí es objeto del impuesto y no esta obligado al desglose')], string="Objeto de impuesto", required=True, default='02')