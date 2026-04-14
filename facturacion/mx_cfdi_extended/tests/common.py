# coding: utf-8
from odoo.addons.mx_cfdi.tests.common import TestMxEdiCommon
from odoo.tools import misc
from odoo.tests import tagged

import base64
import os
import datetime

from pytz import timezone


@tagged('-at_install', 'post_install')
class TestMxExtendedEdiCommon(TestMxEdiCommon):

    @classmethod
    def setUpClass(cls, chart_template_ref='l10n_mx.mx_coa', edi_format_ref='mx_cfdi.edi_cfdi_3_3'):
        super().setUpClass(chart_template_ref=chart_template_ref, edi_format_ref=edi_format_ref)
        cls.company_data['company'].write({
            'mx_cfdi_locality_id': cls.env.ref('mx_cfdi_extended.res_locality_mx_son_04').id,
        })

        cls.product.write({
            'mx_cfdi_tariff_fraction_id': cls.env.ref('mx_cfdi_extended.tariff_fraction_72123099').id,
            'mx_cfdi_umt_aduana_id': cls.env.ref('uom.product_uom_unit').id,
        })
