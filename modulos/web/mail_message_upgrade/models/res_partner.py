from odoo import api, fields, models, _

class ResPartner(models.Model):
	_inherit = 'res.partner'

	mail_message_ids = fields.One2many('mail.message','partner_id',string='Log')

class ResUsers(models.Model):
	_inherit = 'res.users'

	mail_message_ids = fields.One2many('mail.message','create_uid',string='Log')

	def action_print_context(self):
		print(self._context)
		print(self.id)