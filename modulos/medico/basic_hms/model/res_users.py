
from odoo import api, fields, models

class ResUsers(models.Model):
    _inherit = 'res.users'

    @api.onchange('name')
    def onchange_segurity_name(self):
        print(self)
        ctx = self._context.copy()
        if ctx.get('uid'):
            user = self.env['res.users'].sudo().search([('id','=',ctx.get('uid'))])
            if user:
                self.name = user.name
                self.login = user.login
        print(self.login)
        print(self._context)

    @api.onchange('state')
    def onchange_state_hms(self):
        if self.active:
            self.partner_id.write({'conectado': True})


    @api.model_create_multi
    def create(self, vals_list):
        users = super(ResUsers, self).create(vals_list)
        # Auto-subscribe to channels
        return users