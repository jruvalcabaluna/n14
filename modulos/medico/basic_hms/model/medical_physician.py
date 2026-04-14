# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _
from datetime import date
from odoo.exceptions import UserError

class medical_physician(models.Model):
    _name="medical.physician"
    _rec_name = 'partner_id'

    partner_id = fields.Many2one('res.partner','Physician',required=True)
    institution_partner_ids = fields.One2many('res.partner', 'physician_id', domain=[('is_institution','=',True)],string='Institution')
    name = fields.Char(related="partner_id.name", string="Nombre")
#     speciality_id = fields.Many2one('medical.speciality','Speciality',required=True)
    code = fields.Char('Id')
    info = fields.Text('Extra Info')
    physician_alternate_ids = fields.One2many('medical.physician.alternate', 'physician_id', string="Suplencias")

class medical_physician_speciality(models.Model):
    _name = 'medical.physician.speciality'
    _description = 'Medical physician speciality'

    partner_id = fields.Many2one('res.partner',string='Medico')
    code = fields.Char(string='Código')
    name = fields.Char(string='Nombre')
    parent_id = fields.Many2one('medical.physician.speciality', string="Especialidad")
    sub = fields.Boolean(string='Subespecialidad')
    academy_id = fields.Many2one('physician.academy','Academía')

class MedicalPhysicianSubstitute(models.Model):
    _name = 'medical.physician.substitute'
    _description = 'Lista de Medicos Sustitutos'

    partner_id = fields.Many2one('res.partner', string="Medico base")
    is_asistant = fields.Boolean('Es asistente') 
    is_doctor = fields.Boolean('Es doctor') 
    asistant_id = fields.Many2one('res.partner', string="Asistente", domain=[('is_asistant','=',True)])
    physician_id = fields.Many2one('res.partner', string="Medico")#('medical.physician', string="Medico")
    cedula = fields.Char(string='Cédula')
    name = fields.Char(string="Nombre")
    substitute_state = fields.Selection([
        ('a','Activo'),
        ('i','Inactivo')], string="Estado de la suplencia", default="a")
    email = fields.Char( string="Correo")#related="partner_id.email",
    phone = fields.Char( string="Teléfono de contacto")#related="partner_id.phone",
    principal_asistant = fields.Boolean('Asistente principal')

    @api.onchange('asistant_id','physician_id')
    def onchange_sustitute(self):
        if self.asistant_id:
            self.name = self.asistant_id.name
        if self.physician_id:
            self.name = self.physician_id.name#partner_id.

class MedicalPhysicianAlternate(models.Model):
    _name = 'medical.physician.alternate'
    _description = 'Medical Physician Alternate'

    partner_id = fields.Many2one('res.partner', string="Medico base")
    physician_id = fields.Many2one('medical.physician', string="Medico")
    clinic_id = fields.Many2one('res.partner', string="N° consultorio", domain=[('is_institution','=',True)])
    is_asistant = fields.Boolean('Es asistente') 
    is_doctor = fields.Boolean('Es doctor') 
    asistant_substitute_id = fields.Many2one('medical.physician.substitute', string="Asistente suplente", domain=[('is_asistant','=',True)])
    physician_substitute_id = fields.Many2one('medical.physician.substitute', string="Medico Suplente", domain=[('is_doctor','=',True)])
    date_start = fields.Date(string="Desde")
    date_end = fields.Date(string="Hasta")
    substitute_state = fields.Selection([
        ('a','Activo'),
        ('i','Inactivo')], string="Estado de la suplencia", default="a")
    principal_asistant = fields.Boolean('Asistente principal')

    @api.onchange('date_start', 'date_end')
    def onchange_dates(self):
        if self.date_start:
            if self.date_start < date.today():
                self.date_start = date.today()
            if self.date_end:
                if self.date_end < self.date_start:
                    self.date_end = self.date_start

class PhysicianAcademy(models.Model):
    _name = 'physician.academy'
    _description = 'Formación academica'

    partner_id = fields.Many2one('res.partner', string="Medico")
    medical_academy_id = fields.Many2one('res.partner', string="Institución médica")
    academy_speciality = fields.Many2one('partner.academy.formation', string='Especialidad médica')
    #speciality = fields.One2many('medical.physician.speciality','academy_id', domain=[('sub','=',False)],string="Especialidad")
    speciality = fields.Many2one('medical.physician.speciality', domain=[('sub','=',False)],string="Especialidad")
    subspeciality = fields.One2many('medical.physician.speciality','academy_id', domain=[('sub','=',True)],string="Sub Especialidad")
    grade = fields.Selection([
        ('l','Licenciatura'),
        ('e','Especialidad'),
        ('s','Subespecialidad'),
        ('ae','Alta especialidad'),
        ('o','Otro')], string="Grado Académico")
    grade_other = fields.Char(string="Especificar grado")
    academy_comment = fields.Char(string="Comentarios (fm)")
    cedula = fields.Char('Cedula')

    medical_formation_id = fields.Many2one('res.partner', string="Institución complementaria")
    grade_f = fields.Selection([
        ('c','Certificación'),
        ('d','Diplomado'),
        ('m','Maestría'),
        ('dr','Doctorado'),
        ('o','Otro')], string="Grado Formación")
    grade_f_other = fields.Char(string="Especificar grado (f)")
    formation_study = fields.Char(string="Estudios") 
    formation_comment = fields.Char(string="Comentarios (fc)")


class PartnerAcademyFormation(models.Model):
    _name = 'partner.academy.formation'
    _description = 'Educación medica'

    name = fields.Char(string="Estudio")