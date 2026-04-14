# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime

class medical_prescription_line(models.Model):
    _name = "medical.prescription.line"

    name = fields.Many2one('medical.prescription.order','Prescripción ID')
    medicament_id = fields.Many2one('medical.medicament','Medicamento')
    indication = fields.Char('Indicación')
    allow_substitution = fields.Boolean('Permitir sustitución')
    form = fields.Char('Forma')
    prnt = fields.Boolean('Impreso')
    route = fields.Char('Vía de administración')
    dose = fields.Float('dosis')
    dose_unit_id = fields.Many2one('medical.dose.unit', 'Unidad')
    qty = fields.Integer('x')
    medication_dosage_id = fields.Many2one('medical.medication.dosage','Dosificación ID')
    admin_times = fields.Char('Hora de adminstración', size = 128)
    frequency = fields.Integer('frecuencía')
    frequency_unit = fields.Selection([('seconds','Segundo(s)'),('minutes','Minuto(s)'),('hours','Hora(s)'),('days','Día(s)'),('weeks','Semana(s)'),('wr','Cuando se requiera')], 'Unidad de frecuencía')
    duration = fields.Integer('Duración')
    duration_period = fields.Selection([('minutes','Minutos'),('hours','Horas'),('days','Días'),('weeks','Semanas'),('months','Meses'),('years','Años'),('indefine','Indefinido')],'Periodo del tratamiento')
    quantity = fields.Integer('Cantidad')
    review = fields.Datetime('Reseña')
    refills = fields.Integer('Rellenar#')
    short_comment = fields.Char('Comentarios', size=128 )
    #end_treatment = fields.Datetime('Fin del tratamientoEnd of treatment')
    end_treatment  = fields.Datetime('Fin del tratamiento')
    start_treatment = fields.Datetime('Inicio del tratamiento')
    medicament_url = fields.Char('Url', readonly=True, default="https://www.medicamentosplm.com/Home/Medicamento/a/1")


# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
