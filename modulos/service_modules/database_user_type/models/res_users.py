

from odoo import api, models, fields

class ResUsers(models.Model):
	_inherit = 'res.users'

	user_price_type = fields.Selection([
		('xlight','Super ligero'),
		('light','Ligero'),
		('normal','Normal'),
		('test','Pruebas'),
		('multi','Usuario multi'),
		('read','Consulta'),
		('partner','Distribuidor')], string="Tipo de usuario", required=True)