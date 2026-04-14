# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
from datetime import date,datetime
# classes under  menu of laboratry 

class medical_lab(models.Model):

    _name = 'medical.lab'
    # _rec_name = 'test_id'

    name = fields.Char('ID')
    test_id = fields.Many2one('medical.test_type', 'Estudio', required = True)
    test_type = fields.Selection([
        ('g','Gabinete'),
        ('l','Laboratorio'),
        ('r','Radiografía')], string="Tipo de estudio")
    date_analysis =  fields.Datetime('Date of the Analysis' , default = datetime.now())
    patient_id = fields.Many2one('medical.patient','Patient', required = True) 
    partner_id = fields.Many2one(related='patient_id.patient_id', string='Nombre del paciente')
    date_requested = fields.Datetime('Date requested',  default = datetime.now())
    medical_lab_physician_id = fields.Many2one('medical.physician','Pathologist')
    requestor_physician_id = fields.Many2one('medical.physician','Physician')
    critearea_ids = fields.One2many('medical_test.critearea','medical_lab_id', 'Critearea')
    results= fields.Text('Results')
    diagnosis = fields.Text('Diagnosis')
    state = fields.Selection([('draft', 'Borrador'),('tested', 'Realizado'), ('cancel', 'Cancelado')], string="Estado", readonly= True, default = 'draft')
    medical_test_type_id = fields.Many2one('medical.patient.lab.test', 'Prueba')
    
    @api.model
    def create(self,val):
        val['name'] = self.env['ir.sequence'].next_by_code('ltest_seq')
        result = super(medical_lab, self).create(val)
        if val.get('test_id'):
            critearea_obj= self.env['medical_test.critearea']
            criterea_ids = critearea_obj.search([('test_id', '=',val['test_id'] )])
            for id in   criterea_ids:
                critearea_obj.write({'medical_lab_id':result})         

        return result

    def test_report(self):
        return self.env.ref('drable_tools.report_print_lab_result_demo').report_action(self)

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:    
