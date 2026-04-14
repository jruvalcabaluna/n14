
from odoo import api, models, fields, _
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    def button_draft(self):
        print("*********************** draft to process ***************")
        
        try:
            draft = super().button_draft()
            debit = 0.0
            
            if self.move_type == 'out_refund':
                for line in self.line_ids:
                    debit += round(line.debit, 2)
                elements = 0
                debit = round(debit, 2)

                for line in self.line_ids:
                    print(elements)
                    print(line.credit)
                    print(line.debit)
                    if line.credit > 0.0 and elements == 0:
                        print(self.state)
                        print(line.credit)
                        line.sudo().with_context(check_move_validity=False).write({'credit': debit})
                        print(line.credit)
                        elements += 1
                    elif line.credit > 0.0 and elements > 0:
                        print(" *********** line to unlink **********")
                        print(line)
                        line.sudo().with_context(check_move_validity=False).unlink()

                for move in self:
                    if move.mx_cfdi_cfdi_uuid:
                        move.mx_cfdi_origin = move._mx_cfdi_write_cfdi_origin('01', [move.mx_cfdi_cfdi_uuid])

        except Exception as e:
            print("******************* %s **********************"%(e))
            raise UserError(_(e))
            AccountMoveLine = self.env['account.move.line']
            excluded_move_ids = []

            if self._context.get('suspense_moves_mode'):
                excluded_move_ids = AccountMoveLine.search(AccountMoveLine._get_suspense_moves_domain() + [('move_id', 'in', self.ids)]).mapped('move_id').ids
            print("********************** excluded_move_ids *********************")
            print(excluded_move_ids)    
            for move in self:
                print("***************** Move and move line ids *********************")
                print(move)
                print(move.line_ids.mapped('full_reconcile_id.exchange_move_id'))
                if move in move.line_ids.mapped('full_reconcile_id.exchange_move_id'):
                    raise UserError(_('You cannot reset to draft an exchange difference journal entry.'))
                print("******************** move.tax_cash_basis_rec_id **************************")
                print(move.tax_cash_basis_rec_id)
                if move.tax_cash_basis_rec_id:
                    raise UserError(_('You cannot reset to draft a tax cash basis journal entry.'))
                print("********************* Move restrict_mode_hash_table and state *****************")
                print(move.restrict_mode_hash_table)
                print(move.state)
                if move.restrict_mode_hash_table and move.state == 'posted' and move.id not in excluded_move_ids:
                    raise UserError(_('You cannot modify a posted entry of this journal because it is in strict mode.'))
                # We remove all the analytics entries for this journal
                move.mapped('line_ids.analytic_line_ids').unlink()

            try:
                self.mapped('line_ids').remove_move_reconcile()
                self.write({'state': 'draft', 'is_move_sent': False})
            except:
                pass

            try:
                self.mapped('line_ids').filtered(lambda line: line.is_anglo_saxon_line).unlink()
            except:
                pass

            for move in self:
                if move.mx_cfdi_cfdi_uuid:
                    move.mx_cfdi_origin = move._mx_cfdi_write_cfdi_origin('01', [move.mx_cfdi_cfdi_uuid])
                if move.payment_id:
                    move.payment_id.mx_cfdi_force_generate_cfdi = False
                elif move.statement_line_id:
                    move.statement_line_id.mx_cfdi_force_generate_cfdi = False
                    
                if move.edi_show_cancel_button:
                    raise UserError(_(
                        "You can't edit the following journal entry %s because an electronic document has already been "
                        "sent. Please use the 'Request EDI Cancellation' button instead."
                    ) % move.display_name)


            self.edi_document_ids.write({'state': False, 'error': False})
            debit = 0.0
            
            if self.move_type == 'out_refund':
                for line in self.line_ids:
                    debit += round(line.debit, 2)
                elements = 0
                debit = round(debit, 2)

                for line in self.line_ids:
                    print(elements)
                    print(line.credit)
                    print(line.debit)
                    if line.credit > 0.0 and elements == 0:
                        print(self.state)
                        print(line.credit)
                        line.sudo().with_context(check_move_validity=False).write({'credit': debit})
                        print(line.credit)
                        elements += 1
                    elif line.credit > 0.0 and elements > 0:
                        print(" *********** line to unlink **********")
                        print(line)
                        line.sudo().with_context(check_move_validity=False).unlink()

    def _post(self, soft=True):
        # OVERRIDE
        """Post/Validate the documents.

        Posting the documents will give it a number, and check that the document is
        complete (some fields might not be required if not posted but are required
        otherwise).
        If the journal is locked with a hash table, it will be impossible to change
        some fields afterwards.

        :param soft (bool): if True, future documents are not immediately posted,
            but are set to be auto posted automatically at the set accounting date.
            Nothing will be performed on those documents before the accounting date.
        :return Model<account.move>: the documents that have been posted
        """
        for move in self:
            if move.move_type not in ['out_refund','in_refund']:
                return super(AccountMove, self)._post(soft)

        if soft:
            future_moves = self.filtered(lambda move: move.date > fields.Date.context_today(self))
            future_moves.auto_post = True
            for move in future_moves:
                msg = _('This move will be posted at the accounting date: %(date)s', date=format_date(self.env, move.date))
                move.message_post(body=msg)
            to_post = self - future_moves
        else:
            to_post = self

        # `user_has_group` won't be bypassed by `sudo()` since it doesn't change the user anymore.
        if not self.env.su and not self.env.user.has_group('account.group_account_invoice'):
            raise AccessError(_("You don't have the access rights to post an invoice."))
        for move in to_post:
            if move.state == 'posted':
                raise UserError(_('The entry %s (id %s) is already posted.') % (move.name, move.id))
            if not move.line_ids.filtered(lambda line: not line.display_type):
                raise UserError(_('You need to add a line before posting.'))
            if move.auto_post and move.date > fields.Date.context_today(self):
                date_msg = move.date.strftime(get_lang(self.env).date_format)
                raise UserError(_("This move is configured to be auto-posted on %s", date_msg))

            if not move.partner_id:
                if move.is_sale_document():
                    raise UserError(_("The field 'Customer' is required, please complete it to validate the Customer Invoice."))
                elif move.is_purchase_document():
                    raise UserError(_("The field 'Vendor' is required, please complete it to validate the Vendor Bill."))

            if move.is_invoice(include_receipts=True) and float_compare(move.amount_total, 0.0, precision_rounding=move.currency_id.rounding) < 0:
                raise UserError(_("You cannot validate an invoice with a negative total amount. You should create a credit note instead. Use the action menu to transform it into a credit note or refund."))

            # Handle case when the invoice_date is not set. In that case, the invoice_date is set at today and then,
            # lines are recomputed accordingly.
            # /!\ 'check_move_validity' must be there since the dynamic lines will be recomputed outside the 'onchange'
            # environment.
            if not move.invoice_date:
                if move.is_sale_document(include_receipts=True):
                    move.invoice_date = fields.Date.context_today(self)
                    move.with_context(check_move_validity=False)._onchange_invoice_date()
                elif move.is_purchase_document(include_receipts=True):
                    raise UserError(_("The Bill/Refund date is required to validate this document."))

            # When the accounting date is prior to the tax lock date, move it automatically to the next available date.
            # /!\ 'check_move_validity' must be there since the dynamic lines will be recomputed outside the 'onchange'
            # environment.
            if (move.company_id.tax_lock_date and move.date <= move.company_id.tax_lock_date) and (move.line_ids.tax_ids or move.line_ids.tax_tag_ids):
                move.date = move.company_id.tax_lock_date + timedelta(days=1)
                move.with_context(check_move_validity=False)._onchange_currency()

        # Create the analytic lines in batch is faster as it leads to less cache invalidation.
        to_post.mapped('line_ids').create_analytic_lines()
        to_post.write({
            'state': 'posted',
            'posted_before': True,
        })
        uuids = '01|'
        uuid_ids = 0
        for move in to_post:
            move.message_subscribe([p.id for p in [move.partner_id] if p not in move.sudo().message_partner_ids])

            # Compute 'ref' for 'out_invoice'.
            if move._auto_compute_invoice_reference():
                to_write = {
                    'payment_reference': move._get_invoice_computed_reference(),
                    'line_ids': []
                }
                for line in move.line_ids.filtered(lambda line: line.account_id.user_type_id.type in ('receivable', 'payable')):
                    to_write['line_ids'].append((1, line.id, {'name': to_write['payment_reference']}))
                move.write(to_write)

        for move in to_post:
            if move.is_sale_document() \
                    and move.journal_id.sale_activity_type_id \
                    and (move.journal_id.sale_activity_user_id or move.invoice_user_id).id not in (self.env.ref('base.user_root').id, False):
                move.activity_schedule(
                    date_deadline=min((date for date in move.line_ids.mapped('date_maturity') if date), default=move.date),
                    activity_type_id=move.journal_id.sale_activity_type_id.id,
                    summary=move.journal_id.sale_activity_note,
                    user_id=move.journal_id.sale_activity_user_id.id or move.invoice_user_id.id,
                )

        customer_count, supplier_count = defaultdict(int), defaultdict(int)
        for move in to_post:
            if move.is_sale_document():
                customer_count[move.partner_id] += 1
            elif move.is_purchase_document():
                supplier_count[move.partner_id] += 1
        for partner, count in customer_count.items():
            (partner | partner.commercial_partner_id)._increase_rank('customer_rank', count)
        for partner, count in supplier_count.items():
            (partner | partner.commercial_partner_id)._increase_rank('supplier_rank', count)

        # Trigger action for paid invoices in amount is zero
        to_post.filtered(
            lambda m: m.is_invoice(include_receipts=True) and m.currency_id.is_zero(m.amount_total)
        ).action_invoice_paid()

        # Force balance check since nothing prevents another module to create an incorrect entry.
        # This is performed at the very end to avoid flushing fields before the whole processing.
        to_post._check_balanced()
        for move in self:
            if move.move_type in ['out_refund','in_refund']:
                payment_line = self.env['account.move.line']
                line_to_reconcile = self.env['account.move.line']
                payment_line = move.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
                
                payment_line_original = payment_line
                payment_line_id = False
                print('****************** Linea original *****************+')
                #print(payment_line_original.name)
                print(payment_line_original)
                ###### Dispersión ##############
                monto_disperso = 0.0
                print('***************** Distribución **********************+')
                print(len(move.distribution_move_ids.filtered(lambda r: r.amount_to_pay > 0.0)))

                elements = 1
                for distribution in move.distribution_move_ids:
                    payment_line = payment_line_original#.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))

                    if distribution.amount_to_pay > 0.0:
                        print(payment_line)
                        line_to_reconcile = distribution.invoice_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
                        if elements > 1:
                            print("******************* payment line 264 ***********************+")
                            print(payment_line)
                            for pay in payment_line:
                                print(pay.credit)
                                print(pay.credit)
                                print(pay.name)
                                print(pay.reconciled)
                            #payment_line = payment_line.filtered(lambda r: r.credit == distribution.amount_to_pay)
                            print("************************************************ lineas a conciliar ******************")
                            print(payment_line)
                            print(payment_line.debit)
                            print(payment_line.credit)
                            print(line_to_reconcile)
                            print(line_to_reconcile.debit)
                            print(line_to_reconcile.credit)
                            print("************************** amount to pay **************************")
                            print(distribution.amount_to_pay)
                            print("************************** credit *****************************")
                            print(payment_line.credit)
                            print("*************************************************** lineas a conciliar *********************")
                        if line_to_reconcile.reconciled:
                            break

                        try:
                            print(abs(payment_line.debit) + abs(payment_line.credit))
                            if (abs(payment_line.debit) + abs(payment_line.credit)) > distribution.amount_to_pay:
                                if elements < len(move.distribution_move_ids.filtered(lambda r: r.amount_to_pay > 0)):  
                                    payment_line_id = payment_line[0].with_context(check_move_validity=False, skip_account_move_synchronization=True).copy()
                                    print('****************** Linea copiada y creada *****************+')
                                    print(payment_line_id.name)
                                    print(payment_line_id)
                        except Exception as e:
                            print(e)
                            pass
                        if bool(distribution.invoice_id.mx_cfdi_cfdi_uuid):
                            if uuid_ids > 0:
                                uuids += ','+str(distribution.invoice_id.mx_cfdi_cfdi_uuid)
                            else:
                                uuids += str(distribution.invoice_id.mx_cfdi_cfdi_uuid)
                            uuid_ids += 1
                        monto_disperso += distribution.amount_to_pay

                        if payment_line_id:
                            if payment_line_id.debit > 0.0:
                                print("*********** Inicio payment_line debit")
                                print(payment_line_id.name)
                                print(payment_line_id.move_id.name)
                                print(payment_line_id.reconciled)
                                print(payment_line.credit - distribution.amount_to_pay)
                                print(payment_line.debit - distribution.amount_to_pay)
                                print(distribution.amount_to_pay)
                                print("*********** Fin payment_line")
                                if payment_line_id.reconciled:
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': round(payment_line.debit - distribution.amount_to_pay, 2)})
                                    
                                else:
                                    payment_line_id.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': distribution.amount_to_pay, 'reconciled': False})
                                if (payment_line.debit - distribution.amount_to_pay) > 0:
                                    print('****************++ Payment line **************************')
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': round(payment_line.debit - distribution.amount_to_pay, 2)})
                                    print('Linea debit')
                                    print(payment_line.move_id.name)
                                    print(payment_line.name)
                                    print(payment_line)
                                    payment_line = payment_line_id
                                    print('Nueva linea')
                                    print(payment_line.move_id.name)
                                    print(payment_line.name)
                                    print(payment_line)
                                print(payment_line.debit)
                            if payment_line_id.credit > 0.0:
                                print(payment_line_id.name)
                                print(payment_line_id.reconciled)
                                print('****************++ Payment line antes del if**************************')
                                print('id ' + str(payment_line_id.id))
                                print("*********** Inicio payment_line credit")
                                print(payment_line_id.name)
                                print(payment_line_id.move_id.name)
                                print(payment_line_id.reconciled)
                                print(payment_line.credit - distribution.amount_to_pay)
                                print(payment_line.debit - distribution.amount_to_pay)
                                print(distribution.amount_to_pay)
                                print("*********** Fin payment_line")
                                if payment_line_id.reconciled:
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': round(payment_line.credit - distribution.amount_to_pay, 2)})
                                    
                                else:
                                    payment_line_id.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': distribution.amount_to_pay, 'reconciled': False})
                                
                                if (payment_line.credit - distribution.amount_to_pay) > 0.0:
                                    print('****************++ Payment line mayor a 0**************************')
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': round(payment_line.credit - distribution.amount_to_pay, 2)})
                                    print('Linea credit')
                                    print(payment_line.name)
                                    print(payment_line.move_id.name)
                                    print(payment_line)
                                    payment_line = payment_line_id
                                    print('Nueva linea')
                                    print(payment_line.name)
                                    print(payment_line.move_id.name)
                                    print(payment_line)
                                print(payment_line.credit)

                        if elements > 1:
                            print("************** montos despues del if credit arriba de elements: "+str(payment_line.credit)+' debit: '+str(payment_line.debit))
                            print(line_to_reconcile)
                            print(line_to_reconcile + payment_line)
                            print('a conciliar ' + str(line_to_reconcile.id) + ' ' + str(line_to_reconcile.name) + ' ' + str(line_to_reconcile.reconciled))
                            print('a conciliar ' + str(payment_line.id) + ' ' + str(payment_line.name) + ' ' + str(payment_line.reconciled))
                            print(move.move_type)
                        
                            if payment_line.reconciled:    
                                payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'reconciled':False})  
                            
                                print('a conciliar ' + str(payment_line.id) + ' ' + str(payment_line.name) + ' ' + str(payment_line.reconciled))
                                plo = []
                                for pl in payment_line_original:
                                    plo.append(pl.id)
                                if payment_line.id in plo and move.move_type == 'in_refund':
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': distribution.amount_to_pay})
                                if payment_line.id in plo and move.move_type == 'out_refund':
                                    print('******************** out refund **********************')
                                    payment_line.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': distribution.amount_to_pay})
                        #if elements > 1:
                            print("************************************************ lineas a conciliar ******************")
                            print(payment_line)
                            print(payment_line.debit)
                            print(payment_line.credit)
                            print(line_to_reconcile)
                            print(line_to_reconcile.debit)
                            print(line_to_reconcile.credit)
                            print("*************************************************** lineas a conciliar *********************")
                            print(elements)
                            #raise UserError(_('Stop'))
                        try:#filtered(lambda r: r.credit == line_to_reconcile.debit)
                            (line_to_reconcile + payment_line).reconcile()
                        except:
                            pass
                        elements += 1

                if round(monto_disperso, 2) > round(move.amount_total, 2):
                    raise UserError(_('El monto disperso no puede rebasar el monto total de la nota de credito'))
            
            if uuid_ids > 0:  
                if str(move.mx_cfdi_origin)[0:3] == '01|':
                    print(move.mx_cfdi_origin)
                    pass
                else:
                    move.write({'mx_cfdi_origin': uuids})
        
        for line in to_post.line_ids:
            print('debit: '+ str(line.debit)+'credit: '+ str(line.credit))

        if to_post.move_type in ['out_invoice','out_refund']:
            print("************************ Envio de documentos electronicos ****************************")
            edi_document_vals_list = []
            for move in to_post:
                for edi_format in move.journal_id.edi_format_ids:
                    is_edi_needed = move.is_invoice(include_receipts=False) and edi_format._is_required_for_invoice(move)

                    if is_edi_needed:
                        errors = edi_format._check_move_configuration(move)
                        if errors:
                            raise UserError(_("Invalid invoice configuration:\n\n%s") % '\n'.join(errors))

                        existing_edi_document = move.edi_document_ids.filtered(lambda x: x.edi_format_id == edi_format)
                        if existing_edi_document:
                            existing_edi_document.write({
                                'state': 'to_send',
                                'attachment_id': False,
                            })
                        else:
                            edi_document_vals_list.append({
                                'edi_format_id': edi_format.id,
                                'move_id': move.id,
                                'state': 'to_send',
                            })
            self.env['account.edi.document'].create(edi_document_vals_list)
            #to_post.edi_document_ids._process_documents_no_web_services()

        return to_post


class AccountMoveEdiWizard(models.TransientModel):
    _inherit = 'account.move.edi.wizard'
  
    def action_set_draft(self):
        ctx = self._context.copy()
        active_ids = ctx.get('active_ids')
        model = ctx.get('active_model','')
        if model=='account.move' and active_ids:
            invoices = self.env[model].browse(active_ids)
            for invoice in invoices:
                try:
                    invoice.button_draft()#write({'state': 'draft'})
                except Exception as e:
                    print(e)
                    pass
        return True