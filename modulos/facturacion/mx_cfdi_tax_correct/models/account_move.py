
from odoo import api, models, fields, _
from odoo.exceptions import UserError

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

    def _mx_cfdi_get_invoice_line_cfdi_values(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====
        total_wo_discount = invoice.currency_id.round(line.price_unit * line.quantity)
        cfdi_values['price_unit_wo_discount'] = line.price_unit * (1 - (line.discount / 100.0))
        cfdi_values['total_wo_discount'] = total_wo_discount#invoice.currency_id.round(line.price_unit * line.quantity)
        cfdi_values['discount_amount'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
        cfdi_values['price_subtotal_unit'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity)
        
        try:
            cfdi_values['custom_numbers'] = line._mx_cfdi_get_custom_numbers()
        except:
            pass
            
        tax_include_amt = 0.0
        for tax in line.tax_ids:
            if tax.price_include:
                tax_include_amt += round(line.price_unit / (1 + (tax.amount / 100)), 2)
                
        print(tax_include_amt)
        if tax_include_amt > 0:
            
            if line.discount > 0:
                #total_wo_discount = invoice.currency_id.round(line.price_unit * line.quantity)
                #cfdi_values['total_wo_discount'] = total_wo_discount
                cfdi_values['discount_amount'] = round(total_wo_discount * (line.discount / 100), 2)#
            else:
                total_wo_discount = invoice.currency_id.round((tax_include_amt) * line.quantity)
                cfdi_values['total_wo_discount'] = total_wo_discount
                print("**************************** total_wo_discount *******************")
                print(tax_include_amt)
                print(line.price_unit * line.quantity)
                print(invoice.currency_id.round((tax_include_amt) * line.quantity))
                print("******************************************************************")
                cfdi_values['discount_amount'] = round((tax_include_amt) * (line.discount / 100.0), 2)#invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
            cfdi_values['price_subtotal_unit'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity)
            
            print(cfdi_values)
        #raise UserError(_(cfdi_values))
        # ==== Taxes ====

        tax_details = line.tax_ids.compute_all(
            cfdi_values['price_unit_wo_discount'],
            currency=line.currency_id,
            quantity=line.quantity,
            product=line.product_id,
            partner=line.partner_id,
            is_refund=invoice.move_type in ('out_refund', 'in_refund'),
        )
        print("***************** tax details ********************")
        print(tax_details)
        print("**************************************************")
        
        cfdi_values['tax_details'] = {}
        base = 0
        for tax_res in tax_details['taxes']:
            tax = self.env['account.tax'].browse(tax_res['id'])

            if tax.l10n_mx_tax_type == 'Exento':
                continue

            tax_rep_field = 'invoice_repartition_line_ids' if invoice.move_type == 'out_invoice' else 'refund_repartition_line_ids'
            tags = tax[tax_rep_field].tag_ids
            tax_name = {'ISR': '001', 'IVA': '002', 'IEPS': '003'}.get(tags.name) if len(tags) == 1 else None

            cfdi_values['tax_details'].setdefault(tax, {
                'tax': tax,
                'base': round(tax_res['base'], 2),
                'tax_type': tax.l10n_mx_tax_type,
                'tax_amount': tax.amount / 100.0,
                'tax_name': tax_name,
                'total': 0.0,
            })
            base = tax_res['base']
            cfdi_values['tax_details'][tax]['total'] += tax_res['amount']

        #raise UserError(_(cfdi_values))
        if tax_include_amt > 0:
            print(line.discount)
            if line.discount == 0:
                cfdi_values['total_wo_discount'] = base
            else:
                cfdi_values['total_wo_discount'] = base + cfdi_values['discount_amount']
                cfdi_values['price_subtotal_unit'] = cfdi_values['price_subtotal_unit'] - (cfdi_values['tax_details'][tax]['total'] / line.quantity)
                #cfdi_values['total_wo_discount'] = base + cfdi_values['discount_amount'] + cfdi_values['tax_details'][tax]['total']
        else:
            cfdi_values['total_wo_discount'] = base
            if line.discount > 0:
                cfdi_values['total_wo_discount'] = base + cfdi_values['discount_amount']

        cfdi_values['total_wo_discount'] = round(cfdi_values['total_wo_discount'], 2)
        cfdi_values['price_subtotal_unit'] = round(cfdi_values['price_subtotal_unit'], 2)
        #raise UserError(_(cfdi_values))
        cfdi_values['tax_details'] = list(cfdi_values['tax_details'].values())
        cfdi_values['tax_details_transferred'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] >= 0.0]
        cfdi_values['tax_details_withholding'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] < 0.0]

        return cfdi_values

    #def _mx_cfdi_solfact_sign(self, move, credentials, cfdi):
    #    raise UserError(_(cfdi))
    #     try:
    #         transport = Transport(timeout=20)
    #         client = Client(credentials['url'], transport=transport)
    #         response = client.service.timbrar(credentials['username'], credentials['password'], cfdi, False)
    #     except Exception as e:
    #         return {
    #             'errors': [_("The Solucion Factible service failed to sign with the following error: %s", str(e))],
    #         }

    #     res = response.resultados

    #     cfdi_signed = getattr(res[0] if res else response, 'cfdiTimbrado', None)
    #     if cfdi_signed:
    #         return {
    #             'cfdi_signed': cfdi_signed,
    #             'cfdi_encoding': 'str',
    #         }

    #     msg = getattr(res[0] if res else response, 'mensaje', None)
    #     code = getattr(res[0] if res else response, 'status', None)
    #     errors = []
    #     if code:
    #         errors.append(_("Code : %s") % code)
    #     if msg:
    #         errors.append(_("Message : %s") % msg)
    #     return {'errors': errors}

    # def _mx_cfdi_get_invoice_cfdi_values(self, invoice):
    #     ''' Doesn't check if the config is correct so you need to call _mx_cfdi_check_config first.

    #     :param invoice:
    #     :return:
    #     '''

    #     cfdi_values = {
    #         **self._mx_cfdi_get_common_cfdi_values(invoice),
    #         'document_type': 'I' if invoice.move_type == 'out_invoice' else 'E',
    #         'currency_name': invoice.currency_id.name,
    #         'payment_method_code': (invoice.mx_cfdi_payment_method_id.code or '').replace('NA', '99'),
    #         'payment_policy': invoice.mx_cfdi_payment_policy,
    #     }

    #     # ==== Invoice Values ====

    #     invoice_lines = invoice.invoice_line_ids.filtered(lambda inv: not inv.display_type)

    #     if invoice.currency_id == invoice.company_currency_id:
    #         cfdi_values['currency_conversion_rate'] = None
    #     else:
    #         sign = 1 if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
    #         total_amount_currency = sign * invoice.amount_total
    #         total_balance = invoice.amount_total_signed
    #         cfdi_values['currency_conversion_rate'] = total_balance / total_amount_currency

    #     if invoice.partner_bank_id:
    #         digits = [s for s in invoice.partner_bank_id.acc_number if s.isdigit()]
    #         acc_4number = ''.join(digits)[-4:]
    #         cfdi_values['account_4num'] = acc_4number if len(acc_4number) == 4 else None
    #     else:
    #         cfdi_values['account_4num'] = None

    #     if cfdi_values['customer'].country_id.mx_cfdi_code != 'MEX' and cfdi_values['customer_rfc'] not in ('XEXX010101000', 'XAXX010101000'):
    #         cfdi_values['customer_fiscal_residence'] = cfdi_values['customer'].country_id.mx_cfdi_code
    #     else:
    #         cfdi_values['customer_fiscal_residence'] = None

    #     # ==== Invoice lines ====

    #     cfdi_values['invoice_line_values'] = []
    #     for line in invoice_lines:
    #         cfdi_values['invoice_line_values'].append(self._mx_cfdi_get_invoice_line_cfdi_values(invoice, line))

    #     # ==== Totals ====

    #     cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_discount'] for vals in cfdi_values['invoice_line_values'])
    #     cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])

    #     # ==== Taxes ====

    #     cfdi_values['tax_details_transferred'] = {}
    #     cfdi_values['tax_details_withholding'] = {}
    #     for vals in cfdi_values['invoice_line_values']:
    #         for tax_res in vals['tax_details_transferred']:
    #             cfdi_values['tax_details_transferred'].setdefault(tax_res['tax'], {
    #                 'tax': tax_res['tax'],
    #                 'tax_type': tax_res['tax_type'],
    #                 'tax_amount': tax_res['tax_amount'],
    #                 'tax_name': tax_res['tax_name'],
    #                 'total': 0.0,
    #             })
    #             cfdi_values['tax_details_transferred'][tax_res['tax']]['total'] += tax_res['total']
    #         for tax_res in vals['tax_details_withholding']:
    #             cfdi_values['tax_details_withholding'].setdefault(tax_res['tax'], {
    #                 'tax': tax_res['tax'],
    #                 'tax_type': tax_res['tax_type'],
    #                 'tax_amount': tax_res['tax_amount'],
    #                 'tax_name': tax_res['tax_name'],
    #                 'total': 0.0,
    #             })
    #             cfdi_values['tax_details_withholding'][tax_res['tax']]['total'] += tax_res['total']

    #     cfdi_values['tax_details_transferred'] = list(cfdi_values['tax_details_transferred'].values())
    #     cfdi_values['tax_details_withholding'] = list(cfdi_values['tax_details_withholding'].values())
    #     cfdi_values['total_tax_details_transferred'] = sum(vals['total'] for vals in cfdi_values['tax_details_transferred'])
    #     cfdi_values['total_tax_details_withholding'] = sum(vals['total'] for vals in cfdi_values['tax_details_withholding'])

    #     return cfdi_values