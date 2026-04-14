
from odoo import api, fields, models, _

class ResCompany(models.Model):
    _inherit = 'res.company'

    company_type = fields.Selection([
        ('i','Individual'),
        ('e','Empresa')], string="Tipo de perfil", default='i')
    doctor_id = fields.Many2one('medical.physician', string="Doctor principal")
    social_asistance =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="Realiza asistencia social?", default="no")