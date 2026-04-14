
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
            cfdi_values['tax_details'][tax]['total'] += round(tax_res['amount'], 2)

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
        #raise UserError(_(cfdi_values))
        return cfdi_values
