
from odoo import api, models, fields

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def write(self, vals):
        # OVERRIDE
        print(self.move_id)
        for move in self.move_id:
            if (move.posted_before and 'journal_id' in vals and move.journal_id.id != vals['journal_id']):
                move.write({'journal_id': self.journal_id.id})
            print(move.journal_id.name)
            #if (move.name and move.name != '/' and 'journal_id' in vals and move.journal_id.id != vals['journal_id']):
            #    move.write({'name': False})
            #print(move.name)
                #self.move_id.button_cancel()
                #self.write({'move_id': False})
        res = super().write(vals)
        return res
