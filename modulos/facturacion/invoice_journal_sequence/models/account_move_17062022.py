
from odoo import api, models, fields, _
from odoo.exceptions import UserError
from datetime import datetime, date, timedelta

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_post(self):

        move = super(AccountMove, self).action_post()
        print("******************** sequence *********************")
        print(move.journal_id.own_sequence)
        if move.journal_id.own_sequence:
            
            name = str(move.journal_id.prefix)+'/'+str(move.sequence_number)
            move.with_context(check_move_validity=False).write({'name': name})
            move.journal_id.write({'sequence_number': int(move.journal_id.sequence_number) + 1})
        if move.move_type:
            move.write({'mx_cfdi_post_time': datetime.now() - timedelta(hours=8)})
        
        #move.action_process_edi_web_services()
        return move

    def action_process_edi_web_services(self):
        for rec in self:
            if rec.move_type == 'entry':
                rec.write({'mx_cfdi_post_time': datetime.now() - timedelta(hours=8)})

        return super(AccountMove, self).action_process_edi_web_services()

    @api.onchange('partner_id')
    def onchange_partner_comercial_id(self):
        for inv in self:
            if inv.partner_id:
                inv.invoice_user_id = inv.partner_id.user_id.id

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    active = fields.Boolean('Archivar', default=True)
