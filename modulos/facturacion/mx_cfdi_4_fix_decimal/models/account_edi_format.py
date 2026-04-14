
import base64
import re
import math
import decimal

from lxml import etree
from io import BytesIO
from datetime import datetime

from odoo import api, models, fields, _
from odoo.exceptions import UserError
from odoo.tools.xml_utils import _check_with_xsd

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'


    # -------------------------------------------------------------------------
    # CFDI Generation: Invoices
    # -------------------------------------------------------------------------

    def _mx_cfdi_get_invoice_line_cfdi_values(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====

        cfdi_values['price_unit_wo_discount'] = line.price_unit * (1 - (line.discount / 100.0))
        cfdi_values['total_wo_discount'] = round(line.price_unit * line.quantity, invoice.currency_id.decimal_places)#invoice.currency_id.round(line.price_unit * line.quantity)
        cfdi_values['total_wo_disc'] = round(line.price_unit * line.quantity, 2)
        print("**************************** total wo discount ************************************")
        print(invoice.currency_id.round(line.price_unit * line.quantity))
        print(cfdi_values['total_wo_discount'])
        print("***********************************************************************************")
        #raise UserError(_(cfdi_values['total_wo_disc']))
        cfdi_values['discount_amount'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
        #if line.product_id.mx_cfdi_tariff_fraction_id:
        #    if line.product_id.mx_cfdi_tariff_fraction_id.code == '9801000100' and cfdi_values['discount_amount'] == 0:
        #        cfdi_values['discount_amount'] = round(line.price_unit * line.quantity, invoice.currency_id.decimal_places)
        
        cfdi_values['price_subtotal_unit'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity)
        
        # ==== Taxes ====

        tax_details = line.tax_ids.compute_all(
            cfdi_values['price_unit_wo_discount'],
            currency=line.currency_id,
            quantity=line.quantity,
            product=line.product_id,
            partner=line.partner_id,
            is_refund=invoice.move_type in ('out_refund', 'in_refund'),
        )

        cfdi_values['tax_details'] = {}
        for tax_res in tax_details['taxes']:
            tax = self.env['account.tax'].browse(tax_res['id'])

            if tax.l10n_mx_tax_type == 'Exento':
                continue

            tax_rep_field = 'invoice_repartition_line_ids' if invoice.move_type == 'out_invoice' else 'refund_repartition_line_ids'
            tags = tax[tax_rep_field].tag_ids
            tax_name = {'ISR': '001', 'IVA': '002', 'IEPS': '003'}.get(tags.name) if len(tags) == 1 else None

            precision = invoice.currency_id.decimal_places#self.env['decimal.precision'].precision_get('Product Price')
            print("*********************** tax res *******************")
            print(round(tax_res['amount'], precision))
            print(tax_res['base']*(tax.amount/100))
            print(round(tax_res['base']*(tax.amount/100), precision))
            tax_res['amount'] = round(tax_res['base']*(tax.amount/100), precision)
            tax_res['total_amt'] = round(tax_res['base']*(tax.amount/100),2)
            print("***************************************************")
            
            cfdi_values['tax_details'].setdefault(tax, {
                'tax': tax,
                'base': tax_res['base'],
                'tax_type': tax.l10n_mx_tax_type,
                'tax_amount': tax.amount / 100.0,
                'tax_name': tax_name,
                'total': 0.0,
            })

            cfdi_values['tax_details'][tax]['total'] += tax_res['total_amt']

        cfdi_values['tax_details'] = list(cfdi_values['tax_details'].values())
        cfdi_values['tax_details_transferred'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] >= 0.0]
        cfdi_values['tax_details_withholding'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] < 0.0]

        

        return cfdi_values

    def _round_up(n, number, decimals=2):
        multiplier = 10 ** decimals
        return math.ceil(number * multiplier) / multiplier


    def _mx_cfdi_get_invoice_cfdi_values(self, invoice):
        ''' Doesn't check if the config is correct so you need to call _mx_cfdi_check_config first.

        :param invoice:
        :return:
        '''

        cfdi_values = {
            **self._mx_cfdi_get_common_cfdi_values(invoice),
            'document_type': 'I' if invoice.move_type == 'out_invoice' else 'E',
            'currency_name': invoice.currency_id.name,
            'payment_method_code': (invoice.mx_cfdi_payment_method_id.code or '').replace('NA', '99'),
            'payment_policy': invoice.mx_cfdi_payment_policy,
        }

        # ==== Invoice Values ====

        invoice_lines = invoice.invoice_line_ids.filtered(lambda inv: not inv.display_type)

        if invoice.currency_id == invoice.company_currency_id:
            cfdi_values['currency_conversion_rate'] = None
        else:
            sign = 1 if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
            total_amount_currency = sign * invoice.amount_total
            total_balance = invoice.amount_total_signed
            try:
                cfdi_values['currency_conversion_rate'] = total_balance / total_amount_currency
            except:
                cfdi_values['currency_conversion_rate'] = 1
                
        if invoice.partner_bank_id:
            digits = [s for s in invoice.partner_bank_id.acc_number if s.isdigit()]
            acc_4number = ''.join(digits)[-4:]
            cfdi_values['account_4num'] = acc_4number if len(acc_4number) == 4 else None
        else:
            cfdi_values['account_4num'] = None

        if cfdi_values['customer'].country_id.mx_cfdi_code != 'MEX' and cfdi_values['customer_rfc'] not in ('XEXX010101000', 'XAXX010101000'):
            cfdi_values['customer_fiscal_residence'] = cfdi_values['customer'].country_id.mx_cfdi_code
        else:
            cfdi_values['customer_fiscal_residence'] = None

        # ==== Invoice lines ====

        cfdi_values['invoice_line_values'] = []
        for line in invoice_lines:
            cfdi_values['invoice_line_values'].append(self._mx_cfdi_get_invoice_line_cfdi_values(invoice, line))
        #raise UserError(_(cfdi_values))
        # ==== Totals ====

        cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_disc'] for vals in cfdi_values['invoice_line_values'])#, 2) +.01
        print("******************************** total amount untaxed wo discount ***************************************")
        print(cfdi_values['total_amount_untaxed_wo_discount'])
        # Lineas de cambio para koncepto #
        # if not float(cfdi_values['total_amount_untaxed_wo_discount'].is_integer()):
        #     d = decimal.Decimal(str(cfdi_values['total_amount_untaxed_wo_discount']))
        #     decimals = abs(d.as_tuple().exponent)
        #     print(decimals)
        #     if decimals > 2: 
        #         if int(str(cfdi_values['total_amount_untaxed_wo_discount'])[-1]) > 4:
        #             #cfdi_values['total_amount_untaxed_wo_discount'] = round(cfdi_values['total_amount_untaxed_wo_discount'], 2)

        #             cfdi_values['total_amount_untaxed_wo_discount'] = self._round_up(cfdi_values['total_amount_untaxed_wo_discount'])
            
        #     #cfdi_values['total_amount_untaxed_wo_discount'] = round(cfdi_values['total_amount_untaxed_wo_discount'], 2)
        # #raise UserError(_('No'))
        # print("*********************************************************************************************************")
        cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])

        # ==== Taxes ====

        cfdi_values['tax_details_transferred'] = {}
        cfdi_values['tax_details_withholding'] = {}
        for vals in cfdi_values['invoice_line_values']:
            for tax_res in vals['tax_details_transferred']:
                cfdi_values['tax_details_transferred'].setdefault(tax_res['tax'], {
                    'tax': tax_res['tax'],
                    'tax_type': tax_res['tax_type'],
                    'tax_amount': tax_res['tax_amount'],
                    'tax_name': tax_res['tax_name'],
                    'total': 0.0,
                    'base': 0.0
                })
                cfdi_values['tax_details_transferred'][tax_res['tax']]['total'] += tax_res['total']
                cfdi_values['tax_details_transferred'][tax_res['tax']]['base'] = cfdi_values['total_amount_untaxed_wo_discount']#+= tax_res['base']
            
            for tax_res in vals['tax_details_withholding']:
                cfdi_values['tax_details_withholding'].setdefault(tax_res['tax'], {
                    'tax': tax_res['tax'],
                    'tax_type': tax_res['tax_type'],
                    'tax_amount': tax_res['tax_amount'],
                    'tax_name': tax_res['tax_name'],
                    'total': 0.0,
                })
                cfdi_values['tax_details_withholding'][tax_res['tax']]['total'] += tax_res['total']

        cfdi_values['tax_details_transferred'] = list(cfdi_values['tax_details_transferred'].values())
        cfdi_values['tax_details_withholding'] = list(cfdi_values['tax_details_withholding'].values())
        cfdi_values['total_tax_details_transferred'] = sum(vals['total'] for vals in cfdi_values['tax_details_transferred'])
        cfdi_values['total_tax_details_withholding'] = sum(vals['total'] for vals in cfdi_values['tax_details_withholding'])
        cfdi_values['total'] = round(cfdi_values['total_amount_untaxed_wo_discount'], 2) + round(cfdi_values['total_tax_details_transferred'],2) - round(cfdi_values['total_tax_details_withholding'],2)
        print("***************************** cfdi values mx cfdi v4 *******************************")
        print(cfdi_values)

        # External Trade
        customer = cfdi_values['customer']
        try:
            if invoice.mx_cfdi_external_trade:
                mxn = self.env["res.currency"].search([('name', '=', 'MXN')], limit=1)
                usd = self.env["res.currency"].search([('name', '=', 'USD')], limit=1)
                print(mxn)
                print(usd)
                if customer.country_id in self.env.ref('base.europe').country_ids:
                    cfdi_values['ext_trade_num_exp'] = invoice.company_id.mx_cfdi_num_exporter
                else:
                    cfdi_values['ext_trade_num_exp'] = None

                cfdi_values['ext_trade_rate_usd_mxn'] = usd._convert(1.0, mxn, invoice.company_id, invoice.date)
                
                invoice_lines_gb_products = {}
                for line_vals in cfdi_values['invoice_line_values']:
                    invoice_lines_gb_products.setdefault(line_vals['line'].product_id, [])
                    invoice_lines_gb_products[line_vals['line'].product_id].append(line_vals)

                ext_trade_total_price_subtotal_usd = 0.0
                ext_trade_goods_details = []
                for product, line_vals_list in invoice_lines_gb_products.items():
                    price_unit_usd = invoice.currency_id._convert(
                        sum(line_vals['line'].mx_cfdi_price_unit_umt for line_vals in line_vals_list),
                        usd,
                        invoice.company_id,
                        invoice.date,
                    )

                    line_total_usd = invoice.currency_id._convert(
                        sum(line_vals['total_wo_discount'] for line_vals in line_vals_list),
                        usd,
                        invoice.company_id,
                        invoice.date,
                    )
                    ext_trade_total_price_subtotal_usd += line_total_usd

                    ext_trade_goods_details.append({
                        'product': product,
                        'quantity_aduana': sum(line_vals['line'].mx_cfdi_qty_umt for line_vals in line_vals_list),
                        'price_unit_usd': price_unit_usd,
                        'line_total_usd': line_total_usd,
                    })

                # Override 'customer_fiscal_residence' in case of external trade.
                if customer.country_id.mx_cfdi_code != 'MEX':
                    customer_fiscal_residence = customer.country_id.mx_cfdi_code
                else:
                    customer_fiscal_residence = None

                cfdi_values.update({
                    'ext_trade_goods_details': ext_trade_goods_details,
                    'ext_trade_total_price_subtotal_usd': ext_trade_total_price_subtotal_usd,
                    'ext_trade_delivery_partner': self.env['res.partner'].browse(invoice._get_invoice_delivery_partner_id()),
                    'ext_trade_customer_reg_trib': customer.mx_cfdi_curp,

                    'customer_fiscal_residence': customer_fiscal_residence,
                })
        except:
            pass
            
        return cfdi_values