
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

                uuids = '01|'
                uuid_ids = 0
                for move in self:
                    print("***************+ move *****************")
                    for ln in move.distribution_move_ids:
                        if ln.amount_to_pay > 0:
                            if uuid_ids > 0:
                                uuids += ','+str(ln.invoice_id.mx_cfdi_cfdi_uuid)
                            else:
                                uuids += str(ln.invoice_id.mx_cfdi_cfdi_uuid)
                            uuid_ids += 1
                    move.sudo().write({'mx_cfdi_origin': uuids})
                    #if move.mx_cfdi_cfdi_uuid:
                    #    print(move.mx_cfdi_cfdi_uuid)
                    #    move.mx_cfdi_origin = move._mx_cfdi_write_cfdi_origin('01', [move.mx_cfdi_cfdi_uuid])
                    #    print(move.mx_cfdi_origin)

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

                uuids = '01|'
                uuid_ids = 0
                for move in self:
                    print("***************+ move *****************")
                    for ln in move.distribution_move_ids:
                        if ln.amount_to_pay > 0:
                            if uuid_ids > 0:
                                uuids += ','+str(ln.invoice_id.mx_cfdi_cfdi_uuid)
                            else:
                                uuids += str(ln.invoice_id.mx_cfdi_cfdi_uuid)
                            uuid_ids += 1
                    move.sudo().write({'mx_cfdi_origin': uuid_ids})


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