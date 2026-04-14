# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime
from dateutil.relativedelta import relativedelta 
from odoo.exceptions import UserError, ValidationError

class res_partner(models.Model):
    _inherit = 'res.partner'

    
    def set_system_user(self):
        for record in self:
            user_ids = self.env['res.users'].sudo().search([])
            for user in user_ids:
                if not user.partner_id.system_user_id:
                    if record.id == user.partner_id.id:
                       record.system_user_id = user.id

    @api.depends('date_of_birth')
    def onchange_age(self):
        for rec in self:
            if rec.date_of_birth:
                d1 = rec.date_of_birth
                d2 = datetime.today().date()
                rd = relativedelta(d2, d1)
                rec.age = str(rd.years) + "y" +" "+ str(rd.months) + "m" +" "+ str(rd.days) + "d"
                rec.age_int = rd.years
            else:
                rec.age = "No hay fecha de Nacimiento!!"
                rec.age_int = 0

    
    def _get_users(self):
        musers = self.env['res.partner'].search([('is_doctor','=',True)])
        self.muser_ids = musers
        ausers = self.env['res.partner'].search(['|',('is_asistant','=',True),('is_expense_asistant','=',True)])
        self.auser_ids = ausers
        eusers = self.env['res.partner'].search([('is_expense_asistant','=',True)])
        self.euser_ids = eusers
        susers = self.env['res.partner'].search([('is_substitute','=',True)])
        self.suser_ids = susers
    #relationship = fields.Char(string='Relationship')
    ########## Info. Medica General #######################

    def action_principal_asistant(self):
        print(self.name)
        ausers = self.env['res.partner'].search([('principal_asistant','=',True)])
        for au in ausers:
            au.write({'principal_asistant': False})

        if not self.principal_asistant:
            self.principal_asistant = True


    profile_acomplish =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="Perfil completo", default="no")
    last_name1 = fields.Char(string="Apellido paterno")
    last_name2 = fields.Char(string="Apellido materno")
    date_of_birth = fields.Date(string="Fec. Nac.")
    birth_state_id = fields.Many2one('res.country.state', string="Estado nac.", help="Estado de nacimiento del medico")
    marital_status = fields.Selection([('s','Soltero'),('m','Casado'),('w','Viudo'),('d','Divorciado'),('x','Separado')],string='Estado civil')
    sex = fields.Selection([('m', 'Hombre'),('f', 'Mujer')], string ="Sexo")
    #partner_address_id = fields.Many2one('res.partner', string="Address", )
    age = fields.Char(compute=onchange_age,string="Edad",store=True)
    age_int = fields.Integer(string="Edad numero")
    social_asistance =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="Realiza asistencia social?", default="no")
    extra_income =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="Recibe ingresos por honorarios, salarios o asimilados?", default="no")
    cofepris =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="Está registrado en cofepris para emitir recetas?", default="no")
    register_url = fields.Char(string="Registrarse", readonly=True, default="https://tramiteselectronicos02.cofepris.gob.mx/frontendportalgobmx/RegistrarUsuarioOcasional.aspx")
    
    facebook = fields.Char(string="Facebook")
    linkedin = fields.Char(string="Linkedin")
    other_social_network = fields.Char(string="Otra red social")

    ############# Info Medica Laboral ########################
    cedula = fields.Char(string="Cédula profesional")
    medical_praxis = fields.Selection([
        ('c','Clínico'),
        ('cq','Clínico y guirúrgico')], string="Práctica médica")
    #speciality = fields.One2many('medical.physician.speciality','partner_id', domain=[('sub','=',False)],string="Especialidad")
    speciality = fields.Many2one('medical.physician.speciality', domain=[('sub','=',False)],string="Especialidad")
    
    subspeciality = fields.One2many('medical.physician.speciality','partner_id', domain=[('sub','=',True)],string="Sub Especialidad")
    superspeciality = fields.Char(string="Super Especialidad")

    medical_academy_id = fields.Many2one('res.partner', string="Institución médica")
    academy_speciality = fields.Many2one('medical.physician.speciality', string='Especialidad médica')
    grade = fields.Selection([
        ('l','Licenciatura'),
        ('e','Especialidad'),
        ('s','Subespecialidad'),
        ('ae','Alta especialidad'),
        ('o','Otro')], string="Grado académico", default='l')
    grade_other = fields.Char(string="Especificar grado")
    academy_comment = fields.Char(string="Comentarios (fm)")
    medical_academy_ids = fields.One2many('physician.academy','partner_id',string="Formación academica")

    medical_formation_id = fields.Many2one('res.partner', string="Institución complementaria")
    grade_f = fields.Selection([
        ('c','Certificación'),
        ('d','Diplomado'),
        ('m','Maestría'),
        ('dr','Doctorado'),
        ('o','Otro')], string="Grado formación", default='c')
    grade_f_other = fields.Char(string="Especificar grado (f)")
    formation_study = fields.Char(string="Estudios") 
    formation_comment = fields.Char(string="Comentarios (fc)")
    medical_formation_ids = fields.One2many('physician.academy','partner_id',string="Formación complementaria")

    association_ids = fields.One2many('medical.association','partner_id',string="Asociaciones")
    publication_ids = fields.One2many('medical.publication','partner_id',string="Puclicaciones")
    medical_activity_ids = fields.One2many('medical.activity','partner_id',string="Actividades")

    ############ Info. Medica Paciente ##################
    etnic_group = fields.Char(string="Grupo Etnico")
    religious_group = fields.Char(string="Grupo Religioso")
    antivaccine_group = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Antivacuna")
    medical_atention = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Existe?", default="no")
    medical_motive = fields.Char(string="Motivo")

    #################### Info Medica Extra ############333
    radio_phone = fields.Char(string="Radio", size=10)
    phone = fields.Char(string="Teléfono", size=10)
    mobile = fields.Char(string="Celular", size=10)
    relationship = fields.Selection(([
        ('padre','Padre'),
        ('madre','Madre'),
        ('tutor','Tutor'),]),string='Parentesco')
    #relative_partner_id = fields.Many2one('res.partner',string="Relative_id")
    #father = fields.Many2one('res.partner', 'Padre', domain=[('is_relative','=',True)], index=True)
    #mother = fields.Many2one('res.partner', 'Madre', domain=[('is_relative','=',True)], index=True)
    #tutor = fields.Many2one('res.partner', 'Tutor', domain=[('is_relative','=',True)], index=True)

    is_relative = fields.Boolean('Pariente')
    relative_ids = fields.One2many('res.partner', 'parent_id', string='Parientes', domain=[('active', '=', True),('is_relative','=',True)])  # force "active_test" domain to bypass _search() override
    fiscal_address_ids = fields.One2many('res.partner', 'parent_id', string='Parientes', domain=[('active', '=', True),('is_third_address','=',True)])  # force "active_test" domain to bypass _search() override
    is_third_address = fields.Boolean('Tercero para facturar', default=False)

    is_patient = fields.Boolean(string='Patient')
    is_person = fields.Boolean(string="Person")
    is_doctor = fields.Boolean(string="Doctor")
    is_insurance_company = fields.Boolean(string='Insurance Company')
    is_pharmacy = fields.Boolean(string="Pharmacy")
    patient_insurance_ids = fields.One2many('medical.insurance','patient_id')
#     domiciliary_id = fields.Many2one('medical.domiciliary.unit')
    is_institution = fields.Boolean('Clinica')
    is_hospital = fields.Boolean('Hospital')
    is_academy = fields.Boolean('I. Educativa')
    is_address = fields.Boolean('Dirección fiscal')
    company_insurance_ids = fields.One2many('medical.insurance','insurance_company_id','Insurance')
    reference = fields.Char('ID Number')
    insurance_id = fields.Many2one('medical.insurance', string="Seguro")
    physician_id = fields.Many2one('medical.physician', string="Medico")
    under_age = fields.Boolean(string='Menor', default=False)
    blood_type = fields.Selection([('A', 'A'),('B', 'B'),('AB', 'AB'),('O', 'O')], string ="Tipo de Sangre")
    rh = fields.Selection([('-+', '+'),('--', '-')], string ="Rh")
    economy_status = fields.Selection([
        ('A','Asalariado'),
        ('AE','Autoempleo'),
        ('E','Empresario'),
        ('O','Otro')],string="Situacion Economica", default='A')
    economy_status_other = fields.Char(string="Especificar situacion")
    have_doctor = fields.Boolean(string="Cuenta con medico de cabecera?") 
    doctor_id = fields.Many2one('medical.physician',string="Medico de cabecera")
    have_insurance = fields.Boolean(string="Cuenta con seguro medico?")

    refered_by = fields.Selection([
        ('p','Otro Paciente'),
        ('m','Médico'),
        ('o','Otro')],string="Referido por:", default='p')
    medical_patient_id = fields.Many2one('medical.patient.history',string="Historia Clinica Inicial")
    note_of_privacy = fields.Boolean(string="Aviso de privacidad “He leído y acepto los términos del aviso de privacidad”")

    system_user_id = fields.Many2one('res.users', string="Usuario del sistema")

    clinic_ids = fields.One2many('res.partner', 'parent_id', string="Clínicas", domain=[('is_institution','=',True)])
    hospital_ids = fields.One2many('res.partner', 'parent_id', string="Hospitales", domain=[('is_hospital','=',True)])
    address_ids = fields.One2many('res.partner', 'parent_id', string="Dirección fiscal", domain=[('is_address','=',True)])
    clinical_number = fields.Char(string='N° Clinica')
    clinical_state = fields.Selection([
        ('a','Activo'),
        ('i','Inactivo')], string="Estado de la Clinica", default="a")
    clinical_type = fields.Selection([
        ('C','Propio'),
        ('CC','Compartido'),
        ('CV','virtual')], string="Consultorio")
    
    physician_substitute_ids = fields.One2many('medical.physician.substitute', 'partner_id', string="Medicos autorizados", domain=[('is_doctor','=',True)])
    physician_alternate_ids = fields.One2many('medical.physician.alternate', 'partner_id', string="Suplencias medicas", domain=[('is_doctor','=',True)])

    asistant_substitute_ids = fields.One2many('medical.physician.substitute', 'partner_id', string="Asistentes autorizados(as)", domain=[('is_asistant','=',True)])
    asistant_alternate_ids = fields.One2many('medical.physician.alternate', 'partner_id', string="Suplencias asistentes", domain=[('is_asistant','=',True)])

    mx_cfdi_certificate_ids = fields.Many2many(
        related='company_id.mx_cfdi_certificate_ids', readonly=False,
        string='MX Certificados*')
    l10n_mx_esignature_ids = fields.Many2many('l10n.mx.esignature.certificate', string='Certificado FIEL')
    contact_type = fields.Selection(
        [('facturacion', 'Facturación'),
         ('pago','Pagos'),
         ('pm','Procedimientos médicos'),
        ], string='Tipo de contacto',
        default='facturacion')
    ciec = fields.Char(string="CIEC")
    password = fields.Char(string="Contraseña")
    password2 = fields.Char(string="Confirmar contraseña")
    rfc = fields.Char(string="RFC")
    is_asistant = fields.Boolean(string="Asistente")
    is_expense_asistant = fields.Boolean(string="Asistente")
    is_substitute = fields.Boolean(string="Suplente")
    puser_id = fields.Many2one('res.partner')
    muser_ids = fields.One2many('res.partner', 'puser_id', compute="_get_users", string="Perfiles medico")# compute="_get_users",
    auser_ids = fields.One2many('res.partner', 'puser_id', compute="_get_users", string="Perfiles asistente")# compute="_get_users",
    euser_ids = fields.One2many('res.partner', 'puser_id', compute="_get_users", string="Perfiles asistente gasto")
    suser_ids = fields.One2many('res.partner', 'puser_id', compute="_get_users", string="Perfiles suplente")
    patient_type = fields.Selection([('m','Paciente migrado'),('n','Paciente nuevo')], string="Tipo de registro")
    pathology_in_force = fields.Selection([
        ('si','Si'),
        ('no','No')], string="Paciente migrado con patología vigente?") 

    puntosip = fields.Selection([
        ('si','Si'),
        ('no','No')], string="¿Publicar en puntoSIP?") 
    make_invoice = fields.Boolean(string='¿Requiere factura?',default=False)
    private_bank_ids = fields.One2many('res.partner.bank', 'partner_id', string='Bancos de actividad privada')
    account_service = fields.Boolean('Servicio de contabilidad')
    talent_required_ids = fields.One2many('partner.talent.requirement', 'partner_id', string="Talentos")
    talent_required = fields.Boolean('¿Require talento?')
    principal_asistant = fields.Boolean('Asistente principal')
    public_practice =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="¿Trabaja en institución pública?", default="no")
    public_income = fields.Selection([
        ('n','No'),
        ('s','Salarios'),
        ('a','Asimilados a salario'),
        ('h','Honorarios'),
        ('o','Otros')], string="Ingreso publico", default="n")
    public_income_other = fields.Char('Especificar (ingreso publico)')
    private_practice =  fields.Selection([
        ('si','Si'),
        ('no','No')],string="¿Trabaja en institución privada?", default="no")
    private_income = fields.Selection([
        ('n','No'),
        ('s','Salarios'),
        ('a','Asimilados a salario'),
        ('h','Honorarios'),
        ('o','Otros')], string="Ingreso privado", default="n")
    private_income_other = fields.Char('Especificar (ingreso privado)')
    refered_by = fields.Selection([
        ('p','Paciente'),
        ('m','Médico'),
        ('o','Otro')], string="Referido por")
    refered_name = fields.Char(string="Nombre")
    refered_other = fields.Char(string="Especificar referencia")
    
    decline_atention = fields.Selection(([
        ('si','Si'),
        ('no','No')]),string='Recibir Atencion', default="no")
    decline_motive = fields.Text(string="Motivo")
    resource_ids = fields.One2many('resource.calendar','institution_id','Horarios')
    institution_partner_id = fields.Many2one('res.partner',domain=[('is_institution','=',True),('parent_id','=',48)],string="Consultorio")
    privacidad = fields.Boolean('Acepto política de privacidad')
    pricacy_politics = fields.Char('Politicas de privacidad', default="https://nubuserp.com/aviso_de_privacidad")
    terms_conditions = fields.Char('Terminos y condiciones', default="https://nubuserp.com/terminos_y_condiciones")
    zip2 = fields.Char('CP')
    pile_doctor = fields.Char('Medico de cabecera')
    historial = fields.Boolean('Historial completado', default=False)
    conectado = fields.Boolean('Conectado', default=False)
    
    pgeneral = fields.Boolean('Información general', default=False)
    pcontacto = fields.Boolean('Contacto', default=False)
    paseguradora = fields.Boolean('Aseguradoras', default=False)
    pfiscal = fields.Boolean('Información general', default=False)

    registro = fields.Boolean('Registro completo', default=False)
    municipality = fields.Char('Municipio')
    secondary_street = fields.Char('Calle')
    secondary_ext = fields.Char('N° Ext.')
    secondary_int = fields.Char('N° Int.')
    base_company_id = fields.Many2one('res.company', string="Compañia base", default=1)
    company_as = fields.Selection(related='base_company_id.social_asistance', string='Asistencia social')
    
    @api.onchange('vat')
    def onchange_vat_profile(self):
        self.mx_cfdi_curp = self.vat

    # @api.onchange('zip')
    # def onchange_zip(self):
    #     print('Empieza onchange_zip')
    #     print(self.zip)
    #     cp = self.zip
    #     if str(self.zip)[0] == '0':
    #         cp = str(self.zip)[1:]
    #     #city = self.env['res.locality.zip'].search([('zip','=',cp)], order="id", limit=1)
    #     #self.city = city.name
    #     #print(city.name)
    #     zip_id = self.env['res.city.zip'].search([('name','=',cp)])
    #     print(zip_id.city_id.state_id.country_id.id)
    #     colony_id = self.env['res.colony.zip'].search([('zip','=',cp)], order="id", limit=1)
    #     self.colony_id = colony_id.id
    #     print('Colonia')
    #     print(colony_id.name)
    #     self.country_id = zip_id.city_id.state_id.country_id.id
    #     self.state_id = zip_id.city_id.state_id.id
    #     self.city_id = zip_id.city_id.id
    #     print(zip_id.city_id)
    #     print('Termina onchange_zip')


    # @api.onchange('zip2')
    # def onchange_zip(self):
    #     print('Empieza onchange_zip')
    #     print(self.zip2)
    #     cp = self.zip2
    #     try:
    #         if str(self.zip2)[0] == '0':
    #             cp = str(self.zip2)[1:]
    #     except:
    #         pass
    #     #city = self.env['res.locality.zip'].search([('zip','=',cp)], order="id", limit=1)
    #     #self.city = city.name
    #     #self.municipality = city.name
    #     #print(city.name)
    #     #zip_id = self.env['res.city.zip'].search([('name','=',cp)])
    #     #print(zip_id.city_id.state_id.country_id.id)
    #     #colony_id = self.env['res.colony.zip'].search([('zip','=',cp)], order="id", limit=1)
    #     #self.colony_id = colony_id.id
    #     print('Colonia')
    #     print(colony_id.name)
    #     self.country_id = zip_id.city_id.state_id.country_id.id
    #     self.state_id = zip_id.city_id.state_id.id
    #     self.city_id = zip_id.city_id.id
    #     print(zip_id.city_id)
    #     print('Termina onchange_zip')


    @api.onchange('name')
    
    def onchange_name_clinic(self):
        clinic_ids = self.env['res.partner'].search([('is_institution','=',True),('parent_id','=',48)])
        for clinic in clinic_ids:
            self.institution_partner_id = clinic.id

    @api.onchange('age')
    
    def onchange_age(self):
        for partner in self:
            print('Edad')
            print(partner.age_int)
            if int(partner.age_int) <= 17:
                partner.under_age = True
            else:
                partner.under_age = False
            print('Menor')
            print(partner.under_age)

    @api.onchange('mx_cfdi_curp') 
    def onchange_curp(self):
        country_id = self.env['res.country'].search([('code','=','MX')])
        if self.mx_cfdi_curp:
            curp_state = self.mx_cfdi_curp[11:13]
            state_id = self.env['res.country.state'].search([('country_id','=',country_id.id),('curp_state_code','=',curp_state)])
            print(state_id)
            if state_id:
                self.birth_state_id = state_id.id
                self.country_id = state_id.country_id.id
        if not self.mx_cfdi_curp:
            self.birth_state_id = False

        try:
            if self.vat != self.mx_cfdi_curp[0:len(self.vat)-1]:
                raise UserError(_('!Atención\nLos primeros caracteres de la curp deben coincidir con el rfc¡'))
        except:
            pass
    # @api.onchange('mobile', 'phone','radio_phone')
    
    # def onchange_phone(self):

    #     if self.phone:
    #         if not self.phone.isnumeric():
    #             raise UserError(_('!Solo se pueden introducir números¡'))

    #     if self.mobile:  
    #         if not self.mobile.isnumeric():
    #             raise UserError(_('!Solo se pueden introducir números¡'))

    #     if self.radio_phone:
    #         if not self.radio_phone.isnumeric():
    #             raise UserError(_('!Solo se pueden introducir números¡'))

    @api.onchange('phone', 'country_id', 'company_id')
    def _onchange_phone_validation(self):
        pass
        #if self.phone:
        #    self.phone = self.phone_format(self.phone)

    @api.onchange('mobile', 'country_id', 'company_id')
    def _onchange_mobile_validation(self):
        pass
        #if self.mobile:
        #    self.mobile = self.phone_format(self.mobile)

    @api.model
    def create(self, vals):
        partner = super(res_partner, self).create(vals)
        if partner.parent_id:
            return partner
        cero = ''
        lon = 12 
        con = 0
        año = str(partner.create_date.year)[2:]
        mes = partner.create_date.month
        scount = self.env['res.partner'].search([('is_patient','=',True)])
        user_count = len(scount) + 1

        if self.env.context.get('is_doctor'):
            partner.write({'is_doctor': True})
        

        if self.env.context.get('is_substitute'):
            partner.write({'is_substitute': True})

        if partner.is_doctor:
            self.env['medical.physician'].sudo().create({'partner_id': partner.id})
        
        if int(mes) < 12:
            mes = '0'+ str(mes)

        while con < lon:
            con += 1
            cero += '0' 
        partner.write({'ref': str('paciente/'+str(mes)+str(año)+"-"+cero+str(user_count))})

        try:
            values = {'street_name': vals.get('street_name'),
                'street_number': vals.get('street_number'),
                'street_number2': vals.get('street_number2'),
                'city': vals.get('city'),
                'zip': vals.get('zip2'),
                'zip2': vals.get('zip2'),
                'colony_id': vals.get('colony_id'),
                'city_id': vals.get('city_id'),
                'company_id': 1,
                }
            print(partner.city)
            partner.write(values)
            print(partner.city)
        except:
            pass

        ehistory_id = False
        print('Menor de edad')
        print(partner.under_age)
        print(vals)
        print(vals.get('is_third_address'))
        if int(partner.age_int) < 18 and vals.get('is_patient'):
            partner.under_age = True

        if partner.under_age and vals.get('is_patient'):
            relatives = 0
            print('Parientes')
            print(partner.relative_ids)
            print(vals.get('is_relative'))#.get('relative_ids'))
            if vals.get('is_relative'):#for relative in partner.relative_ids:
                relatives += 1

            if len(partner.relative_ids):
                pass
            elif relatives < 1:
                raise ValidationError(_('Cuando el paciente es menor se debe llenar al menos algun adulto responsable (padre, madre o tutor.'))
        
        if partner:
            password = 'paciente' + str(partner.id)
        else:
            password = 'paciente001'

        ir_config_obj = self.env['ir.config_parameter'].sudo().search([('key','=','web.base.url')])

        if partner:
            if not partner.email:
                correo = 'paciente'+str(partner.id)+'@paciente.com'
            else:
                correo = partner.email

            if partner.is_patient:
                expediente_id = self.env['medical.patient'].search([('patient_id','=',partner.id)])
                ehistory_id = self.env['medical.patient.history'].search([('patient_id','=',partner.id)])
                print(ehistory_id)
                if not expediente_id and self._context.get('model'):
                    expediente_id = self.env['medical.patient'].create({'patient_id': partner.id, 'social_asistance': partner.social_asistance})
                    
                    exp_con = 0 
                    exp_cero = ''

                    while exp_con < lon:
                        exp_con += 1
                        exp_cero += '0' 

                    expediente_id.write({'patient_ref': str('expediente/'+str(mes)+str(año)+"-"+exp_cero+str(expediente_id.id)), 'name': str('expediente/'+str(mes)+str(año)+"-"+exp_cero+str(expediente_id.id))})

                if not ehistory_id:
                    print('ehistory_id')
                    ehistory_id = self.env['medical.patient.history'].sudo().create({'patient_id': partner.id, 'social_asistance': partner.social_asistance})
                    
                    hcip_con = 0 
                    hcip_cero = ''

                    while hcip_con < lon:
                        hcip_con += 1
                        hcip_cero += '0' 

                    ehistory_id.write({'hcip_ref': str('hcip/'+str(mes)+str(año)+"-"+hcip_cero+str(ehistory_id.id)), 'name': str('hcip/'+str(mes)+str(año)+"-"+hcip_cero+str(ehistory_id.id))})
                
                print(ehistory_id)
                    
                partner_usr = self.env['res.users'].with_context({'forcecreate':True}).sudo().create(
                    {'name':partner.name,
                    'login':correo,
                    'password': password,
                    'partner_id':partner.id,
                    'sel_groups_1_9_10':'1',
                    'notification_type':'email',
                    'odoobot_state':'not_initialized',
                    })

                try:
                    patient_group_id = self.env['res.groups'].search([('name','=','Paciente')])
                    print('grupo')
                    print(patient_group_id)
                    qry = """insert into res_groups_users_rel (uid, gid) values (%s,%s)"""%(partner_usr.id, patient_group_id.id)
                    self._cr.execute(qry)
                    gu_rel = self._cr.fetchall()
                    #gu_rel = self.env['res.groups.users.rel'].create({'uid': partner_usr.id, 'gid': patient_group_id.id})
                    print(gu_rel)
                except Exception as e:
                    print(e)
                    pass
                print(ir_config_obj)
                print(self._cr.dbname)
                dblink = str(ir_config_obj.value)+'/web/login?db='+str(self._cr.dbname)
                partner.sudo().write({'system_user_id':partner_usr.id, 'comment':dblink, 'email':correo, 'password': password})
                ehistory_id.sudo().write({'user_id': partner_usr.id})

        return partner

    @api.onchange('social_asistance')
    def onchange_social_asistance(self):
        self.ensure_one()
        for partner in self._origin:
            hcip = self.env['medical.patient.history'].sudo().search([('patient_id','=',partner.id)])
            print(hcip)
            if hcip:
                hcip.sudo().write({'social_asistance': self.social_asistance})

    # 
    # def name_get(self):
    #     res = []
    #     for partner in self:
    #         print(partner.is_patient)
    #         if partner.is_patient:
    #             name = partner._get_name() + ' ' + str(partner.last_name1) + ' ' + str(partner.last_name2)
    #         else:
    #             name = partner._get_name()
    #         print('Nombre')
    #         print(name)
    #         res.append((partner.id, name))
    #     return res

    # @api.model
    # def _name_search(self, name, args=None, operator='ilike', limit=100, name_get_uid=None):
    #     print(name)
    #     for partner in self:
    #         if partner.is_patient:
    #             name += ' ' + str(partner.last_name1) + ' ' + str(partner.last_name2)
    #     return super(res_partner, self)._name_search(name, args, operator=operator, limit=limit, name_get_uid=name_get_uid)

    
    def finish_registry(self):
        for partner in self:
            if partner.is_doctor:
                return partner.sudo().write({'registro': True})
            # 1.- Información general #
            msg = 'Atención! \nFalta llenar el/los siguiente(s) campo(s) para terminar el registro:'
            show_msg = False
            vals_1 = '\n 1.- Información general: '
            info_gen = False
            company = self.env['res.company'].search([('id','=',1)])
            company.write({'social_asistance': partner.social_asistance})
            if not bool(partner.vat):
                info_gen = True
                vals_1 += ' rfc, '
                #raise UserError(_('Atención! \nFalta llenar el campo  de la pestaña 1.- Información general para terminar el registro'))
            if not bool(partner.mx_cfdi_curp):
                info_gen = True
                vals_1 += 'curp, '
                #raise UserError(_('Atención! \nFalta llenar el campo curp de la pestaña 1.- Información general para terminar el registro'))
            if not bool(partner.sex):
                info_gen = True
                vals_1 += 'sexo, '
                #raise UserError(_('Atención! \nFalta llenar el campo sexo de la pestaña 1.- Información general para terminar el registro'))
            #if not bool(partner.blood_type):
            #    info_gen = True
            #    vals_1 += 'tipo de sangre, '
                #raise UserError(_('Atención! \nFalta llenar el campo tipo de sangre para de la pestaña 1.- Información general terminar el registro'))
            #if not bool(partner.rh):
            #    info_gen = True
            #    vals_1 += 'rh, '
                #raise UserError(_('Atención! \nFalta llenar el campo rh para de la pestaña 1.- Información general terminar el registro'))
            #if not bool(partner.marital_status):
            #    info_gen = True
            #    vals_1 += 'estado civil, '
                #raise UserError(_('Atención! \nFalta llenar el campo estado civil de la pestaña 1.- Información general para terminar el registro'))
            #if not bool(partner.etnic_group):
            #    vals_1 += 'grupo etnico, '
                #raise UserError(_('Atención! \nFalta llenar el campo grupo etnico de la pestaña 1.- Información general para terminar el registro'))
            #if not bool(partner.religious_group):
            #    vals_1 += 'curp, '
                #raise UserError(_('Atención! \nFalta llenar el campo grupo religioso de la pestaña 1.- Información general para terminar el registro'))
            #if not bool(partner.antivaccine_group):
            #    vals_1 += 'curp, '
                #raise UserError(_('Atención! \nFalta llenar el campo antivacuna de la pestaña 1.- Información general para terminar el registro'))
            #if not bool(partner.decline_atention):
            #    vals_1 += 'curp, '
                #raise UserError(_('Atención! \nFalta llenar el campo ¿Tiene algun motivo de rechazo a atención médica? de la pestaña 1.- Información general para terminar el registro'))
            if info_gen:
                show_msg = True
                msg += vals_1

            contact_dom = False 
            vals_2 = '\n 2.- Contacto y domicilio: '
            # 2.- Contacto y domicilio #
            #if not bool(partner.phone):
            #    raise UserError(_('Atención! \nFalta llenar el campo teléfono de la pestaña 2.- Contacto y domicilio para terminar el registro'))
            if not bool(partner.zip2):
                contact_dom = True
                vals_2 += 'cp'
                #raise UserError(_('Atención! \nFalta llenar el campo CP de la pestaña 2.- Contacto y domicilio para terminar el registro'))
            
            if contact_dom:
                show_msg = True
                msg += vals_2
            #if not bool(partner.street_name):
            #    raise UserError(_('Atención! \nFalta llenar el campo Calle de la pestaña 2.- Contacto y domicilio para terminar el registro'))
            #if not bool(partner.street_number):
            #    raise UserError(_('Atención! \nFalta llenar el campo N° Ext de la pestaña 2.- Contacto y domicilio para terminar el registro'))

            # 5.- Terminos y condiciones #
            #if not bool(partner.privacidad):
            #    raise UserError(_('Atención! \nFalta aceptar la política de privacidad de la pestaña 5.- Política de privacidad'))
            if show_msg:
                raise UserError(_(msg))
            
            partner.sudo().write({'registro': True})

        print(self._uid)
        action = self.env.ref('drable_tools.action_medical_patient_history').read()[0]
        action['domain'] = [('user_id','=',self._uid)]
            #action['domain'] = [('id', 'in', purchase.id)]

        action['context'] = {'default_patient_id': self.id}
        tree_view = [(self.env.ref('drable_tools.medical_patients_history_tree_view').id, 'tree')]
            #form_view = [(self.env.ref('purchase.purchase_order_form').id, 'form')]
        if 'views' in action:
            action['views'] = tree_view + [(state,view) for state,view in action['views'] if view != 'tree']
                #action['views'] = form_view + [(state,view) for state,view in action['views'] if view != 'form']
        else:
            action['views'] = tree_view
                #action['views'] = form_view
            #action['res_id'] = purchase.id

        return action
        #raise UserError(_(self._context))
        # if not self.privacidad:
        #     warning = {
        #             'title': _('¡Atención!'),
        #             'message': _('Se deben aceptar las politicas de privacidad para acompletar el registro.'),
        #         }
        #     print(warning)
        #     view = self.env.ref('sh_message.sh_message_wizard')
        #     view_id =  view and view.id or False
        #     context = dict(self._context or {})
        #     context['message'] = "Se deben aceptar las politicas de privacidad para finalizar el registro."
        #     return {
        #         'name': '¡Atención!',
        #         'type': 'ir.actions.act_window',
        #         'view_type': 'form',
        #         'view_mode': 'form',
        #         'res_model': 'sh.message.wizard',
        #         'views': [(view.id, 'form')],
        #         'view_id': view.id,
        #         'target': 'new',
        #         'context': context
        #     }
        #     #return {'warning': warning}
        #     #return {
        #     #    'name': '¡Atención!',
        #     #    'type': 'ir.actions.act_window',
        #     #    'view_type': 'form',
        #     #    'view_mode': 'form',

        #     #}

    
    def hcip(self):
        print(self._uid)
        action = self.env.ref('drable_tools.action_medical_patient_history').read()[0]
        action['domain'] = [('user_id','=',self._uid)]
            #action['domain'] = [('id', 'in', purchase.id)]
        tree_view = [(self.env.ref('drable_tools.medical_patients_history_tree_view').id, 'tree')]
            #form_view = [(self.env.ref('purchase.purchase_order_form').id, 'form')]
        if 'views' in action:
            action['views'] = tree_view + [(state,view) for state,view in action['views'] if view != 'tree']
                #action['views'] = form_view + [(state,view) for state,view in action['views'] if view != 'form']
        else:
            action['views'] = tree_view
                #action['views'] = form_view
            #action['res_id'] = purchase.id

        return action
        
    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        partner = self
        name = partner.name or ''
        if bool(partner.last_name1):
            name += ' ' + partner.last_name1

        if bool(partner.last_name2):
            name += ' ' + partner.last_name2
        
        if bool(partner.function):
            name += ' ,' + partner.function 

        if partner.company_name or partner.parent_id:
            if not name and partner.type in ['invoice', 'delivery', 'other']:
                name = dict(self.fields_get(['type'])['type']['selection'])[partner.type]
            if not partner.is_company:
                name = self._get_contact_name(partner, name)
        if self._context.get('show_address_only'):
            name = partner._display_address(without_company=True)
        if self._context.get('show_address'):
            name = name + "\n" + partner._display_address(without_company=True)
        name = name.replace('\n\n', '\n')
        name = name.replace('\n\n', '\n')
        if self._context.get('address_inline'):
            name = name.replace('\n', ', ')
        if self._context.get('show_email') and partner.email:
            name = "%s <%s>" % (name, partner.email)
        if self._context.get('html_format'):
            name = name.replace('\n', '<br/>')
        if self._context.get('show_vat') and partner.vat:
            name = "%s ‒ %s" % (name, partner.vat)
        return name

    def name_get(self):
        res = []
        for partner in self:
            name = partner._get_name()
            res.append((partner.id, name))
        return res

    def save(self):
        for rec in self:
            vals = {
                'patient_type': rec.patient_type,
                'pathology_in_force': rec.pathology_in_force,
                'refered_by': rec.refered_by,
                'institution_partner_id': rec.institution_partner_id,
            }
        raise UserError(_(vals))
        action = self.env.ref('drable_tools.action_medical_patient_history').read()[0]
        action['domain'] = [('user_id','=',self._uid)]
            #action['domain'] = [('id', 'in', purchase.id)]
        tree_view = [(self.env.ref('drable_tools.medical_patients_history_tree_view').id, 'tree')]
            #form_view = [(self.env.ref('purchase.purchase_order_form').id, 'form')]
        if 'views' in action:
            action['views'] = tree_view + [(state,view) for state,view in action['views'] if view != 'tree']
                #action['views'] = form_view + [(state,view) for state,view in action['views'] if view != 'form']
        else:
            action['views'] = tree_view
                #action['views'] = form_view
            #action['res_id'] = purchase.id

        return action
        return True

    def confirm_politics(self):

        if str(self.password) != str(self.password2):
            raise UserError(_('!Atención\n Las contraseñas no coinciden¡'))

        if not self.privacidad:
            raise UserError(_('!Atención\n No se ha aceptado la politica de privacidad¡'))

        user_id = self.env['res.users'].sudo().search([('partner_id','=',self.id)])
        print(user_id)
        user_id.sudo().write({'password': str(self.password)})

        self.sudo().write({'conectado':True})

        return True

class ResCountryState(models.Model):
    _inherit = 'res.country.state'

    curp_state_code = fields.Char(string='Codigo Curp')


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    clabe = fields.Char(string="Clabe", size=18)
    ai_bank = fields.Selection([
        ('a','Activo'),
        ('i','Inactivo')], string="Situacion")
    tdd = fields.Char(string="TDD/C últimos 4 dígitos", size=4)

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    df_type = fields.Selection([
        ('s','Sip'),
        ('f','Fiscal'),
        ('e','Estudio'),
        ('p','Propio')], string="Tipo de archivo digital")

    df_state = fields.Selection(
        [('p','Pendiente'),
        ('c','Completo')], string="Estado del documento")

    partner_id = fields.Many2one('res.partner', string="Paciente")

class PartnerTalentRequirement(models.Model):
    _name = 'partner.talent.requirement'
    _description = 'Requerimientos de empresa y talento'

    partner_id = fields.Many2one('res.partner', string='Asociado')
    user_id = fields.Many2one('res.users', string='Usuario')
    talent_kind = fields.Many2one('partner.experience.area', string="Talento")
    other_talent = fields.Char()
    kind_position = fields.Many2one('partner.area.position', string="Posicion")
    other_position = fields.Char()
    positions_number = fields.Integer(string="# Posiciones")
    contract_priority = fields.Selection([
        ('a','Alta'),
        ('m','Media'),
        ('b','Baja')],string="Prioridad")
    priority_ref = fields.Char()

#class ResPartnerPerfilWizard(models.TransientModel):
#    _name = "res.partner.perfil.wizard"
#    _inherit = "res.partner"
#    _description = "Ventanas de llenado de perfil"


#    channel_ids = fields.Many2many('mail.channel', 'mail_channel_partner_wizard', 'partner_id', 'channel_id', string='Channels', copy=False)
    

#    def save(self):
#        return True

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4: