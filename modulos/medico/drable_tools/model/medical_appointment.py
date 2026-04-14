# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
#from datetime import datetime, date
from datetime import date, datetime, timedelta
from odoo.exceptions import UserError

class medical_appointment(models.Model):
    _name = "medical.appointment"
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _description = 'medical_appointment'

    def _get_date_end(self):
        return datetime.now()+timedelta(hours=1)

    def _get_link(self):
        param_ids = self.env['ir.config_parameter'].sudo().search([], order="id")
        print(self._cr.dbname)
        url_db = ''
        for param in param_ids:
            print(param.key)
            if param.key == 'web.base.url':
                print(param.value)
                url_db = param.value+'/web/login?db='+self._cr.dbname+'#view_type=form&model=medical.appointment&id=%s&active_id=%s&auth_login=%s'%(self._context.get('active_id'), self._context.get('active_id'), self.partner_id.email)
                break

        print(url_db)
        for record in self:
            record.url_db = url_db

        return url_db

    name = fields.Char(string="Cita N°", readonly=True ,copy=True)
    is_invoiced = fields.Boolean(copy=False,default = False)
    institution_partner_id = fields.Many2one('res.partner',domain=[('is_institution','=',True),('parent_id','=',48)],string="Consultorio")
    inpatient_registration_id = fields.Many2one('medical.inpatient.registration',string="Registo de Paciente")
    patient_status = fields.Selection([
            ('ambulatory', 'Ambulatorio'),
            ('outpatient', 'Paciente Externo'),
            ('inpatient', 'Paciente Interno'),
        ], 'Tipo de Paciente', sort=False,default='outpatient')
    partner_id = fields.Many2one('res.partner', string="Paciente", domain=[('is_patient','=',True)])
    patient_id = fields.Many2one('medical.patient','Expediente',required=True)#, readonly=False, store=True, default=_get_patient)
    urgency_level = fields.Selection([
            ('a', 'Normal'),
            ('b', 'Urgente'),
            ('c', 'Emergencia Medica'),
        ], 'Nivel de Urgencia', sort=False,default="b")
    appointment_date = fields.Datetime('Fecha de Consulta',default = fields.Datetime.now)#required=True, 
    appointment_end = fields.Datetime('Fecha de Termino', default =_get_date_end)
    doctor_id = fields.Many2one('medical.physician','Medico')
    doctor_sustitute_id = fields.Many2one('medical.physician','Medico')
#     speciality_id = fields.Many2one('medical.speciality','Speciality',required=True)
    no_invoice = fields.Boolean(string='Exento de Factura',default=True)
    validity_status = fields.Selection([
            ('invoice', 'Facturado'),
            ('tobe', 'Para Facturar'),
        ], 'Estado de Validacion', sort=False,readonly=True,default='tobe')
    appointment_validity_date = fields.Datetime('Fecha de Validacion', default = fields.Datetime.now)
    consultations_id = fields.Many2one('product.product','Servicio de Consulta')
    comments = fields.Text(string="Informacion")
    state = fields.Selection([
        ('draft','Pendiente de Confirmar'),
        ('confirmed','Confirmada'),
        ('waiting','Sala de espera'),
        ('process','En consulta'),
        ('post','Postconsulta'),
        ('cancel','Cancelada'),
        ('done','Cerrada')],string="Estado",default='draft')
    invoice_to_insurer = fields.Boolean('Facturar a Aseguradora')
    medical_patient_psc_ids = fields.Many2many('medical.patient.psc',string='Lista de Sintomas Pediatricos')
    insurer_id = fields.Many2one('medical.insurance','Seguro')
    partner_invoice_id = fields.Many2one('res.partner', 'Facturar a')
    invoice_id = fields.Many2one('account.move', 'Factura')
    duration = fields.Integer('Duracion')
    motive = fields.Char(string='Motivo')
    medical_physical_check_ids = fields.One2many('physical.check','appointment_id',string='Exploración Fisica')
    medical_physical_check_id = fields.Many2one('physical.check',string='Exploración Fisica')
    third = fields.Boolean(string='Tercero', default=False)
    type = fields.Selection([
        ('C','Cita de primera vez'),
        ('PN','Padecimiento Nuevo'),
        ('S','Seguimiento'),
        ('AD', 'A distancia'),
        ], string="Tipo de Visita", required=True)
    company_type = fields.Selection([
        ('i','Individual'),
        ('e','Empresa')], string="Tipo de Clinica")
    test_requirement = fields.Boolean(string='¿Requiere estudios de laboratorio?')
    lab_test_ids = fields.One2many('medical.patient.lab.test', 'appointment_id', string="Estudios de laboratorio")

    gab_test_requirement = fields.Boolean(string='¿Requiere estudios de gabinete?')
    gab_test_ids = fields.One2many('medical.patient.lab.test', 'appointment_id', string="Estudios de gabinete")

    syntoms = fields.Char('Sintomas')
    invoice_required = fields.Selection([
        ('si','Si'),
        ('no','No')],string="¿Requiere factura?")
    ########### Exploracion Fisica #########################
    # syntoms = fields.Char(string="Sintomas")
    # left_arm = fields.Char(string='Brazo Izquierdo')
    # right_arm = fields.Char(string='Brazo Derecho')
    # heart_frecuency = fields.Char(string='Frecuencia Cardiaca')
    # breath_frecuency = fields.Char(string='Frecuencia Respiratora')
    # temperature = fields.Integer(string='Temperatura')
    # weight = fields.Integer(string='Peso')
    # size = fields.Integer(string='Talla')
    # imc = fields.Char(string='IMC')
    # head = fields.Char(string='Cabeza')
    # neck = fields.Char(string='Cuello')
    # chest = fields.Char(string='Torax')
    # ab = fields.Char(string='Abdomen')
    # body_limb = fields.Char(string='Extremidades')
    # heart = fields.Char(string='Corazon')
    # skin = fields.Char(string='Piel')
    # neurology = fields.Char(string='Neurológico')
    # mental_state = fields.Char(string='Estado Mental')
    #owner_name = fields.Many2one('res.partner','Owner')
    
    #### 22-01-2021 ####
    appointment_report = fields.Binary(string="Consulta impresa")
    treatment_ids = fields.One2many('medical.patient.disease', 'appointment_id', string="Tratamientos vigentes")
    diagnosis_id = fields.Many2one('medical.patient.disease', string="Diagnostico")
    
    medical_prescription_order_ids = fields.One2many('medical.prescription.order','appointment_id',string='Prescripcion')
    prescription_generate= fields.Boolean('Generar recetas')
    company_id = fields.Many2one('res.company', string='Company', change_default=True,
        required=True, readonly=True, states={'draft': [('readonly', False)]},
        default=lambda self: self.env['res.company']._company_default_get('account.move'))
    user_id = fields.Many2one('res.users','Usuario')
    service_ids = fields.One2many('product.product', 'appointment_id', string='Conceptos a facturar')
    app_date = fields.Date('Fecha')
    date_hour = fields.Float('Hora')#Many2one('medical.appointment.schedule', 'Hora')
    url_db = fields.Char(compute='_get_link', string='Base de acceso')
    request_doc = fields.Boolean('Solicitar documentos')
    history_id = fields.Many2one(related='patient_id.medical_patient_history_id', string='Historia clínica')
    
    base_company_id = fields.Many2one('res.company', string="Compañia base", default=1)
    company_as = fields.Selection(related='base_company_id.social_asistance', string='Asistencia social')
    social_asistance =  fields.Selection(related="partner_id.social_asistance",string="Asistencia social?")
    appoint_addendum_ids = fields.One2many('appoint.addendum', 'appointment_id', 'Notas de addendum')    
    partner_ref = fields.Char(related="partner_id.ref", string="CIR")

    @api.onchange('treatment_ids')
    def onchange_treatment(self):
        if not self.patient_id:
            raise UserError(_('Se debe definir un paciente antes de crear y/o escoger un tratamiento'))

    @api.onchange('invoice_required')
    def onchange_invoice_required(self):
        for partner in self.partner_id.child_ids:
            if partner.type == 'invoice':
                self.partner_invoice_id = partner.id

    @api.onchange('app_date')
    def onchange_app_date(self):
        if self.app_date:
            if self.app_date < date.today():
                raise UserError(_('!¡Atención\n no se puede agendar una fecha anterior al dia actual¡'))

        print(self)

    @api.onchange('partner_id')
    def onchange_partner(self):
        self.ensure_one()
        expediente_id = self.env['medical.patient'].search([('patient_id','=',self.partner_id.id)], order="id desc", limit=1)
        user_id = self.env['res.users'].sudo().search([('partner_id','=',self.patient_id.id)])
        print(self.partner_id.institution_partner_id)
        print(expediente_id)
        print(user_id)
        for rec in self:
            if expediente_id:
                rec.patient_id = expediente_id.id
                rec.user_id = user_id.id
            if rec.partner_id.institution_partner_id:
                print(rec.partner_id.institution_partner_id.id)
                rec.institution_partner_id = rec.partner_id.institution_partner_id.id

    @api.onchange('type')
    def onchange_type(self):
        self.ensure_one()
        if self.company_id.company_type != 'e':
            self.doctor_id =  self.company_id.partner_id.id

        if self.partner_id.institution_partner_id:
            self.institution_partner_id = self.institution_partner_id.id
        else:
            clinic_ids = self.env['res.partner'].search([('is_institution','=',True),('parent_id','=',48)])
            for clinic in clinic_ids:
                self.institution_partner_id = clinic.id

        self.user_id = self._context.get('uid')
        print(self._context.get('uid'))
        user_id = self.env['res.users'].sudo().search([('id','=',self._context.get('uid'))])
        user_id = False
        if user_id:
            print(user_id)
            self.partner_id = user_id.partner_id.id
            print(user_id.partner_id)
            exp_id = self.env['medical.patient'].sudo().search([('patient_id','=',user_id.partner_id.id)], order="id desc", limit=1)
            print(exp_id)
            if exp_id:
                self.patient_id = exp_id.id
        try:
            print(date.today())
            alternate_ids = self.env['medical.physician.alternate'].sudo().search([('date_start','>=',date.today())])
            print('onchange_partner')
            print(alternate_ids)
            if len(alternate_ids) > 0:
                for alternate in alternate_ids:
                    if alternate.date_end <= date.today() and alternate.clinic_id.id == self.institution_partner_id.id:
                        self.doctor_id = alternate.physician_substitute_id.id
            else:
                self.doctor_id = self.company_id.doctor_id.id
        except:
            self.doctor_id = self.company_id.doctor_id.id

    @api.onchange('patient_id')
    def onchange_name(self):
        ins_obj = self.env['medical.insurance']
        ins_record = ins_obj.search([('medical_insurance_partner_id', '=', self.patient_id.patient_id.id)])
        company_id = self.env['res.company'].search([], order="id desc", limit=1)

       
        self.company_type = company_id.company_type
        if self.company_type == 'i':
            #if self.
            self.doctor_id = company_id.partner_id.id
            print(company_id.partner_id.physician_alternate_ids)
            print(self.doctor_id.physician_alternate_ids)
            if self.doctor_id.physician_alternate_ids:
                for substitute in self.doctor_id.physician_alternate_ids:
                    if date.today() < substitute.date_end:

                        self.doctor_id = substitute.physician_alternate_id.id
                        break

        if self.patient_id:
            try:
                if self.patient_id.primary_care_physician_id:
                    self.doctor_id = self.patient_id.primary_care_physician_id.id
            except:
                pass

        if len(ins_record)>=1:
            self.insurer_id = ins_record[0].id
        else:
            self.insurer_id = False

        try:
            alternate_ids = self.env['medical.physician.alternate'].sudo().search([('date_start','>=',date.today()),('clinic_id','=',self.institution_partner_id.id)])
            for alternate in alternate_ids:
                self.doctor_id = alternate.physician_substitute_id.id
        except:
            self.doctor_id = self.company_id.doctor_id.id

        if not self.doctor_id:
            print('Sin doctor')
            doctor_user = self.env['res.users'].sudo().search([('id','=',6)])
            if doctor_user:
                self.doctor_id = doctor_user.partner_id.id

    @api.model
    def create(self, vals):

        vals['name'] = self.env['ir.sequence'].next_by_code('medical.appointment') or 'APT'
        msg_body = 'Appointment created'
        result = super(medical_appointment, self).create(vals)
        result.message_post(body=msg_body)
        result.patient_id.appointment_type = result.type
        result.patient_id.appointment_date = result.appointment_date
        if not result.doctor_id:
            today = result.app_date
            print(today-timedelta(days=1))
            print(today+timedelta(days=1))
            user_id = self.env['res.users'].sudo().search([('id','=',self.env.uid)])
            suplent_ids = self.env['medical.physician.alternate'].sudo().search([('partner_id','=',user_id.partner_id.id),('clinic_id','=',result.institution_partner_id.id),('date_start','<=',today),('date_end','>=',today)])
            print(("********** Datos: partner %s clinica %s inicial %s final %s")%(str(user_id.partner_id.id), str(result.institution_partner_id.id), str(today), str(today)))
            
            if len(suplent_ids) > 0:
                print("************* suplentes *********************")
                for suplent in suplent_ids:
                    doctor_id = self.env['medical.physician'].sudo().search([('partner_id','=',suplent.physician_substitute_id.physician_id.id)]) 
                    result.write({'doctor_id': doctor_id.id})
                    break
            else:
                print("************ doctor *******************+")    
                doctor_id = self.env['medical.physician'].sudo().search([('partner_id','=',48)])    
                result.write({'doctor_id': doctor_id.id})
        
        
        if result.request_doc:
            attach_id = self.env['ir.attachment'].sudo().search([('res_model','=','medical.appoinment'),('res_id','=',result.id)])
            if not attach_id:
                attach_id = self.env['ir.attachment'].sudo().create({
                        'name': str(result.name), 
                        'type': 'binary',
                        'df_type': 'e',
                        'df_state': 'p',
                        'res_model': 'medical.appointment',
                        'res_id': result.id,
                        'partner_id': result.partner_id.id,
                    })
        return result

    def add_physical_check(self):
        wiz = self.env['physical.check.wizard'].sudo().create({
            'appointment_id': self.id, 
            'patient_id': self.patient_id.id, 
            'syntoms': self.syntoms})
        print(wiz)

        view = self.env.ref('drable_tools.action_physical_check')
        print(view)
        #action = self.env.ref('drable_tools.action_physical_check').read()[0]
        #action['domain'] = [('user_id','=',self._uid)]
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

        #return action
        return {
            'name': _('Exploración física'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'physical.check',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'current',
            'res_id': wiz.id,
            'context': self.env.context,
        }

    def write(self, vals):
        result = True
        result |= super(medical_appointment, self).write(vals)

        if self.request_doc:
            attach_id = self.env['ir.attachment'].sudo().search([('res_model','=','medical.appoinment'),('res_id','=',self.id)])
            if not attach_id:
                attach_id = self.env['ir.attachment'].sudo().create({
                        'name': str(self.name), 
                        'type': 'binary',
                        'df_type': 'e',
                        'df_state': 'p',
                        'res_model': 'medical.appointment',
                        'res_id': self.id,
                        'partner_id': self.partner_id.id,
                    })

        for lab_test in self.lab_test_ids:
            self.write({'request_doc': True})

        for gab_test in self.gab_test_ids:
            self.write({'request_doc': True})

        return result

    @api.onchange('doctor_id')
    def onchange_doctor(self):
        if self.patient_id:
            if self.patient_id:
                try:
                    if self.patient_id.primary_care_physician_id.id != self.doctor_id.id:
                        self.third = True
                    if self.patient_id.primary_care_physician_id.id == self.doctor_id.id:
                        self.third = False
                except:
                    pass
#         if not self.doctor_id:
#             self.speciality_id = ""
#         doc = self.env['medical.speciality'].browse(self.doctor_id.id)
#         self.speciality_id = doc.id

    @api.onchange('inpatient_registration_id')
    def onchange_patient(self):
        if not self.inpatient_registration_id:
            if self._context.get('default_patient_id'):
                patient = self.env['medical.patient'].search([('id','=',self._context.get('default_patient_id'))])
                if patient:
                    self.patient_id = patient.id
            else:
                self.patient_id = ""
        inpatient_obj = self.env['medical.inpatient.registration'].browse(self.inpatient_registration_id.id)
        if inpatient_obj:
            self.patient_id = inpatient_obj.id

    """@api.constrains('appointment_date','appointment_edate')
    def check_date(self):
        for obj in self:
            start_date = obj.appointment_date
            end_date = obj.appointment_end

        if start_date and end_date:
            DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"  ## Set your date format here
            from_dt = datetime.strptime(start_date, DATETIME_FORMAT)
            to_dt = datetime.strptime(end_date, DATETIME_FORMAT)

            if to_dt < from_dt:
                return False
        return True"""

    #@api.onchange('patient_id')
    #def on_change_patient_id(self):
    #    self.owner_name = self.patient_id.patient_id.owner_id

    """_constraints = [
        (check_date, 'Appointment Start Date must be before Appointment End Date ! ', ['appointment_date','appointment_end']),
    ]"""

    
    def confirm(self):
        if self.company_id.company_type != 'e':
            self.doctor_id =  self.company_id.partner_id.id

        if len(self.treatment_ids) == 0:
            if self.type in ['S','TV']:
                raise UserError(_('Se necesita colocar al menos algun tratamiento para consultas de Seguimiento y/o Tratamento vigente'))

        self.write({'state': 'confirmed'})


    
    def draft(self):
        self.write({'state': 'draft'})

    
    def waiting(self):
        check_id = self.env['physical.check'].sudo().create({
            'appointment_id': self.id, 
            'patient_id': self.patient_id.id, 
            'syntoms': self.syntoms,
            'name': 'Exploración: ' + str(date.today())})

        self.write({'state': 'waiting', 'medical_physical_check_id': check_id})

    
    def process(self):
        if self.medical_physical_check_id:
            self.medical_physical_check_id.write({'state': 'process'}) 
        self.write({'state': 'process'})

        #self.write({'state': 'post'})

    def done(self):
        if self.medical_physical_check_id:
            self.medical_physical_check_id.write({'state': 'done'}) 
        self.write({'state': 'done'})

    
    def cancel(self):
        

        self.write({'state': 'cancel'})

    
    def print_prescription(self):
        return self.env.ref('drable_tools.report_print_prescription').report_action(self)


    
    def view_patient_invoice(self):
        self.write({'state': 'cancel'})


    
    def create_invoice(self):
        lab_req_obj = self.env['medical.appointment']
        account_invoice_obj  = self.env['account.move']
        account_invoice_line_obj = self.env['account.move.line']

        for appointment in self:
            if len(appointment.service_ids) < 1:
                raise UserError(_('¡Atención, debe haber al menos un concepto a facturar para realizar la factura!'))

            if appointment.is_invoiced:
                raise UserError(_('¡Atención, esta consulta ya ha sido facturada previamente!'))

            inv = account_invoice_obj.create({
                'partner_id': appointment.partner_invoice_id.id,
                'date_invoice': date.today(),
                'account_id': appointment.patient_id.patient_id.property_account_receivable_id.id,
                })

            for line in appointment.service_ids:
                inv_line =  account_invoice_line_obj.create({
                    'product_id': line.id ,
                    'product_uom': line.uom_id.id,
                    'name': line.name,
                    'product_uom_qty': 1,
                    'price_unit': line.lst_price,
                    'account_id': appointment.patient_id.patient_id.property_account_receivable_id.id,
                    'invoice_id': inv.id})

            if inv:
                appointment.write({'is_invoiced': True})
                imd = self.env['ir.model.data']
                action = imd.xmlid_to_object('account.action_invoice_tree1')
                list_view_id = imd.xmlid_to_res_id('account.move_form')#imd.xmlid_to_res_id('account.view_order_form')
                result = {
                                'name': action.name,
                                'help': action.help,
                                'type': action.type,
                                'views': [ [list_view_id,'form' ]],
                                'target': action.target,
                                'context': action.context,
                                'res_model': action.res_model,
                                'res_id':inv.id,
                            }
                
                result['domain'] = "[('id','=',%s)]" % inv.id

            appointment.write({'invoice_id': inv.id})

        return result

    
    def create_invoice_(self):
        lab_req_obj = self.env['medical.appointment']
        account_invoice_obj  = self.env['account.move']
        account_invoice_line_obj = self.env['account.move.line']

        lab_req = lab_req_obj
        if lab_req.is_invoiced == True:
            raise UserError(_(' La factura ya existe'))
        if lab_req.no_invoice == False:
            res = account_invoice_obj.create({'partner_id': lab_req.patient_id.patient_id.id,
                                                   'date_invoice': date.today(),
                                             'account_id':lab_req.patient_id.patient_id.property_account_receivable_id.id,
                                             })

            res1 = account_invoice_line_obj.create({'product_id':lab_req.consultations_id.id ,
                                             'product_uom': lab_req.consultations_id.uom_id.id,
                                             'name': lab_req.consultations_id.name,
                                             'product_uom_qty':1,
                                             'price_unit':lab_req.consultations_id.lst_price,
                                             'account_id': lab_req.patient_id.patient_id.property_account_receivable_id.id,
                                             'invoice_id': res.id})

            if res:
                lab_req.write({'is_invoiced': True})
                imd = self.env['ir.model.data']
                action = imd.xmlid_to_object('account.action_invoice_tree1')
                list_view_id = imd.xmlid_to_res_id('account.view_order_form')
                result = {
                                'name': action.name,
                                'help': action.help,
                                'type': action.type,
                                'views': [ [list_view_id,'form' ]],
                                'target': action.target,
                                'context': action.context,
                                'res_model': action.res_model,
                                'res_id':res.id,
                            }
                if res:
                    result['domain'] = "[('id','=',%s)]" % res.id
        else:
             raise UserError(_(' La consulta esta como sin factura'))
        return result

    
    def action_sent_appointment(self):
        '''
        This function opens a window to compose an email, with the edi sale template message loaded by default
        '''
        self.ensure_one()
        ir_model_data = self.env['ir.model.data']
        try:
            template_id = ir_model_data.get_object_reference('drable_tools', 'email_template_appointment')[1]
        except ValueError:
            template_id = False
        try:
            compose_form_id = ir_model_data.get_object_reference('mail', 'email_compose_message_wizard_form')[1]
        except ValueError:
            compose_form_id = False
        #lang = self.env.context.get('lang')
        #template = template_id and self.env['mail.template'].browse(template_id)
        
        template = self.env.ref('drable_tools.email_template_appointment', raise_if_not_found=False)
        lang = False
        if template:# and template.lang:
            lang = template._render_lang(self.ids)[self.id]#template(template.lang, 'medical.appointment', self.ids[0])
        ctx = {
            'default_model': 'medical.appointment',
            'default_res_id': self.ids[0],
            'default_use_template': bool(template_id),
            'default_template_id': template_id,
            'default_composition_mode': 'comment',
            'mark_so_as_sent': True,
            'model_description': self.with_context(lang=lang).name,
            'custom_layout': "mail.mail_notification_paynow",
            'proforma': self.env.context.get('proforma', False),
            'force_email': True
        }
        return {
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form_id, 'form')],
            'view_id': compose_form_id,
            'target': 'new',
            'context': ctx,
        }


    
    def post(self):
        self.ensure_one()
        wiz = self.env['appoint.next'].sudo().create({'appoint_id': self.id})
        view = self.env.ref('drable_tools.appoint_next_wizard_form_view').sudo()
        print(wiz)
        print(view.name)

        return {
            'name': _('Acción siguiente'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'appoint.next',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'res_id': wiz.id,
            'context': self.env.context,
        }

    def add_comment(self):
        self.ensure_one()
        print(self)
        print(self.id)
        wiz = self.env['appoint.comment.wizard'].create({'appointment_id': self.id})
        view = self.env.ref('drable_tools.appoint_comment_wizard_form_view')#action_appoint_comment_wizard')
        print(wiz)
        print(view.name)
        ctx = self.env.context.copy()
        ctx.update({'appointment_id': self.id})
        return {
            'name': _('Comentario'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'appoint.comment.wizard',
            #'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'res_id': wiz.id,
            'context': ctx,
        }

    def expediente(self):
        action = self.env.ref('drable_tools.action_medical_patient').read()[0]
        action['domain'] = [('id','=',self.patient_id.id)]
            #action['domain'] = [('id', 'in', purchase.id)]
        tree_view = [(self.env.ref('drable_tools.medical_patients_tree_view').id, 'tree')]
            #form_view = [(self.env.ref('purchase.purchase_order_form').id, 'form')]
        if 'views' in action:
            action['views'] = tree_view + [(state,view) for state,view in action['views'] if view != 'tree']
                #action['views'] = form_view + [(state,view) for state,view in action['views'] if view != 'form']
        else:
            action['views'] = tree_view
                #action['views'] = form_view
            #action['res_id'] = purchase.id

        return action

    def hcip(self):
        action = self.env.ref('drable_tools.action_medical_patient_history').read()[0]
        action['domain'] = [('id','=',self.history_id.id)]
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

class AppointCommentWizard(models.TransientModel):
    _name = 'appoint.comment.wizard'
    _description = 'Wizard para agregar comentarios'

    comment = fields.Text('Comentarios')
    appointment_id = fields.Many2one('medical.appointment', string="Consulta")

    def add_comment(self):
        print(self.env.context)
        print(self.appointment_id)
        comment = ''
        comment += str(self.appointment_id.comments)
        comment += '\n' + str(date.today())
        comment += '\n' + str(self.comment)
        self.appointment_id.write({'comments': comment})
        return True

class PhysicalCheck(models.Model):
    _name = 'physical.check'
    _inherit = 'mail.thread'
    _description = 'Physical Check'

    date = fields.Date(string="Fecha", default=date.today())
    appointment_id = fields.Many2one('medical.appointment', string='Consulta', invisible=True)
    patient_id = fields.Many2one('medical.patient', string="Paciente", invisible=True)
    syntoms = fields.Char(string="Sintomas")
    left_arm = fields.Char(string='Brazo Izquierdo')
    right_arm = fields.Char(string='Brazo Derecho')
    heart_frecuency = fields.Char(string='F. Cardiaca')
    breath_frecuency = fields.Char(string='F. Respiratoria')
    temperature = fields.Float(string='Temperatura')
    weight = fields.Integer(string='Peso')
    height = fields.Integer(string="Estatura (cm)")
    size = fields.Integer(string='Talla')
    imc = fields.Char(string='IMC')
    head = fields.Char(string='Cabeza')
    neck = fields.Char(string='Cuello')
    chest = fields.Char(string='Tórax')
    ab = fields.Char(string='Abdomen')
    body_limb = fields.Char(string='Extremidades')
    heart = fields.Char(string='Corazón')
    skin = fields.Char(string='Piel')
    neurology = fields.Char(string='Neurológico')
    mental_state = fields.Char(string='Estado mental')
    waist = fields.Char(string="Cintura (cm)")
    glucose = fields.Char(string="Glucosa")
    tabd = fields.Char(string="TA(bd)")
    tabi = fields.Char(string="TA(bi)")
    risk_factor = fields.Selection([
        ('none',''),
        ('si','Si'),
        ('no','No')], string="Factor de riesgo")
    concept_id = fields.One2many('concept.check.detail', 'check_id', string="Exploración personalizada")
    preasure = fields.Char('Presión')
    name = fields.Char()
    state = fields.Selection([
        ('draft','Pendiente de Confirmar'),
        ('confirmed','Confirmada'),
        ('waiting','Sala de espera'),
        ('process','En consulta'),
        ('post','Postconsulta'),
        ('cancel','Cancelada'),
        ('done','Cerrada')],string="Estado",default='draft')

    @api.onchange('weight','height','waist','tabd','tabi')
    
    def onchange_imc(self):
        if self.weight > 0 and self.height > 0:
            self.imc = round(self.weight / ((self.height/100)**2), 1)
        max_weight = 80
        if self.patient_id.sex == 'm':
            max_weight = 90
        if int(self.tabd) >= 130 and int(self.tabi) >= 85 and float(self.waist) >= max_weight and float(self.imc) >= 30:
            self.risk_factor = 'si'

    @api.model
    def create(self, values):
        check = super(PhysicalCheck, self).create(values)
        check.name = str(date.today())

        return check

class ConceptCheck(models.Model):
    _name = 'concept.check'
    _description = 'Conceptos exploración por aparatos'

    name = fields.Char()

class ConceptCheckDetail(models.Model):
    _name = 'concept.check.detail'
    _description = 'Detalle de conceptos de exploración'

    name = fields.Char()
    data = fields.Char()
    concept_check_id = fields.Many2one('concept.check', string="Concepto")
    appointment_id = fields.Many2one('medical.appointment', string="Consulta")
    check_id = fields.Many2one('physical.check', string="Exploración")

class PhysicalCheckWizard(models.TransientModel):
    _name = 'physical.check.wizard'
    _inherit = 'physical.check'
    _description = 'Physical check wizard'

class MedicalAppointmentCancelation(models.TransientModel):
    _name = 'medical.appointment.cancelation'
    _description = 'Cancelación de consulta'

    motivo = fields.Char()

class MedicalAppointmentSchedule(models.Model):
    _name = 'medical.appointment.schedule'
    _description = 'Horarios de atención por clinica'

    def _get_schedule(self):
        schedule = []
        resource_ids = self.env['resource.calendar'].sudo().search([])#('institution_id','=',self.institution_id.id)
        resource_ids = self.resource_id
        app_date = self.resource_id.appointment_date
        time = datetime.now().hour
        today = datetime.now().weekday()
        if not self.appointment_date:
            app_date = date.today()
        print(self.resource_id)
        print('Fechas')
        print(self.resource_id.attendance_ids)
        print(self.id)
        print(self.resource_id.id)
        #if resource_ids:
        #    for resource in resource_ids:
        for day in self.resource_id.attendance_ids:
            print(day)
            if str(day.dayofweek) == str(app_date.weekday()):
                print(day.dayofweek)
                print(day.hour_from)
                print(day.hour_to)
                hour = int(day.hour_from)
                while hour < day.hour_to:
                    if resource.interval == 'm':
                        pass
                    elif resource.interval == 'h':
                        if app_date:
                            if today == app_date.weekday():
                                if hour > time:
                                    schedule.append((str(hour), str(str(hour)+':00')))
                            else:
                                schedule.append((str(hour), str(str(hour)+':00')))
                        else:
                            schedule.append((str(hour), str(str(hour)+':00')))

                    hour += 1

        #print(schedule)
        #print(resource_ids)
        #print(app_date.strftime("%A"))
        #print(app_date.weekday())

        return schedule


    def _get_year(self):
        y = int(date.today().year) - 1
        years = []
        while y < 2100:
            years.append((y, str(y)))
            y += 1 
        return years

    def action_schedule(self):
        schedule = []
        resource_ids = self.env['resource.calendar'].sudo().search([])#('institution_id','=',self.institution_id.id)
        app_date = self.appointment_date
        if not self.appointment_date:
            app_date = date.today()

        if resource_ids:
            for resource in resource_ids:
                for day in resource.attendance_ids:
                    if str(day.dayofweek) == str(app_date.weekday()):
                        print(day.dayofweek)
                        print(day.hour_from)
                        print(day.hour_to)
                        hour = int(day.hour_from)
                        while hour < day.hour_to:
                            attendance_id = self.env['medical.appointment.schedule'].search([('appointment_date','=',self.appointment_date)])
                            if resource.interval == 'm':
                                pass
                            elif resource.interval == 'h':
                                schedule.append((str(hour), str(str(hour)+':00')))
                            hour += 1
        for rec in self:
            print(schedule)
            rec.appointment_hour = schedule

    @api.onchange('institution_id')
    def onchange_institution(self):
        self.ensure_one()
        #self._get_schedule()

    @api.onchange('appoinment_date')
    def onchange_appointment_date(self):
        self.ensure_one()
        print(self.appointment_hour)

    @api.onchange('doctor_id')
    def _onchange_doctor_id(self):
        app_date = self.resource_id.appointment_date

        if not app_date:
            warning = {
                    'title': _('Warning!'),
                    'message': _('Se debe elegir primero la fecha.'),
                }
            return {'warning': warning}
            #raise UserError(_('Se debe elegir primero la fecha'))

    @api.onchange('appointment_hour')
    def onchange_appointment_hour(self):
        self._get_schedule()

    institution_id = fields.Many2one('res.partner', 'Hospital/Clinica', domain=[('is_institution','=',True)])
    doctor_id = fields.Many2one('res.partner', 'Medico', domain=[('is_doctor','=',True)])
    resource_id = fields.Many2one('resource.calendar', 'Horarios')
    appointment_date = fields.Date('Dia')
    appointment_hour = fields.Selection(selection='_get_schedule', string="Hora")
    interval = fields.Selection([
        ('m','Minutos'),
        ('h','Horas')
        ], string="Intervalo")

class AppointAddendum(models.Model):
    _name = 'appoint.addendum'
    _description = 'Notas de addendum consulta'

    appointment_id = fields.Many2one('medical.appointment','Consulta', readonly=True)
    name = fields.Char('Nombre')
    date = fields.Date('Fecha', readonly=True, default=fields.Date.today)
    note = fields.Text('Nota')

    @api.model
    def create(self, vals):
        note = super(AppointAddendum, self).create(vals)
        name = ''
        name += note.name + ' n°: ' + str(note.id) + ' fecha: ' + str(note.date)
        note.write({'name': name})
        return note

class AppointNext(models.Model):
    _name = 'appoint.next'
    _description = 'Siguiente accion en la consulta'

    date = fields.Date(string="Fecha")
    comment = fields.Text(string='Accion siguiente')
    appoint_id = fields.Many2one('medical.appointment', string="Consulta")

    @api.onchange('date')
    def onchange_date(self):
        if self.date:
            if self.date < date.today():
                raise UserError(_('!¡Atención\n no se puede agendar una fecha anterior al dia actual¡'))

    def finalize_appointment(self):
        print(self)
        comment = str(self.appoint_id.comments)
        comment += '\n' + str(self.date) + '\n' + str(self.comment) 
        print(self.appoint_id)
        self.appoint_id.sudo().write({'state': 'post', 'comments': comment})

        return True

class ProductProduct(models.Model):
    _inherit = 'product.product'

    appointment_id = fields.Many2one('medical.appointment','Consulta')

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:
