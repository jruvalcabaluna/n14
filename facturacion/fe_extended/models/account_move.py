
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    def write(self, vals):
        return super(AccountMove, self).write(vals)

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    sat_code = fields.Many2one('product.unspsc.code', string='Codigo SAT', store=True)
    sat_udm = fields.Many2one('product.unspsc.code', string='UdM SAT', store=True)

    @api.onchange('product_id')
    def onchange_product_sat(self):
        for rec in self:
            rec.sat_code = rec.product_id.unspsc_code_id.id

    @api.onchange('product_uom_id')
    def onchange_product_udm(self):
        for rec in self:
            if bool(rec.product_uom_id.unspsc_code_id):
                rec.sat_udm = rec.product_uom_id.unspsc_code_id.id

    def write(self, vals):
        vals.update({
            'sat_code': self.sat_code.id,
            'sat_udm': self.sat_udm.id,
            })
        return super(AccountMoveLine, self).write(vals)

    #@api.onchange('sat_code')
    #def onchange_sat_code(self):
        #if not self.product_id:
        #    raise UserError(_('¡Atención!\nNo se ha establecido ningun producto, establesca un producto primero y despues establesca la clave del sat a facturar!'))
        
    #    for rec in self:
    #        if rec.product_id:
    #            if not rec.product_id.unspsc_code_id:
    #                rec.product_id.unspsc_code_id = rec.sat_code.id

    #@api.onchange('sat_udm')
    #def onchange_sat_udm(self):
        #if not self.product_id:
        #    raise UserError(_('¡Atención!\nNo se ha establecido ningun producto, establesca un producto primero y despues establesca la clave del sat a facturar!'))
        
        #if not self.product_uom_id:
        #    raise UserError(_('¡Atención!\nNo se ha establecido ninguna unidad de medida, establesca una unidad primero y despues establesca la clave udm sat a facturar!'))
  
    #    for rec in self:
    #        if rec.product_uom_id:
    #            if not rec.product_uom_id.unspsc_code_id:
    #                rec.product_uom_id.unspsc_code_id = rec.sat_udm.id