# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime

class medical_prescription_order(models.Model):
    _name = "medical.prescription.order"
    _description = 'Recetas'

    name = fields.Char('Prescription ID')
    patient_id = fields.Many2one('medical.patient','Patient ID')
    #prescription_date = fields.Datetime('Prescription Date', default=fields.Datetime.now)
    prescription_date = fields.Date('Prescription Date', default=fields.Date.today)
    user_id = fields.Many2one('res.users','Login User',readonly=True, default=lambda self: self.env.user)
    no_invoice = fields.Boolean('Invoice exempt')
    inv_id = fields.Many2one('account.invoice','Invoice')
    invoice_to_insurer = fields.Boolean('Invoice to Insurance')
    doctor_id = fields.Many2one('medical.physician','Prescribing Doctor')
    medical_appointment_id = fields.Many2one('medical.appointment','Appointment')
    state = fields.Selection([('invoiced','To Invoiced'),('tobe','To Be Invoiced')], 'Invoice Status')
    pharmacy_partner_id = fields.Many2one('res.partner',domain=[('is_pharmacy','=',True)], string='Pharmacy')
    clinic_id = fields.Many2one('res.partner',domain=[('is_institution','=',True)], string='Clínica')
    prescription_line_ids = fields.One2many('medical.prescription.line','name','Prescription Line')
    invoice_done= fields.Boolean('Invoice Done')
    notes = fields.Text('Prescription Note')
    appointment_id = fields.Many2one('medical.appointment')
    partner_id = fields.Char(string="Paciente")

    is_invoiced = fields.Boolean(copy=False,default = False)
    insurer_id = fields.Many2one('medical.insurance', 'Insurer')
    is_shipped = fields.Boolean(default  =  False,copy=False)
    disease_id = fields.Many2one('medical.patient.disease', string="Paciente Enfermo")
    treatment_ids = fields.One2many('medical.patient.disease', 'prescription_id', string="Tratamientos vigentes")
    pathology_id = fields.Many2one('medical.pathology', string="Enfermedad")
    register_url = fields.Char(string="Registrarse", readonly=True, default="https://tramiteselectronicos02.cofepris.gob.mx/frontendportalgobmx/RegistrarUsuarioOcasional.aspx")
    access_url = fields.Char(string="Acceder", readonly=True, default="https://tramiteselectronicos02.cofepris.gob.mx/frontendportalgobmx/login.aspx")
    pricelist_id = fields.Many2one('product.pricelist', 'Lista de precios')
    #@api.onchange('patient_id')
    #def on_change_patient_id(self):
    #    self.owner_name_id = self.patient_id.patient_id.owner_id

    @api.model
    def create(self , vals):
        vals['name'] = self.env['ir.sequence'].next_by_code('medical.prescription.order') or '/'
        print(self._context)
        print(vals)
        if not 'appointment_id' in self._context:
            vals.update({'appointment_id': False})
        print(vals)
        
        return super(medical_prescription_order, self).create(vals)


    def prescription_report(self):
        return self.env.ref('drable_tools.medical_prescriptions').report_action(self)#report_print_prescription

    @api.onchange('name')
    def onchange_name(self):
        self.ensure_one()
        print(self._context)
        if self._context.get('default_patient_id'):
            self.patient_id = self._context.get('default_patient_id')
        ins_obj = self.env['medical.insurance']
        ins_record = ins_obj.search([('medical_insurance_partner_id', '=', self.patient_id.patient_id.id)], order="id desc", limit=1)
        self.insurer_id = ins_record.id or False

    @api.onchange('name')
    def onchange_p_name(self):
        self.pricelist_id = 1 or False


# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
