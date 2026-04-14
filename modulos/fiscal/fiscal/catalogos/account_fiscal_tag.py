
from odoo import api, models, fields, _
from odoo.exceptions import UserError, ValidationError

class AccountFiscalTag(models.Model):
    _name = 'account.fiscal.tag'
    _description = 'Fiscal Tag'

    name = fields.Char('Nombre de etiqueta', required=True)
    applicability = fields.Selection([('codes', 'Codigos'), ('category', 'Rubros'),('rate','Indices')], required=True, default='codes')
    color = fields.Integer('Color Index')
    active = fields.Boolean(default=True, help="Set active to false to hide the Account Tag without removing it.")
    #tax_report_line_ids = fields.Many2many(string="Tax Report Lines", comodel_name='account.tax.report.line', relation='account_tax_report_line_tags_rel', help="The tax report lines using this tag")
    #tax_negate = fields.Boolean(string="Negate Tax Balance", help="Check this box to negate the absolute value of the balance of the lines associated with this tag in tax report computation.")
    #country_id = fields.Many2one(string="Country", comodel_name='res.country', help="Country for which this tag is available, when applied on taxes.")
    code_id = fields.Many2one('account.fiscal.code','Codigo fiscal')
    #@api.model
    #def _get_tax_tags(self, tag_name, country_id):
    #    """ Returns all the tax tags corresponding to the tag name given in parameter
    #    in the specified country.
    #    """
    #    escaped_tag_name = tag_name.replace('\\', '\\\\').replace('%', '\%').replace('_', '\_')
    #    return self.env['account.account.tag'].search([('name', '=like', '_' + escaped_tag_name), ('country_id', '=', country_id), ('applicability', '=', 'taxes')])

    #@api.constrains('country_id', 'applicability')
    #def _validate_tag_country(self):
    #    for record in self:
    #        if record.applicability == 'taxes' and not record.country_id:
    #            raise ValidationError(_("A tag defined to be used on taxes must always have a country set."))