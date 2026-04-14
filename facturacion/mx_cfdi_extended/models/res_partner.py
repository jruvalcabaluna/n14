# coding: utf-8

from odoo import api, fields, models, _


class ResPartner(models.Model):
    _inherit = 'res.partner'

    # == Address ==
    mx_cfdi_locality = fields.Char(
        string="Locality Name",
        store=True, readonly=False,
        compute='_compute_mx_cfdi_locality')
    mx_cfdi_locality_id = fields.Many2one(
        comodel_name='mx_cfdi.res.locality',
        string="Locality",
        help="Optional attribute used in the XML that serves to define the locality where the domicile is located.")

    # == External Trade ==
    mx_cfdi_curp = fields.Char(
        string="CURP", size=18,
        help="In Mexico, the Single Code of Population Registration (CURP) is a unique alphanumeric code of 18 "
             "characters used to officially identify both residents and Mexican citizens throughout the country.")
    mx_cfdi_external_trade = fields.Boolean(
        'Need external trade?', help='check this box to add by default '
        'the external trade complement in invoices for this customer.')

    @api.depends('mx_cfdi_locality_id')
    def _compute_mx_cfdi_locality(self):
        for partner in self:
            partner.mx_cfdi_locality = partner.mx_cfdi_locality_id.name
