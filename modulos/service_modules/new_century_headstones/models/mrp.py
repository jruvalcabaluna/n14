
from odoo import api, fields, models, _
from odoo.exceptions import UserError
from datetime import date, datetime as dt
import datetime
import webbrowser
from odoo.tools.misc import get_lang

class MrpProduction(models.Model):
    _inherit = ['mrp.production','portal.mixin', 'mail.thread', 'mail.activity.mixin']
    _name = 'mrp.production'

    def _get_user(self):
        for rec in self:
            rec.actual_uid = self.env.uid

    active = fields.Boolean('Active/Deactive', default=True)
    partner_id = fields.Many2one('res.partner', 'Customer name', tracking=True)
    code = fields.Char('Code', tracking=True)
    name = fields.Char('Name', tracking=True)
    funeral_home = fields.Char('Funeral home or Individual saller', tracking=True)
    cementery_name = fields.Char('Cementery name', tracking=True)
    decease_person_name1 = fields.Char("Deasece person's name #1", tracking=True)
    decease_person_name2 = fields.Char("Deasece person's name #2", tracking=True)
    stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')], tracking=True)
    size_type = fields.Char(related="stone_size.name", tracking=True)
    other_size = fields.Char('Other size', tracking=True)
    stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')], tracking=True)
    color_type = fields.Char(related="stone_color.name", tracking=True)
    other_color = fields.Char('Other color', tracking=True)
    stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')], tracking=True)
    cut_type = fields.Char(related="stone_cut.name", tracking=True)
    other_cut = fields.Char('Other cut', tracking=True)
    photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')], tracking=True)
    photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')], tracking=True)   
    wide = fields.Float('Wide', tracking=True)
    lon = fields.Float('Long', tracking=True)
    thick = fields.Float('Thick', tracking=True)
    profile = fields.Char('Profile', tracking=True)
    use_files = fields.Char('Use files', tracking=True)
    sale_type = fields.Selection([
        ('i','Internet sale'),
        ('d','Direct sale')], string="Sale type", tracking=True)
    engraving_type = fields.Selection([
        ('te','Traditional engraving'), 
        ('le','Laser Engraving'), 
        ('tle','Traditional & Laser')], string="Engraving type", tracking=True)
    isale_order = fields.Char('Internet order #', tracking=True)
    headstone_design_id = fields.Many2one('stone.design','Design', tracking=True) 
    have_design = fields.Boolean('Diseño', tracking=True)
    product_id2 = fields.Many2one(
        'product.product', 'Product',
        domain="""[
            ('type', 'in', ['product', 'consu']),
            '|',
                ('company_id', '=', False),
                ('company_id', '=', company_id)
        ]
        """,
        required=False, check_company=True,
        states={'draft': [('readonly', False)]}, tracking=True)
    planned_date = fields.Date('Planned date', tracking=True) 
    customer_email = fields.Char('Customer email', tracking=True)
    invoice_user_id = fields.Many2one('res.users', copy=False,
        string='Salesperson',
        default=lambda self: self.env.user, tracking=True)
    type_name = fields.Char('Type Name', tracking=True)
    actual_uid = fields.Many2one('res.users', compute="_get_user")
    product_ant =  fields.Char()

    ################### 17-11-2021 ##################
    use_negative = fields.Boolean('Use product without stock')
    product_id3 = fields.Many2one(
        'product.product', 'Product',
        domain="""[
            ('type', 'in', ['product', 'consu']),
            '|',
                ('company_id', '=', False),
                ('company_id', '=', company_id)
        ]
        """,
        required=False, check_company=True,
        states={'draft': [('readonly', False)]}, tracking=True)

    @api.onchange('product_id3')
    def onchange_negative(self):
        if self.product_id3:
            self.product_id2 = self.product_id3.id

    def action_mrp_sent(self):
        """ Open a window to compose an email, with the edi invoice template
            message loaded by default
        """
        self.ensure_one()
        template = self.env.ref('new_century_headstones.email_template_new_century_headstones', raise_if_not_found=False)
        lang = False
        print(template)
        if template:
            lang = template._render_lang(self.ids)[self.id]
        if not lang:
            lang = get_lang(self.env).code
        compose_form = self.env.ref('mail.email_compose_message_wizard_form', raise_if_not_found=False)
        print(compose_form)
        ctx = dict(
            default_model='mrp.production',
            default_res_id=self.id,
            default_email_to= self.customer_email,
            # For the sake of consistency we need a default_res_model if
            # default_res_id is set. Not renaming default_model as it can
            # create many side-effects.
            default_res_model='mrp.production',
            default_use_template=bool(template),
            default_template_id=template and template.id or False,
            default_composition_mode='comment',
            mark_invoice_as_sent=True,
            custom_layout="mail.mail_notification_paynow",
            model_description=self.with_context(lang=lang).type_name,
            force_email=True
        )
        print("******************** ctx ******************")
        print(ctx)
        return {
            'name': _('Send Order'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'views': [(compose_form.id, 'form')],
            'view_id': compose_form.id,
            'target': 'new',
            'context': ctx,
        }

    def _plan_workorders(self, replan=False):
        """ Plan all the production's workorders depending on the workcenters
        work schedule.

        :param replan: If it is a replan, only ready and pending workorder will be take in account
        :type replan: bool.
        """
        self.ensure_one()
        print(self.workorder_ids)
        if not self.workorder_ids:
            if self.bom_id:
                self.workorder_ids = self.bom_id.operation_ids
            else:
                return
        # Schedule all work orders (new ones and those already created)
        qty_to_produce = max(self.product_qty - self.qty_produced, 0)
        qty_to_produce = self.product_uom_id._compute_quantity(qty_to_produce, self.product_id.uom_id)
        start_date = max(self.date_planned_start, datetime.datetime.now())
        if replan:
            workorder_ids = self.workorder_ids.filtered(lambda wo: wo.state in ['ready', 'pending'])
            # We plan the manufacturing order according to its `date_planned_start`, but if
            # `date_planned_start` is in the past, we plan it as soon as possible.
            workorder_ids.leave_id.unlink()
        else:
            workorder_ids = self.workorder_ids.filtered(lambda wo: not wo.date_planned_start)
        for workorder in workorder_ids:
            workcenters = workorder.workcenter_id | workorder.workcenter_id.alternative_workcenter_ids

            best_finished_date = datetime.datetime.max
            vals = {}
            for workcenter in workcenters:
                # compute theoretical duration
                if workorder.workcenter_id == workcenter:
                    duration_expected = workorder.duration_expected
                else:
                    duration_expected = workorder._get_duration_expected(alternative_workcenter=workcenter)

                from_date, to_date = workcenter._get_first_available_slot(start_date, duration_expected)
                # If the workcenter is unavailable, try planning on the next one
                if not from_date:
                    continue
                # Check if this workcenter is better than the previous ones
                if to_date and to_date < best_finished_date:
                    best_start_date = from_date
                    best_finished_date = to_date
                    best_workcenter = workcenter
                    vals = {
                        'workcenter_id': workcenter.id,
                        'duration_expected': duration_expected,
                    }

            # If none of the workcenter are available, raise
            if best_finished_date == datetime.datetime.max:
                raise UserError(_('Impossible to plan the workorder. Please check the workcenter availabilities.'))

            # Instantiate start_date for the next workorder planning
            if workorder.next_work_order_id:
                start_date = best_finished_date

            # Create leave on chosen workcenter calendar
            leave = self.env['resource.calendar.leaves'].create({
                'name': workorder.display_name,
                'calendar_id': best_workcenter.resource_calendar_id.id,
                'date_from': best_start_date,
                'date_to': best_finished_date,
                'resource_id': best_workcenter.resource_id.id,
                'time_type': 'other'
            })
            vals['leave_id'] = leave.id
            workorder.write(vals)
        self.with_context(force_date=True).write({
            'date_planned_start': self.workorder_ids[0].date_planned_start,
            'date_planned_finished': self.workorder_ids[-1].date_planned_finished
        })

    def button_done(self):
        self.ensure_one()
        
        template = self.env.ref('new_century_headstones.email_template_new_century_headstones', raise_if_not_found=False)
        lang = False
        att = self.env['ir.attachment']
        adjuntos = []
        print(template)
        if template:
            lang = template._render_lang(self.ids)[self.id]
        if not lang:
            lang = get_lang(self.env).code
        compose_form = self.env.ref('mail.email_compose_message_wizard_form', raise_if_not_found=False)

        adj = att.search([(
            'res_model', '=', 'mrp.production'), ('res_id', '=', self.ids[0])])
 
        for ad in adj: 
            adjuntos.append(ad.id)

        adj = att.search([(
            'res_model', '=', False), ('name', '=', 'Thank you card.docx')], order="id", limit=1)

        for ad in adj: 
            adjuntos.append(ad.id)
        print("************ adjuntos **********")
        print(adjuntos)

        ctx = dict(
            default_model='mrp.production',
            default_res_id=self.id,
            default_reply_to= self.customer_email,
            default_email_to= self.customer_email,
            # For the sake of consistency we need a default_res_model if
            # default_res_id is set. Not renaming default_model as it can
            # create many side-effects.
            default_res_model='mrp.production',
            default_attachment_ids= adjuntos,
            default_use_template=bool(template),
            default_template_id=template and template.id or False,
            default_composition_mode='comment',
            mark_invoice_as_sent=True,
            model_description=self.with_context(lang=lang).type_name,
            force_email=True
        )

        partner = self.env['res.partner'].search([('name','=','Usuario base')])
        partner.sudo().write({'email': self.customer_email})

        message = {
            'partner_ids': [partner.id],
        }

        mail = self.env['mail.compose.message'].with_context(ctx).create(message)
        print("************* mail **************")
        print(mail)
        send = mail.sudo().send_mail()
        print(send)
        #print(self.acs_webcam_url)
        #webbrowser.open_new_tab(self.acs_webcam_url)

        return self.write({'state': 'done'})#webbrowser.open_new_tab(self.acs_webcam_url)

    def button_progress(self):
        for wo in self.workorder_ids:
            wo.write({'state': 'progress'})
            
        return self.write({'state': 'progress'})

    def open_cam(self):
        webbrowser.open_new(self.acs_webcam_url)
        webbrowser.open_new_tab(self.acs_webcam_url)


    def add_design(self):
        
        self.ensure_one()
        wiz = self.env['stone.design.wizard'].create({'production_id': self.id})
        view = self.env.ref('new_century_headstones.stone_design_form_view_wizard')
        print(wiz)
        print(view.name)

        return {
            'name': _('Headstone design'),
            'type': 'ir.actions.act_window',
            'view_type': 'form',
            'view_mode': 'form',
            'res_model': 'stone.design.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
            'res_id': wiz.id,
            'context': self.env.context,
        }

    def action_confirm(self):
        self._check_company()

        if True:
            #self.write({'state':'confirmed'})
            workorder_ids = []
            if self.bom_id:
                for workorder in self.bom_id.operation_ids:
                    workorder_ids.append(workorder.id)
                self.workorder_ids
            orders_to_plan = self.filtered(lambda order: not order.is_planned)
            print("********* Action confirm MRP NEW CENTURY HEADSTONES 294*************")
            print(orders_to_plan)
            #orders_to_confirm = orders_to_plan.filtered(lambda mo: mo.state == 'draft')
            #orders_to_confirm.action_confirm()
            for order in orders_to_plan:
                order._plan_workorders()
                print(order)
            self.write({'state': 'progress'})

            if self.use_negative:
                negative_qty = self.product_id3.negative_qty
                negative_qty += self.product_qty
                self.product_id3.write({'negative_qty':negative_qty})
                return True
            print("************** 325")
            print(self.product_id2)
            print(self.actual_uid)
            try:
                if self.actual_uid.id in [1,2,6] and not self.product_id2:
                    return True
                
                if self.active:
                    print("************** TRY 327")
                    if self.origin:
                        sale_id = self.env['sale.order'].sudo().search([('name','=',self.origin)])
                        qty_done = 0
                        if sale_id:
                            for sline in sale_id.order_line:
                                qty_done += sline.product_uom_qty

                        pick_id = self.env['stock.picking'].sudo().search([('origin','=',self.origin),('state','=','assigned')])
                        if pick_id:
                            for line in pick_id.move_line_ids_without_package:
                                line.sudo().write({'qty_done':qty_done})
                    else:
                        pick_id = self.env['stock.picking'].sudo().create({'picking_type_id': 2,'date_done': dt.now(), 'location_id': 8,'location_dest_id': 5, 'origin': self.name})
                        print(pick_id)
                        if pick_id:
                            smove_id = self.env['stock.move'].sudo().create({
                                'name': self.product_id2.name,
                                'product_id': self.product_id2.id, 
                                'product_uom_qty': 1, 
                                'product_uom': self.product_id2.uom_id.id,
                                'location_id': 8,
                                'location_dest_id': 5,
                                'picking_id': pick_id.id})
                            print(smove_id)
                        if smove_id:
                            pick_id.sudo().action_confirm()
                            
                            assign = pick_id.action_assign()
                            smove_id.sudo().write({
                                'quantity_done': 1,
                                })

                    if pick_id.state == 'assigned':
                        pick_id.sudo().button_validate()
                    elif self.actual_uid.id not in [1,2,6]:
                        raise UserError(_('Atention! There`s not enought stock of product %s'%(self.product_id2.name)))

            except Exception as e:
                print(e)
                if self.actual_uid.id in [1,2,6] and not self.product_id2:
                    return True
                else:
                    raise UserError(_('Atention exception! There`s not enought stock of product %s'%(self.product_id2.name)))
                #pass
            return True

        # for production in self:
        #     if production.bom_id:
        #         production.consumption = production.bom_id.consumption
        #     if not production.move_raw_ids:
        #         raise UserError(_("Add some materials to consume before marking this MO as to do."))
        #     # In case of Serial number tracking, force the UoM to the UoM of product
        #     if production.product_tracking == 'serial' and production.product_uom_id != production.product_id.uom_id:
        #         production.write({
        #             'product_qty': production.product_uom_id._compute_quantity(production.product_qty, production.product_id.uom_id),
        #             'product_uom_id': production.product_id.uom_id
        #         })
        #         for move_finish in production.move_finished_ids.filtered(lambda m: m.product_id == production.product_id):
        #             move_finish.write({
        #                 'product_uom_qty': move_finish.product_uom._compute_quantity(move_finish.product_uom_qty, move_finish.product_id.uom_id),
        #                 'product_uom': move_finish.product_id.uom_id
        #             })
        #     production.move_raw_ids._adjust_procure_method()
        #     (production.move_raw_ids | production.move_finished_ids)._action_confirm()
        #     production.workorder_ids._action_confirm()
        #     # run scheduler for moves forecasted to not have enough in stock
        #     production.move_raw_ids._trigger_scheduler()



        #return True

    @api.onchange('product_id2')
    def onchange_product_id2(self):
        product_id = self.env['product.product'].search([('type','=','product'),('name','=','Process')], order="id", limit=1)
        #uom_id = self.env['uom.uom'].search([('id','=',1)])
        #workorder_ids = [] 
        if product_id:
            self.product_id = product_id.id

            self.onchange_product_id()
            bom_id = self.env['mrp.bom'].search([('product_id','=',product_id.id),('name','=','Process')], order="id", limit=1)#('name','=','Process'),
            if bom_id:
                self.bom_id = bom_id.id
                self._onchange_bom_id()
            #for workorder in bom_id.operation_ids:
            #    workorder_ids.append(workorder.id)
            #self.workorder_ids = workorder_ids
        #if uom_id:
        #    self.product_uom_id = uom_id.id


    @api.onchange('bom_id')
    def _onchange_bom_id(self):
        print('onchange_bom_id')
        if not self.product_id and self.bom_id:
            self.product_id = self.bom_id.product_id or self.bom_id.product_tmpl_id.product_variant_ids[0]
        if not self.product_id:
            self.product_id = self.env['product.product'].search([('name','=','Process'),('type','=','product')], order="id", limit=1)
        if not self.bom_id:
            product_id = self.env['product.template'].search([('name','=','Process'),('type','=','product')], order="id", limit=1)
            bom_id = self.env['mrp.bom'].search([('product_tmpl_id','=',product_id.id),('name','=','Process')], order="id", limit=1)#('name','=','Process'),
            print(product_id)
            print(bom_id)
            if bom_id:
                self.bom_id = bom_id.id
                print(bom_id.name)
                print(bom_id.product_id.type)
                print(self.product_id.id)
        print('*******product_id')
        print(self.product_id)
        print('*******bom_id')
        print(self.bom_id)
        self.product_qty = self.bom_id.product_qty or 1.0
        print('*******product_qty')
        print(self.product_qty)
        self.product_uom_id = self.bom_id and self.bom_id.product_uom_id.id or self.product_id.uom_id.id
        print('*******product_uom_id')
        print(self.product_uom_id)
        self.move_raw_ids = [(2, move.id) for move in self.move_raw_ids.filtered(lambda m: m.bom_line_id)]
        print('*******move_raw_ids')
        print(self.move_raw_ids)
        self.move_finished_ids = [(2, move.id) for move in self.move_finished_ids]
        print('*******move_finished_ids')
        print(self.move_finished_ids)
        self.picking_type_id = self.bom_id.picking_type_id or self.picking_type_id
        print('*******picking_type_id')
        print(self.picking_type_id)

    @api.onchange('product_id', 'picking_type_id', 'company_id')
    def onchange_product_id(self):
        """ Finds UoM of changed product. """
        print("onchange_product_id")
        if not self.product_id:
            self.bom_id = False
        elif not self.bom_id or self.bom_id.product_tmpl_id != self.product_tmpl_id or (self.bom_id.product_id and self.bom_id.product_id != self.product_id):
            bom = self.env['mrp.bom']._bom_find(product=self.product_id, picking_type=self.picking_type_id, company_id=self.company_id.id, bom_type='normal')
            if bom:
                self.bom_id = bom.id
                self.product_qty = self.bom_id.product_qty
                self.product_uom_id = self.bom_id.product_uom_id.id
            else:
                #self.bom_id = False
                self.product_uom_id = self.product_id.uom_id.id


class StoneDesign(models.Model):
    _name = 'stone.design'
    _description = 'Diseño de la lapida'

    #production_id = fields.Many2one('sale.order.line','Linea de pedido')
    stock_move_id = fields.Many2one('stock.move','Linea de movimiento de stock')
    production_id = fields.Many2one('mrp.production','Production')
    code = fields.Char('Code')
    name = fields.Char('Name')
    funeral_home = fields.Char('Funeral home or Individual saller')
    cementery_name = fields.Char('Cementery name')
    decease_person_name1 = fields.Char("Deasece person's name #1")
    decease_person_name2 = fields.Char("Deasece person's name #2")
    stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
    size_type = fields.Char(related="stone_size.name")
    other_size = fields.Char('Other size')
    stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
    color_type = fields.Char(related="stone_color.name")
    other_color = fields.Char('Other color')
    stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
    cut_type = fields.Char(related="stone_cut.name")
    other_cut = fields.Char('Other cut')
    photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
    photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])   
    wide = fields.Float('Wide')
    lon = fields.Float('Long')
    thick = fields.Float('Thick')
    profile = fields.Char('Profile')

class StoneDesignWizard(models.TransientModel):
    _name = 'stone.design.wizard'
    _description = 'Diseño de la lapida'

    #production_id = fields.Many2one('sale.order.line','Linea de pedido')
    stock_move_id = fields.Many2one('stock.move','Linea de movimiento de stock')
    production_id = fields.Many2one('mrp.production','Production')
    code = fields.Char('Code')
    name = fields.Char('Name')
    funeral_home = fields.Char('Funeral home or Individual saller')
    cementery_name = fields.Char('Cementery name')
    decease_person_name1 = fields.Char("Deasece person's name #1")
    decease_person_name2 = fields.Char("Deasece person's name #2")
    stone_size = fields.Many2one('stone.attributes', domain=[('type','=','size')])
    size_type = fields.Char(related="stone_size.name")
    other_size = fields.Char('Other size')
    stone_color = fields.Many2one('stone.attributes', domain=[('type','=','color')])
    color_type = fields.Char(related="stone_color.name")
    other_color = fields.Char('Other color')
    stone_cut = fields.Many2one('stone.attributes', domain=[('type','=','cut')])
    cut_type = fields.Char(related="stone_cut.name")
    other_cut = fields.Char('Other cut')
    photo_type1 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])
    photo_type2 = fields.Many2one('stone.attributes', domain=[('type','=','photo')])   
    wide = fields.Float('Wide')
    lon = fields.Float('Long')
    thick = fields.Float('Thick')
    profile = fields.Char('Profile')

    def confirm(self):
        print(self.production_id.id)
        print(self.funeral_home)
        print(self.cementery_name)
        print(self.decease_person_name1)
        print(self.decease_person_name2)
        print(self.stone_size)
        print(self.stone_color)
        print(self.stone_cut)
        print(self.photo_type1)
        print(self.photo_type2)
        haedstone_id = self.env['stone.design'].create({
            'production_id': self.production_id.id,
            'funeral_home': self.funeral_home,
            'cementery_name': self.cementery_name,
            'decease_person_name1': self.decease_person_name1,
            'decease_person_name2': self.decease_person_name2,
            'stone_size': self.stone_size.id,
            'stone_color': self.stone_color.id,
            'stone_cut': self.stone_cut.id,
            'photo_type1': self.photo_type1.id,
            'photo_type2': self.photo_type2.id,
            })
        print(haedstone_id)
        haedstone_id.write({
            'name': 'Design ' + str(haedstone_id.id) + ' ' + str(self.production_id.name)})
        production_id = self.production_id.write({'headstone_design_id': haedstone_id.id, 'have_design': True, 'decease_person_name1': self.decease_person_name1, 'decease_person_name2': self.decease_person_name2})
        #order_id = self.production_id.order_id.write({'have_design': True})
        #print(line_id)
        return True

class StoneAttributes(models.Model):
    _name = 'stone.attributes'
    _description = 'Atributos de la lapida'

    code = fields.Char('Code')
    name = fields.Char('Name')
    attrib = fields.Char('Attribute')
    type = fields.Selection(
        [('size','Size'),
        ('color','Color'),
        ('cut','Cut'),
        ('photo','Photo'),
        ('pol','Polish')])
    up = fields.Float('Up')
    right = fields.Float('Right')
    finish = fields.Float('Finish')
    active = fields.Boolean('Active', default=True)

    # def _get_name(self):
    #     """ Utility method to allow name_get to be overrided without re-browse the partner """
    #     att = self
    #     name = str(att.attrib) or ''
    #     if bool(att.up):
    #         name += ' ' + str(att.up)
    #     if bool(att.right):
    #         name += ' ' + str(att.right)
    #     if bool(att.up):
    #         name += ' ' + str(att.up)

    #     return name

    # def name_get(self):
    #     res = []
    #     for att in self:
    #         name = att._get_name()
    #         res.append((att.id, name))
    #     return res

    @api.onchange('code')
    def onchange_code(self):
        self.name = '['+str(self.code)+']'

    @api.onchange('attrib')
    def onchange_attrib(self):
        if bool(self.code):
            self.name += ' ' + str(self.attrib)
        else:
            self.name = str(self.attrib)

    @api.onchange('up')
    def onchange_up(self):
        if bool(self.attrib):
            self.name += ' ' + str(self.up) + ' "'
        else:
            self.name = str(self.up) + ' "'

    @api.onchange('right')
    def onchange_right(self):
        self.name += ' ' + str(self.right) + ' "'

    @api.onchange('finish')
    def onchange_finish(self):
        self.name += ' ' + str(self.finish) + ' "'

    def name_get(self):
        for rec in self:
            rec.name = ''
            if bool(rec.code):
                rec.name += '['+str(rec.code)+'] -'
            if bool(rec.attrib):
                rec.name += ' '+str(rec.attrib)
            if bool(rec.up):
                rec.name += ' '+str(rec.up)
            if bool(rec.right):
                rec.name += ' '+str(rec.right)
            if bool(rec.finish):
                rec.name += ' '+str(rec.finish)

        return super(StoneAttributes, self).name_get()

class MrpRoutingWorkcenter(models.Model):
    _inherit = 'mrp.routing.workcenter'

    @api.onchange('workcenter_id')
    def onchange_workcenter(self):
        self.ensure_one()
        self.name = self.workcenter_id.name

class MrBom(models.Model):
    _inherit = 'mrp.bom'


    product_tmpl_id = fields.Many2one(
        'product.template', 'Product',
        check_company=True, index=True,
        domain="[('type', 'in', ['product', 'consu']), '|', ('company_id', '=', False), ('company_id', '=', company_id)]", required=False)
    name = fields.Char('Name')

class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    decease_person_name1 = fields.Char(related="production_id.decease_person_name1", string='Decease person')
    active = fields.Boolean('Activo', default=True)

    def button_start(self):
        mo_state = self.production_id.state
        super(MrpWorkorder, self).button_start()
        self.production_id.sudo().write({'state': mo_state})
        return True

    def button_finish(self):
        mo_state = self.production_id.state
        super(MrpWorkorder, self).button_finish()
        self.production_id.sudo().write({'state': mo_state})
        return True

    def button_active(self):
        if self.active:
            self.active = False
        else:
            self.active = True

        return True 

class ProductProduct(models.Model):
    _inherit = 'product.product'

    negative_qty = fields.Float('Negative stock')

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        picking_id = super(StockPicking, self).button_validate()
        lines = []
        for picking in self:
            if picking.picking_type_id.code == 'incoming':
                for move in picking.move_ids_without_package:
                    if move.product_id.negative_qty > 0:
                        line_vals = {
                            'name': move.product_id.name,
                            'product_id': move.product_id.id, 
                            'product_uom_qty': move.product_uom_qty, 
                            'product_uom': move.product_id.uom_id.id,
                            'location_id': move.location_dest_id.id,
                            'location_dest_id': move.location_id.id,
                        }
                        line_id = self.env['stock.move'].sudo().create(line_vals)
                        lines.append(line_id)
                if len(lines) > 0:
                    operation_type_id = self.env['stock.picking.type'].sudo().search([('code','=','outgoing')], limit=1)
                    pick_vals = {
                        'picking_type_id': operation_type_id.id,
                        'location_id': picking.location_dest_id.id,
                        'location_dest_id': picking.location_id.id,
                        'scheduled_date': picking.scheduled_date
                    }
                    pick_id = self.env['stock.picking'].sudo().create(pick_vals)
                    for line in lines:
                        line.sudo().write({'picking_id': pick_id.id})
                        if line.product_id.negative_qty > 0 and line.product_uom_qty <= line.product_id.negative_qty:
                            qty = line.product_id.negative_qty-line.product_uom_qty
                            line.product_id.sudo().write({'negative_qty':qty})

                    pick_id.sudo().action_confirm()
                            
                    assign = pick_id.action_assign()
                    for line in lines:
                        line.sudo().write({
                            'quantity_done': 1,
                            })
                    if pick_id.state == 'assigned':
                        pick_id.sudo().button_validate()
                    
        return picking_id