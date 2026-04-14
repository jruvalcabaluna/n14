
from odoo import api, fields, models

class ProductProduct(models.Model):
	_inherit = 'product.product'


	is_medicament = fields.Boolean(string="Medicamento")
	is_vaccine = fields.Boolean(string="Vacuna")
	is_consultation = fields.Boolean(string="Consulta")
	is_lab_test = fields.Boolean(string='Estudio de laboratorio')

class ProductTemplate(models.Model):
	_inherit = 'product.template'


	is_medicament = fields.Boolean(string="Medicamento")
	is_vaccine = fields.Boolean(string="Vacuna")
	is_consultation = fields.Boolean(string="Consulta")
	is_lab_test = fields.Boolean(string='Estudio de laboratorio')
	vaccine_stage = fields.Selection([
		('child','Infantil 0-9 años'),
		('teen','Adolocente 10-19 años'),
		('adult','Adulto 20-59 años'),
		('grand','Adulto mayor 60+')], string="Etapa de vacuna")