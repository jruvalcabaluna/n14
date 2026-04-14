
from odoo import api, models, fields
from odoo.exceptions import UserError

class AccountJournal(models.Model):
	_inherit = 'account.journal'

	own_sequence = fields.Boolean('Secuencia personalizada')
	prefix = fields.Char('Prefijo')
	sequence_number = fields.Integer('Numero siguiente', default=1)