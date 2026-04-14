
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime, timedelta
from odoo.tools import float_compare, date_utils, email_split, email_re
from collections import defaultdict
from pytz import timezone

class AccountMove(models.Model):
    _inherit = 'account.move'

    distribution_move_ids = fields.One2many('move.distribution.line', 'nc_id', string='Facturas')

    @api.onchange('partner_id')
    def onchange_payment_partner_id(self):
        if self.partner_id:
            self.get_partner_invoices()

    def button_draft(self):
        print("*********************** draft to process ***************")
        try:
            draft = super().button_draft()
        except Exception as e:
            print("******************* %s **********************"%(e))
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
            
        #print("******************** draft processed **************")
        #print(draft)
        #return draft


    def get_partner_invoices(self):
        invoices = []
        res = ()
        self.distribution_move_ids = []
        for move in self:
            if move.move_type not in ['out_refund', 'in_refund']:
                return True

            if move.move_type == 'out_refund':
                #res = {'invoice': 'out_invoice'}#, 'bills': 'in_invoice', 'credit_note': 'in_refund', 'debit_note': 'out_refund'}
                res = ('move_type', '=', 'out_invoice')
        
            elif move.move_type == 'in_refund':
                #res = {'invoice': 'in_invoice'}
                res = ('move_type', '=', 'in_invoice')
        print(move.move_type)
        domain = [res, ('state', '=', 'posted'), ('amount_residual', '>', 0), ('partner_id', '=', self.partner_id.id)]
        print(domain)
        #domain = [('type', '=', res[self.invoice_type]), ('state', '=', 'open'), ('partner_id', '=', self.partner_id.id)]
        invoice_ids = self.env['account.move'].search(domain, order="invoice_date_due")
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
                'nc_id': self.id,
            })
        print(len(invoices))
        self.distribution_move_ids = [(0, 0, inv) for inv in invoices]  
        if len(invoices) < 1:
            self.distribution_move_ids = []
            for line in self.distribution_move_ids:
                line.sudo().unlink()
            print(self.distribution_move_ids)
        return True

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
        if to_post.edi_state == 'to_send' and to_post.move_type == 'out_refund':
            if not to_post.mx_cfdi_cfdi_uuid:
                to_post.edi_document_ids._process_documents_no_web_services()

        return to_post

    @api.model
    def _mx_cfdi_read_cfdi_origin(self, cfdi_origin):
        splitted = cfdi_origin.split('|')
        print("****************** splitted *********************")
        print(splitted)
        if len(splitted) != 2:
            return False

        try:
            code = int(splitted[0])
        except ValueError:
            return False

        if code < 1 or code > 7:
            return False
        print(splitted[0], [uuid.strip() for uuid in splitted[1].split(',')])
        return splitted[0], [uuid.strip() for uuid in splitted[1].split(',')]
    # def register_payment(self, payment_line, writeoff_acc_id=False, writeoff_journal_id=False):
    #     """ Reconcile payable/receivable lines from the invoice with payment_line """
    #     line_to_reconcile = self.env['account.move.line']
    #     for inv in self:
    #         line_to_reconcile += inv.move_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
        
    #     return (line_to_reconcile + payment_line).reconcile(writeoff_acc_id, writeoff_journal_id)



class AccountEdiFormat(models.Model):
    _inherit = 'account.edi.format'

    def _check_move_configuration(self, move):
        """ Checks the move and relevant records for potential error (missing data, etc).

        :param invoice: The move to check.
        :returns:       A list of error messages.
        """
        # TO OVERRIDE
        return []
        
    def _mx_cfdi_get_common_cfdi_values(self, move):
        ''' Generic values to generate a cfdi for a journal entry.
        :param move:    The account.move record to which generate the CFDI.
        :return:        A python dictionary.
        '''

        def _format_string_cfdi(text, size=100):
            """Replace from text received the characters that are not found in the
            regex. This regex is taken from SAT documentation
            https://goo.gl/C9sKH6
            text: Text to remove extra characters
            size: Cut the string in size len
            Ex. 'Product ABC (small size)' - 'Product ABC small size'"""
            if not text:
                return None
            text = text.replace('|', ' ')
            return text.strip()[:size]

        def _format_float_cfdi(amount, precision):
            if amount is None or amount is False:
                return None
            return '%.*f' % (precision, amount)

        company = move.company_id
        certificate = company.mx_cfdi_certificate_ids.sudo().get_valid_certificate()
        currency_precision = move.currency_id.mx_cfdi_decimal_places

        customer = move.partner_id if move.partner_id.type == 'invoice' else move.partner_id.commercial_partner_id
        supplier = move.company_id.partner_id.commercial_partner_id

        #if not customer:
        customer_rfc = False
        #if customer.country_id and customer.country_id.code != 'MX':
        #    customer_rfc = 'XEXX010101000'
        if customer.vat:
            customer_rfc = customer.vat.strip()
        #elif customer.country_id.code in (False, 'MX'):
        #    customer_rfc = 'XAXX010101000'
        #else:
        #    customer_rfc = 'XEXX010101000'

        if move.mx_cfdi_origin:
            origin_type, origin_uuids = move._mx_cfdi_read_cfdi_origin(move.mx_cfdi_origin)
        else:
            origin_type = None
            origin_uuids = []
        print("******************** Move post time **************************")
        print(move.mx_cfdi_post_time)
        partner = move.company_id.partner_id.commercial_partner_id
            # northwest area
        if partner.state_id.code == 'BCN':
            tz = timezone('America/Tijuana')
            # Southeast area
        elif partner.state_id.code == 'ROO':
            tz = timezone('America/Cancun')
            # Pacific area
        elif partner.state_id.code in ('BCS', 'CHH', 'SIN', 'NAY'):
            tz = timezone('America/Chihuahua')
            # Sonora
        elif partner.state_id.code in ('SON',):
            tz = timezone('America/Hermosillo')
            # By default, takes the central area timezone
        else:
            tz = timezone('America/Mexico_City')

        post_time = datetime.now(tz).replace(microsecond = 0)# - timedelta(hours=6)
        #if bool(move.mx_cfdi_post_time):
        #    post_time = move.mx_cfdi_post_time
        #print(post_time)
        return {
            **self._mx_cfdi_get_serie_and_folio(move),
            'certificate': certificate,
            'certificate_number': certificate.serial_number,
            'certificate_key': certificate.sudo().get_data()[0],
            'record': move,
            'cfdi_date': post_time.strftime('%Y-%m-%dT%H:%M:%S'),#
            'supplier': supplier,
            'customer': customer,
            'customer_rfc': customer_rfc,
            'issued_address': move._get_mx_cfdi_issued_address(),
            'currency_precision': currency_precision,
            'origin_type': origin_type,
            'origin_uuids': origin_uuids,
            'format_string': _format_string_cfdi,
            'format_float': _format_float_cfdi,
        }
