
from odoo import api, models, fields

class ResPartner(models.Model):
	_inherit = 'res.partner'

	qr_constancia = fields.Image("QR Constancia", max_width=1920, max_height=1920)

class ResCompany(models.Model):
	_inherit = 'res.company'

	qr_constancia = fields.Image("QR Constancia", max_width=1920, max_height=1920)
