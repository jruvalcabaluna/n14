from odoo import api, fields, models, _
from odoo.exceptions import UserError

class Sector(models.Model):
	_name = 'partner.sector'
	_description = 'Sector Empresarial'

	name = fields.Char(string='Nombre')
	

class Subsector(models.Model):
	_name = 'partner.subsector'
	_description = 'Subsector'

	sector_id = fields.Many2one('partner.sector', string="Sector")
	name = fields.Char(string='Nombre')
	

class Activities(models.Model):
	_name = 'partner.activities'
	_description = 'Actividades Especificas'

	subsector_id = fields.Many2one('partner.subsector', string="Subsector")
	name = fields.Char(string='Nombre')
	

class Vision(models.Model):
	_name = 'partner.vision'
	_description = 'Visión Empresarial'

	name = fields.Char(string='Nombre')
	

class Culture(models.Model):
	_name = 'partner.culture'
	_description = 'Cultura Corporativa'

	name = fields.Char(string='Nombre')
	

class Institutionalization(models.Model):
	_name = 'partner.institutionalization'
	_description = 'Institucionalización'

	name = fields.Char(string='Nombre')
	

class Knowledge(models.Model):
	_name = 'partner.knowledge'
	_description = 'Saber Hacer'

	name = fields.Char(string='Nombre')
		

class Performance(models.Model):
	_name = 'partner.performance'
	_description = 'Medición Desempeño'

	name = fields.Char(string='Nombre')
	

class HumanCapital(models.Model):
	_name = 'partner.hc'
	_description = 'Gestión Capital Humano'

	name = fields.Char(string='Nombre')
	

class PartnerExperienceArea(models.Model):
	_name = 'partner.experience.area'
	_description = 'Areas de Experiencia'

	name = fields.Char(string='Nombre')
	

class PartnerAreaPosition(models.Model):
	_name = 'partner.area.position'
	_description = 'Posicion de Experiencia'

	name = fields.Char(string='Nombre')
	

class BussinesProcess(models.Model):
	_name = 'partner.bp'
	_description = 'Procesos de Negocio'

	name = fields.Char(string='Nombre')

class BussinesEngineering(models.Model):
	_name = 'partner.be'
	_description = 'Ingenieria de Negocios'

	name = fields.Char(string='Nombre')
	

class SupportStructure(models.Model):
	_name = 'partner.ss'
	_description = 'Estructura de Soporte'

	name = fields.Char(string='Nombre')
	
class PartnerTalentAttitude(models.Model):
	_name = 'partner.ta'
	_description = 'Actitud'

	name = fields.Char(string='Nombre')
	
class PartnerTalentKnowledge(models.Model):
	_name = 'partner.tk'
	_description = 'Conocimiento y Aprendizaje'

	name = fields.Char(string='Nombre')
	
class PartnerTalentComunication(models.Model):
	_name = 'partner.tc'
	_description = 'Comunicación Efectiva'

	name = fields.Char(string='Nombre')
	
class PartnerTalentInfluence(models.Model):
	_name = 'partner.ti'
	_description = 'Influencia y Persuación'

	name = fields.Char(string='Nombre')
	
class PartnerTalentIntrapersonal(models.Model):
	_name = 'partner.intra'
	_description = 'Intrapersonales'

	name = fields.Char(string='Nombre')
	
class PartnerTalentInterpersonal(models.Model):
	_name = 'partner.inter'
	_description = 'Interpersonales'

	name = fields.Char(string='Nombre')
	