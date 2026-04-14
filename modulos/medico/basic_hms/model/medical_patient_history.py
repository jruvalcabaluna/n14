# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.
from ast import literal_eval
from odoo import api, fields, models, _
from datetime import date,datetime
from dateutil.relativedelta import relativedelta 
from odoo.exceptions import UserError

class MedicalPatientHistory(models.Model):
    
    _name = 'medical.patient.history'
    _description = 'Medical Patient History'
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin', 'utm.mixin']
#    _rec_name = 'patient_history_id'

    def _set_user_type(self):
        self.ensure_one()
        user = self.env['res.users'].sudo().search([('id','=',self._uid)])
        for hcip in self:    
            if user:
                hcip.is_doctor = user.partner_id.is_doctor
                hcip.is_patient = user.partner_id.is_patient


    hcip_ref = fields.Char(string="N° expediente")
    addendum_note_ids = fields.One2many('addendum.note', 'patient_history_id', string="Notas de addendum", domain=[('model','=','medical.disease.history')])
    allergy_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum alergias", domain=[('model','=','medical.patient.allergy')])
    surgical_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum cirugias", domain=[('model','=','medical.patient.surgical')])
    adiction_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum adicciones", domain=[('model','=','adiction')])
    ginecology_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum ginecologia y obstetricía", domain=[('model','=','ginecology')])
    family_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum famlia", domain=[('model','=','family')])
    diet_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum dieta y ejercicio", domain=[('model','=','diet')])
    sexuality_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum sexualidad", domain=[('model','=','sexuality')])
    security_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum seguridad", domain=[('model','=','security')])
    job_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum seguridad", domain=[('model','=','medical.patient.job.line')])
    socioeconomic_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum seguridad", domain=[('model','=','socioeconomic')])
    familyeconomic_addendum_ids = fields.One2many('addendum.note', 'patient_history_id', string="Addendum seguridad", domain=[('model','=','familyeconomic')])
    

    ############## Generales ###########################
    name = fields.Char(string='ID', readonly=True, default='Historico')
    sex = fields.Selection(related="patient_id.sex", string="Sexo")#[('m', 'Masculino'),('f', 'Femenino')], string ="Sexo")
    user_id = fields.Many2one('res.users', 'Usuario')

############################ Estilo de Vida #########################
    excercise = fields.Selection([
        ('si','Si'),
        ('no','No')],string='Excercise')
    excercise_minutes_day = fields.Integer(string="Minutes/Day")
    sleep_hours = fields.Integer(string="Hours of sleep")
    sleep_during_daytime = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Sleep at daytime")
    number_of_meals = fields.Integer(string="Meals per day")
    coffee = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Coffee')
    coffee_cups = fields.Integer(string='Cups Per Day')
    eats_alone = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Eats alone")
    soft_drinks = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Soft drinks(sugar)")
    salt = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Salt")
    diet = fields.Selection([
        ('si','Si'),
        ('no','No')], string=" Currently on a diet ")
    diet_info = fields.Char(string=' Diet info ')
    general_info = fields.Text(string="Info")
    lifestyle_info = fields.Text('Lifestyle Information')

######################## Adicciones ###################################3
    smoking = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Smokes")#, default="no")
    smoking_number = fields.Integer(string="Cigarretes a day")
    ex_smoker = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Ex-smoker")#, default="no")
    second_hand_smoker = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Passive smoker")#, default="no")
    age_start_smoking = fields.Integer(string="Age started to smoke")
    age_quit_smoking = fields.Integer(string="Age of quitting")
    drug_usage = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Drug Habits')#, default="no")
    drug = fields.Char(string="Droga")
    drug_iv = fields.Selection([
        ('si','Si'),
        ('no','No')], string='IV drug user')#, default="no")
    inmune = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Vacunas")#, default="no")
    skin_mark = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Tiene tatuajes o perforaciones?")#, default="no")
    other = fields.Char(string="Otros") 
    ex_drug_addict = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Ex drug addict')#, default="no")
    age_start_drugs = fields.Integer(string='Age started drugs')
    age_quit_drugs = fields.Integer(string="Age quit drugs")
    alcohol = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Drinks Alcohol")#, default="no")
    ex_alcohol = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Ex alcoholic")#, default="no")
    age_start_drinking = fields.Integer(string="Age started to drink")
    age_quit_drinking = fields.Integer(string="Age quit drinking")
    alcohol_beer_number = fields.Integer(string="Beer / day")
    alcohol_wine_number = fields.Integer(string="Wine / day")
    alcohol_liquor_number = fields.Integer(string="Liquor / day")

############################ Sexualidad #################################
    sex_oral = fields.Selection([('0','Nulo'),
                                 ('1','Activo'),
                                 ('2','Pasivo'),
                                 ('3','Ambos')],string='Sexo Oral')
    sex_anal = fields.Selection([('0','Nulo'),
                                 ('1','Activo'),
                                 ('2','Pasivo'),
                                 ('3','Ambos')],string='Sexo Anal')
    prostitute = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Prostitute')
    sex_with_prostitutes = fields.Selection([
        ('si','Si'),
        ('no','No')], string=' Sex with prostitutes ')
    sexual_preferences = fields.Selection([
            ('h', 'Heterosexual'),
            ('g', 'Homosexual'),
            ('b', 'Bisexual'),
            ('t', 'Transexual'),
        ], 'Sexual Orientation', sort=False)
    sexual_practices = fields.Selection([
            ('s', 'Sexo Seguro / Con Proteccion'),
            ('r', 'Sexo Riesgoso / Sin Proteccion'),
        ], 'Practica Sexual', sort=False)
    sexual_partners = fields.Selection([
            ('m', 'Monogamo'),
            ('t', 'Polygamo'),
        ], 'Pareja Sexual', sort=False)
    sexual_partners_number = fields.Integer('Number of sexual partners')
    first_sexual_encounter = fields.Integer('Age first sexual encounter')
    anticonceptive_ids = fields.One2many('medical.anticonceptive','patient_history_id','Anticonceptivos')
    anticonceptive = fields.Selection([
            ('0', 'Ninguno'),
            ('1', 'Pastilla / Minipastilla'),
            ('2', 'Condon Masculino'),
            ('3', 'Vasectomia'),
            ('4', 'Esterilisacion Femenina'),
            ('5', 'Dispositivo Intra-uterino'),
            ('6', 'Metodo de Retirada'),
            ('7', 'Control del Ciclo de Fertilidad'),
            ('8', 'Inyeccion Anticonceptivo'),
            ('9', 'Parche Cutaneo'),
            ('10', 'Condon Femenino'),
        ], 'Anticonceptive Method', sort=False)
    sexuality_info = fields.Text('Extra Information')

####################### Seguridad ##############################
    family_vehicle = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Maneja vehículo familiar')
    motorcycle_rider = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Motorcycle Rider', help="The patient rides motorcycles")#, default='no')
    another_ride = fields.Selection([
        ('si','Si'),
        ('no','No')], '¿Maneja otro tipo de vehículo?')#, default='no')
    other_vehicle = fields.Char('Especificar vehiculo')
    driving_hours = fields.Integer('¿Cuántas horas maneja al día promedio?')
    helmet = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Uses helmet', help="The patient uses the proper motorcycle helmet")#, default='no')
    traffic_laws = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Obeys Traffic Laws', help="Check if the patient is a safe driver")#, default='no')
    car_revision = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Car Revision', help="Maintain the vehicle. Do periodical checks - tires,breaks ...")#, default='no')
    car_seat_belt = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Seat belt', help="Safety measures when driving : safety belt")#, default='no')
    car_child_safety = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Car Child Safety', help="Safety measures when driving : child seats, proper seat belting, not seating on the front seat, ....")#, default='no')
    home_safety = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Home safety', help="Keep safety measures for kids in the kitchen, correct storage of chemicals, ...")#, default='no')

######################### Ginecologia ##############################################
    fertile = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Fertile')#, default="no")
    menarche = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Menarquia")#, default="no")#fields.Integer('Menarche age')
    ritmo = fields.Integer(string="Ritmo")
    fum = fields.Date(string="Fecha última menstruación")
    sexual_init = fields.Selection([
        ('A','15 en adelante'),
        ('B','20 en adelante')], string="Inicio de vida sexual activa")
    anticonceptive_use = fields.Selection([
        ('si','Si'),
        ('no','No')],
        string="Uso de Anticonceptivo?", default='si')
    anticonceptive_espec = fields.Char(string="Especificar")

    menopausal = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Menopausal')#, default="no")
    menopause = fields.Integer('Menopause age')
    menstrual_history_ids = fields.One2many('medical.patient.menstrual.history','patient_history_id')
    breast_self_examination = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Breast self-examination')#, default="no")
    mammography = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Mammography')#, default="no")
    pap_test = fields.Selection([
        ('si','Si'),
        ('no','No')], string='PAP test')#, default="no")
    last_pap_test = fields.Date('Last PAP test')
    colposcopy = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Colposcopy')#, default="no")
    mammography_history_ids = fields.One2many('medical.patient.mammography.history','patient_history_id')
    pap_history_ids = fields.One2many('medical.patient.pap.history','patient_history_id')
    colposcopy_history_ids = fields.One2many('medical.patient.colposcopy.history','patient_history_id')
    pregnancies = fields.Integer('Pregnancies')
    premature = fields.Integer('Premature')
    stillbirths = fields.Integer('Stillbirths')
    abortions = fields.Integer('Abortions')
    pregnancy_history_ids = fields.One2many('medical.patient.pregnency','patient_history_id')
    ex_alcoholic = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Ex alcoholic')#, default="no")
    currently_pregnant = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Currently Pregnant')#, default="no")

    born_alive = fields.Integer('Born Alive')
    gpa = fields.Char('GPA')
    works_at_home = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Works At Home')#, default="no")
    colposcopy_last = fields.Date('Last colposcopy')
    mammography_last = fields.Date('Last mammography')

    menopausal = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Menopausal')#, default="no")
    pap_test_last = fields.Date('Last PAP Test')
    colposcopy = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Colpscopy')#, default="no")
    gravida = fields.Integer('Pregnancies')

    deaths_2nd_week = fields.Integer('Deceased after 2nd week')
    deaths_1st_week = fields.Integer('Deceased after 1st week')
    full_term = fields.Integer('Full Term')

    medical_history_ids = fields.One2many('medical.disease.history','patient_history_id',string="Historico")
    medical_surgical_ids = fields.One2many('medical.patient.surgical','patient_history_id',string="Antecedentes Quirúrgicos")
    medical_allergy_ids = fields.One2many('medical.patient.allergy','patient_history_id',string="Alergias") 

##################### Familia ####################################
    # father_alive = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="¿Padre vivo?")
    # father_ill = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="¿Padece o padeció alguna enfermedad relevante?")#, default='no')
    # father_disease = fields.One2many('medical.patient.disease','patient_history_id', string="(Especificarla)")
    # mother_alive = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="¿Madre viva?")
    # mother_ill = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="Padece alguna enfermedad?")#, default='no')
    # mother_disease = fields.One2many('medical.patient.disease','patient_history_id', string="Padece alguna enfermedad?(Especificar)")
    # relatives = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="Hermanos(as) Vivos(as)?")#, default='no')
    # relatives_qty = fields.Integer(string="Cuantos")
    # relatives_ill = fields.Selection([
    #     ('si','Si'),
    #     ('no','No')], string="Alguno padece alguna enfermedad?")#, default='no')
    # relatives_disease = fields.One2many('medical.patient.disease','patient_history_id', string="Padecen alguna enfermedad?(Especificar)")

    ########################### Documentos Digitales ######################################
    attachment_ids = fields.One2many('ir.attachment', 'patient_history_id', string="Documentos Digitales")
    medical_patient_id = fields.Many2one('medical.patient',string="Paciente")
    patient_id = fields.Many2one('res.partner',domain=[('is_patient','=',True)],string="Patient", required= True)
    social_asistance = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Asistencia Social", default=False)
    patient_job_ids = fields.One2many('medical.patient.job.line', 'patient_history_id')
    ################# Socio Economico ##############################33
    ses = fields.Selection([
            ('', ''),
            ('0', 'Bajo'),
            ('1', 'Bajo-Medio'),
            ('2', 'Medio'),
            ('3', 'Medio-Alto'),
            ('4', 'Alto'),
        ], 'Socioeconomics', help="SES - Socioeconomic Status", sort=False)
    education = fields.Selection([('0','Nula'),
                                  ('1','Primaria Trunca'),
                                  ('2','Primaria'),
                                  ('3','Secundaria Trunca'),
                                  ('4','Secundaria'),
                                  ('5','Preparatoria Trunca'),
                                  ('6','Preparatoria'),
                                  ('7','Carrera Tecnica'),
                                  ('8','Universidad'),
                                  ('9', 'Postgrado')],string='Education Level')
    housing = fields.Selection([
            ('', ''),
            ('0', 'Choza, Condiciones sanitarias deficientes'),
            ('1', 'Pequeña, concurrida pero con buenas condiciones sanitarias'),
            ('2', 'Comfortable y buenas condiciones sanitarias'),
            ('3', 'Espaciosa y con excelentes condiciones sanitarias'),
            ('4', 'Lujosa y con excelentes condiciones sanitarias'),
        ], 'Condiciones de vivienda', help="Housing and sanitary living conditions", sort=False)
    housing_type = fields.Selection([
        ('C','Casa'),
        ('D','Departamento'),
        ('O','Otro')],string='Tipo de vivienda')
    housing_owner = fields.Selection([
        ('P','Propia'),
        ('R','Rentada')],string='Propia o rentada')
    works = fields.Boolean('Works')
    hours_outside = fields.Integer('Hours outside home', help="Number of hours a day the patient spend outside the house")
    hostile_area = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Hostile Area')#, default='no')
    notes = fields.Text(string="Extra info")
    sewers = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Sanitary Sewers')#, default='no')
    water = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Running Water')#, default='no')
    trash = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Trash recollection')#, default='no')
    electricity = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Electrical supply')#, default='no')
    gas = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Gas supply')#, default='no')
    telephone = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Telephone')#, default='no')
    television = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Television')#, default='no')
    internet = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Internet')#, default='no')
    single_parent= fields.Selection([
        ('si','Si'),
        ('no','No')], 'Single parent family')#, default='no')
    domestic_violence = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Domestic violence')#, default='no')
    working_children = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Working children')#, default='no')
    teenage_pregnancy = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Teenage pregnancy')#, default='no')
    sexual_abuse = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Sexual abuse')#, default='no')
    drug_addiction = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Drug addiction')#, default='no')
    school_withdrawal = fields.Selection([
        ('si','Si'),
        ('no','No')], 'School withdrawal')#, default='no')
    prison_past = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Has been in prison')#, default='no')
    prison_current = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Is currently in prison')#, default='no')
    relative_in_prison = fields.Selection([
        ('si','Si'),
        ('no','No')], 'Relative in prison', help="Check if someone from the nuclear family - parents sibblings  is or has been in prison")#, default='no')
    fam_apgar_help = fields.Selection([
            ('', ''),
            ('0', 'Ninguna'),
            ('1', 'Moderada'),
            ('2', 'Demasiada'),
        ], 'Help from family',
            help="Is the patient satisfied with the level of help coming from the family when there is a problem ?", sort=False)
    fam_apgar_discussion = fields.Selection([
            ('', ''),
            ('0', 'Ninguna'),
            ('1', 'Moderada'),
            ('2', 'Demasiada'),
        ], 'Problems discussion',
            help="Is the patient satisfied with the level talking over the problems as family ?", sort=False)
    fam_apgar_decisions = fields.Selection([
            ('', ''),
            ('0', 'Ninguna'),
            ('1', 'Moderada'),
            ('2', 'Demasiada'),
        ], 'Decision making',
            help="Is the patient satisfied with the level of making important decisions as a group ?", sort=False)
    fam_apgar_timesharing = fields.Selection([
            ('', ''),
            ('0', 'Ninguna'),
            ('1', 'Moderada'),
            ('2', 'Demasiada'),
        ], 'Time sharing',
            help="Is the patient satisfied with the level of time that they spend together ?", sort=False)
    fam_apgar_affection = fields.Selection([
            ('', ''),
            ('0', 'Ninguna'),
            ('1', 'Moderada'),
            ('2', 'Demasiada'),
        ], 'Family affection',
            help="Is the patient satisfied with the level of affection coming from the family ?", sort=False)
    fam_apgar_score = fields.Integer('Score', help="Total Family APGAR 7 - 10 : Functional Family 4 - 6  : Some level of disfunction \n"
                                          "0 - 3  : Severe disfunctional family \n")
    lab_test_ids = fields.One2many('medical.patient.lab.test','patient_id')
    fertile = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Fertile')#, default="no")
    menarche_age  = fields.Integer('Menarche age')
    menopausal = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Menopausal')#, default="no")
    pap_test_last = fields.Date('Last PAP Test')
    colposcopy = fields.Selection([
        ('si','Si'),
        ('no','No')], string='Colpscopy')#, default="no")
    gravida = fields.Integer('Pregnancies')
    medical_vaccination_ids = fields.One2many('medical.vaccination','medical_patient_vaccines_id')
    medical_appointments_ids = fields.One2many('medical.appointment','patient_id', string='Consultas')
    medical_third_appointments_ids = fields.One2many('medical.appointment','patient_id', domain=[('third','=',True)], string='Consultas de Terceros')
    lastname = fields.Char('Last Name')
    report_date = fields.Date('Date',default = datetime.today().date())
    medication_ids = fields.One2many('medical.patient.medication1','medical_patient_medication_id')
    #medications = fields.One2many('medical.patient.medication','medical_patient_medication_id',string='Medication')
    deaths_2nd_week = fields.Integer('Deceased after 2nd week')
    deaths_1st_week = fields.Integer('Deceased after 1st week')
    full_term = fields.Integer('Full Term')
#     occupation_id = fields.Many2one('medical.occupation','Occupation')
    ses_notes = fields.Text('Notes')
    attachment_ids = fields.One2many('ir.attachment','patient_id',string="Expedientes")

    term_condition = fields.Selection([
        ('si','Si'),
        ('no','No')],string='Aceptar')

    term_motive = fields.Char(string='Movito de Negacion')

    patient_active = fields.Boolean(string="Paciente Activo", default=True)
    inactive_motive = fields.Selection(([
        ('A','Cambio de Residencia'),
        ('B','Derivado a otro Dr.')]),
        string="Motivo de Partida?")

##################### Familia ####################################
    adopted = fields.Selection([
        ('si','Si'),
        ('no','No')], string="¿Es adoptado?")
    father_alive = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Padre vivo?")
    father_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Padece alguna enfermedad?")#, default='no')
    father_disease = fields.Char(string="(Especificar)")#One2many('medical.patient.disease','patient_id', string="(Especificar)")
    mother_alive = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Madre viva?")
    mother_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Padece alguna enfermedad?")#, default='no')
    mother_disease = fields.Char(string="(Especificar)")#One2many('medical.patient.disease','patient_id', string="Padece alguna enfermedad?(Especificar)")
    relatives = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Hermanos(as) vivos(as)?")#, default='no')
    relatives_qty = fields.Integer(string="Cuántos")
    relatives_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Alguno padece o padeció alguna enfermedad relevante?")#, default='no')
    relatives_disease = fields.Char(string="(Especificar)")#One2many('medical.patient.disease','patient_id', string="Padecen alguna enfermedad?(Especificar)")
    is_doctor = fields.Boolean(compute='_set_user_type',string='Es doctor')
    is_patient = fields.Boolean(compute='_set_user_type',string='Es paciente')
    registro = fields.Boolean('Registro completo', default=False)

    # @api.model
    # def create(self, values):
    #     history_id = self.env['medical.patient.history'].search([('medical_patient_id','=',self.id)], order="id desc", limit=1)
    #     if history_id:
    #         raise UserError(_('Ya existe una historia clinica inicial para este paciente, no se puede crear otra!'))
    @api.onchange('partner_id')
    def onchange_partner_id(self):
        self.ensure_one()
        for hcip in self:
            if hcip.partner_id:
                hcip.social_asistance = hcip.partner_id.social_asistance
                hcip.sex = hcip.partner_id.sex

    
    def finish_registry(self):
        for partner in self:
            partner.write({'registro': 'si'})
        return True


    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        hcip = self
        name = hcip.hcip_ref or ''

        return name

    def name_get(self):
        res = []
        for hcip in self:
            name = hcip._get_name()
            res.append((hcip.id, name))
        return res

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    patient_history_id = fields.Many2one('medical.patient.history')
# vim=expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:


class AddendumNote(models.Model):
    _name = 'addendum.note'
    _description = 'Notas de addendum'

    name = fields.Char('Nombre')
    date = fields.Date(default=fields.Date.today)
    description = fields.Text('Nota')
    patient_history_id = fields.Many2one('medical.patient.history', 'Historico')
    model = fields.Char('Modelo')
    file = fields.Binary('Archivo')
