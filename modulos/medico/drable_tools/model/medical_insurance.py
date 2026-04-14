# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import models, fields, api, _

class medical_insurance(models.Model):
    _name = 'medical.insurance'
    _rec_name = 'insurance_company_id'
    _description = 'Seguro médico'

    number = fields.Char('Numero')
    medical_insurance_partner_id = fields.Many2one('res.partner','Propietario',required=True)
    patient_id = fields.Many2one('res.partner', string="Paciente")
    contact_ids = fields.One2many('res.partner','insurance_id', string="Contactos")

    clinic_ids = fields.One2many('res.partner', 'insurance_id', string="Clinicas")
    is_doctor = fields.Boolean(string="Doctor")
    is_patient = fields.Boolean(string="Paciente")
    type =  fields.Selection([('state','Estado'),('private','Privado'),('labour_union','Sindical / Union Laboral')],'Tipo de Seguro')
    agreement_type = fields.Selection([
        ('1','Descuento en costo de consulta'),
        ('2','Pago directo de aseguradora'),
        ('3','Otro')],'Tipo de convenio')
    other_agreement = fields.Char(string="Otro (especificar)")
    member_since= fields.Date('Miembro Desde')
    insurance_company_id = fields.Many2one('res.partner',domain=[('is_insurance_company','=',True)],string='Compañia Aseguradora')
    category = fields.Char('Categoria')
    notes= fields.Text('Info. Extra')
    member_exp = fields.Date('Expira')
    medical_insurance_plan_id = fields.Many2one('medical.insurance.plan','Plan')
    name = fields.Char(string='Plan', index=True)
    phone = fields.Char(string='Telefono', index=True)
    email = fields.Char(string='Correo electronico', index=True)
    agreement_clinic_ids = fields.One2many('res.partner','insurance_id', string='Clinicas')

    def _get_name(self):
        """ Utility method to allow name_get to be overrided without re-browse the partner """
        insurance = self
        name = insurance.name or ''

        #if partner.company_name or partner.parent_id:
        #    if not name and partner.type in ['invoice', 'delivery', 'other']:
        #        name = dict(self.fields_get(['type'])['type']['selection'])[partner.type]
        #    if not partner.is_company:
        #        name = "%s, %s" % (partner.commercial_company_name or partner.parent_id.name, name)
        #if self._context.get('show_address_only'):
        #    name = partner._display_address(without_company=True)
        #if self._context.get('show_address'):
        #    name = name + "\n" + partner._display_address(without_company=True)
        #name = name.replace('\n\n', '\n')
        #name = name.replace('\n\n', '\n')
        #if self._context.get('address_inline'):
        #    name = name.replace('\n', ', ')
        #if self._context.get('show_email') and partner.email:
        #    name = "%s <%s>" % (name, partner.email)
        #if self._context.get('html_format'):
        #    name = name.replace('\n', '<br/>')
        #if self._context.get('show_vat') and partner.vat:
        #    name = "%s ‒ %s" % (name, partner.vat)
        name = name + ' ' + str(insurance.number) 
        return name

    def name_get(self):
        res = []
        for insurance in self:
            name = insurance._get_name()
            res.append((insurance.id, name))
        return res

# vim:expandtab:smartindent:tabstop=4:softtabstop=4:shiftwidth=4:s
