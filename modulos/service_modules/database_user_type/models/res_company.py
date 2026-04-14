

from odoo import api, models, fields

class ResCompany(models.Model):
	_inherit = 'res.company'

	db_state = fields.Selection([
		('imp','Implementación'),
		('base','Plantilla base'),
		('demo','Demo'),
		('test','Pruebas'),
		('pro','Productiva')], string="Estado de la base", required=True)