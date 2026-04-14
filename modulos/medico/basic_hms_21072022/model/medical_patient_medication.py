# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime

class medical_patient_medication(models.Model):
    _name = 'medical.patient.medication'

    medicament = fields.Many2one('medical.medicament',string='Medicamento',required=True)
    medical_patient_medication_id1 = fields.Many2one('medical.patient',string='Medicacion')
    is_active = fields.Boolean(string='Activo', default = True)
    start_treatment = fields.Datetime(string='Inicio del Tratamiento',required=True)
    course_completed = fields.Boolean(string="Curso Completado")
    doctor_physician_id = fields.Many2one('medical.physician',string='Enfermero(a)')
    indication = fields.Many2one('medical.pathology',string='Indicacion')
    end_treatment = fields.Datetime(string='Fin del Tratamiento',required=True)
    discontinued = fields.Boolean(string='Descontinuado')
#     form = fields.Many2one('medical.drug.form',string='Form')
    route = fields.Many2one('medical.drug.route',string=" Via de Administracion ")
    dose = fields.Float(string='Dosis')
    qty = fields.Integer(string='X')
    dose_unit = fields.Many2one('medical.dose.unit',string='Unidad Dosis')
    duration = fields.Integer(string="Duracion del Tratamiento")
    duration_period = fields.Selection([('minutes','Minutos'),
                                        ('hours','horas'),
                                        ('days','Dias'),
                                        ('weeks','Semanas'),
                                        ('months','Meses'),
                                        ('years','Años'),
                                        ('indefine','Indefinido')],string='Periodo del Tratamiento')
    common_dosage = fields.Many2one('medical.medication.dosage',string='Frequencia')
    admin_times = fields.Char(string='Horas de Administracion')
    frequency = fields.Integer(string='Frequencia')
    frequency_unit = fields.Selection([('seconds','Segundos'),
                                       ('minutes','Minutos'),
                                       ('hours','Horas'),
                                       ('days','Dias'),
                                       ('weeks','Semanas'),
                                       ('weeks','Semanas'),
                                       ('wr','Cuando se Requiere')],string='Unidad')
    notes =fields.Text(string='Notas')
    medical_patient_medication_id = fields.Many2one('medical.patient','Paciente')
#     new_born_id =  fields.Many2one('medical.newborn', 'New Born')

class MedicalAnticonceptive(models.Model):
    _name = 'medical.anticonceptive'
    _description = 'Anticonceptivos'

    code = fields.Char('Codigo')
    name = fields.Char('Nombre')
    patient_id = fields.Many2one('medical.patient','Paciente')
    patient_history_id = fields.Many2one('medical.patient.history','Historico paciente')