
from odoo import api, models, fields, _
from odoo.exceptions import UserError

from datetime import datetime
import pytz
import json

class PosOrder(models.Model):
    _inherit = 'pos.order'

    def action_pos_order_cancel(self):
        invoice_id = self.env['account.move'].search([('payment_reference','=',self.name)])
        if not invoice_id:
            invoice_id = self.env['account.move'].search([('ref','=',self.name)])
        if invoice_id:
            if invoice_id.invoice_payments_widget != 'false':
                #for pay in invoice_id.invoice_payments_widget:
                print(bool(invoice_id.invoice_payments_widget))
                payment_dict = json.loads(invoice_id.invoice_payments_widget)
                try:
                    if payment_dict.get('content'):
                        payment_dict = payment_dict.get('content')[0]
                        print(payment_dict)
                    print(payment_dict.get('payment_id'))
                    payment_id = self.env['account.payment'].sudo().search([('id','=',payment_dict.get('payment_id'))])
                    if payment_id:
                        payment_id.sudo().action_draft()
                        payment_id.sudo().write({'state':'cancel'})

                    if not payment_id:
                        payment_id = self.env['account.move'].sudo().search([('id','=',payment_dict.get('move_id'))])
                        payment_id.sudo().button_draft()
                        payment_id.sudo().write({'state':'cancel'})
                    print(payment_id)
                except Exception as e:
                    print(e)
                    pass
            #raise UserError(_(invoice_id.invoice_payments_widget))
            #payment_ids = self.env['account.payment'].sudo().search([()])
            #for payment in payment_ids:
            #    payment.action_draft()
            #    payment.sudo().write({'state':'cancel'})

            invoice_id.button_cancel_posted_moves()
            invoice_id.action_process_edi_web_services()
            invoice_id.sudo().write({'state': 'cancel'})

        picking_id = self.env['stock.picking'].search([('origin','=',self.name),('state','=','done')])
        if picking_id:
            picking_type_id = picking_id.picking_type_id.return_picking_type_id.id or picking_id.picking_type_id.id
            new_picking = picking_id.copy({
            'move_lines': [],
            'picking_type_id': picking_type_id,
            'state': 'draft',
            'origin': _("Return of %s", picking_id.name),
            'location_id': picking_id.location_dest_id.id,
            'location_dest_id': picking_id.location_id.id})
            new_picking.message_post_with_view('mail.message_origin_link',
                values={'self': new_picking, 'origin': picking_id},
                subtype_id=self.env.ref('mail.mt_note').id)

            for move in picking_id.move_ids_without_package:
                line_vals = {
                    'picking_id': new_picking.id,
                    'product_id': move.product_id.id,
                    'name': move.product_id.name,
                    'product_uom_qty': move.product_uom_qty,
                    'quantity_done': move.quantity_done,
                    'product_uom': move.product_uom.id,
                    'location_id': picking_id.location_dest_id.id,
                    'location_dest_id': picking_id.location_id.id,
                    }
                line_id = self.env['stock.move'].sudo().create(line_vals)

            new_picking.action_confirm()
            new_picking.action_assign()
            new_picking.button_validate()

            if self.picking_refund_count > 0: 
                picking_ids = self.env['stock.picking'].search([('origin','=',self.pos_reference),('state','=','done')])
                for picking in picking_ids:
                    dev_vals = {
                    'scheduled_date': datetime.now(),
                    'picking_type_id': picking.picking_type_id.id,
                    'location_id': picking.location_dest_id.id,
                    'location_dest_id': picking.location_id.id,
                    'origin': picking.name
                    }
                    dev_id = self.env['stock.picking'].sudo().create(dev_vals)
                    for move in picking.move_ids_without_package:
                        line_vals = {
                        'picking_id': dev_id.id,
                        'product_id': move.product_id.id,
                        'name': move.product_id.name,
                        'product_uom_qty': move.product_uom_qty,
                        'quantity_done': move.quantity_done,
                        'product_uom': move.product_uom.id,
                        'location_id': picking.location_dest_id.id,
                        'location_dest_id': picking.location_id.id,
                        }
                        line_id = self.env['stock.move'].sudo().create(line_vals)
                    dev_id.action_confirm()
                    dev_id.action_assign()
                    dev_id.button_validate()

            for payment in self.payment_ids:
                payment.sudo().unlink()

        return self.write({'state': 'cancel'})

class PosSession(models.Model):
    _inherit = 'pos.session'

    def _reconcile_account_move_lines(self, data):
        # reconcile cash receivable lines
        split_cash_statement_lines = data.get('split_cash_statement_lines')
        combine_cash_statement_lines = data.get('combine_cash_statement_lines')
        split_cash_receivable_lines = data.get('split_cash_receivable_lines')
        combine_cash_receivable_lines = data.get('combine_cash_receivable_lines')
        order_account_move_receivable_lines = data.get('order_account_move_receivable_lines')
        invoice_receivable_lines = data.get('invoice_receivable_lines')
        stock_output_lines = data.get('stock_output_lines')

        for statement in self.statement_ids:
            if not self.config_id.cash_control:
                statement.write({'balance_end_real': statement.balance_end})
            statement.button_post()
            print("**************** button post ******************")
            all_lines = (
                  split_cash_statement_lines[statement].mapped('move_id.line_ids').filtered(lambda aml: aml.account_id.internal_type == 'receivable')
                | combine_cash_statement_lines[statement].mapped('move_id.line_ids').filtered(lambda aml: aml.account_id.internal_type == 'receivable')
                | split_cash_receivable_lines[statement]
                | combine_cash_receivable_lines[statement]
            )
            accounts = all_lines.mapped('account_id')
            lines_by_account = [all_lines.filtered(lambda l: l.account_id == account) for account in accounts]
            for lines in lines_by_account:
                print("******************** reconcile lines by account before **********")
                lines.reconcile()
                print("******************** reconcile lines by account after **********")
            # We try to validate the statement after the reconciliation is done
            # because validating the statement requires each statement line to be
            # reconciled.
            # Furthermore, if the validation failed, which is caused by unreconciled
            # cash difference statement line, we just ignore that. Leaving the statement
            # not yet validated. Manual reconciliation and validation should be made
            # by the user in the accounting app.
            try:
                statement.button_validate()
            except UserError:
                pass

        # reconcile invoice receivable lines
        print(order_account_move_receivable_lines)
        for account_id in order_account_move_receivable_lines:
            print(order_account_move_receivable_lines[account_id])
            for order in order_account_move_receivable_lines[account_id]:
                if order.parent_state != 'cancel':
                    print("****************** account reconcile before ***********************")
                    try:
                        ( order_account_move_receivable_lines[account_id]
                        | invoice_receivable_lines.get(account_id, self.env['account.move.line'])
                        ).reconcile()
                    except Exception as e:
                        print(e)
                        pass
                    print("****************** account reconcile after ***********************")
        # reconcile stock output lines
        pickings = self.picking_ids.filtered(lambda p: not p.pos_order_id)
        pickings |= self.order_ids.filtered(lambda o: not o.is_invoiced).mapped('picking_ids')
        stock_moves = self.env['stock.move'].search([('picking_id', 'in', pickings.ids)])
        stock_account_move_lines = self.env['account.move'].search([('stock_move_id', 'in', stock_moves.ids)]).mapped('line_ids')
        print(stock_account_move_lines)
        for account_id in stock_output_lines:
            ( stock_output_lines[account_id].filtered(lambda aml: not aml.reconciled)
            | stock_account_move_lines.filtered(lambda aml: aml.account_id == account_id)
            ).reconcile()
            print("***************** Account id lint 66 **************************")
            print(account_id)
        return data
    