# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.
from ast import literal_eval
from odoo import api, fields, models, _
from datetime import date,datetime
from dateutil.relativedelta import relativedelta 
from odoo.exceptions import UserError

class medical_patient(models.Model):
    
    _name = 'medical.patient'
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _rec_name = 'patient_id'

    @api.onchange('patient_id')
    def _onchange_patient(self):
        '''
        The purpose of the method is to define a domain for the available
        purchase orders.
        '''
        try:
            address_id = self.patient_id
            self.partner_address_id = address_id
        except:
            address_id = self.patient_id.id
            self.partner_address_id = address_id

    
    def print_report(self):
        return self.env.ref('drable_tools.report_print_patient_card').report_action(self)

    def patient_self(self):
        raise UserError(_(self._context))

    @api.depends('date_of_birth')
    def onchange_age(self):
        for rec in self:
            if rec.date_of_birth:
                print(rec.date_of_birth)
                d1 = rec.date_of_birth
                d2 = datetime.today().date()
                rd = relativedelta(d2, d1)
                rec.age = str(rd.years) + "y" +" "+ str(rd.months) + "m" +" "+ str(rd.days) + "d"
                rec.age_years = rd.years
            else:
                rec.age = "No Date Of Birth!!"

    def compute_years(self):
        print("compute")
        print(self)
        for rec in self:
            rec.age_years = date.today().year - rec.patient_id.date_of_birth.year

    #def _get_physical_checks(self):
    #    self.ensure_one()
    #    for patient in self:
    #        checks = self.env['physical.check'].search([('patient_id','=',patient.id)])
    #        patient.medical_physical_check_ids = checks

    
    def _get_user(self):
        for patient in self:
            user_id = self.env['res.users'].sudo().search([('id','=',self.env.uid)])
            doctor_id = False
            if user_id.partner_id.is_doctor:
                doctor_id = self.env['medical.physician'].sudo().search([('partner_id','=',user_id.partner_id.id)])
                if not doctor_id:
                    doctor_id = self.env['medical.physician'].sudo().search([('partner_id','=',48)])
            if patient.patient_id:
                try:
                    patient.blood_type = patient.patient_id.blood_type
                    patient.rh = patient.patient_id.rh
                    patient.decline_atention = patient.patient_id.decline_atention
                    patient.decline_motive = patient.patient_id.decline_motive
                    patient.primary_care_physician_id = doctor_id.id
                    patient.primary_care_physician = patient.patient_id.pile_doctor
                    patient.social_asistance = patient.patient_id.social_asistance
                except:
                    pass
            if patient.patient_id.email:
                patient.email = patient.patient_id.email

    def _get_history(self):
        self.ensure_one()
        allergies = []
        diseases = []
        for exp in self:
            exp.medical_allergy_ids = False
            exp.disease_ids = False
            exp.medical_patient_history_id = False
            hci = self.env['medical.patient.history'].search([('patient_id','=',exp.patient_id.id)], order="id", limit=1)
            if hci:
                exp.medical_patient_history_id = hci.id
                for allergy in hci.medical_allergy_ids:
                    allergies.append(allergy.id)
                exp.medical_allergy_ids = allergies

                for disease in hci.medical_history_ids:
                    if disease.is_permanent == 'si':
                        diseases.append(disease.id)
                print(diseases)
                exp.disease_ids = diseases

    def _get_appointment(self):
        self.ensure_one()
        appointments = []
        checks = []
        treatments = []
        for exp in self:
            exp.current_clinic_id = False
            appoint_ids = self.env['medical.appointment'].search([('partner_id','=',exp.patient_id.id),('state','=','process')])
            exp.appointment_type = 'PN'
            exp.medical_appointment_ids = False
            #exp.medical_physical_check_ids = False
            #exp.patient_disease_ids = False
            #exp.patient_diagnosis_ids = False

            if len(appoint_ids) > 0:
                for appoint in appoint_ids:
                    appointments.append(appoint.id)
                    print(appointments)
                    exp.appointment_type = appoint.type
                    checks.append(appoint.medical_physical_check_id.id)
                    print(appoint.institution_partner_id)
                    print(appoint.institution_partner_id)
                    exp.current_clinic_id = appoint.institution_partner_id.id
                    if not appoint.institution_partner_id:
                        exp.current_clinic_id = exp.patient_id.institution_partner_id.id

                    for treat in appoint.treatment_ids:
                        treatments.append(treat.id)

                exp.medical_appointment_ids = appointments
                #exp.medical_physical_check_ids = checks
                #exp.patient_disease_ids = treatments
                #exp.patient_diagnosis_ids = treatments

    ############## Generales ###########################
    def _get_system_user(self):
        user_id = self.env['res.users'].sudo().search([('id','=',6)])
        for rec in self:
            rec.user_id =  user_id.id

    user_id = fields.Many2one('res.users', compute="_get_system_user", string="Usuario")
    user_partner_id = fields.Many2one(related="user_id.partner_id", string="Contacto del usuario")
    user_partner_ss = fields.Selection(related="user_partner_id.social_asistance", string="Medico de asistencia social")
    comments = fields.Text(string="Comentarios")
    current_clinic_id = fields.Many2one('res.partner', compute="_get_appointment", domain=[('is_institution','=',True)], string="Clinica actual")
    patient_id = fields.Many2one('res.partner',domain=[('is_patient','=',True)],string="Patient", required= True)
    name = fields.Char(string='ID', readonly=True)
    email = fields.Char(compute='_get_user', string="Usuario de sistema")
    last_name = fields.Char('Last Name')
    date_of_birth = fields.Date(string="Date of Birth")
    sex = fields.Selection([('m', 'Hombre'),('f', 'Mujer')], string ="Sexo")
    age = fields.Char(related="patient_id.age",string="Patient Age")#compute=onchange_age,string="Patient Age",store=True)
    age_years = fields.Integer(compute=compute_years,string="Patient Age",store=False)
    status = fields.Selection([
        ('A','Activo'),
        ('I','Inactivo'),
        ('F','Finado')], string="Estatus")
    patient_ref = fields.Char(string="N° expediente")
    this_day = fields.Date('Hoy', default=fields.Date.today)
    etnic_group = fields.Char(string="Grupo etnico")
    religious_group = fields.Char(string="Grupo religioso")
    antivaccine_group = fields.Char(string="Grupo antivacuna")
    medical_allergy_ids = fields.One2many('medical.patient.allergy','patient_id', compute="_get_history", string="Alérgias") 
    patient_disease_ids = fields.One2many('medical.patient.disease','patient_id', domain=[('is_on_treatment','=',True)])#, compute="_get_appointment") 
    #patient_diagnosis_ids = fields.One2many('medical.patient.disease','patient_id')#, compute="_get_appointment")
    #diseases_ids = fields.One2many('medical.patient.disease','patient_id', compute="_get_history", domain=[('is_permanent','=',True)])
    disease_ids = fields.One2many('medical.disease.history','patient_id', compute="_get_history")
    appointment_type = fields.Selection([
        ('C','Cita de primera vez'),
        ('PN','Padecimiento Nuevo'),
        #('NP','Nueva Patologia'),
        ('S','Seguimiento'),
        #('TV','Tratamiento Vigente'),
        ('AD', 'A distancia'),], compute="_get_appointment", string="Tipo de visita")
    appointment_date = fields.Datetime(string="Fecha visita anterior")
    patient_prescription_ids = fields.One2many('medical.prescription.order', 'partner_id', string="Recetas")
    social_asistance = fields.Selection([
        ('si','Si'),
        ('no','No')],string="Asistencia social", compute="_get_user", default=False)
    medical_patient_history_id = fields.Many2one('medical.patient.history', compute="_get_history", string="Historia clínica inicial")

    ############################### #############################
    critical_info = fields.Text(string="Patient Critical Information")
    decline_atention = fields.Selection(([
        ('si','Si'),
        ('no','No')]), compute="_get_user", string='Recibir atención', default="no")
    decline_motive = fields.Text(compute="_get_user", string="Motivo")
    photo = fields.Binary(string="Picture")
    blood_type = fields.Selection([('A', 'A'),('B', 'B'),('AB', 'AB'),('O', 'O')], compute="_get_user", string ="Tipo de sangre")
    rh = fields.Selection([('-+', '+'),('--', '-')], compute="_get_user", string ="Rh")
#     medical_ethnicity_id = fields.Many2one('medical.ethnicity',string="Ethnic Group")
    marital_status = fields.Selection([('s','Soltero'),('m','Casado'),('w','Viudo'),('d','Divorciado'),('x','Separado')],string='Estado civil')
#     family_code_id = fields.Many2one('medical.family_code',string="Family")
    deceased = fields.Boolean(string='Deceased')
    date_of_death = fields.Datetime(string="Date of Death")
    cause_of_death = fields.Char(string='Cause of Death')
    receivable = fields.Float(string="Receivable", readonly=True)
    current_insurance_id = fields.Many2one('medical.insurance',string="Insurance")
    partner_address_id = fields.Many2one('res.partner', string='Direccion', change_default=True,
        readonly=True, track_visibility='always')
    primary_care_physician_id = fields.Many2one('medical.physician', compute="_get_user", string="Primary Care Doctor")
    primary_care_physician = fields.Char(compute="_get_user", string="Medico de cabecera")
    patient_status = fields.Char(string="Hospitalization Status",readonly=True)
    patient_job_ids = fields.One2many('medical.patient.job.line', 'patient_id')
    patient_psc_ids = fields.One2many('medical.patient.psc','patient_id')
    evaluation_ids = fields.One2many('medical.patient.evaluation','medical_patient_id',string="Evalution")
    excercise = fields.Boolean(string='Excercise')
    excercise_minutes_day = fields.Integer(string="Minutes/Day")
    sleep_hours = fields.Integer(string="Hours of sleep")
    sleep_during_daytime = fields.Boolean(string="Sleep at daytime")
    number_of_meals = fields.Integer(string="Meals per day")
    coffee = fields.Boolean('Coffee')
    coffee_cups = fields.Integer(string='Cups Per Day')
    eats_alone = fields.Boolean(string="Eats alone")
    soft_drinks = fields.Boolean(string="Soft drinks(sugar)")
    salt = fields.Boolean(string="Salt")
    diet = fields.Boolean(string=" Currently on a diet ")
    diet_info = fields.Integer(string=' Diet info ')
    general_info = fields.Text(string="Info")
    lifestyle_info = fields.Text('Lifestyle Information')
    smoking = fields.Boolean(string="Smokes")
    smoking_number = fields.Integer(string="Cigarretes a day")
    ex_smoker = fields.Boolean(string="Ex-smoker")
    second_hand_smoker = fields.Boolean(string="Passive smoker")
    age_start_smoking = fields.Integer(string="Age started to smoke")
    age_quit_smoking = fields.Integer(string="Age of quitting")
    drug_usage = fields.Boolean(string='Drug Habits')
    drug = fields.Char(string="Droga")
    drug_iv = fields.Boolean(string='IV drug user')
    inmune = fields.Boolean(string="Inmunizaciones")
    skin_mark = fields.Boolean(string="Tiene Tatuajes o Perforaciones?")
    other = fields.Char(string="Otros") 
    ex_drug_addict = fields.Boolean(string='Ex drug addict')
    age_start_drugs = fields.Integer(string='Age started drugs')
    age_quit_drugs = fields.Integer(string="Age quit drugs")
    alcohol = fields.Boolean(string="Drinks Alcohol")
    ex_alcohol = fields.Boolean(string="Ex alcoholic")
    age_start_drinking = fields.Integer(string="Age started to drink")
    age_quit_drinking = fields.Integer(string="Age quit drinking")
    alcohol_beer_number = fields.Integer(string="Beer / day")
    alcohol_wine_number = fields.Integer(string="Wine / day")
    alcohol_liquor_number = fields.Integer(string="Liquor / day")
    cage_ids = fields.One2many('medical.patient.cage','patient_id')
#     drugs_ids = fields.Many2many('medical.drugs_recreational', string="Drugs")
    sex_oral = fields.Selection([('0','Nulo'),
                                 ('1','Activo'),
                                 ('2','Pasivo'),
                                 ('3','Ambos')],string='Sexo Oral')
    sex_anal = fields.Selection([('0','Nulo'),
                                 ('1','Activo'),
                                 ('2','Pasivo'),
                                 ('3','Ambos')],string='Sexo Anal')
    prostitute = fields.Boolean(string='Prostitute')
    sex_with_prostitutes = fields.Boolean(string=' Sex with prostitutes ')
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
    motorcycle_rider = fields.Boolean('Motorcycle Rider', help="The patient rides motorcycles")
    helmet = fields.Boolean('Uses helmet', help="The patient uses the proper motorcycle helmet")
    traffic_laws = fields.Boolean('Obeys Traffic Laws', help="Check if the patient is a safe driver")
    car_revision = fields.Boolean('Car Revision', help="Maintain the vehicle. Do periodical checks - tires,breaks ...")
    car_seat_belt = fields.Boolean('Seat belt', help="Safety measures when driving : safety belt")
    car_child_safety = fields.Boolean('Car Child Safety', help="Safety measures when driving : child seats, proper seat belting, not seating on the front seat, ....")
    home_safety = fields.Boolean('Home safety', help="Keep safety measures for kids in the kitchen, correct storage of chemicals, ...")
    fertile = fields.Boolean('Fertile')
    menarche = fields.Integer('Menarche age')
    menopausal = fields.Boolean('Menopausal')
    menopause = fields.Integer('Menopause age')
    menstrual_history_ids = fields.One2many('medical.patient.menstrual.history','patient_id')
    breast_self_examination = fields.Boolean('Breast self-examination')
    mammography = fields.Boolean('Mammography')
    pap_test = fields.Boolean('PAP test')
    last_pap_test = fields.Date('Last PAP test')
    colposcopy = fields.Boolean('Colposcopy')
    mammography_history_ids = fields.One2many('medical.patient.mammography.history','patient_id')
    pap_history_ids = fields.One2many('medical.patient.pap.history','patient_id')
    colposcopy_history_ids = fields.One2many('medical.patient.colposcopy.history','patient_id')
    pregnancies = fields.Integer('Pregnancies')
    premature = fields.Integer('Premature')
    stillbirths = fields.Integer('Stillbirths')
    abortions = fields.Integer('Abortions')
    pregnancy_history_ids = fields.One2many('medical.patient.pregnency','patient_id')
#    genetic_risks_ids = fields.Many2many('medical.genetic.risk',string="Genetic Risks")
    family_history_ids = fields.Many2many('medical.family.disease',string="Family Disease Lines")
    perinatal_ids = fields.Many2many('medical.preinatal')
    ex_alcoholic = fields.Boolean('Ex alcoholic')
    currently_pregnant = fields.Boolean('Currently Pregnant')
#    surgery_ids = fields.One2many('medical.surgery','patient_id')
    born_alive = fields.Integer('Born Alive')
    gpa = fields.Char('GPA')
    works_at_home = fields.Boolean('Works At Home')
    colposcopy_last = fields.Date('Last colposcopy')
    mammography_last = fields.Date('Last mammography')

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
        ('R','Rentada')],string='Propia o Rentada')
    works = fields.Boolean('Works')
    hours_outside = fields.Integer('Hours outside home', help="Number of hours a day the patient spend outside the house")
    hostile_area = fields.Boolean('Hostile Area')
    notes = fields.Text(string="Extra info")
    sewers = fields.Boolean('Sanitary Sewers')
    water = fields.Boolean('Running Water')
    trash = fields.Boolean('Trash recollection')
    electricity = fields.Boolean('Electrical supply')
    gas = fields.Boolean('Gas supply')
    telephone = fields.Boolean('Telephone')
    television = fields.Boolean('Television')
    internet = fields.Boolean('Internet')
    single_parent= fields.Boolean('Single parent family')
    domestic_violence = fields.Boolean('Domestic violence')
    working_children = fields.Boolean('Working children')
    teenage_pregnancy = fields.Boolean('Teenage pregnancy')
    sexual_abuse = fields.Boolean('Sexual abuse')
    drug_addiction = fields.Boolean('Drug addiction')
    school_withdrawal = fields.Boolean('School withdrawal')
    prison_past = fields.Boolean('Has been in prison')
    prison_current = fields.Boolean('Is currently in prison')
    relative_in_prison = fields.Boolean('Relative in prison', help="Check if someone from the nuclear family - parents sibblings  is or has been in prison")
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
    lab_ids = fields.One2many('medical.lab','patient_id')
    fertile = fields.Boolean('Fertile')
    menarche_age  = fields.Integer('Menarche age')
    menopausal = fields.Boolean('Menopausal')
    pap_test_last = fields.Date('Last PAP Test')
    colposcopy = fields.Boolean('Colpscopy')
    gravida = fields.Integer('Pregnancies')
    medical_vaccination_ids = fields.One2many('medical.vaccination','medical_patient_vaccines_id')
    medical_vaccination_child_ids = fields.One2many('medical.vaccination','medical_patient_vaccines_id')
    medical_vaccination_man_ids = fields.One2many('medical.vaccination','medical_patient_vaccines_id')
    medical_vaccination_grand_ids = fields.One2many('medical.vaccination','medical_patient_vaccines_id')
    medical_appointments_ids = fields.One2many('medical.appointment','patient_id', string='Consultas')
    medical_appointment_ids = fields.One2many('medical.appointment','patient_id', compute="_get_appointment", string='En curso')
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

    medical_history_ids = fields.One2many('medical.disease.history','patient_id',string="Historico")
    medical_surgical_ids = fields.One2many('medical.patient.surgical','patient_id',string="Antecedentes Quirúrgicos")

    adopted = fields.Selection([
        ('si','Si'),
        ('no','No')], string="¿Es adoptado?")
    father_alive = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Padre Vivo?")
    father_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Padece alguna enfermedad?", default='no')
    father_disease = fields.One2many('medical.patient.disease','patient_id', string="(Especificar)")
    mother_alive = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Madre Viva?")
    mother_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Padece alguna enfermedad?", default='no')
    mother_disease = fields.One2many('medical.patient.disease','patient_id', string="Padece alguna enfermedad?(Especificar)")
    relatives = fields.Selection([
        ('si','Si'),
        ('no','No'),
        ('na','No lo se')], string="Hermanos(as) Vivos(as)?", default='no')
    relatives_qty = fields.Integer(string="Cuantos")
    relatives_ill = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Alguno padece alguna enfermedad?", default='no')
    relatives_disease = fields.One2many('medical.patient.disease','patient_id', string="Padecen alguna enfermedad?(Especificar)")
    ######### Exploracion Fisica ##############3

    medical_physical_check_ids = fields.One2many('physical.check','patient_id', string='Exploración Fisica', domain=[('state','=','process')])#, compute='_get_appointment')

    ########################### Documentos Digitales ######################################
    attachment_ids = fields.One2many('ir.attachment', 'patient_id', string="Documentos Digitales")
    history_state = fields.Selection([
        ('SH','Sin Historial'),
        ('CH','Con Historial')], string="Estatus Historial", default="SH")
    base_company_id = fields.Many2one('res.company', string="Compañia base", default=1)
    company_as = fields.Selection(related='base_company_id.social_asistance', string='Asistencia social')

    def get_con(self):
        raise UserError(_(self._context))

    def add_valoration(self):
        disease_id = self.env['medical.patient.disease'].sudo().create({
            'patient_id': self.id, })

        action = self.env.ref('drable_tools.action_medical_patient_disease').read()[0]
        action['domain'] = literal_eval(action['domain'])
        #action = self.env.ref('drable_tools.action_physical_check').read()[0]
        action['domain'] = [('id','=',disease_id.id)]
        action['domain'].append(('patient_id', '=', self.id))
        #action['domain'] = [('patient_id','=',self.patient_id),('appointment_id','=',self.id)]
        #action['context'] = {'default_appointment_id': self.id, 'default_patient_id': self.patient_id, 'default_syntoms': self.syntoms}
            #action['domain'] = [('id', 'in', purchase.id)]
        #tree_view = [(self.env.ref('drable_tools.medical_patients_history_tree_view').id, 'tree')]
            #form_view = [(self.env.ref('purchase.purchase_order_form').id, 'form')]
        #if 'views' in action:
        #    action['views'] = tree_view + [(state,view) for state,view in action['views'] if view != 'tree']
                #action['views'] = form_view + [(state,view) for state,view in action['views'] if view != 'form']
        #else:
        #    action['views'] = tree_view
                #action['views'] = form_view
            #action['res_id'] = purchase.id

        return action

    def action_view_patient_diseases(self):
        self.ensure_one()
        action = self.env.ref('drable_tools.action_medical_patient_disease_tree').read()[0]
        action['domain'] = literal_eval(action['domain'])
        action['domain'].append(('patient_id', '=', self.id))
        return action

    
    def action_view_patient_medication(self):
        self.ensure_one()
        action = self.env.ref('drable_tools.action_medical_patient_medication1_tree').read()[0]
        action['domain'] = literal_eval(action['domain'])
        action['domain'].append(('medical_patient_medication_id', '=', self.id))
        return action


    
    def action_view_patient_vacinnation(self):
        self.ensure_one()
        action = self.env.ref('drable_tools.action_medical_patient_vaccination_tree').read()[0]
        action['domain'] = literal_eval(action['domain'])
        action['domain'].append(('medical_patient_vaccines_id', '=', self.id))
        return action

    
    def action_view_patient_evaluation(self):
        self.ensure_one()
        action = self.env.ref('drable_tools.action_view_patient_evaluation').read()[0]
        action['domain'] = literal_eval(action['domain'])
        action['domain'].append(('medical_patient_id', '=', self.id))
        return action

    
    def action_view_patient_prescription(self):
        self.ensure_one()
        action = self.env.ref('drable_tools.action_medical_prescription_order').read()[0]
        action['domain'] = literal_eval(action['domain'])
        action['domain'].append(('patient_id', '=', self.id))
        return action

    @api.model
    def create(self,val):
        appointment = self._context.get('appointment_id')
        res_partner_obj = self.env['res.partner']
        if appointment:
            val_1 = {'name': self.env['res.partner'].browse(val['patient_id']).name}
            patient= res_partner_obj.create(val_1)
            val.update({'patient_id': patient.id})
        if val.get('date_of_birth'):
            dt = val.get('date_of_birth')
            d1 = datetime.strptime(str(dt), "%Y-%m-%d").date()
            d2 = datetime.today().date()
            rd = relativedelta(d2, d1)
            age = str(rd.years) + "y" +" "+ str(rd.months) + "m" +" "+ str(rd.days) + "d"
            val.update({'age':age} )

        patient_id  = self.env['ir.sequence'].next_by_code('medical.patient')
        if patient_id:
            val.update({
                        'name':patient_id,
                       })
        result = super(medical_patient, self).create(val)
        return result

    @api.onchange('patient_id')
    
    def onchange_patient_id(self):
        for patient in self:
            patient.sex = patient.patient_id.sex
            patient.marital_status = patient.patient_id.marital_status
            patient.date_of_birth = patient.patient_id.date_of_birth
            patient.partner_address_id = patient.patient_id.id
            for insurance in patient.patient_id.patient_insurance_ids:
                if (insurance.member_exp - date.today()).days > 0:
                    patient.current_insurance_id = insurance.id
                    break

    def add_comment(self):
        self.ensure_one()
        wiz = self.env['appoint.comment.wizard'].create({'appointment_id': self.id})
        view = self.env.ref('drable_tools.action_appoint_comment_wizard')
        print(wiz)
        print(view.name)

        return {
            'name': _('Comentario'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'appoint.comment.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'res_id': wiz.id,
            'context': self.env.context,
        }

    
    def action_create_patient_history(self):
        for patient in self:
            if not patient.patient_id:
                raise UserError(_('Favor de Ingresar el paciente antes de crear la historia clinica!'))
            view = self.env.ref('drable_tools.medical_patients_history_form_view')
            history = self.env['medical.patient.history'].create({'name':'Historico', 'medical_patient_id': patient.id, 'patient_id': patient.patient_id.id})
        
        return {
            'name': _('Confirmar'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'wizard.confirm',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'res_id': history.id,
        }

    @api.onchange('medical_patient_history_id')
    
    def onchange_medical_history(self):
        if not self.medical_patient_history_id:
            if self.history_state == 'CH':
                raise UserError(_('No se puede eliminar la historia clinica inicial de un paciente'))

        if self.medical_patient_history_id:
            self.history_state = 'CH'

    @api.onchange('patient_id')
    def onchange_patient_id(self):
        self.ensure_one()
        for hcip in self:
            if hcip.patient_id:
                hcip.social_asistance = hcip.patient_id.social_asistance

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        expediente = self
        name = expediente.patient_ref or ''

        return name

    def name_get(self):
        res = []
        for expediente in self:
            name = expediente._get_name()
            res.append((expediente.id, name))
        return res


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    patient_id = fields.Many2one('medical.patient')
    lab_test_id = fields.Many2one('medical.lab','Estudio solicitado')
    appointment_date = fields.Date('Fecha de consulta o indicación del estudio')
    received_date = fields.Date('Fecha en que recibió el médico')
    received_type = fields.Selection([
        ('doc','Físico'),
        ('mail','Correo'),
        ('usb','USB'),
        ('cd','CD'),
        ('url','Link')], string="Formato de entrega al médico")
    exp_date = fields.Date('Fecha en que se agregó al ECE del paciente')
# vim=expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:

class MedicalAssociation(models.Model):
    _name = 'medical.association'
    _description = 'Asociación médica'

    name = fields.Char(string="Name")
    partner_id = fields.Many2one('res.partner', string="Contacto", invisible=True)

class MedicalPublication(models.Model):
    _name = 'medical.publication'
    _description = 'Publicación médica'

    name = fields.Char(string="Name")
    partner_id = fields.Many2one('res.partner', string="Contacto", invisible=True)
    date = fields.Date('Fecha')
    publish_in = fields.Char('Publicado en')
    attach_id = fields.Binary(string="Archivo digital")


class MedicalActivity(models.Model):
    _name = 'medical.activity'
    _description = 'Actividades médicas complementarias'

    name = fields.Char(string="Name")
    partner_id = fields.Many2one('res.partner', string="Contacto", invisible=True)