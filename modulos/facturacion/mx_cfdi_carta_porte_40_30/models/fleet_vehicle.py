
from odoo import api, models, fields

class FleetVehicle(models.Model):
    _inherit = 'fleet.vehicle'

    permsct = fields.Many2one('permiso.sct','Permiso SCT')
    numpermsct = fields.Char('N° permiso SCT')
    cvehicular = fields.Many2one('config.autoparte', 'Configuración vehicular')
    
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

    aseguradora = fields.Char('Aseguradora')
    poliza_seguro = fields.Char('N° poliza')

    remolque_ids = fields.One2many('transporte.remolque','fleet_id','Remolques')

class TransporteRemolque(models.Model):
    _inherit = 'transporte.remolque'

    fleet_id = fields.Many2one('fleet.vehicle','Vehiculo')