
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime, timedelta
from odoo.tools import float_compare, date_utils, email_split, email_re
from collections import defaultdict

class AccountMove(models.Model):
    _inherit = 'account.move'

    residual_amount = fields.Float(string="Saldo", readonly=True)

    @api.onchange('invoice_line_ids')
    def onchange_inv_lines(self):
        print('************************** Amount total ***********************')
        self.residual_amount = self.amount_total

    @api.onchange('amount_total')
    def onchange_amount_multi(self):
        print('************************** Amount total ***********************')
        self.residual_amount = self.amount_total

    @api.onchange('distribution_move_ids')
    def onchange_distribution(self):
        self.residual_amount = self.amount_total
        for line in self.distribution_move_ids:
            print('********** Line dist ************')
            print(line)
            if line.amount_to_pay > 0:
                print('********** Line amount to pay ************')
                print(line.amount_to_pay)
                self.residual_amount -= line.amount_to_pay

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
        invoice_ids = self.env['account.move'].search(domain, order='invoice_date_due')
        print(invoice_ids)
        for inv in invoice_ids:
            invoices.append({
                'partner_id': inv.partner_id.id,
                'date_invoice': inv.invoice_date,
                'due_date_invoice': inv.invoice_date_due,
                'ref': inv.ref,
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
                