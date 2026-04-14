
from odoo import api, models, fields, _
from odoo.exceptions import UserError

class MasterUtilities(models.Model):
	_name = 'master.utilities'
	_description = 'Utilidades'

	def action_close_inactive(self):
		self.env.cr.execute('SELECT datname FROM pg_database;')
		database_lst = self.env.cr.fetchall()
		for db in database_lst:
			try:
				self.env.cr.execute('''SELECT pg_terminate_backend(pg_stat_activity.pid)
					FROM pg_stat_activity
					WHERE datname = '%s'
					AND pid <> pg_backend_pid();'''%(db[0]))
				print(db[0])
				close = self.env.cr.fetchall()
				print(close)
			except Exception as e:
				print(e)
				pass
				
		return True