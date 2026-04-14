# -*- coding: utf-8 -*-

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # == External Trade==
    mx_cfdi_num_exporter = fields.Char(
        related='company_id.mx_cfdi_num_exporter', readonly=False,
        string='Number of Reliable Exporter')
