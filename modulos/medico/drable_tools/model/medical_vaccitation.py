# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime

class medical_vaccination(models.Model):
    _name = 'medical.vaccination'

    @api.onchange('patient_age')
    def onchange_age(self):
        self.ensure_one()
        print(self)
        try:
            if self.medical_patient_vaccines_id:
                print(self.medical_patient_vaccines_id)
                if self.patient_age < 10:
                    self.patient_stage = 'child'

                else:
                    self.patient_stage = 'adult'
        
        except Exception as e:
            print(e)
            pass

    def _get_stage(self):
        for rec in self:
            if rec.patient_age < 10:
                rec.patient_stage = 'child'
            else:
                rec.patient_stage = 'adult'

    vaccine_product_id = fields.Many2one('product.template',string='Vacuna',required=True)
    institution_partner_id = fields.Many2one('res.partner',domain=[('is_institution','=',True)],string='Clinica',required=True)
    next_dose_date = fields.Datetime(string='Siguiente Dosis')
    vaccine_expiration_date = fields.Datetime(string='Fecha Caducidad',required=False)
    observations = fields.Char(string='Observationes')
    dose = fields.Integer(string='Dosis N°',required=False)
    date = fields.Datetime(string='Fecha' ,required=True)
    vaccine_lot = fields.Char(string='Lote N°')
#     new_born_id = fields.Many2one('medical.newborn',string="Newborn")
    medical_patient_vaccines_id = fields.Many2one('medical.patient',string='Paciente')
    patient_age = fields.Integer(related='medical_patient_vaccines_id.age_years', string='Edad')
    patient_stage = fields.Char(compute="_get_stage", string='Etapa')

