# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _
# classes under cofigration menu of laboratry 

class medical_test_type(models.Model):

    _name  = 'medical.test_type'

    name = fields.Char('Nombre')# , required = True)
    code  =  fields.Char('Codigo')# , required = True)
    critearea_ids = fields.One2many('medical_test.critearea', 'test_id','Criterio')
    service_product_id = fields.Many2one('product.template','Servicio')# , required = True)
    service_product_test_id = fields.Many2one('product.product','Servicio')
    info  = fields.Text('Info. extra')
    
    test_type = fields.Selection([
        ('g','Gabinete'),
        ('l','Laboratorio'),
        ('r','Radiografía')], string="Tipo de estudio")
