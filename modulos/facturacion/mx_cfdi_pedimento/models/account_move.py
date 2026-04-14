
from odoo import api, models, fields

class AccountMoveLine(models.Model):
	_inherit = 'account.move.line'

	pedimento = fields.Char(string="Pedimento")