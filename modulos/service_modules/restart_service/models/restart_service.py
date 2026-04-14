
from odoo import api, fields, models, _
from odoo.exceptions import UserError

import os

class RestartService(models.Model):
	_name = 'restart.service'
	_description = 'Reinicio de servicio'

	name = fields.Char('Nombre del servicio')
	passwd = fields.Char('Contraseña', default="holoserp001")
	base = fields.Char('Base(s) soportada')

	def restart_service(self):
		cmd = 'sudo /etc/init.d/'
		cmd += self.name
		cmd += ' restart'
		print(cmd)
		#raise UserError(_(cmd))
		try:
			os.system('echo %s|sudo -S %s' % (self.passwd, cmd))
			#print(os.system(cmd))
		except Exception as e:
			raise UserError(_(e))