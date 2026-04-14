
from odoo import api, fields, models, tools, _
from odoo.exceptions import ValidationError, UserError
from odoo.tools.float_utils import float_repr

import base64
import requests

from lxml import etree
from lxml.objectify import fromstring
from pytz import timezone
from datetime import datetime, timedelta
from dateutil.relativedelta import relativedelta
from odoo.tools.misc import get_lang

class Certificate(models.Model):
    _inherit = 'mx_cfdi.certificate'

    def hello(self):
        return True

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_get_valid_certificate_date(self):
        certificate_id = self.env['mx_cfdi.certificate'].sudo().search([], order='id desc', limit=1)
        print(certificate_id)
        if certificate_id:
            certificate_end_date = certificate_id.date_end
            print(certificate_end_date)
            print(datetime.now() + timedelta(days=30))
            if True:#certificate_end_date <= datetime.now() + timedelta(days=30):
                template = self.env.ref('mx_cfdi_certificate_alert.certificate_alert', raise_if_not_found=False)
                lang = False
                #att = self.env['ir.attachment']
                #adjuntos = []
                print(template)
                try:
                    if template:
                        lang = template._render_lang(self.ids)[self.id]
                except:
                    pass

                if not lang:
                    lang = get_lang(self.env).code
                compose_form = self.env.ref('mail.email_compose_message_wizard_form', raise_if_not_found=False)

                #adj = att.search([(
                #    'res_model', '=', 'mrp.production'), ('res_id', '=', self.ids[0])])
         
                #for ad in adj: 
                #    adjuntos.append(ad.id)

                #adj = att.search([(
                #    'res_model', '=', False), ('name', '=', 'Thank you card.docx')], order="id", limit=1)

                #for ad in adj: 
                #    adjuntos.append(ad.id)
                #print("************ adjuntos **********")
                #print(adjuntos)
                move_id = self.env['account.move'].search([], order='id', limit=1)
                ctx = dict(
                    default_model='account.move',#'mx_cfdi.certificate',
                    default_res_id=move_id.id,
                    default_reply_to= 'jruvalcaba.luna@hotmail.com',#,'gaby.aguirre@nubuserp.com',#self.customer_email,
                    default_email_to= 'jruvalcaba.luna@hotmail.com',#,'gaby.aguirre@nubuserp.com',#self.customer_email,
                    # For the sake of consistency we need a default_res_model if
                    # default_res_id is set. Not renaming default_model as it can
                    # create many side-effects.
                    default_res_model='account.move',#'mx_cfdi.certificate',
                    default_attachment_ids= False,#adjuntos,
                    default_use_template=bool(template),
                    default_template_id=template and template.id or False,
                    default_composition_mode='comment',
                    mark_invoice_as_sent=True,
                    #model_description=self.with_context(lang=lang).type_name,
                    force_email=True
                )

                contador_id = self.env['res.partner'].search([('email','=','arivas@nubuserp.com')])
                if not contador_id:
                    contador_id = self.env['res.partner'].sudo().create(
                        {'email':'arivas@nubuserp.com',
                        'name':'Alfonso rivas'})
                print(contador_id)
                admin_id = self.env['res.partner'].search([('email','=','gaby.aguirre@nubuserp.com')])
                if not admin_id:
                    admin_id = self.env['res.partner'].sudo().create(
                        {'email':'gaby.aguirre@nubuserp.com',
                        'name':'Gabriela Aguirre'})
                print(admin_id)
                sistemas_id = self.env['res.partner'].search([('email','=','jruvalcaba@nubuserp.com')])
                if not sistemas_id:
                    sistemas_id = self.env['res.partner'].sudo().create(
                        {'email':'jruvalcaba@nubuserp.com',
                        'name':'Jose Ruvalcaba'})
                print(sistemas_id)
                #partner = self.env['res.partner'].search([('name','=','Pepe')])

                #partner = user.partner_id#self.env['res.partner'].search([('name','=','Usuario base')])
                #partner.sudo().write({'email': self.customer_email})
                partners = []
                partners.append(contador_id.id)
                partners.append(admin_id.id)
                partners.append(sistemas_id.id)

                message = {
                    'partner_ids': partners,
                    'body': 'El certificado %s esta proximo a caducar o se encuentra caducado, fecha de caducidad %s'%(certificate_id.serial_number, str(certificate_id.date_end))
                }

                mail = self.env['mail.compose.message'].with_context(ctx).create(message)
                print("************* mail **************")
                print(mail)
                #raise UserError(_(mail.body))
                send = mail.sudo().send_mail()
                print(send)
                #print(self.acs_webcam_url)
                #webbrowser.open_new_tab(self.acs_webcam_url)

        #return True#self.write({'state': 'done'})

                #raise UserError(_(certificate_end_date))