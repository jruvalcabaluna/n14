from odoo import api, fields, models, _
from odoo.exceptions import UserError

class MailMessage(models.Model):
    _inherit = 'mail.message'

    partner_id = fields.Many2one('res.partner', string="Contacto")
    user_id = fields.Many2one('res.users', string="Contacto")

class MailChannel(models.Model):
    _inherit = 'mail.channel'

    partner_id = fields.Many2one('res.partner', string="Contacto")
    user_id = fields.Many2one('res.users', string="Contacto")

class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    @api.returns('mail.message', lambda value: value.id)
    def message_post(self, **kwargs):

        message = super(MailThread, self).message_post(**kwargs)
        print(message.model)
        model = str(message.model)
        res_id = message.res_id
        obj = False
        if message.model:
            if message.res_id:
                obj = self.env[model].search([('id','=',res_id)])
                print(obj)
        print(message)
        if obj:
            try:
                if obj.partner_id:
                    message.write({'partner_id':obj.partner_id.id, 'user_id':self._uid})
                else:
                    message.write({'user_id':self._uid})
                    print(message)
            except:
                pass
                
        return message
