# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime

class medical_patient_medication1(models.Model):
    _name = 'medical.patient.medication1'
    _rec_name = 'medical_patient_medication_id'

    medical_medicament_id = fields.Many2one('medical.medicament',string='Medicamento',required=True)
    medical_patient_medication_id = fields.Many2one('medical.patient',string='Medicacion')
    is_active = fields.Boolean(string='Activo', default = True)
    orphan = fields.Boolean(string="Medicamento Huerfano?")
#     new_born_id =  fields.Many2one('medical.newborn', 'New Born')
    start_treatment = fields.Datetime(string='Inicio del Tratamiento',required=True)
    course_completed = fields.Boolean(string="Curse Completado")
    doctor_physician_id = fields.Many2one('medical.physician',string='Enfermero')
    indication_pathology_id = fields.Many2one('medical.pathology',string='Indicacion')
    end_treatment = fields.Datetime(string='Fin del Tratamiento',required=True)
    discontinued = fields.Boolean(string='Descontinuado')
#     drug_from_id = fields.Many2one('medical.drug.form',string='Form')
    drug_route_id = fields.Many2one('medical.drug.route',string=" Via de Administracion ")
    dose = fields.Float(string='Dosis')
    qty = fields.Integer(string='X')
    dose_unit_id = fields.Many2one('medical.dose.unit',string='Unidad Dosis')
    duration = fields.Integer(string="Duracion del Tratamiento")
    duration_period = fields.Selection([('minutes','Minutos'),
                                        ('hours','Horas'),
                                        ('days','Dias'),
                                        ('months','Meses'),
                                        ('years','Años'),
                                        ('indefine','Indefinido')],string='Periodo de Tratamiento')
    medication_dosage_id = fields.Many2one('medical.medication.dosage',string='Frequencia')
    admin_times = fields.Char(string='Horas de Administracion')
    frequency = fields.Integer(string='Frequency')
    frequency_unit = fields.Selection([('seconds','Segundos'),
                                       ('minutes','Minutos'),
                                       ('hours','Horas'),
                                       ('days','Dias'),
                                       ('weeks','Semanas'),
                                       ('wr','Cuando se Requiere')],string='Unidad')
    notes =fields.Text(string='Notas')
    allergy_id =  fields.Many2one('medical.patient.allergy','Alergia')

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        medicament = self
        name = medicament.medical_medicament_id.product_id.name or ''

        return name

    def name_get(self):
        res = []
        for medicament in self:
            name = medicament._get_name()
            res.append((medicament.id, name))
        return res
# vim=expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
