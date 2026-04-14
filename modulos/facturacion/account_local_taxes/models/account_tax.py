from odoo import api, fields, models, _

class AccountTax(models.Model):
	_inherit = 'account.tax'

	local = fields.Boolean(string='Impuesto Local', default=False)