
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_user(self):
        for rec in self:
            rec.actual_uid = self.env.uid

    actual_uid = fields.Many2one('res.users', compute="_get_user")
    # funeral_home = fields.Char('Funeral home or Individual saller')
    # cementery_name = fields.Char('Cementery name')
    # decease_person_name1 = fields.Char("Deasece person's name #1")
    # decease_person_name2 = fields.Char("Deasece person's name #2")
    # have_design = fields.Boolean('Tiene diseño?', default=False)

    def action_confirm(self):
        #if not self.have_design:
        #    raise UserError(_('¡To confirm the order, you have to add the desing of the headstone first!'))
        for line in self.order_line:
            print(line.qty_available_today)
            if line.qty_available_today - line.product_uom_qty <= 0.0:
                if self.actual_uid.id in [1,2,6]:
                    pass
                else:
                    raise UserError(_('You cant confirm this sale, you plan to sell %s and your avaiable stock is %s'%(line.product_uom_qty,line.qty_available_today)))

        
        confirm = super(SaleOrder, self).action_confirm()
        # try:
        #     if self.mrp_production_count > 0:
        #         self.ensure_one()
        #         mrp_production_ids = self.procurement_group_id.stock_move_ids.created_production_id.procurement_group_id.mrp_production_ids.ids
        #         print(mrp_production_ids)
        #         for mrp in self.env['mrp.production'].browse(mrp_production_ids):
        #             for sline in self.order_line:
        #                 print(sline.product_id.id)
        #                 if mrp.product_id.id == sline.product_id.id:
        #                     print(mrp.product_id.id)
        #                     mrp.write({'headstone_design_id': sline.headstone_design_id.id,})
        # except Exception as e:
        #     print(e)
        #     pass
        for line in self.order_line:
            bom_id = self.env['mrp.bom'].sudo().search([], limit=1)
            mrp_id = self.env['mrp.production'].sudo().create({
                'partner_id': self.partner_id.id,
                'product_id': line.product_id.id,
                'product_id2': line.product_id.id, 
                'product_uom_id': line.product_uom.id,
                'product_qty': line.product_uom_qty,
                'bom_id': bom_id.id,
                'origin': self.name,
                })
            mrp_id._create_workorder()
            mrp_id.sudo().write({'state':'draft'})
            break

        return confirm

# class SaleOrderLine(models.Model):
#     _inherit = 'sale.order.line'

#     headstone_design_id = fields.Many2one('stone.design','Diseño')
#     have_design = fields.Boolean('Tiene diseño?', default=False)
#     #stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
#     #size_type = fields.Selection(related="stone_size.type")
#     #other_size = fields.Char('Other size')
#     #stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
#     #color_type = fields.Selection(related="stone_color.type")
#     #other_color = fields.Char('Other color')
#     #stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
#     #cut_type = fields.Selection(related="stone_cut.type")
#     #other_cut = fields.Char('Other cut')
#     #photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
#     #photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])

#     def add_design(self):
        
#         self.ensure_one()
#         wiz = self.env['stone.design.wizard'].create({'sale_line_id': self.id})
#         view = self.env.ref('new_century_headstones.stone_design_form_view_wizard')
#         print(wiz)
#         print(view.name)

#         return {
#             'name': _('Headstone design'),
#             'type': 'ir.actions.act_window',
#             'view_type': 'form',
#             'view_mode': 'form',
#             'res_model': 'stone.design.wizard',
#             'views': [(view.id, 'form')],
#             'view_id': view.id,
#             'target': 'new',
#             'res_id': wiz.id,
#             'context': self.env.context,
#         }


# class StockMove(models.Model):
#     _inherit = 'stock.move'

#     headstone_design_id = fields.Many2one('stone.design','Diseño') 
#     #stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
#     #size_type = fields.Char(related="stone_size.name")
#     #other_size = fields.Char('Other size')
#     #stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
#     #color_type = fields.Char(related="stone_color.name")
#     #other_color = fields.Char('Other color')
#     #stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
#     #cut_type = fields.Char(related="stone_cut.name")
#     #other_cut = fields.Char('Other cut')
#     #photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
#     #photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])   

# class StoneDesign(models.Model):
#     _name = 'stone.design'
#     _description = 'Diseño de la lapida'

#     sale_line_id = fields.Many2one('sale.order.line','Linea de pedido')
#     stock_move_id = fields.Many2one('stock.move','Linea de movimiento de stock')
#     code = fields.Char('Code')
#     name = fields.Char('Name')
#     funeral_home = fields.Char('Funeral home or Individual saller')
#     cementery_name = fields.Char('Cementery name')
#     decease_person_name1 = fields.Char("Deasece person's name #1")
#     decease_person_name2 = fields.Char("Deasece person's name #2")
#     stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
#     size_type = fields.Char(related="stone_size.name")
#     other_size = fields.Char('Other size')
#     stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
#     color_type = fields.Char(related="stone_color.name")
#     other_color = fields.Char('Other color')
#     stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
#     cut_type = fields.Char(related="stone_cut.name")
#     other_cut = fields.Char('Other cut')
#     photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
#     photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])   

# class StoneDesign(models.TransientModel):
#     _name = 'stone.design.wizard'
#     _description = 'Diseño de la lapida'

#     sale_line_id = fields.Many2one('sale.order.line','Linea de pedido')
#     stock_move_id = fields.Many2one('stock.move','Linea de movimiento de stock')
#     code = fields.Char('Code')
#     name = fields.Char('Name')
#     funeral_home = fields.Char('Funeral home or Individual saller')
#     cementery_name = fields.Char('Cementery name')
#     decease_person_name1 = fields.Char("Deasece person's name #1")
#     decease_person_name2 = fields.Char("Deasece person's name #2")
#     stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
#     size_type = fields.Char(related="stone_size.name")
#     other_size = fields.Char('Other size')
#     stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
#     color_type = fields.Char(related="stone_color.name")
#     other_color = fields.Char('Other color')
#     stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
#     cut_type = fields.Char(related="stone_cut.name")
#     other_cut = fields.Char('Other cut')
#     photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
#     photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])  

#     def confirm(self):
#         print(self.sale_line_id.id)
#         print(self.funeral_home)
#         print(self.cementery_name)
#         print(self.decease_person_name1)
#         print(self.decease_person_name2)
#         print(self.stone_size)
#         print(self.stone_color)
#         print(self.stone_cut)
#         print(self.photo_type1)
#         print(self.photo_type2)
#         haedstone_id = self.env['stone.design'].create({
#             'sale_line_id': self.sale_line_id.id,
#             'funeral_home': self.funeral_home,
#             'cementery_name': self.cementery_name,
#             'decease_person_name1': self.decease_person_name1,
#             'decease_person_name2': self.decease_person_name2,
#             'stone_size': self.stone_size.id,
#             'stone_color': self.stone_color.id,
#             'stone_cut': self.stone_cut.id,
#             'photo_type1': self.photo_type1.id,
#             'photo_type2': self.photo_type2.id,
#             })
#         print(haedstone_id)
#         haedstone_id.write({
#             'name': 'Design ' + str(haedstone_id.id) + ' ' + str(self.sale_line_id.order_id.name)})
#         line_id = self.sale_line_id.write({'headstone_design_id': haedstone_id.id, 'have_design': True})
#         order_id = self.sale_line_id.order_id.write({'have_design': True})
#         print(line_id)
#         return True

# class StoneAttributes(models.Model):
#     _name = 'stone.attributes'
#     _description = 'Atributos de la lapida'

#     name = fields.Char('Name')
#     attrib = fields.Char('Attribute')
#     type = fields.Selection(
#         [('size','Size'),
#         ('color','Color'),
#         ('cut','Cut'),
#         ('photo','Photo'),])
#     up = fields.Float('Up')
#     right = fields.Float('Right')
#     finish = fields.Float('Finish')

#     # def _get_name(self):
#     #     """ Utility method to allow name_get to be overrided without re-browse the partner """
#     #     att = self
#     #     name = str(att.attrib) or ''
#     #     if bool(att.up):
#     #         name += ' ' + str(att.up)
#     #     if bool(att.right):
#     #         name += ' ' + str(att.right)
#     #     if bool(att.up):
#     #         name += ' ' + str(att.up)

#     #     return name

#     # def name_get(self):
#     #     res = []
#     #     for att in self:
#     #         name = att._get_name()
#     #         res.append((att.id, name))
#     #     return res

#     @api.onchange('attrib')
#     def onchange_attrib(self):
#         self.name = str(self.attrib)

#     @api.onchange('up')
#     def onchange_up(self):
#         if bool(self.attrib):
#             self.name += ' ' + str(self.up) + ' "'
#         else:
#             self.name = str(self.up) + ' "'

#     @api.onchange('right')
#     def onchange_right(self):
#         self.name += ' ' + str(self.right) + ' "'

#     @api.onchange('finish')
#     def onchange_finish(self):
#         self.name += ' ' + str(self.finish) + ' "'