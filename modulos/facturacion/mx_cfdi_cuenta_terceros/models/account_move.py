
from odoo import api, models, fields

class AccountMove(models.Model):
    _inherit = 'account.move'

    #use_third = fields.Boolean('Pago por cuenta de tercero')
    #line_third_ids = fields.One2many('account.move.line','move_id','Conceptos',
    #    copy=False, readonly=True,
    #    domain=[('exclude_from_third_tab', '=', False)],
    #    states={'draft': [('readonly', False)]})

    # @api.depends(
    #     'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual',
    #     'line_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual_currency',
    #     'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual',
    #     'line_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual_currency',
    #     'line_ids.debit',
    #     'line_ids.credit',
    #     'line_ids.currency_id',
    #     'line_ids.amount_currency',
    #     'line_ids.amount_residual',
    #     'line_ids.amount_residual_currency',
    #     'line_ids.payment_id.state',
    #     'line_third_ids.full_reconcile_id',
    #     'line_third_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual',
    #     'line_third_ids.matched_debit_ids.debit_move_id.move_id.line_ids.amount_residual_currency',
    #     'line_third_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual',
    #     'line_third_ids.matched_credit_ids.credit_move_id.move_id.line_ids.amount_residual_currency',
    #     'line_third_ids.debit',
    #     'line_third_ids.credit',
    #     'line_third_ids.currency_id',
    #     'line_third_ids.amount_currency',
    #     'line_third_ids.amount_residual',
    #     'line_third_ids.amount_residual_currency',
    #     'line_third_ids.payment_id.state',
    #     'line_third_ids.full_reconcile_id')
    # def _compute_amount(self):
    #     for move in self:

    #         if move.payment_state == 'invoicing_legacy':
    #             # invoicing_legacy state is set via SQL when setting setting field
    #             # invoicing_switch_threshold (defined in account_accountant).
    #             # The only way of going out of this state is through this setting,
    #             # so we don't recompute it here.
    #             move.payment_state = move.payment_state
    #             continue

    #         total_untaxed = 0.0
    #         total_untaxed_currency = 0.0
    #         total_tax = 0.0
    #         total_tax_currency = 0.0
    #         total_to_pay = 0.0
    #         total_residual = 0.0
    #         total_residual_currency = 0.0
    #         total = 0.0
    #         total_currency = 0.0
    #         currencies = set()

    #         for line in move.line_ids:
    #             if line.currency_id and line in move._get_lines_onchange_currency():
    #                 currencies.add(line.currency_id)

    #             if move.is_invoice(include_receipts=True):
    #                 # === Invoices ===

    #                 if not line.exclude_from_invoice_tab:
    #                     # Untaxed amount.
    #                     total_untaxed += line.balance
    #                     total_untaxed_currency += line.amount_currency
    #                     total += line.balance
    #                     total_currency += line.amount_currency
    #                 elif line.tax_line_id:
    #                     # Tax amount.
    #                     total_tax += line.balance
    #                     total_tax_currency += line.amount_currency
    #                     total += line.balance
    #                     total_currency += line.amount_currency
    #                 elif line.account_id.user_type_id.type in ('receivable', 'payable'):
    #                     # Residual amount.
    #                     total_to_pay += line.balance
    #                     total_residual += line.amount_residual
    #                     total_residual_currency += line.amount_residual_currency
    #             else:
    #                 # === Miscellaneous journal entry ===
    #                 if line.debit:
    #                     total += line.balance
    #                     total_currency += line.amount_currency

    #         for line in move.line_third_ids:
    #             print("********************** third ***************************")
    #             if line.currency_id and line in move._get_third_lines_onchange_currency():
    #                 currencies.add(line.currency_id)

    #             if move.is_invoice(include_receipts=True):
    #                 # === Invoices ===

    #                 if not line.exclude_from_invoice_tab:
    #                     # Untaxed amount.
    #                     total_untaxed += line.balance
    #                     total_untaxed_currency += line.amount_currency
    #                     total += line.balance
    #                     total_currency += line.amount_currency
    #                 elif line.tax_line_id:
    #                     # Tax amount.
    #                     total_tax += line.balance
    #                     total_tax_currency += line.amount_currency
    #                     total += line.balance
    #                     total_currency += line.amount_currency
    #                 elif line.account_id.user_type_id.type in ('receivable', 'payable'):
    #                     # Residual amount.
    #                     total_to_pay += line.balance
    #                     total_residual += line.amount_residual
    #                     total_residual_currency += line.amount_residual_currency
    #             else:
    #                 # === Miscellaneous journal entry ===
    #                 if line.debit:
    #                     total += line.balance
    #                     total_currency += line.amount_currency

    #         if move.move_type == 'entry' or move.is_outbound():
    #             sign = 1
    #         else:
    #             sign = -1
    #         move.amount_untaxed = sign * (total_untaxed_currency if len(currencies) == 1 else total_untaxed)
    #         move.amount_tax = sign * (total_tax_currency if len(currencies) == 1 else total_tax)
    #         move.amount_total = sign * (total_currency if len(currencies) == 1 else total)
    #         move.amount_residual = -sign * (total_residual_currency if len(currencies) == 1 else total_residual)
    #         move.amount_untaxed_signed = -total_untaxed
    #         move.amount_tax_signed = -total_tax
    #         move.amount_total_signed = abs(total) if move.move_type == 'entry' else -total
    #         move.amount_residual_signed = total_residual

    #         currency = len(currencies) == 1 and currencies.pop() or move.company_id.currency_id

    #         # Compute 'payment_state'.
    #         new_pmt_state = 'not_paid' if move.move_type != 'entry' else False

    #         if move.is_invoice(include_receipts=True) and move.state == 'posted':

    #             if currency.is_zero(move.amount_residual):
    #                 reconciled_payments = move._get_reconciled_payments()
    #                 if not reconciled_payments or all(payment.is_matched for payment in reconciled_payments):
    #                     new_pmt_state = 'paid'
    #                 else:
    #                     new_pmt_state = move._get_invoice_in_payment_state()
    #             elif currency.compare_amounts(total_to_pay, total_residual) != 0:
    #                 new_pmt_state = 'partial'

    #         if new_pmt_state == 'paid' and move.move_type in ('in_invoice', 'out_invoice', 'entry'):
    #             reverse_type = move.move_type == 'in_invoice' and 'in_refund' or move.move_type == 'out_invoice' and 'out_refund' or 'entry'
    #             reverse_moves = self.env['account.move'].search([('reversed_entry_id', '=', move.id), ('state', '=', 'posted'), ('move_type', '=', reverse_type)])

    #             # We only set 'reversed' state in cas of 1 to 1 full reconciliation with a reverse entry; otherwise, we use the regular 'paid' state
    #             reverse_moves_full_recs = reverse_moves.mapped('line_ids.full_reconcile_id')
                
    #             if reverse_moves_full_recs.mapped('reconciled_line_ids.move_id').filtered(lambda x: x not in (reverse_moves + reverse_moves_full_recs.mapped('exchange_move_id'))) == move:
    #                 new_pmt_state = 'reversed'

    #             reverse_moves_third_full_recs = reverse_moves.mapped('line_third_ids.full_reconcile_id')
                
    #             if reverse_moves_third_full_recs.mapped('reconciled_line_ids.move_id').filtered(lambda x: x not in (reverse_moves + reverse_moves_full_recs.mapped('exchange_move_id'))) == move:
    #                 new_pmt_state = 'reversed'

    #         move.payment_state = new_pmt_state

    # def _inverse_amount_total(self):
    #     for move in self:
    #         if len(move.line_ids) != 2 or move.is_invoice(include_receipts=True):
    #             continue

    #         to_write = []

    #         amount_currency = abs(move.amount_total)
    #         balance = move.currency_id._convert(amount_currency, move.company_currency_id, move.company_id, move.date)

    #         for line in move.line_ids:
    #             if not line.currency_id.is_zero(balance - abs(line.balance)):
    #                 to_write.append((1, line.id, {
    #                     'debit': line.balance > 0.0 and balance or 0.0,
    #                     'credit': line.balance < 0.0 and balance or 0.0,
    #                     'amount_currency': line.balance > 0.0 and amount_currency or -amount_currency,
    #                 }))

    #         move.write({'line_ids': to_write})

    # def _get_third_lines_onchange_currency(self):
    #     # Override needed for COGS
    #     return self.line_third_ids

    # @api.model
    # def _mx_cfdi_third_amount_to_text(self):
    #     """Method to transform a float amount to text words
    #     E.g. 100 - ONE HUNDRED
    #     :returns: Amount transformed to words mexican format for invoices
    #     :rtype: str
    #     """
    #     self.ensure_one()

    #     currency_name = self.currency_id.name.upper()

    #     # M.N. = Moneda Nacional (National Currency)
    #     # M.E. = Moneda Extranjera (Foreign Currency)
    #     currency_type = 'M.N' if currency_name == 'MXN' else 'M.E.'
    #     amount_total = 0.0
    #     for line in self.line_third_ids:
    #         amount_total = line.price_subtotal
    #     # Split integer and decimal part
    #     amount_i, amount_d = divmod(amount_total, 1)
    #     amount_d = round(amount_d, 2)
    #     amount_d = int(round(amount_d * 100, 2))

    #     words = self.currency_id.with_context(lang=self.partner_id.lang or 'es_ES').amount_to_text(amount_i).upper()
    #     return '%(words)s %(amount_d)02d/100 %(currency_type)s' % {
    #         'words': words,
    #         'amount_d': amount_d,
    #         'currency_type': currency_type,
    #     }

#     @api.onchange('invoice_line_ids')
#     def _onchange_invoice_line_ids(self):
#         current_invoice_lines = self.line_ids.filtered(lambda line: not line.exclude_from_invoice_tab)
#         others_lines = self.line_ids - current_invoice_lines
#         if others_lines and current_invoice_lines - self.invoice_line_ids:
#             others_lines[0].recompute_tax_line = True
#         self.line_ids = others_lines + self.invoice_line_ids
#         self._onchange_recompute_dynamic_lines()

#     @api.onchange('line_third_ids')
#     def _onchange_line_third_ids(self):
#         current_third_lines = self.line_ids.filtered(lambda line: not line.exclude_from_third_tab)
#         others_lines = self.line_ids - current_third_lines
#         if others_lines and current_third_lines - self.line_third_ids:
#             others_lines[0].recompute_tax_line = True
#         self.line_ids = others_lines + self.line_third_ids
#         self._onchange_recompute_dynamic_lines()

#     def _recompute_dynamic_lines(self, recompute_all_taxes=False, recompute_tax_base_amount=False):
#         ''' Recompute all lines that depend of others.

#         For example, tax lines depends of base lines (lines having tax_ids set). This is also the case of cash rounding
#         lines that depend of base lines or tax lines depending the cash rounding strategy. When a payment term is set,
#         this method will auto-balance the move with payment term lines.

#         :param recompute_all_taxes: Force the computation of taxes. If set to False, the computation will be done
#                                     or not depending of the field 'recompute_tax_line' in lines.
#         '''
#         for invoice in self:
#             # Dispatch lines and pre-compute some aggregated values like taxes.
#             for line in invoice.line_ids:
#                 print("************************* invoice lines ******************************")
#                 print(line)
#                 if line.recompute_tax_line:
#                     recompute_all_taxes = True
#                     line.recompute_tax_line = False

#             # Compute taxes.
#             if recompute_all_taxes:
#                 invoice._recompute_tax_lines()
#             if recompute_tax_base_amount:
#                 invoice._recompute_tax_lines(recompute_tax_base_amount=True)

#             if invoice.is_invoice(include_receipts=True):

#                 # Compute cash rounding.
#                 invoice._recompute_cash_rounding_lines()

#                 # Compute payment terms.
#                 invoice._recompute_payment_terms_lines()

#                 # Only synchronize one2many in onchange.
#                 if invoice != invoice._origin:
#                     invoice.invoice_line_ids = invoice.line_ids.filtered(lambda line: not line.exclude_from_invoice_tab)
#                     invoice.line_third_ids = invoice.line_ids.filtered(lambda line: not line.exclude_from_third_tab)

#     def _recompute_tax_lines(self, recompute_tax_base_amount=False):
#         ''' Compute the dynamic tax lines of the journal entry.

#         :param lines_map: The line_ids dispatched by type containing:
#             * base_lines: The lines having a tax_ids set.
#             * tax_lines: The lines having a tax_line_id set.
#             * terms_lines: The lines generated by the payment terms of the invoice.
#             * rounding_lines: The cash rounding lines of the invoice.
#         '''
#         self.ensure_one()
#         in_draft_mode = self != self._origin

#         def _serialize_tax_grouping_key(grouping_dict):
#             ''' Serialize the dictionary values to be used in the taxes_map.
#             :param grouping_dict: The values returned by '_get_tax_grouping_key_from_tax_line' or '_get_tax_grouping_key_from_base_line'.
#             :return: A string representing the values.
#             '''
#             return '-'.join(str(v) for v in grouping_dict.values())

#         def _compute_base_line_taxes(base_line):
#             ''' Compute taxes amounts both in company currency / foreign currency as the ratio between
#             amount_currency & balance could not be the same as the expected currency rate.
#             The 'amount_currency' value will be set on compute_all(...)['taxes'] in multi-currency.
#             :param base_line:   The account.move.line owning the taxes.
#             :return:            The result of the compute_all method.
#             '''
#             move = base_line.move_id

#             if move.is_invoice(include_receipts=True):
#                 handle_price_include = True
#                 sign = -1 if move.is_inbound() else 1
#                 quantity = base_line.quantity
#                 is_refund = move.move_type in ('out_refund', 'in_refund')
#                 price_unit_wo_discount = sign * base_line.price_unit * (1 - (base_line.discount / 100.0))
#             else:
#                 handle_price_include = False
#                 quantity = 1.0
#                 tax_type = base_line.tax_ids[0].type_tax_use if base_line.tax_ids else None
#                 is_refund = (tax_type == 'sale' and base_line.debit) or (tax_type == 'purchase' and base_line.credit)
#                 price_unit_wo_discount = base_line.balance

#             balance_taxes_res = base_line.tax_ids._origin.with_context(force_sign=move._get_tax_force_sign()).compute_all(
#                 price_unit_wo_discount,
#                 currency=base_line.currency_id,
#                 quantity=quantity,
#                 product=base_line.product_id,
#                 partner=base_line.partner_id,
#                 is_refund=is_refund,
#                 handle_price_include=handle_price_include,
#             )

#             if move.move_type == 'entry':
#                 repartition_field = is_refund and 'refund_repartition_line_ids' or 'invoice_repartition_line_ids'
#                 repartition_tags = base_line.tax_ids.flatten_taxes_hierarchy().mapped(repartition_field).filtered(lambda x: x.repartition_type == 'base').tag_ids
#                 tags_need_inversion = (tax_type == 'sale' and not is_refund) or (tax_type == 'purchase' and is_refund)
#                 if tags_need_inversion:
#                     balance_taxes_res['base_tags'] = base_line._revert_signed_tags(repartition_tags).ids
#                     for tax_res in balance_taxes_res['taxes']:
#                         tax_res['tag_ids'] = base_line._revert_signed_tags(self.env['account.account.tag'].browse(tax_res['tag_ids'])).ids

#             return balance_taxes_res

#         taxes_map = {}

#         # ==== Add tax lines ====
#         to_remove = self.env['account.move.line']
#         for line in self.line_ids.filtered('tax_repartition_line_id'):
#             grouping_dict = self._get_tax_grouping_key_from_tax_line(line)
#             grouping_key = _serialize_tax_grouping_key(grouping_dict)
#             if grouping_key in taxes_map:
#                 # A line with the same key does already exist, we only need one
#                 # to modify it; we have to drop this one.
#                 to_remove += line
#             else:
#                 taxes_map[grouping_key] = {
#                     'tax_line': line,
#                     'amount': 0.0,
#                     'tax_base_amount': 0.0,
#                     'grouping_dict': False,
#                 }
#         self.line_ids -= to_remove

#         # ==== Mount base lines ====
#         for line in self.line_ids.filtered(lambda line: not line.tax_repartition_line_id):
#             # Don't call compute_all if there is no tax.
#             if not line.tax_ids:
#                 line.tax_tag_ids = [(5, 0, 0)]
#                 continue

#             compute_all_vals = _compute_base_line_taxes(line)

#             # Assign tags on base line
#             line.tax_tag_ids = compute_all_vals['base_tags'] or [(5, 0, 0)]

#             tax_exigible = True
#             for tax_vals in compute_all_vals['taxes']:
#                 grouping_dict = self._get_tax_grouping_key_from_base_line(line, tax_vals)
#                 grouping_key = _serialize_tax_grouping_key(grouping_dict)

#                 tax_repartition_line = self.env['account.tax.repartition.line'].browse(tax_vals['tax_repartition_line_id'])
#                 tax = tax_repartition_line.invoice_tax_id or tax_repartition_line.refund_tax_id

#                 if tax.tax_exigibility == 'on_payment':
#                     tax_exigible = False

#                 taxes_map_entry = taxes_map.setdefault(grouping_key, {
#                     'tax_line': None,
#                     'amount': 0.0,
#                     'tax_base_amount': 0.0,
#                     'grouping_dict': False,
#                 })
#                 taxes_map_entry['amount'] += tax_vals['amount']
#                 taxes_map_entry['tax_base_amount'] += self._get_base_amount_to_display(tax_vals['base'], tax_repartition_line, tax_vals['group'])
#                 taxes_map_entry['grouping_dict'] = grouping_dict
#             line.tax_exigible = tax_exigible

#         # ==== Process taxes_map ====
#         for taxes_map_entry in taxes_map.values():
#             # The tax line is no longer used in any base lines, drop it.
#             if taxes_map_entry['tax_line'] and not taxes_map_entry['grouping_dict']:
#                 self.line_ids -= taxes_map_entry['tax_line']
#                 continue

#             currency = self.env['res.currency'].browse(taxes_map_entry['grouping_dict']['currency_id'])

#             # Don't create tax lines with zero balance.
#             if currency.is_zero(taxes_map_entry['amount']):
#                 if taxes_map_entry['tax_line']:
#                     self.line_ids -= taxes_map_entry['tax_line']
#                 continue

#             # tax_base_amount field is expressed using the company currency.
#             tax_base_amount = currency._convert(taxes_map_entry['tax_base_amount'], self.company_currency_id, self.company_id, self.date or fields.Date.context_today(self))

#             # Recompute only the tax_base_amount.
#             if taxes_map_entry['tax_line'] and recompute_tax_base_amount:
#                 taxes_map_entry['tax_line'].tax_base_amount = tax_base_amount
#                 continue

#             balance = currency._convert(
#                 taxes_map_entry['amount'],
#                 self.journal_id.company_id.currency_id,
#                 self.journal_id.company_id,
#                 self.date or fields.Date.context_today(self),
#             )
#             to_write_on_line = {
#                 'amount_currency': taxes_map_entry['amount'],
#                 'currency_id': taxes_map_entry['grouping_dict']['currency_id'],
#                 'debit': balance > 0.0 and balance or 0.0,
#                 'credit': balance < 0.0 and -balance or 0.0,
#                 'tax_base_amount': tax_base_amount,
#             }

#             if taxes_map_entry['tax_line']:
#                 # Update an existing tax line.
#                 taxes_map_entry['tax_line'].update(to_write_on_line)
#             else:
#                 create_method = in_draft_mode and self.env['account.move.line'].new or self.env['account.move.line'].create
#                 tax_repartition_line_id = taxes_map_entry['grouping_dict']['tax_repartition_line_id']
#                 tax_repartition_line = self.env['account.tax.repartition.line'].browse(tax_repartition_line_id)
#                 tax = tax_repartition_line.invoice_tax_id or tax_repartition_line.refund_tax_id
#                 taxes_map_entry['tax_line'] = create_method({
#                     **to_write_on_line,
#                     'name': tax.name,
#                     'move_id': self.id,
#                     'partner_id': line.partner_id.id,
#                     'company_id': line.company_id.id,
#                     'company_currency_id': line.company_currency_id.id,
#                     'tax_base_amount': tax_base_amount,
#                     'exclude_from_invoice_tab': True,
#                     'exclude_from_third_tab': True,
#                     'tax_exigible': tax.tax_exigibility == 'on_invoice',
#                     **taxes_map_entry['grouping_dict'],
#                 })

#             if in_draft_mode:
#                 taxes_map_entry['tax_line'].update(taxes_map_entry['tax_line']._get_fields_onchange_balance(force_computation=True))

#     def _recompute_cash_rounding_lines(self):
#         ''' Handle the cash rounding feature on invoices.

#         In some countries, the smallest coins do not exist. For example, in Switzerland, there is no coin for 0.01 CHF.
#         For this reason, if invoices are paid in cash, you have to round their total amount to the smallest coin that
#         exists in the currency. For the CHF, the smallest coin is 0.05 CHF.

#         There are two strategies for the rounding:

#         1) Add a line on the invoice for the rounding: The cash rounding line is added as a new invoice line.
#         2) Add the rounding in the biggest tax amount: The cash rounding line is added as a new tax line on the tax
#         having the biggest balance.
#         '''
#         self.ensure_one()
#         in_draft_mode = self != self._origin
#         print("**************************** Recompute cash ****************************************************")
#         def _compute_cash_rounding(self, total_amount_currency):
#             ''' Compute the amount differences due to the cash rounding.
#             :param self:                    The current account.move record.
#             :param total_amount_currency:   The invoice's total in invoice's currency.
#             :return:                        The amount differences both in company's currency & invoice's currency.
#             '''
#             difference = self.invoice_cash_rounding_id.compute_difference(self.currency_id, total_amount_currency)
#             if self.currency_id == self.company_id.currency_id:
#                 diff_amount_currency = diff_balance = difference
#             else:
#                 diff_amount_currency = difference
#                 diff_balance = self.currency_id._convert(diff_amount_currency, self.company_id.currency_id, self.company_id, self.date)
#             return diff_balance, diff_amount_currency

#         def _apply_cash_rounding(self, diff_balance, diff_amount_currency, cash_rounding_line):
#             ''' Apply the cash rounding.
#             :param self:                    The current account.move record.
#             :param diff_balance:            The computed balance to set on the new rounding line.
#             :param diff_amount_currency:    The computed amount in invoice's currency to set on the new rounding line.
#             :param cash_rounding_line:      The existing cash rounding line.
#             :return:                        The newly created rounding line.
#             '''
#             rounding_line_vals = {
#                 'debit': diff_balance > 0.0 and diff_balance or 0.0,
#                 'credit': diff_balance < 0.0 and -diff_balance or 0.0,
#                 'quantity': 1.0,
#                 'amount_currency': diff_amount_currency,
#                 'partner_id': self.partner_id.id,
#                 'move_id': self.id,
#                 'currency_id': self.currency_id,
#                 'company_id': self.company_id.id,
#                 'company_currency_id': self.company_id.currency_id.id,
#                 'is_rounding_line': True,
#                 'sequence': 9999,
#             }

#             if self.invoice_cash_rounding_id.strategy == 'biggest_tax':
#                 biggest_tax_line = None
#                 for tax_line in self.line_ids.filtered('tax_repartition_line_id'):
#                     if not biggest_tax_line or tax_line.price_subtotal > biggest_tax_line.price_subtotal:
#                         biggest_tax_line = tax_line

#                 # No tax found.
#                 if not biggest_tax_line:
#                     return

#                 rounding_line_vals.update({
#                     'name': _('%s (rounding)', biggest_tax_line.name),
#                     'account_id': biggest_tax_line.account_id.id,
#                     'tax_repartition_line_id': biggest_tax_line.tax_repartition_line_id.id,
#                     'tax_exigible': biggest_tax_line.tax_exigible,
#                     'exclude_from_invoice_tab': True,
#                     'exclude_from_third_tab': True,
#                 })

#             elif self.invoice_cash_rounding_id.strategy == 'add_invoice_line':
#                 if diff_balance > 0.0 and self.invoice_cash_rounding_id.loss_account_id:
#                     account_id = self.invoice_cash_rounding_id.loss_account_id.id
#                 else:
#                     account_id = self.invoice_cash_rounding_id.profit_account_id.id
#                 rounding_line_vals.update({
#                     'name': self.invoice_cash_rounding_id.name,
#                     'account_id': account_id,
#                 })

#             # Create or update the cash rounding line.
#             if cash_rounding_line:
#                 cash_rounding_line.update({
#                     'amount_currency': rounding_line_vals['amount_currency'],
#                     'debit': rounding_line_vals['debit'],
#                     'credit': rounding_line_vals['credit'],
#                     'account_id': rounding_line_vals['account_id'],
#                 })
#             else:
#                 create_method = in_draft_mode and self.env['account.move.line'].new or self.env['account.move.line'].create
#                 cash_rounding_line = create_method(rounding_line_vals)

#             if in_draft_mode:
#                 cash_rounding_line.update(cash_rounding_line._get_fields_onchange_balance(force_computation=True))

#         existing_cash_rounding_line = self.line_ids.filtered(lambda line: line.is_rounding_line)
#         print("**************************************** cash lines *************************************")
#         print(existing_cash_rounding_line)
#         # The cash rounding has been removed.
#         if not self.invoice_cash_rounding_id:
#             self.line_ids -= existing_cash_rounding_line
#             print("********************************** not invoice cash rouding **************************************")
#             print(self.line_ids)
#             return

#         # The cash rounding strategy has changed.
#         if self.invoice_cash_rounding_id and existing_cash_rounding_line:
#             strategy = self.invoice_cash_rounding_id.strategy
#             old_strategy = 'biggest_tax' if existing_cash_rounding_line.tax_line_id else 'add_invoice_line'
#             if strategy != old_strategy:
#                 self.line_ids -= existing_cash_rounding_line
#                 existing_cash_rounding_line = self.env['account.move.line']

#         others_lines = self.line_ids.filtered(lambda line: line.account_id.user_type_id.type not in ('receivable', 'payable'))
#         others_lines -= existing_cash_rounding_line
#         total_amount_currency = sum(others_lines.mapped('amount_currency'))
#         print("*************************************** other lines *************************************")
#         print(others_lines)

#         diff_balance, diff_amount_currency = _compute_cash_rounding(self, total_amount_currency)

#         # The invoice is already rounded.
#         if self.currency_id.is_zero(diff_balance) and self.currency_id.is_zero(diff_amount_currency):
#             self.line_ids -= existing_cash_rounding_line
#             return

#         _apply_cash_rounding(self, diff_balance, diff_amount_currency, existing_cash_rounding_line)

#     def _recompute_payment_terms_lines(self):
#         ''' Compute the dynamic payment term lines of the journal entry.'''
#         self.ensure_one()
#         self = self.with_company(self.company_id)
#         in_draft_mode = self != self._origin
#         today = fields.Date.context_today(self)
#         self = self.with_company(self.journal_id.company_id)

#         def _get_payment_terms_computation_date(self):
#             ''' Get the date from invoice that will be used to compute the payment terms.
#             :param self:    The current account.move record.
#             :return:        A datetime.date object.
#             '''
#             if self.invoice_payment_term_id:
#                 return self.invoice_date or today
#             else:
#                 return self.invoice_date_due or self.invoice_date or today

#         def _get_payment_terms_account(self, payment_terms_lines):
#             ''' Get the account from invoice that will be set as receivable / payable account.
#             :param self:                    The current account.move record.
#             :param payment_terms_lines:     The current payment terms lines.
#             :return:                        An account.account record.
#             '''
#             if payment_terms_lines:
#                 # Retrieve account from previous payment terms lines in order to allow the user to set a custom one.
#                 return payment_terms_lines[0].account_id
#             elif self.partner_id:
#                 # Retrieve account from partner.
#                 if self.is_sale_document(include_receipts=True):
#                     return self.partner_id.property_account_receivable_id
#                 else:
#                     return self.partner_id.property_account_payable_id
#             else:
#                 # Search new account.
#                 domain = [
#                     ('company_id', '=', self.company_id.id),
#                     ('internal_type', '=', 'receivable' if self.move_type in ('out_invoice', 'out_refund', 'out_receipt') else 'payable'),
#                 ]
#                 return self.env['account.account'].search(domain, limit=1)

#         def _compute_payment_terms(self, date, total_balance, total_amount_currency):
#             ''' Compute the payment terms.
#             :param self:                    The current account.move record.
#             :param date:                    The date computed by '_get_payment_terms_computation_date'.
#             :param total_balance:           The invoice's total in company's currency.
#             :param total_amount_currency:   The invoice's total in invoice's currency.
#             :return:                        A list <to_pay_company_currency, to_pay_invoice_currency, due_date>.
#             '''
#             if self.invoice_payment_term_id:
#                 to_compute = self.invoice_payment_term_id.compute(total_balance, date_ref=date, currency=self.company_id.currency_id)
#                 if self.currency_id == self.company_id.currency_id:
#                     # Single-currency.
#                     return [(b[0], b[1], b[1]) for b in to_compute]
#                 else:
#                     # Multi-currencies.
#                     to_compute_currency = self.invoice_payment_term_id.compute(total_amount_currency, date_ref=date, currency=self.currency_id)
#                     return [(b[0], b[1], ac[1]) for b, ac in zip(to_compute, to_compute_currency)]
#             else:
#                 return [(fields.Date.to_string(date), total_balance, total_amount_currency)]

#         def _compute_diff_payment_terms_lines(self, existing_terms_lines, account, to_compute):
#             ''' Process the result of the '_compute_payment_terms' method and creates/updates corresponding invoice lines.
#             :param self:                    The current account.move record.
#             :param existing_terms_lines:    The current payment terms lines.
#             :param account:                 The account.account record returned by '_get_payment_terms_account'.
#             :param to_compute:              The list returned by '_compute_payment_terms'.
#             '''
#             # As we try to update existing lines, sort them by due date.
#             existing_terms_lines = existing_terms_lines.sorted(lambda line: line.date_maturity or today)
#             existing_terms_lines_index = 0

#             # Recompute amls: update existing line or create new one for each payment term.
#             new_terms_lines = self.env['account.move.line']
#             for date_maturity, balance, amount_currency in to_compute:
#                 if self.journal_id.company_id.currency_id.is_zero(balance) and len(to_compute) > 1:
#                     continue

#                 if existing_terms_lines_index < len(existing_terms_lines):
#                     # Update existing line.
#                     candidate = existing_terms_lines[existing_terms_lines_index]
#                     existing_terms_lines_index += 1
#                     candidate.update({
#                         'date_maturity': date_maturity,
#                         'amount_currency': -amount_currency,
#                         'debit': balance < 0.0 and -balance or 0.0,
#                         'credit': balance > 0.0 and balance or 0.0,
#                     })
#                 else:
#                     # Create new line.
#                     create_method = in_draft_mode and self.env['account.move.line'].new or self.env['account.move.line'].create
#                     candidate = create_method({
#                         'name': self.payment_reference or '',
#                         'debit': balance < 0.0 and -balance or 0.0,
#                         'credit': balance > 0.0 and balance or 0.0,
#                         'quantity': 1.0,
#                         'amount_currency': -amount_currency,
#                         'date_maturity': date_maturity,
#                         'move_id': self.id,
#                         'currency_id': self.currency_id.id,
#                         'account_id': account.id,
#                         'partner_id': self.commercial_partner_id.id,
#                         'exclude_from_invoice_tab': True,
#                         'exclude_from_third_tab': True,
#                     })
#                 new_terms_lines += candidate
#                 if in_draft_mode:
#                     candidate.update(candidate._get_fields_onchange_balance(force_computation=True))
#             return new_terms_lines

#         existing_terms_lines = self.line_ids.filtered(lambda line: line.account_id.user_type_id.type in ('receivable', 'payable'))
#         others_lines = self.line_ids.filtered(lambda line: line.account_id.user_type_id.type not in ('receivable', 'payable'))
#         company_currency_id = (self.company_id or self.env.company).currency_id
#         total_balance = sum(others_lines.mapped(lambda l: company_currency_id.round(l.balance)))
#         total_amount_currency = sum(others_lines.mapped('amount_currency'))

#         if not others_lines:
#             self.line_ids -= existing_terms_lines
#             return

#         computation_date = _get_payment_terms_computation_date(self)
#         account = _get_payment_terms_account(self, existing_terms_lines)
#         to_compute = _compute_payment_terms(self, computation_date, total_balance, total_amount_currency)
#         new_terms_lines = _compute_diff_payment_terms_lines(self, existing_terms_lines, account, to_compute)

#         # Remove old terms lines that are no longer needed.
#         self.line_ids -= existing_terms_lines - new_terms_lines

#         if new_terms_lines:
#             self.payment_reference = new_terms_lines[-1].name or ''
#             self.invoice_date_due = new_terms_lines[-1].date_maturity

# class AccountMoveLine(models.Model):
#     _inherit = 'account.move.line'

#     exclude_from_third_tab = fields.Boolean(help="Campo que permite distinguir un concepto a cuenta a terceros.", default=True)

    @api.model
    def _mx_cfdi_third_amount_to_text(self):
        """Method to transform a float amount to text words
        E.g. 100 - ONE HUNDRED
        :returns: Amount transformed to words mexican format for invoices
        :rtype: str
        """
        self.ensure_one()

        currency_name = self.currency_id.name.upper()

        # M.N. = Moneda Nacional (National Currency)
        # M.E. = Moneda Extranjera (Foreign Currency)
        currency_type = 'M.N' if currency_name == 'MXN' else 'M.E.'

        # Split integer and decimal part
        amount_total = 0
        for line in self.line_ids:
            if line.product_id.third_account:
                amount_total += line.price_subtotal

        amount_i, amount_d = divmod(amount_total, 1)
        amount_d = round(amount_d, 2)
        amount_d = int(round(amount_d * 100, 2))

        words = self.currency_id.with_context(lang=self.partner_id.lang or 'es_ES').amount_to_text(amount_i).upper()
        return '%(words)s %(amount_d)02d/100 %(currency_type)s' % {
            'words': words,
            'amount_d': amount_d,
            'currency_type': currency_type,
        }

class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

    # -------------------------------------------------------------------------
    # CFDI Generation: Invoices
    # -------------------------------------------------------------------------

    def _mx_cfdi_get_invoice_line_cfdi_values(self, invoice, line):
        cfdi_values = {'line': line}

        # ==== Amounts ====

        cfdi_values['price_unit_wo_discount'] = line.price_unit * (1 - (line.discount / 100.0))
        cfdi_values['total_wo_discount'] = invoice.currency_id.round(line.price_unit * line.quantity)
        cfdi_values['discount_amount'] = invoice.currency_id.round(cfdi_values['total_wo_discount'] - line.price_subtotal)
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

            cfdi_values['tax_details'].setdefault(tax, {
                'tax': tax,
                'base': tax_res['base'],
                'tax_type': tax.l10n_mx_tax_type,
                'tax_amount': tax.amount / 100.0,
                'tax_name': tax_name,
                'total': 0.0,
            })

            cfdi_values['tax_details'][tax]['total'] += tax_res['amount']

        cfdi_values['tax_details'] = list(cfdi_values['tax_details'].values())
        cfdi_values['tax_details_transferred'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] >= 0.0]
        cfdi_values['tax_details_withholding'] = [tax_res for tax_res in cfdi_values['tax_details'] if tax_res['tax_amount'] < 0.0]

        return cfdi_values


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

        third_amount = 0
        for line in invoice.invoice_line_ids:
            if line.product_id.third_account:
                third_amount += line.price_subtotal
        print("***************************************** third amount *******************************************")
        print(third_amount)

        # ==== Invoice Values ====

        invoice_lines = invoice.invoice_line_ids.filtered(lambda inv: not inv.display_type)

        if invoice.currency_id == invoice.company_currency_id:
            cfdi_values['currency_conversion_rate'] = None
        else:
            sign = 1 if invoice.move_type in ('out_invoice', 'out_receipt', 'in_refund') else -1
            total_amount_currency = sign * invoice.amount_total
            total_balance = invoice.amount_total_signed
            cfdi_values['currency_conversion_rate'] = total_balance / total_amount_currency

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
            if not line.product_id.third_account:
                cfdi_values['invoice_line_values'].append(self._mx_cfdi_get_invoice_line_cfdi_values(invoice, line))

        # ==== Totals ====

        cfdi_values['total_amount_untaxed_wo_discount'] = sum(vals['total_wo_discount'] for vals in cfdi_values['invoice_line_values'])
        cfdi_values['total_amount_untaxed_discount'] = sum(vals['discount_amount'] for vals in cfdi_values['invoice_line_values'])
        cfdi_values['amount_total'] = invoice.amount_total - third_amount
        cfdi_values['total_third_amount'] = third_amount

        # ==== Taxes ====

        cfdi_values['tax_details_transferred'] = {}
        cfdi_values['tax_details_withholding'] = {}
        for vals in cfdi_values['invoice_line_values']:
            print(vals)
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
                cfdi_values['tax_details_transferred'][tax_res['tax']]['base'] += tax_res['base']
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

        return cfdi_values