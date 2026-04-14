
from odoo import api, fields, models, _
from odoo.exceptions import UserError

class SaleOrder(models.Model):
	_inherit = 'sale.order'

	def action_confirm(self):
		sale_id = super().action_confirm()
		for sale in self:
			crm_id = self.env['crm.lead'].search([('partner_id','=',sale.partner_id.id)])
			print("**************************************** CRM id ************************************")
			print(crm_id)
			if not crm_id:
				print('****************************** Not crm id ***************************************+')
				crm_id = self.env['crm.lead'].create({'name': sale.name,'partner_id':sale.partner_id.id, 'expected_revenue': sale.amount_untaxed})
				print(crm_id)

		return sale_id