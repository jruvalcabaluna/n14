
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
        tax_include_amt = 0.0
        for tax in line.tax_ids:
            if tax.price_include:
                tax_include_amt += round(line.price_unit / (1 + (tax.amount / 100)), 2)
                

        if tax_include_amt > 0:
            #print(tax_include_amt)
            #print(tax.amount)
            #print((1 + (tax.amount / 100)))
            #print(tax_include_amt/ (1 + (tax.amount / 100)))
            #tax_include_amt = round(tax_include_amt/ (1 + (tax.amount / 100)), 2)
            total_wo_discount = invoice.currency_id.round((tax_include_amt) * line.quantity)
            #cfdi_values['price_unit_wo_discount'] = (line.price_unit - tax_include_amt) * (1 - (line.discount / 100.0))
            cfdi_values['total_wo_discount'] = total_wo_discount
            print("**************************** total_wo_discount *******************")
            print(tax_include_amt)
            print(line.price_unit * line.quantity)
            print(invoice.currency_id.round((tax_include_amt) * line.quantity))
            print("******************************************************************")
            cfdi_values['discount_amount'] = (tax_include_amt) * (line.discount / 100.0)#invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
            cfdi_values['price_subtotal_unit'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] / line.quantity)
            #print(cfdi_values)
        #raise UserError(_(tax_include_amt))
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
        #raise UserError(_(tax_details))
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
                'base': tax_res['base'],
                'tax_type': tax.l10n_mx_tax_type,
                'tax_amount': tax.amount / 100.0,
                'tax_name': tax_name,
                'total': 0.0,
            })
            base = tax_res['base']
            cfdi_values['tax_details'][tax]['total'] += tax_res['amount']

        cfdi_values['total_wo_discount'] = base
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