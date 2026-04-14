# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OdooERP, Open Source Management Solution
#
#    Copyright (c) 2021 Nubus ERP - https://www.nubuserp.com/
#    All Rights Reserved.
#    info Nubus ERP
############################################################################
#    Coded by: 
#             Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
############################################################################

from odoo import api, fields, models, _

class ResourceCalendar(models.Model):
    _inherit = 'resource.calendar'

    @api.onchange('appointment_date')
    def onchange_appointment_date(self):
        print(self.appointment_date)

    institution_id = fields.Many2one('res.partner', 'Consultorio', domain=[('is_institution','=',True)])
    is_institution = fields.Boolean(related='institution_id.is_institution', string='Institucion')
    appoinment_duration = fields.Integer(string='Duración estandar de la consulta')
    interval = fields.Selection([
        ('m','Minutos'),
        ('h','Horas')
        ], string="Intervalo")
    schedule_ids = fields.One2many('medical.appointment.schedule', 'resource_id', 'Horarios')
    appointment_date = fields.Date('Dia')


class ResourceCalendarAttendance(models.Model):
    _inherit = 'resource.calendar.attendance'

    interval = fields.Selection([
        ('m','Minutos'),
        ('h','Horas')
        ], string="Intervalo")
