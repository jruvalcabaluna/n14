# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from datetime import date,datetime
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class medical_patient_disease(models.Model):
    _name = "medical.patient.disease"
    _description = 'medical_patient_disease'
    #_inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _rec_name = 'patient_id'

    def _get_sex(self):
        self.ensure_one()
        for disease in self:
            print(disease)
            print(self._context)
            if self._context.get('patient_id'):
                patiet_id = self.env['medical.patient'].search('id','=',self._context.get('patient_id'))
                disease.sex = patient_id.patient_id.sex   
            if disease.patient_id:
                disease.sex = disease.patient_id.patient_id.sex 
            else:
                disease.sex = 'NA'

    def _set_user_type(self):
        self.ensure_one()
        user = self.env['res.users'].sudo().search([('id','=',self._uid)])
        for rec in self:    
            if user:
                rec.is_doctor = user.partner_id.is_doctor
                rec.is_patient = user.partner_id.is_patient

    is_doctor = fields.Boolean(compute='_set_user_type',string='Es doctor')
    is_patient = fields.Boolean(compute='_set_user_type',string='Es paciente')
    name = fields.Char(string="Enfermedad")
    code = fields.Char(string="Codigo")
    prediagnosis_id = fields.Many2one('medical.pathology',string="Prediagnóstico", required=True)
    prediagnosis_date = fields.Date(string="F. prediagnóstico")
    prediagnosis_comment = fields.Char(string="Observaciones")

    diagnosis_id = fields.Many2one('medical.pathology',string="Diagnostico")
    pathology_id = fields.Many2one('medical.pathology','Patología')#, required=True)
    disease_severity =  fields.Selection([('1_mi','Leve'),
                               ('2_mo','Moderada'),
                               ('3_sv','Severa')],'Severidad')
    status =  fields.Selection([('c','Cronica'),
                               ('s','Status quo'),
                               ('h','Curada'),
                               ('i','Mejorando'),
                               ('w','Empeorando')],'Status of the disease')
    is_infectious = fields.Boolean('Infectious Disease')
    is_active = fields.Boolean('Active disease')
    short_comment = fields.Text('Remarks')
    diagnosis_date = fields.Date('Date of Diagnosis', default=date.today())
    healed_date = fields.Date('Healed')
    age = fields.Integer('Age when diagnosed')
    doctor_id = fields.Many2one('medical.physician','Physician')
    is_allergic = fields.Boolean('Allergic Disease')
    allergy_type =  fields.Selection([('da','Drag Allergy'),
                               ('fa','Alergia Alimentaria'),
                               ('ma','Alergia Miscelánea'),
                               ('mc','Contraindicacion Miscelánea')],'Allergy type')
    pregnancy_warning = fields.Boolean('Pregnancy warning')
    week_of_pregnancy = fields.Integer('Contracted in pregnancy week #')

    is_on_treatment = fields.Boolean('Currently on Treatment', default=True)
    active_treatment = fields.Selection([
        ('si','Si'),
        ('no','No'),], string="Tratamiento Vigente", default='si')
    treatment_description = fields.Char('Treatment Description')
    date_start_treatment = fields.Date('Start of treatment')
    date_stop_treatment = fields.Date('End of treatment')
#     medical_procedure_id = fields.Many2one('medical.procedure','Code')

    patient_id = fields.Many2one('medical.patient',string="Paciente")
#     new_born_id = fields.Many2one('medical.newborn',string="Newborn")
    extra_info = fields.Text('info')
    medical_prescription_ids = fields.One2many('medical.prescription.order','disease_id',string="Tratamientos")
    prescription_id = fields.Many2one('medical.prescription.order', 'Receta')
    sex = fields.Selection([
        ('m', 'Masculino'),
        ('f', 'Femenino'),
        ('NA', 'No Aplica')], compute='_get_sex', string='Sexo')
    pain_zone = fields.Char(string='Zona de dolor')
    pain_intensity = fields.Selection([
        ('N','Nula'),
        ('L','Leve'),
        ('M','Media'),
        ('A','Alta'), ],string="Intensidad del dolor")
    pain_cause = fields.Char(string='¿Cuándo aumenta o disminuye el dolor?')
    syntoms = fields.Char(string="Síntomas")
    odd = fields.Char(string='Pronóstico')
    is_permanent = fields.Boolean(string='Permanente')
    patient_history_id = fields.Many2one('medical.patient.history','Paciente')
    medicament_ids = fields.One2many('medical.medicament', 'disease_id', string="Medicamentos")

    #### 22-01-2021 ####
    appointment_id =  fields.Many2one('medical.appointment', string="Cita")
    treatment_ids = fields.One2many('patient.treatment','diagnosis_id', string="Tratamientos")
    evolution = fields.Text('Evolución')

    @api.model
    def create(self, vals):
        #params = False
        #if self._context.get('params'):
        #    params = self._context.get('params')

        #if params:
        #    vals.update({'patient_id': params.get('id')})
        #raise UserError(_(self._context.get('params')))
        vals.update({'is_on_treatment': True})
        vals.update({'active_treatment': 'si'})
        #raise UserError(_(vals))
        print(vals)
        if not 'default_appointment_id' in self._context:
            vals.update({'appointment_id': False})

        return super(medical_patient_disease, self).create(vals)

    @api.onchange('healed_date')
    def onchange_healed_date(self):
        self.active_treatment = 'no'
        self.is_on_treatment = False

    @api.onchange('pathology_id')
    def onchange_status(self):
        self.sex = self.patient_id.patient_id.sex
        prescription_ids = self.env['medical.prescription.order'].search([('pathology_id','=',self.pathology_id.id)])
        self.medical_prescription_ids = prescription_ids

    
    @api.depends('name', 'code')
    def name_get(self):
        result = []
        for disease in self:
            try:
                name = str(disease.pathology_id.name)
            except:
                name = 'Patoloǵia'
            result.append((disease.id, name))
        return result

    @api.onchange('is_on_treatment')
    def onchange_treatment(self):
        if self.is_on_treatment:
            self.active_treatment = 'si'
        if not self.is_on_treatment:
            self.active_treatment = 'no'

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        treatment = self
        name = treatment.name or ''
        if bool(treatment.prediagnosis_id):
            name = name + ' ' + treatment.prediagnosis_id.name

        if bool(treatment.diagnosis_id):
            name = name + ' ' + treatment.diagnosis_id.name
        # if bool(partner.last_name2):
        #     name += ' ' + partner.last_name2
        
        # if bool(partner.function):
        #     name += ' ,' + partner.function 

        # if partner.company_name or partner.parent_id:
        #     if not name and partner.type in ['invoice', 'delivery', 'other']:
        #         name = dict(self.fields_get(['type'])['type']['selection'])[partner.type]
        #     if not partner.is_company:
        #         name = self._get_contact_name(partner, name)
        # if self._context.get('show_address_only'):
        #     name = partner._display_address(without_company=True)
        # if self._context.get('show_address'):
        #     name = name + "\n" + partner._display_address(without_company=True)
        # name = name.replace('\n\n', '\n')
        # name = name.replace('\n\n', '\n')
        # if self._context.get('address_inline'):
        #     name = name.replace('\n', ', ')
        # if self._context.get('show_email') and partner.email:
        #     name = "%s <%s>" % (name, partner.email)
        # if self._context.get('html_format'):
        #     name = name.replace('\n', '<br/>')
        # if self._context.get('show_vat') and partner.vat:
        #     name = "%s ‒ %s" % (name, partner.vat)
        return name

    def name_get(self):
        res = []
        for treatment in self:
            name = treatment._get_name()
            res.append((treatment.id, name))
        return res



class MedicalPatientAllergy(models.Model):
    _name = 'medical.patient.allergy'
    _description = 'Medical Patient Allergy'

    name = fields.Char(string="Alergia", required=True)
    description = fields.Char(string="Descripcion") 
    code = fields.Char(string="Codigo")
    grade = fields.Selection([
        ('Nulo','Nulo'),
        ('Leve','Leve'),
        ('Regular','Regular'),
        ('Fuerte','Fuerte'),
        ('Severo','Severo')], string="Grado", default='Nulo')
    syntoms = fields.Char(string="Síntomas") 
    is_allergic = fields.Boolean('Alergico')
    allergy_type =  fields.Selection([('da','Alergia Arrastrada'),
                               ('fa','Alergia Alimentaria'),
                               ('ma','Alergia Miscelánea'),
                               ('am','Alergia a Medicamento'),
                               ('mc','Contraindicacion Miscelánea')],'Tipo de Alergia')
    medication_ids = fields.One2many('medical.patient.medication1','medical_patient_medication_id')
    patient_id = fields.Many2one('medical.patient','Paciente')
    patient_disease_history_id = fields.Many2one('medical.disease.history','Paciente')
    patient_history_id = fields.Many2one('medical.patient.history','Paciente')

    #@api.model
    #def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
    #    args = args or []
    #    domain = []
    #    if name:
    #        domain = ['|', ('code', '=ilike', name.split(' ')[0] + '%'), ('name', operator, name)]
    #        if operator in expression.NEGATIVE_TERM_OPERATORS:
    #            domain = ['&', '!'] + domain[1:]
    #    account_ids = self._search(domain + args, limit=limit, access_rights_uid=name_get_uid)
    #    return self.browse(account_ids).name_get()

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        allergy = self
        name = allergy.name or ''
        if bool(allergy.description):
            name += ' ' + allergy.description 

        name += ' ' +  dict(self._fields['allergy_type'].selection).get(allergy.allergy_type) 

        if bool(allergy.grade):
            name += ' ' +  allergy.grade


        return name

    def name_get(self):
        res = []
        for treatment in self:
            name = treatment._get_name()
            res.append((treatment.id, name))
        return res


class MedicalPatientHistory(models.Model):
    _name = 'medical.disease.history'
    _description = 'Medical disease History'
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin', 'utm.mixin']

    name = fields.Char(string="Enfermedad")
    type = fields.Selection([
        ('0',''),
        ('1','Cardiovasculares'),
        ('2','Pulmonares'),
        ('3','Digestivos'),
        ('4','Diabetes'),
        ('5','Renales'),
        ('6','Quirúrgicos'),
        ('7','Alérgicos'),
        ('8','Transfusiones'),
        ('9','Cancer'),
        ('10','VIH'),
        ('11','Autoinmunes'),
        ('12','Enfermedades Neurologicas'),
        ('13','Hipertensión'),
        ('14','Otra')
        ], string='Tipo', default='0')
    other_type = fields.Char('Otro tipo')
    pathology_id = fields.Many2one('medical.patient.disease',string="Patologia")
    status = fields.Selection([
        ('0','En remisión'),
        ('1','Bien'),
        ('2','Regular'),
        ('3','Mal'),
        ('4','Grave')], string="Estado")
    state_active = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Padecimiento activo", default="no")
    infeccious = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Infeccioso", default="no")
    severity = fields.Selection([('1_mi','Leve'),
                               ('2_mo','Moderada'),
                               ('3_sv','Severa')],'Severidad')
    #end_date = fields.Date(string="Fecha de termino")
    end_date = fields.Char(string="Fecha de termino")
    patient_id = fields.Many2one('medical.patient','Paciente')
    patient_history_id = fields.Many2one('medical.patient.history','Paciente')
    is_permanent = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Permanente', default="no")

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        treatment = self
        name = ''
        if bool(treatment.name):
            name = str(treatment.name) or ''

        name += dict(self._fields['type'].selection).get(treatment.type) 

        if bool(treatment.other_type):
            name += ', ' + treatment.other_type

        if bool(treatment.pathology_id):
            name = name + ' ' + treatment.pathology_id.name

        return name

    def name_get(self):
        res = []
        for treatment in self:
            name = treatment._get_name()
            res.append((treatment.id, name))
        return res

    @api.onchange('type')
    def onchange_type(self):
        name = ''
        if bool(self.type):
            name += dict(self._fields['type'].selection).get(self.type) + ' '
        
        if bool(self.other_type):
            name += str(self.other_type)
        
        self.name = name


    @api.onchange('other_type')
    def onchange_other_type(self):
        name = ''
        if bool(self.type):
            name += dict(self._fields['type'].selection).get(self.type) + ' '
        
        if bool(self.other_type):
            name += str(self.other_type)
        
        self.name = name

class MedicalPatientSurgical(models.Model):
    _name = 'medical.patient.surgical'
    _description = 'Medical Patient Surgical'

    name = fields.Char('Procedimiento')
    date = fields.Date('Fecha Aproximada')
    estimated_date = fields.Char()
    tecnique = fields.Char('Técnica utilizada')
    patient_id = fields.Many2one('medical.patient','Paciente')
    patient_history_id = fields.Many2one('medical.patient.history','Paciente')

class PatientTreatment(models.Model):
    _name = 'patient.treatment'
    _description = 'Tratamientos'

    diagnosis_id = fields.Many2one('medical.patient.disease')
    #is_on_treatment = fields.Boolean('Tratamiento vigente')
    active_treatment = fields.Selection([
        ('si','Si'),
        ('no','No'),], string="Tratamiento Vigente", default='0')
    treatment_description = fields.Char('Descripción del tratamiento')
    date_start_treatment = fields.Date('Fecha de inicio')
    date_stop_treatment = fields.Date('Fecha de alta')
#     medical_procedure_id = fields.Many2one('medical.procedure','Code')
    medicament_ids = fields.One2many('medical.medicament', 'disease_id', string="Medicamentos")
    medicament_id = fields.Many2one('medical.medicament', string="Medicamento")

    patient_id = fields.Many2one('medical.patient',string="Paciente")

    route = fields.Char('Vía de administración')
    dose = fields.Float('Dosis')
    dose_unit_id = fields.Many2one('medical.dose.unit', 'Unidad')
    medication_dosage_id = fields.Many2one('medical.medication.dosage','Docificación ID')
    admin_times = fields.Char('Hora de adminstración', size = 128)
    frequency = fields.Integer('Frecuencía')
    frequency_unit = fields.Selection([('seconds','Segundos'),('minutes','Minutos'),('hours','Horas'),('days','Días'),('weeks','Semanas'),('wr','Cuando se requiera')], 'Unidad de frecuencía')
    duration = fields.Integer('Duración')
    duration_period = fields.Selection([('minutes','Minutos'),('hours','Horas'),('days','Días'),('months','Meses'),('years','Años'),('indefine','Indefinido')],'Periodo del tratamiento')
# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4: