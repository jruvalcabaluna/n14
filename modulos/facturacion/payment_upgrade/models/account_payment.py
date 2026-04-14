
import base64

from odoo import api, models, fields, _
from odoo.exceptions import UserError

class AccountPayment(models.Model):
    _inherit = 'account.payment'


    def action_payment_sent(self):
        """ Open a window to compose an email, with the edi invoice template
            message loaded by default
        """
        self.ensure_one()
        template = self.env.ref('account.mail_template_data_payment_receipt', raise_if_not_found=False)
        lang = False
        
        if template:
            lang = template._render_lang(self.ids)[self.id]
        if not lang:
            lang = get_lang(self.env).code
        compose_form = self.env.ref('mail.email_compose_message_wizard_form', False)
            
        att = self.env['ir.attachment']
        adjuntos = []
        adj = att.search([(
            'res_model', '=', 'account.move'), ('res_id', '=', self.move_id.id), ('mimetype','=','text/plain')], order="id desc", limit=1)
        
        if not adj:
            adj = att.search([(
            'res_model', '=', 'account.move'), ('res_id', '=', self.move_id.id), ('mimetype','=','application/xml')], order="id desc", limit=1)
         
        if not adj:   
            adj = att.search([(
            'res_model', '=', 'account.payment'), ('res_id', '=', self.id), ('mimetype','=','application/xml')], order="id desc", limit=1)

        for ad in adj: 
            adjuntos.append(ad.id)

        pdf_adj = att.search([(
            'res_model', '=', 'account.move'), ('res_id', '=', self.move_id.id), ('mimetype','=','application/pdf')], order="id desc", limit=1)

        if not pdf_adj:
            pdf_adj = []
            pdf = self.env.ref('account.action_report_payment_receipt')._render_qweb_pdf(self.ids)
            fdata = base64.b64encode(pdf[0])
                #print"****************** string ****************** ", res['cfdi_xml']
            data_attach = {
                    'name': self.name+'.pdf',
                    'datas': fdata,
                    #'datas_fname': self.name+'.pdf',
                    'description': 'Complemento de pago',
                    'res_model': 'account.move',
                    'res_id': self.move_id.id,
                    'type': 'binary',
                }
            attach = att.create(data_attach)
            pdf_adj.append(attach)

        for ad in pdf_adj: 
            adjuntos.append(ad.id)

        partner_ids = [self.partner_id.id]

        ctx = dict(
            default_model='account.payment',
            default_partner_ids = partner_ids,
            default_subject='Envio de complemento',
            default_res_id=self.id,
            default_body = 'Buen dia, me es un placer saludarle y enviarle sus documentos del complemento de pago',
            default_use_template=bool(template),
            default_template_id=template and template.id or False,
            default_attachment_ids= adjuntos,
            default_composition_mode='comment',
            mark_invoice_as_sent=True,
        )
            #
            #custom_layout="account.mail_template_data_notification_email_account_invoice"

        return {
            'name': _('Envio de complemento'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form.id, 'form')],
            'view_id': compose_form.id,
            'target': 'new',
            'context': ctx,
        }
