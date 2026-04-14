# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


# def create_list_html(array):
#     '''Convert an array of string to a html list.
#     :param array: A list of strings
#     :return: an empty string if not array, an html list otherwise.
#     '''
#     if not array:
#         return ''
#     msg = ''
#     for item in array:
#         msg += '<li>' + item + '</li>'
#     return '<ul>' + msg + '</ul>'

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    distribution_line_ids = fields.One2many('payment.distribution.line', 'payment_id', string='Partial Inovice Line')


    @api.model_create_multi
    def create(self, vals_list):
        payment_method = vals_list[0].get('mx_cfdi_payment_method_id')
        payment_id = super(AccountPayment, self).create(vals_list)
        payment_id.write({'mx_cfdi_payment_method_id': payment_method})

        return payment_id#raise UserError(_(payment_method))

    @api.onchange('partner_id')
    def onchange_payment_partner_id(self):
        if self.partner_id:
            self.get_partner_invoices()

    def get_partner_invoices(self):
        invoices = []
        res = {}
        for payment in self:
            if payment.payment_type == 'inbound':
                #res = {'invoice': 'out_invoice'}#, 'bills': 'in_invoice', 'credit_note': 'in_refund', 'debit_note': 'out_refund'}
                res = ('move_type', '=', 'out_invoice')
        
            elif payment.payment_type == 'outbound':
                #res = {'invoice': 'in_invoice'}
                res = ('move_type', '=', 'in_invoice')
        
        domain = [res, ('state', '=', 'posted'), ('partner_id', '=', self.partner_id.id)]
        print(domain)
        #domain = [('type', '=', res[self.invoice_type]), ('state', '=', 'open'), ('partner_id', '=', self.partner_id.id)]
        invoice_ids = self.env['account.move'].search(domain)
        print(invoice_ids)
        for inv in invoice_ids:
            invoices.append({
                'partner_id': inv.partner_id.id,
                'date_invoice': inv.invoice_date,
                'residual': inv.amount_residual,
                'invoice_total' : inv.amount_total,
                'invoice_id': inv.id,
                'invoice_num': inv.name,
                'currency_id': inv.currency_id and inv.currency_id.id or False,
                'payment_id': self.id,
            })
        print(len(invoices))
        self.distribution_line_ids = [(0, 0, inv) for inv in invoices]  
        if len(invoices) < 1:
            self.distribution_line_ids = []
            for line in self.distribution_line_ids:
                line.sudo().unlink()
            print(self.distribution_line_ids)
        return True
    
    def action_post(self):
        dist_amount = 0
        for line in self.distribution_line_ids:
            if line.amount_to_pay > 0.0:
                dist_amount += line.amount_to_pay

        print('********************************** dist amount ***************************************')
        print(dist_amount)
        if self.amount < dist_amount:
            raise UserError(_('¡Atención\nEl monto dispersado a pagar es mayor al monto del pago!\nMonto dispersado %s monto del pago %s'%(str(dist_amount), str(self.amount))))


        res = self.amount - dist_amount

        
        
        for line in self.distribution_line_ids:
            
            if line.amount_to_pay > 0.0:
                deb_amt = 0
                cre_amt = 0

                deb_liq = 0
                cre_liq = 0
                if self.payment_type == 'inbound':
                    name = 'Pago de cliente '
                    deb_amt = line.amount_to_pay
                    cre_liq = line.amount_to_pay
                if self.payment_type == 'outbound':
                    name = 'Pago de proveedor '
                    cre_amt = line.amount_to_pay
                    deb_liq = line.amount_to_pay

                name += '$ ' + str(line.amount_to_pay) + ' - ' + str(self.partner_id.name) + ' - ' + line.invoice_id.name
                if res == 0:
                    for mline in self.move_id.line_ids:
                        if mline.dist_line_id:
                            continue
                        if mline.credit > 0.0:
                            mline.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'dist_line_id':line.id, 'credit': line.amount_to_pay, 'name': name})
                        if mline.debit > 0.0:
                            mline.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'dist_line_id':line.id, 'debit': line.amount_to_pay, 'name': name})

                dis_line_ids = self.env['account.move.line'].search([('move_id','=',self.move_id.id),('dist_line_id','=',line.id)])
                if len(dis_line_ids) < 1:
                    self.env['account.move.line'].with_context(check_move_validity=False, skip_account_move_synchronization=True).create({
                        'move_id': self.move_id.id,
                        'currency_id': line.invoice_id.currency_id.id,
                        'partner_id': self.partner_id.id,
                        'account_id': self.journal_id.payment_credit_account_id.id if cre_amt < 0.0 else self.journal_id.payment_debit_account_id.id,
                        'credit': cre_amt,
                        'debit': deb_amt,
                        'dist_line_id': line.id,
                        'name': name
                        })

                    self.env['account.move.line'].with_context(check_move_validity=False, skip_account_move_synchronization=True).create({
                        'move_id': self.move_id.id,
                        'currency_id': line.invoice_id.currency_id.id,
                        'partner_id': self.partner_id.id,
                        'account_id': self.destination_account_id.id,
                        'credit': cre_liq,
                        'debit': deb_liq,
                        'dist_line_id': line.id,
                        'name': name
                    })
        move_lines = [] 
        for line in self.move_id.line_ids:
            move_lines.append(line.id)
            print(line)
            if line.dist_line_id:
                continue

            if line.account_id.id == self.destination_account_id.id:
                print('If')
                if self.payment_type == 'inbound':
                    if line.credit == self.amount:
                        residual = line.credit - dist_amount
                if self.payment_type == 'outbound':
                    if line.debit == self.amount:
                        residual = line.debit - dist_amount
                try:
                    if residual > 0.0:
                        
                        if self.payment_type == 'inbound':
                            line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': residual})
                        if self.payment_type == 'outbound':
                            line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': residual})
                except Exception as e:
                    print(e)
                print(line.credit)
                print(line.debit)
                print(dist_amount)
            else:
                print('else')
                if self.payment_type == 'inbound':
                    if line.debit == self.amount:
                        residual = line.debit - dist_amount
                if self.payment_type == 'outbound':
                    if line.credit == self.amount:
                        residual = line.credit - dist_amount

                try:
                    if residual > 0.0:
                        
                        if self.payment_type == 'inbound':
                            line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': residual})
                        if self.payment_type == 'outbound':
                            line.with_context(check_move_validity=False, skip_account_move_synchronization=True)
                except Exception as e:
                    print(e)
                print(line.credit)
                print(line.debit)
                print(dist_amount)
                #raise UserError(_('aqui'))

        return super(AccountPayment, self).action_post()
    #@api.multi
    #def show_reconciled_invoices(self):
    #    for rec in self:
    #        raise UserError(_(rec.reconciled_invoice_ids))

    # def _create_payment_entry(self, amount):
    #     """ Create a journal entry corresponding to a payment, if the payment references invoice(s) they are reconciled.
    #         Return the journal entry.
    #     """
    #     aml_obj = self.env['account.move.line'].with_context(check_move_validity=False)
        
    #     move = self.env['account.move'].create(self._get_move_vals())

    #     #Write line corresponding to invoice payment
    #     for rec in self:
    #         to_pay = 0
    #         counterparts = []
    #         for inv in rec.distribution_line_ids:
    #             to_pay += inv.amount_to_pay

    #         if round(to_pay, 2) > 0.0:
    #             for inv in rec.distribution_line_ids:
    #                 if inv.amount_to_pay > 0.0:
    #                     if rec.payment_type == 'inbound':
    #                         amount = inv.amount_to_pay * -1
    #                     else:
    #                         amount = inv.amount_to_pay
                            
    #                     debit, credit, amount_currency, currency_id = aml_obj.with_context(date=self.payment_date)._compute_amount_fields(amount, self.currency_id, self.company_id.currency_id)
        
    #                     counterpart_aml_dict = self._get_shared_move_line_vals(debit, credit, amount_currency, move.id, False)
    #                     counterpart_aml_dict.update(self._get_counterpart_move_line_vals(inv.invoice_id))#self.invoice_ids))
    #                     counterpart_aml_dict.update({'currency_id': currency_id})
    #                     counterpart_aml_dict.update({'invoice_id': inv.invoice_id.id})
    #                     counterpart_aml = aml_obj.create(counterpart_aml_dict)
    #                     cpart = {}
    #                     cpart.update({'inv': inv.invoice_id, 'aml': counterpart_aml})
    #                     counterparts.append(cpart)

    #                     #Reconcile with the invoices
    #                     if self.payment_difference_handling == 'reconcile' and self.payment_difference:
    #                         writeoff_line = self._get_shared_move_line_vals(0, 0, 0, move.id, False)
    #                         debit_wo, credit_wo, amount_currency_wo, currency_id = aml_obj.with_context(date=self.payment_date)._compute_amount_fields(self.payment_difference, self.currency_id, self.company_id.currency_id)
    #                         writeoff_line['name'] = self.writeoff_label
    #                         writeoff_line['account_id'] = self.writeoff_account_id.id
    #                         writeoff_line['debit'] = debit_wo
    #                         writeoff_line['credit'] = credit_wo
    #                         writeoff_line['amount_currency'] = amount_currency_wo
    #                         writeoff_line['currency_id'] = currency_id
    #                         writeoff_line = aml_obj.create(writeoff_line)
    #                         if counterpart_aml['debit'] or (writeoff_line['credit'] and not counterpart_aml['credit']):
    #                             counterpart_aml['debit'] += credit_wo - debit_wo
    #                         if counterpart_aml['credit'] or (writeoff_line['debit'] and not counterpart_aml['debit']):
    #                             counterpart_aml['credit'] += debit_wo - credit_wo
    #                         counterpart_aml['amount_currency'] -= amount_currency_wo

    #                     #Write counterpart lines
    #                     if not self.currency_id.is_zero(self.amount):
    #                         if not self.currency_id != self.company_id.currency_id:
    #                             amount_currency = 0
    #                         liquidity_aml_dict = self._get_shared_move_line_vals(credit, debit, -amount_currency, move.id, False)
    #                         liquidity_aml_dict.update(self._get_liquidity_move_line_vals(-amount))
    #                         aml_obj.create(liquidity_aml_dict)

    #             #validate the payment
    #             if not self.journal_id.post_at_bank_rec:
    #                 move.post()

    #             #reconcile the invoice receivable/payable line(s) with the payment
    #             reconcile_invs = []
    #             for cparts in counterparts:
    #                 reconcile = cparts['inv'].register_payment(cparts['aml'])

    #         else:
    #             debit, credit, amount_currency, currency_id = aml_obj.with_context(date=self.payment_date)._compute_amount_fields(amount, self.currency_id, self.company_id.currency_id)

    #             counterpart_aml_dict = self._get_shared_move_line_vals(debit, credit, amount_currency, move.id, False)
    #             counterpart_aml_dict.update(self._get_counterpart_move_line_vals(self.invoice_ids))
    #             counterpart_aml_dict.update({'currency_id': currency_id})
    #             counterpart_aml = aml_obj.create(counterpart_aml_dict)

    #             #Reconcile with the invoices
    #             if self.payment_difference_handling == 'reconcile' and self.payment_difference:
    #                 writeoff_line = self._get_shared_move_line_vals(0, 0, 0, move.id, False)
    #                 debit_wo, credit_wo, amount_currency_wo, currency_id = aml_obj.with_context(date=self.payment_date)._compute_amount_fields(self.payment_difference, self.currency_id, self.company_id.currency_id)
    #                 writeoff_line['name'] = self.writeoff_label
    #                 writeoff_line['account_id'] = self.writeoff_account_id.id
    #                 writeoff_line['debit'] = debit_wo
    #                 writeoff_line['credit'] = credit_wo
    #                 writeoff_line['amount_currency'] = amount_currency_wo
    #                 writeoff_line['currency_id'] = currency_id
    #                 writeoff_line = aml_obj.create(writeoff_line)
    #                 if counterpart_aml['debit'] or (writeoff_line['credit'] and not counterpart_aml['credit']):
    #                     counterpart_aml['debit'] += credit_wo - debit_wo
    #                 if counterpart_aml['credit'] or (writeoff_line['debit'] and not counterpart_aml['debit']):
    #                     counterpart_aml['credit'] += debit_wo - credit_wo
    #                 counterpart_aml['amount_currency'] -= amount_currency_wo

    #             #Write counterpart lines
    #             if not self.currency_id.is_zero(self.amount):
    #                 if not self.currency_id != self.company_id.currency_id:
    #                     amount_currency = 0
    #                 liquidity_aml_dict = self._get_shared_move_line_vals(credit, debit, -amount_currency, move.id, False)
    #                 liquidity_aml_dict.update(self._get_liquidity_move_line_vals(-amount))
    #                 aml_obj.create(liquidity_aml_dict)

    #             #validate the payment
    #             if not self.journal_id.post_at_bank_rec:
    #                 move.post()

    #             #reconcile the invoice receivable/payable line(s) with the payment
    #             if self.invoice_ids:
    #                 self.invoice_ids.register_payment(counterpart_aml)

    #     return move

    # def mx_cfdi_is_required(self):
    #     to_pay = 0
    #     invoices = []
    #     for rec in self:
    #         for inv in rec.distribution_line_ids:
    #             to_pay += inv.amount_to_pay
    #             if inv.amount_to_pay > 0.0:
    #                 invoices.append(inv.invoice_id.id)


    #     if round(to_pay, 2) > 0.0:
    #         self.invoice_ids = invoices

    #     self.ensure_one()
    #     required = (
    #         self.payment_type == 'inbound' and
    #         self.company_id.country_id == self.env.ref('base.mx') and
    #         not self.invoice_ids.filtered(lambda i: i.type != 'out_invoice'))
    #     if not required:
    #         return required

    #     messages = []
    #     if self.invoice_ids and False in self.invoice_ids.mapped('mx_cfdi_cfdi_uuid'):
    #          messages.append(_(
    #             'Algunas Facturas que se pagaran '#Some of the invoices that will be paid with this record
    #             'no estan timbradas, y el UUID es requerido para indicar '#are not signed, and the UUID is required to indicate
    #             'las facturas que se pagaran en este CFDI'))#the invoices that are paid with this CFDI

    #     if not self.invoice_ids:
    #         messages.append(_(
    #             '<b>This payment <b>has not</b> invoices related.'
    #             '</b><br/><br/>'
    #             'Which actions can you take?\n'
    #             '<ul>'
    #             '<ol>If this is an payment advance, you need to create a new '
    #             'invoice with a product that will represent the payment in '
    #             'advance and reconcile such invoice with this payment. For '
    #             'more information please read '
    #             '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Caso_uso_Anticipo.pdf">'
    #             'this SAT reference.</a></ol>'
    #             '<ol>If you already have the invoices that are paid make the '
    #             'payment matching of them.</ol>'
    #             '</ul>'
    #             '<p>If you follow this steps once you finish them and the '
    #             'paid amount is bellow the sum of invoices the payment '
    #             'will be automatically signed'
    #             '</p>'))
    #     if self.invoice_ids and not self.invoice_ids.filtered(
    #             lambda i: i._mx_cfdi_get_payment_policy() == 'PPD'):
    #         messages.append(_(
    #             '<b>The invoices related with this payment have the payment '
    #             'method as <b>PUE</b>.'
    #             '</b><br/><br/>'
    #             'When an invoice has the payment method <b>PUE</b> do not '
    #             'requires generate a payment complement. For more information '
    #             'please read '
    #             '<a href="http://omawww.sat.gob.mx/informacion_fiscal/factura_electronica/Documents/Complementoscfdi/Guia_comple_pagos.pdf">'
    #             'this SAT reference.</a>, Pag. 3. Or read the '
    #             '<a href="https://www.odoo.com/documentation/user/11.0/es/accounting/localizations/mexico.html#payments-just-available-for-cfdi-3-3">'
    #             'Odoo documentation</a> to know how to indicate the payment '
    #             'method in the invoice CFDI.'
    #             ))
    #     if messages:
    #         self.message_post(body=create_list_html(messages))
    #         return False
    #     return required

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    dist_line_id = fields.Many2one('payment.distribution.line', string="Line de distribución")