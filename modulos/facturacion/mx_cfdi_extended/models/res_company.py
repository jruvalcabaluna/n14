# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    # == Address ==
    mx_cfdi_locality = fields.Char(
        compute='_compute_mx_cfdi_locality',
        inverse='_inverse_mx_cfdi_locality')
    mx_cfdi_locality_id = fields.Many2one(
        'mx_cfdi.res.locality', string='Locality',
        related='partner_id.mx_cfdi_locality_id', readonly=False,
        help='Municipality configured for this company')

    # == External Trade ==
    mx_cfdi_num_exporter = fields.Char(
        'Number of Reliable Exporter',
        help='Indicates the number of reliable exporter in accordance '
        'with Article 22 of Annex 1 of the Free Trade Agreement with the '
        'European Association and the Decision of the European Community. '
        'Used in External Trade in the attribute "NumeroExportadorConfiable".')

    def _compute_mx_cfdi_locality(self):
        for company in self:
            address_data = company.partner_id.sudo().address_get(adr_pref=['contact'])
            if address_data['contact']:
                partner = company.partner_id.sudo().browse(address_data['contact'])
                company.mx_cfdi_locality = partner.mx_cfdi_locality
            else:
                company.mx_cfdi_locality = None

    def _inverse_mx_cfdi_locality(self):
        for company in self:
            company.partner_id.mx_cfdi_locality = company.mx_cfdi_locality
