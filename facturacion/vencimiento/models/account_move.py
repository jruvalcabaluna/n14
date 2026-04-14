
from odoo import models, fields
from datetime import datetime, date, timedelta
from pytz import timezone
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    daydiff = fields.Integer('Dias Venc.', store=False, compute="_get_daydiff")

    def _get_daydiff(self):
        print(self)
        for rec in self:
            rec.daydiff = 0
            if rec.state == 'posted':

                tz = timezone('America/Mexico_city')
                
                
                if rec.invoice_payment_term_id:
                    for term in rec.invoice_payment_term_id.line_ids:
                        print(term.days)
                        if term.days:
                            days = term.days
                        else:
                            days = 0
                    date_due = rec.invoice_date + timedelta(days=days)
                elif bool(rec.invoice_date_due):
                    date_due = rec.invoice_date_due

                daydiff = datetime.now(tz).date() - date_due
                print(rec.state)
                print(rec.amount_residual_signed)
                print(daydiff.days)
                if rec.state in ['cancel','draft']:
                    rec.daydiff = 0
                elif rec.payment_state == 'paid':
                    rec.daydiff = 0
                elif rec.amount_residual_signed == 0 and rec.state == 'posted':
                    rec.daydiff = 0
                elif daydiff.days < 0:
                    rec.daydiff = daydiff.days
                elif daydiff.days > 0:
                    rec.daydiff = daydiff.days