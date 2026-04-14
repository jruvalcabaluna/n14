# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime
from odoo.exceptions import Warning
# classes under  menu of laboratry 

class medical_patient_lab_test(models.Model):
    _name = 'medical.patient.lab.test'
    _inherit = ['portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _rec_name = 'medical_test_type_id'

    def get_docs(self):
        attach_ids = self.env['ir.attachment'].sudo().search([('res_model','=','medical.patient.lab.test'),('res_id','=',self.id)])
        print('Adjuntos')
        print(attach_ids)
        self.doc_count = int(len(attach_ids))
        for test in self:
            test.doc_count = len(attach_ids)

    request = fields.Char('Solicitud', readonly = True)
    #date =  fields.Datetime('Fecha', default = fields.Datetime.now)
    date =  fields.Date('Fecha', default = fields.Date.today)
    lab_test_owner_partner_id = fields.Many2one('res.partner', 'Nombre del solicitante')
    urgent =  fields.Boolean('Urgente',)
    owner_partner_id = fields.Many2one('res.partner')
    state = fields.Selection([('draft', 'Borrador'),('tested', 'Realizado'), ('cancel', 'Cancelado')], string="Estado", readonly= True, default = 'draft')
    medical_test_type_id = fields.Many2one('medical.test_type', 'Tipo de prueba',required = True)
    patient_id = fields.Many2one('medical.patient','Paciente' )
    doctor_id = fields.Many2one('medical.physician','Doctor',required=True)
    insurer_id = fields.Many2one('medical.insurance','Aseguradora')
    invoice_to_insurer = fields.Boolean('Facturar a aseguradora')
    lab_res_created = fields.Boolean(default  =  False) 
    is_invoiced = fields.Boolean(copy=False,default = False)
    appointment_id = fields.Many2one("medical.appointment", string="Consulta")
    doc_count = fields.Integer(string="Numero de documentos adjuntos", defaut=0)#compute="get_docs", , store=True)
    have_doc = fields.Boolean(string="Tiene documentos adjuntos", default=False)
    #attach_ids = fields.One2many('ir.attachment','lab_test_id','Adjuntos')
    
    @api.model
    def create(self, vals):
        vals['request'] = self.env['ir.sequence'].next_by_code('test_seq')
        result = super(medical_patient_lab_test, self).create(vals)
        return result 

    def cancel_lab_test(self):
        self.write({'state': 'cancel'})

    def create_lab_test(self):
        res_ids = []
        for browse_record in self:
            result = {}
            medical_lab_obj = self.env['medical.lab']
            res=medical_lab_obj.create({
                                        'name': self.env['ir.sequence'].next_by_code('ltest_seq'),
                                       'patient_id': browse_record.patient_id.id,
                                       'date_requested':browse_record.date or False,
                                       'test_id':browse_record.medical_test_type_id.id or False,
                                       'requestor_physician_id': browse_record.doctor_id.id or False,
                                       })
            res_ids.append(res.id)
            if res_ids:                     
                imd = self.env['ir.model.data']
                action = imd.xmlid_to_object('drable_tools.action_medical_lab_form')
                list_view_id = imd.xmlid_to_res_id('drable_tools.medical_lab_tree_view')
                form_view_id  =  imd.xmlid_to_res_id('drable_tools.medical_lab_form_view')
                result = {
                                'name': action.name,
                                'help': action.help,
                                'type': action.type,
                                'views': [ [list_view_id,'tree' ],[form_view_id,'form']],
                                'target': action.target,
                                'context': action.context,
                                'res_model': action.res_model,
                                'res_id':res.id,
                                
                            }

            if res_ids:
                    result['domain'] = "[('id','=',%s)]" % res_ids

        return result

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    @api.model
    def create(self, values):
        attach = super(IrAttachment, self).create(values)
        try:
            if 'medical.patient.lab.test' in attach.res_model:
                lab_test = self.env['medical.patient.lab.test'].sudo().search([('id','=',attach.res_id)])
                if lab_test:
                    attachs = len(self.env['ir.attachment'].search([('res_model','=','medical.patient.lab.test'),('res_id','=',attach.res_id)]))
                    lab_test.write({'doc_count': attachs, 'have_doc': True})
        except Exception as e:
            print(e)

        return attach

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:    
