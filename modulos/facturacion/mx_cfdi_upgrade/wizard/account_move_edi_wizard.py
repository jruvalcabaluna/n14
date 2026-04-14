
from odoo import api, models, fields
from odoo.exceptions import UserError

class AccountMoveEdiWizard(models.TransientModel):
    _name = 'account.move.edi.wizard'
    _description = 'Account move edi wizard'

    def action_process_edi_web_services(self):
        ctx = self._context.copy()
        active_ids = ctx.get('active_ids')
        model = ctx.get('active_model','')
        if model=='account.move' and active_ids:
            invoices = self.env[model].browse(active_ids)
            for invoice in invoices:
                try:
                    invoice.edi_document_ids.filtered(lambda d: d.state in ('to_send', 'to_cancel'))._process_documents_web_services()
                except:
                    pass
        return True

    def action_cancel_edi_web_services(self):
        ctx = self._context.copy()
        active_ids = ctx.get('active_ids')
        model = ctx.get('active_model','')
        if model=='account.move' and active_ids:
            invoices = self.env[model].browse(active_ids)
            for invoice in invoices:
                try:
                    invoice.button_cancel_posted_moves()
                except:
                    pass
        return True

    def action_set_draft(self):
        ctx = self._context.copy()
        active_ids = ctx.get('active_ids')
        model = ctx.get('active_model','')
        if model=='account.move' and active_ids:
            invoices = self.env[model].browse(active_ids)
            for invoice in invoices:
                try:
                    invoice.write({'state': 'draft'})
                except:
                    pass
        return True