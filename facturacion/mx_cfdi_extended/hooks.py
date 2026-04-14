# coding: utf-8
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from os.path import join, dirname, realpath
from odoo import api, SUPERUSER_ID
import csv


def post_init_hook(cr, registry):
    env = api.Environment(cr, SUPERUSER_ID, {})
    mx_country = env["res.country"].search([("code", "=", "MX")])

    # ==== Load mx_cfdi.res.locality ====

    if not env['mx_cfdi.res.locality'].search_count([]):
        csv_path = join(dirname(realpath(__file__)), 'data', 'mx_cfdi.res.locality.csv')
        tariff_fraction_vals_list = []
        with open(csv_path, 'r') as csv_file:
            for row in csv.DictReader(csv_file, delimiter='|', fieldnames=['code', 'name', 'state_xml_id']):
                state = env.ref('base.%s' % row['state_xml_id'], raise_if_not_found=False)
                tariff_fraction_vals_list.append({
                    'code': row['code'],
                    'name': row['name'],
                    'state_id': state.id if state else False,
                    'country_id': mx_country.id,
                })

        localities = env['mx_cfdi.res.locality'].create(tariff_fraction_vals_list)

        if localities:
            cr.execute('''
               INSERT INTO ir_model_data (name, res_id, module, model, noupdate)
                   SELECT 
                        'res_locality_mx_' || lower(res_country_state.code) || '_' || mx_cfdi_res_locality.code,
                        mx_cfdi_res_locality.id,
                        'mx_cfdi_extended',
                        'mx_cfdi.res.locality',
                        TRUE
                   FROM mx_cfdi_res_locality
                   JOIN res_country_state ON res_country_state.id = mx_cfdi_res_locality.state_id
                   WHERE mx_cfdi_res_locality.id IN %s
            ''', [tuple(localities.ids)])

    # ==== Load mx_cfdi.tariff.fraction ====

    if not env['mx_cfdi.tariff.fraction'].search_count([]):
        csv_path = join(dirname(realpath(__file__)), 'data', 'mx_cfdi.tariff.fraction.csv')
        tariff_fraction_vals_list = []
        with open(csv_path, 'r') as csv_file:
            for row in csv.DictReader(csv_file, delimiter='|', fieldnames=['code', 'name', 'uom_code']):
                tariff_fraction_vals_list.append(row)

        tariff_fractions = env['mx_cfdi.tariff.fraction'].create(tariff_fraction_vals_list)

        if tariff_fractions:
            cr.execute('''
               INSERT INTO ir_model_data (name, res_id, module, model, noupdate)
                   SELECT 
                        'tariff_fraction_' || mx_cfdi_tariff_fraction.code,
                        mx_cfdi_tariff_fraction.id,
                        'mx_cfdi_extended',
                        'mx_cfdi.tariff.fraction',
                        TRUE
                   FROM mx_cfdi_tariff_fraction
                   WHERE mx_cfdi_tariff_fraction.id IN %s
            ''', [tuple(tariff_fractions.ids)])


def uninstall_hook(cr, registry):
    cr.execute("DELETE FROM ir_model_data WHERE model='mx_cfdi.tariff.fraction';")
