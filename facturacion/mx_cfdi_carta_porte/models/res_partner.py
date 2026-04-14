
from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    operador = fields.Boolean('Es operador')
    tipofigura = fields.Selection([
        ('01','Operador'),
        ('02','Propietario'),
        ('03','Arrendador'),
        ('04','Notificado')], 'Tipo')
    parte = fields.Selection([
        ('PT01','Camión unitario'),
        ('PT02','Camión'),
        ('PT03','Tractocamión'),
        ('PT04','Remolque'),
        ('PT05','Semirremolque'),
        ('PT06','Vehículo ligero de carga'),
        ('PT07','Grúa'),
        ('PT08','Aeronave'),
        ('PT09','Barco o buque'),
        ('PT10','Carro o vagón'),
        ('PT11','Contenedor'),
        ('PT12','Locomotora')],'Parte transporte')
    numlic = fields.Char('N° licencia')
    country_id = fields.Many2one('res.country', required=True, default=156)
    #mx_cfdi_colony = fields.Many2one('catalogo.colonia')
    #transportista = fields.Boolean('Transportista')