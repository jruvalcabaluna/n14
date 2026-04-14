
from odoo import api, fields, models

class AccountMove(models.Model):
    _inherit = 'account.move'

    def write(self, vals):
        for move in self:
            if (move.posted_before and 'journal_id' in vals and move.journal_id.id != vals['journal_id']):
                move.write({'posted_before': False})
            print(move.posted_before)
            if (move.name and move.name != '/' and 'journal_id' in vals and move.journal_id.id != vals['journal_id']):
                move.write({'name': False})
            print(move.name)

        return super().write(vals)