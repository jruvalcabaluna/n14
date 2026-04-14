# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from datetime import date,datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class medical_patient_job_line(models.Model):
    _name = "medical.patient.job.line"
    _description = 'medical_patient_job_line'
    
    patient_id = fields.Many2one('medical.patient', string="Paciente")
    patient_history_id = fields.Many2one('medical.patient.history', string="Historico")
    ocupations = fields.Text(string="Ocupacion")
    activities = fields.Text(string="Actividades Realizadas")
    accidents = fields.Text(string="Accidentes de Trabajos")
    risks = fields.Text(string="Riesgo Ocupacional")