import base64
import logging
import time
from datetime import datetime, timedelta
from os import path
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from pytz import timezone
from lxml import etree, objectify
from suds.client import Client

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError, UserError
from odoo.tools.misc import format_date
from odoo.tools import float_round, date_utils

from .safe_eval import ast, Transformer
from .jinja_extension import RaiseExtension
from lxml.objectify import fromstring

CFDI_XSLT_CADENA = 'mx_cfdi/data/3.3/cadenaoriginal.xslt'

_logger = logging.getLogger(__name__)

_errors = {
    'bank_account': _('Falta configurar la cuenta bancaria del empleado.'),
    'employer_number': _('Falta configurar el número del empleado.'),
    'social_security': _('Falta configurar el número del seguro social del empleado.'),
    'payslip_type': _('Falta configurar el tipo de estructura del pago de nómina.'),
    'contract_type': _('Falta configurar el codigo del tipo de contrato.'),
    'company_curp': _('La CURP es requerida cuando la compañia es personal.'),
    'tipo_regimen_tipo_contrato': _(
        'Cuando un tipo de contrato esta entre el 01 y 08, '
        'el régimen del empleado debe ser 02, 03 o 04.',
    ),
}


def _domain2statement(domain):
    statement = ''
    operator = False
    for d in domain:
        if not operator:
            if isinstance(d, str):
                if d == '|':
                    operator = ' or'
                continue
            else:
                operator = False
        statement += ' o.' + str(d[0]) + ' '
        statement += (d[1] == '=' and '==' or d[1]) + ' '
        statement += (
            (isinstance(d[2], str) and '\'' + d[2] + '\'' or str(d[2]))
        )
        if d != domain[-1]:
            statement += operator or ' and'
        operator = False


def required_field(value, error):
    """Filter used to enforce a required value on template

    @param value: Value to evaluate and enforce presence
    @type value: any
    @param error: Error message to display if value not present
    @type error: str
    @raise ValidationError: if value is not set
    """
    if not value:
        raise ValidationError(error)
    return value


class HrPayslip(models.Model):
    _name = 'hr.payslip'
    _inherit = ['hr.payslip', 'mail.thread']

    @api.model
    def _default_currency_id(self):
        return self.env.user.company_id.currency_id

    worked_days_line_ids = fields.One2many('hr.payslip.worked_days', 'payslip_id',
        string='Payslip Worked Days', copy=True#, readonly=True,
        #states={'draft': [('readonly', False)], 'verify': [('readonly', False)]}
        )
    no_certificado = fields.Char(
        'No. Certificado', size=64, copy=False,
        help='Number of serie of certificate used for the invoice',
    )
    certificado = fields.Text(
        'Certificado', copy=False,
        help='Certificate used in the invoice',
    )#size=64, 
    sello = fields.Text('Sello', copy=False, help='Digital Stamp')#size=512, 
    cadena_original = fields.Text(
        'Cadena original', copy=False,
        help='Data stream with the information contained in the electronic'
        ' invoice',
    )#size=512, 
    cfdi_folio_fiscal = fields.Char(
        'CFD-I Folio Fiscal', size=64, copy=False,
        help='Folio used in the electronic invoice',
    )
    date_payroll = fields.Datetime(
        'Fecha', readonly=True,
        states={'draft': [('readonly', False)]}, index=True,
        help='Keep empty to use the current date',
    )
    payment_type = fields.Many2one(
        'mx_cfdi.payment.method', string='Forma de pago',
        help='Indicates the way it was paid or will be paid the invoice,'
        'where the options could be: check, bank transfer, reservoir in '
        'account bank, credit card, cash etc. If not know as will be '
        'paid the invoice, leave empty and the XML show “Unidentified”.',
    )
    currency_id = fields.Many2one(
        'res.currency', 'Moneda', required=True, readonly=True,
        states={'draft': [('readonly', False)]}, 
        default=lambda self: self._default_currency_id(),
    )#track_visibility='always',
    cfdi_fecha_timbrado = fields.Datetime(
        'CFD-I Fecha timbrado', copy=False,
        help='Date when is stamped the electronic invoice',
    )
    cfdi_sello = fields.Text(
        'CFD-I Sello', copy=False, help='Sign assigned by the SAT',
    )
    cfdi_cadena_original = fields.Text(
        'CFD-I Cadena original', copy=False,
        help='Original String used in the electronic invoice',
    )
    cfdi_no_certificado = fields.Char(
        'Certificado SAT CFDI', copy=False,
        help='SAT Certificate used for sign current file',
    )
    date_tz = fields.Datetime(
        compute='_compute_date_tz', string='Fecha nómina',
        help='Date of Invoice with Time Zone',
    )
    antiquity = fields.Integer(
        compute='_compute_antiquity', help='Antiquity in weeks',
    )
    total_days = fields.Integer(
        compute='_compute_total_days',
        help='Helper field to compute the total days included in payslip',
    )
    cfdi_nomina = fields.Binary()
    source_resource = fields.Selection([
        ('IP', 'Propio'),
        ('IF', 'Federal'),
        ('IM', 'Mixto')], string='Fuente de ingreso',
        help='Used in XML to identify the source of the resource used '
        'for the payment of payroll of the personnel that provides or '
        'performs a subordinate or assimilated personal service to salaries '
        'in the dependencies. This value will be set in the XML attribute '
        '"OrigenRecurso" to node "EntidadSNCF".')
    amount_sncf = fields.Float(
        string='Monto', help='When the attribute in "Source Resource" is "IM" '
        'this attribute must be added to set in the XML attribute '
        '"MontoRecursoPropio" in node "EntidadSNCF", and must be less that '
        '"TotalPercepciones" + "TotalOtrosPagos"')

    imss1 = fields.Float('Imss 1')
    imss2 = fields.Float('Imnss 2')

    @api.onchange('journal_id')
    def onchange_journal_id(self):
        if not self.journal_id:
            journal_id = self.env['account.journal'].sudo().search([('type','=','purchase')], order="id", limit=1)
            if journal_id:
                self.journal_id = journal_id.id

    @api.onchange('employee_id', 'struct_id', 'contract_id', 'date_from', 'date_to')
    def _onchange_employee(self):
        if (not self.employee_id) or (not self.date_from) or (not self.date_to):
            return

        employee = self.employee_id
        date_from = self.date_from
        date_to = self.date_to

        self.company_id = employee.company_id
        if not self.contract_id or self.employee_id != self.contract_id.employee_id: # Add a default contract if not already defined
            contracts = employee._get_contracts(date_from, date_to)

            if not contracts or not contracts[0].structure_type_id.default_struct_id:
                self.contract_id = False
                self.struct_id = False
                return
            self.contract_id = contracts[0]
            self.struct_id = contracts[0].structure_type_id.default_struct_id

        lang = employee.sudo().address_home_id.lang or self.env.user.lang
        context = {'lang': lang}
        payslip_name = self.struct_id.payslip_name or _('Salary Slip')
        del context

        self.name = '%s - %s - %s' % (
            payslip_name,
            self.employee_id.name or '',
            format_date(self.env, self.date_from, date_format="MMMM y", lang_code=lang)
        )

        if date_to > date_utils.end_of(fields.Date.today(), 'month'):
            self.warning_message = _(
                "This payslip can be erroneous! Work entries may not be generated for the period from %(start)s to %(end)s.",
                start=date_utils.add(date_utils.end_of(fields.Date.today(), 'month'), days=1),
                end=date_to,
            )
        else:
            self.warning_message = False

        self.worked_days_line_ids = self._get_new_worked_days_lines()

    def _get_new_worked_days_lines(self):
        print("*********************** new worked days ************************")
        print(self.struct_id.use_worked_day_lines)
        if self.struct_id.use_worked_day_lines:
            # computation of the salary worked days
            worked_days_line_values = self._get_worked_day_lines()
            print(worked_days_line_values)
            worked_days_lines = self.worked_days_line_ids.browse([])
            for r in worked_days_line_values:
                r['payslip_id'] = self.id
                worked_days_lines |= worked_days_lines.new(r)
            return worked_days_lines
        else:
            return [(5, False, False)]

    @api.onchange('employee_id')
    def onchange_employee(self):
        contract_id = self.env['hr.contract'].sudo().search([('employee_id','=',self.employee_id.id)])
        if contract_id:
            self.contract_id = contract_id.id
            self.struct_id = contract_id.struct_id.id
    
    def _compute_date_tz(self):
        for record in self.filtered('date_payroll'):
            record.date_tz = timezone('America/Mexico_City').localize(
                record.date_payroll).strftime('%Y-%m-%d %H:%M:%S')

    
    def _compute_antiquity(self):
        for record in self:
            begin = record.contract_id.date_start
            end = record.date_to + timedelta(days=1)
            record.antiquity = (end - begin).days / 7

    
    def _compute_total_days(self):
        for record in self:
            total_days = 0
            for days in record.worked_days_line_ids:
                total_days += days.number_of_days
            record.total_days = total_days


    def get_imss(self):
        self._get_imss('c_obrera')
    
    def _get_imss(self, fee_name='c_obrera'):
        # Calculate amount to pay for IMSS according to actual IMSS tables
        # pylint: disable=eval-used,unused-variable
        result = 0
        #transformer = Transformer()
        smgvdf = self.env['hr.payroll'].search(  # noqa: F841
            [('date_start', '<=', self.date_from)], limit=1,
            order='date_start desc',
        ).smgvdf
        sbc = self.contract_id.integrated_wage  # noqa: F841
        total_days = self.contract_id.isr_table.number_of_days
        imss_table = self.env['imss.table'].search([])

        for row in imss_table:
            tree = ast.parse(row.base, mode='eval')
            # raises RuntimeError on invalid code
            #transformer.visit(tree)

            # compile the ast into a code object
            clause = compile(tree, '<AST>', 'eval')

            # and eval the compiled object
            base = eval(clause)
            if base > 0:
                fee = getattr(row, fee_name)
                result = result + base * (fee / 100) * total_days
        
        return result

    def get_imss2(self):
        self._get_imss2('c_patronal')

    def _get_imss2(self, fee_name='c_patronal'):
        # Calculate amount to pay for IMSS according to actual IMSS tables
        # pylint: disable=eval-used,unused-variable
        result = 0
        #transformer = Transformer()
        smgvdf = self.env['hr.payroll'].search(  # noqa: F841
            [('date_start', '<=', self.date_from)], limit=1,
            order='date_start desc',
        ).smgvdf
        sbc = self.contract_id.integrated_wage  # noqa: F841
        total_days = self.contract_id.isr_table.number_of_days
        imss_table = self.env['imss.table'].search([])

        for row in imss_table:
            tree = ast.parse(row.base, mode='eval')
            # raises RuntimeError on invalid code
            #transformer.visit(tree)

            # compile the ast into a code object
            clause = compile(tree, '<AST>', 'eval')

            # and eval the compiled object
            base = eval(clause)
            print("********************************** BASE *********************")
            print(base)
            if base > 0:
                fee = getattr(row, fee_name)
                result = result + base * (fee / 100) * total_days
        print(result)
        return result

    def action_payslip_cancel(self):
        #if self.filtered(lambda slip: slip.state == 'done'):
        #    raise UserError(_("Cannot cancel a payslip that is done."))
        self.write({'state': 'cancel'})
        self.mapped('payslip_run_id').action_close()

    def manual(self):
        return self.sudo().write({'state':'verify'})

    def compute_isr(self):
        for line in self.line_ids:
            if 'VIATICOS' in line.name.upper() and 'OTRO' in line.category_id.code.upper():
                base = line.amount
                isr_table = self.env['isr.table']
                days = self.date_to-self.date_from
                days = days.days
                isr_type = 'Diario'
                if days > 1 and days <= 7:
                    isr_type = 'Semanal'
                elif days > 7 and days <= 13:
                    isr_type = 'Catorcenal'
                if days > 13 and days <= 16:
                    isr_type = 'Quincenal'
                if days > 15:
                    isr_type = 'Mensual' 

                isr_table_type = self.env['isr.table.type'].sudo().search([('name','=',isr_type)])
                
                isr_values = isr_table.search(
                    [('type_id', '=', isr_table_type.id), ('limite_min', '<=', base),('limite_max','>=',base)],
                    limit=1, order='limite_min desc',
                )
                
                print("******************************** valores isr ****************************")
                print("isr_values %s"%str(isr_values.type_id.name))
                print("Base %s"%str(base))
                print("limite inferior %s"%str(isr_values.limite_min))
                new_base = base - isr_values.limite_min
                print("Diferencia %s"%str(new_base))
                print("Excedente %s"%str(isr_values.excedente))
                im = new_base * (isr_values.excedente / 100)
                print("Impuesto marginal %s"%str(im))
                result = im + isr_values.cuota_fija#isr_values.cuota_fija#new_base * isr_values.excedente + isr_values.cuota_fija
                print("Result %s"%str(result))
                
                rule_id = self.env['hr.salary.rule'].search([('name','=','ISR')])
                isr_line_id = self.env['hr.payslip.line'].sudo().search([('name','=','ISR'),('slip_id','=',self.id)])
                if not isr_line_id:
                    self.env['hr.payslip.line'].sudo().create({
                        'amount': result,
                        'amount_fix': result,
                        'category_id': rule_id.category_id.id,
                        'code': rule_id.code,
                        'company_id': self.company_id.id,
                        'contract_id': self.contract_id.id,
                        'date_from': self.date_from,
                        'date_to': self.date_to,
                        'employee_id': self.employee_id.id,
                        'name': rule_id.name,
                        'quantity': 1.0,
                        'rate': 100.0,
                        'salary_rule_id': rule_id.id,
                        'sequence': 999,
                        'slip_id': self.id,
                        'total': result,
                    })
                else:
                    isr_line_id.sudo().write({
                        'amount': result,
                        'amount_fix': result,
                        'total': result,
                        })

        if self.state == 'draft':
            self.write({'state':'verify'})   
        
        return True
    
    def compute_sheet(self):
        payslip = super().compute_sheet()
        base = 0
        rubros = []
        for line in self.line_ids:
            #print(line)
            #print(line.name)
            #print(line.amount)
            rubros.append(line.name)
            if 'Sueldos' in line.name:
                base += line.amount
            if 'ISR Ordinario' in line.name and line.amount == 0:
                isr_table = self.env['isr.table']
                #print("************ Contrato *****************")
                #print(base)
                #print(self.contract_id)
                #print(self.contract_id.isr_table)
                isr_values = isr_table.search(
                    [('type_id', '=', self.contract_id.isr_table.id), ('limite_min', '<=', base)],
                    limit=1, order='limite_min desc',
                )
                #print(isr_values)
                new_base = base - isr_values.limite_min
                #print(new_base)
                result = new_base * isr_values.excedente + isr_values.cuota_fija
                #print(result)
                line.sudo().write({'amount': result})
                line.amount = result

            if 'Provisión IMSS' in line.name and line.amount == 0:
                result = self._get_imss2('c_patronal')
                line.sudo().write({'amount': result})

            if 'Seguridad Social' in line.name and line.amount == 0:
                result = self._get_imss('c_obrera')
                line.sudo().write({'amount': result})
        
        for expense in self:
            if not 'Subsidio al empleo' in rubros:
                rule_id = self.env['hr.salary.rule'].search([('name','=','Subsidio al empleo')])
                subcidio_amt = 0
                subcidio_ids = expense.env['isr.subcidio.table'].sudo().search([('type_id','=',expense.contract_id.isr_table.id)])
                print("*************** tabla de isr *****************")
                print(subcidio_ids)
                for sub in subcidio_ids:
                    print("******************* subsidio ***************")
                    print(base)
                    print(sub.limite_min)
                    print(sub.limite_max)
                    print(sub.subcidio)
                    if sub.limite_min >= base and sub.limite_max <= base:
                        
                        subcidio_amt = sub.subcidio

                self.env['hr.payslip.line'].sudo().create({
                        'amount': subcidio_amt,
                        'amount_fix': subcidio_amt,
                        'category_id': rule_id.category_id.id,
                        'code': rule_id.code,
                        'company_id': expense.company_id.id,
                        'contract_id': expense.contract_id.id,
                        'date_from': expense.date_from,
                        'date_to': expense.date_to,
                        'employee_id': expense.employee_id.id,
                        'name': rule_id.name,
                        'quantity': 1.0,
                        'rate': 100.0,
                        'salary_rule_id': rule_id.id,
                        'sequence': 150,
                        'slip_id': expense.id,
                        'total': subcidio_amt,
                    })
        return payslip

    def cancel_done_sheet(self):
        """ Cancel payslip on SAT and also cancel payslip """
        cfdi_obj = self.env['ir.attachment']
        for payslip in self:
            # First we are going to try cancel the payslip, and only when
            # the payslip is properly cancelled then we try to cancel the
            # cfdi on SAT
            payslip.cancel_sheet()

            # Search for cfdis to cancel on SAT
            cfdis = cfdi_obj.search([
                ('res_id', '=', payslip.id),
                ('type_attachment', '=', 'hr.payslip'),
            ])
            for cfdi in cfdis:
                if cfdi.state != 'cancel':
                    cfdi.signal_cancel([cfdi.id])

    
    def action_printable(self):
        attachment_obj = self.env['ir.attachment']
        ir_attach_obj = self.env['ir.attachment.facturae.mx']
        for payslip in self:
            # the value of data is in this way because the report is aeroo
            data = {
                'model': 'hr.payslip',
                'id': payslip.id,
                'report_type': 'aeroo',
            }
            result, mimetype = self.render_report(
                self._cr, self._uid, [payslip.id],
                'payroll_report_aeroo', data, context=self._context,
            )
            vat = payslip.company_id.partner_id.vat_split
            name = vat + '_' + payslip.number + '.' + mimetype
            attachment = attachment_obj.create({
                'name': name,
                'datas_fname': name,
                'datas': base64.encodestring(result),
                'res_model': 'hr.payslip',
                'res_id': payslip.id,
            })
            ir_attach_obj.write({
                'file_xml_sign': attachment.id,
                'state': 'signed',
                'last_date': time.strftime('%Y-%m-%d %H:%M:%S'),
            })
        return

    @api.model
    def create_ir_attachment_facturae(self):
        for payslip in self:
            payslip._get_signed_xml()
            vat = payslip.company_id.partner_id.vat
            
            if payslip.number:
                name = vat + '_' + payslip.number + '.xml'
            else:
                name = vat + '_' + 'prueba.xml'
            attachment = self.env['ir.attachment'].create({
                'name': name,
                'res_model': 'hr.payslip',
                'res_id': payslip.id,
                'datas': self.cfdi_nomina,
                #'datas_fname': name,
            })
            payslip.message_post(
                body=_('CFDI generated'),
                attachment_ids=[attachment.id])
            # call the function which creates pdf report
            # payslip.action_printable()
        return

    def action_payslip_done(self):
        for payslip in self:
            if not payslip.date_payroll:
                payslip.date_payroll = fields.Datetime.now()
            payslip.create_ir_attachment_facturae()
        return super().action_payslip_done()

    
    def _get_cfdi_dict_data(self):
        self.ensure_one()
        # Crate an environment of jinja in the templates directory
        env = Environment(
            loader=FileSystemLoader(
                path.join(
                    path.dirname(path.abspath(__file__)), '../templates',),),
            extensions=[RaiseExtension],
            undefined=StrictUndefined, autoescape=True,
        )
        # Add custom filters
        env.filters['required_field'] = required_field
        template = env.get_template('nomina1_2.mako')

        total_percepciones_grav = 0.0
        total_percepciones_ex = 0.0
        # Iterate in each line_ids to get importeGravado and importeExento
        for line in self.line_ids:
            if line.category_id.code == 'PERC':
                percepcion = {
                    'tipo': line.salary_rule_id.code_sat,
                    'concepto': line.name,
                    'importegravado': line.taxable_amount,
                    'importeexento': line.total - line.taxable_amount,
                    'clave': line.code,
                }
                total_percepciones_grav += percepcion['importegravado']
                total_percepciones_ex += percepcion['importeexento']
        emitter = self.company_id
        # Covert date to a date with time zone
        date_payroll_tz = datetime.now(timezone(
            'America/Mexico_City')).strftime('%Y-%m-%dT%H:%M:%S')
        # Covert date to an adequate date
        payment_day = self.date_tz.strftime('%Y-%m-%d')
        # Create a template and pass a context
        total_percepciones = sum(self.line_ids.filtered(
            lambda l: l.category_id.code == 'PERC').mapped('total'))
        total_deducciones = sum(self.line_ids.filtered(
            lambda l: l.category_id.code == 'DEDC').mapped('total'))
        total_otrospagos = sum(self.line_ids.filtered(
            lambda l: l.category_id.code == 'OTROS').mapped('total')) + sum(self.line_ids.filtered(
            lambda l: l.category_id.code == 'VIATICOS').mapped('total'))

        total_impuestos_retenidos = sum(self.line_ids.filtered(
            lambda l: l.salary_rule_id.code_sat == '002' and l.category_id.code == 'DEDC').mapped('total'))  # noqa
        days_overtime = lambda l: sum([w.number_of_days for w in l.payslip.id.worked_days_line_ids if w.code == l.code])  # noqa
        hours_overtime = lambda l: sum([w.number_of_hours for w in l.payslip.id.worked_days_line_ids if w.code == l.code])  # noqa
        total_other_ded = sum(self.line_ids.filtered(
            lambda l: l.salary_rule_id.code_sat != '002' and l.category_id.code == 'DEDC').mapped('total'))  # noqa
        has_other = self.line_ids.filtered(
            lambda l: l.category_id.code == 'OTROS')
        #certificate_id = self.company_id.certificate_id
        certificate_ids = self.company_id.mx_cfdi_certificate_ids
        certificate_id = certificate_ids.sudo().get_valid_certificate()
        if not certificate_id:
            raise ValidationError(_('No valid certificate found'))

        if not certificate_id:
            raise ValidationError(_(
                'No tienes definido certificado para esta compañia !'))
        xml_data = template.render(
            payslip=self, emitter=emitter,
            percepciones_totalgravado=total_percepciones_grav,
            percepciones_totalexento=total_percepciones_ex,
            date=date_payroll_tz,
            payment_day=payment_day,
            errors=_errors, total_percepciones=total_percepciones,
            total_deducciones=total_deducciones,
            total_otrospagos=total_otrospagos,
            TotalImpuestosRetenidos=total_impuestos_retenidos,
            days_overtime=days_overtime, hours_overtime=hours_overtime,
            total_other_ded=total_other_ded, has_other=has_other,
            certificate=certificate_id,
            cer_data=certificate_id.sudo().get_data()[0].decode(),
        )
        _logger.debug('Jinja XML result: %s', xml_data)
        self.cfdi_nomina = base64.b64encode(xml_data.encode())
        return True

    
    def _get_signed_xml(self):
        for payroll in self:
            payroll._get_cfdi_dict_data()
            payroll.set_sign_data()
            company_id = payroll.company_id.id
            copy_context = dict(self._context)
            copy_context.update({'company_id': company_id})
            self.sign_cfdi()
            return True

    
    def sign_cfdi(self):
        invoice = self.env['account.move']
        eformat = self.env['account.edi.format']
        for record in self.filtered('cfdi_nomina'):
            pac_usr = ''
            pac_pwd = ''
            pac_url = ''
            pac = self.company_id.mx_cfdi_pac#._mx_cfdi_get_solfact_credentials(record.company_id, 'sign')

            if pac == 'solfact':
                if self.company_id.mx_cfdi_pac_test_env:
                    pac_info = {
                        'username': 'testing@solucionfactible.com',
                        'password': 'timbrado.SF.16672',
                        'url': 'https://testing.solucionfactible.com/ws/services/Timbrado?wsdl',
                    }
                else:
                    if not self.company_id.mx_cfdi_pac_username or not self.company_id.mx_cfdi_pac_password:
                        return {
                            'errors': [_("The username and/or password are missing.")]
                        }

                    pac_info = {
                        'username': self.company_id.mx_cfdi_pac_username,
                        'password': self.company_id.mx_cfdi_pac_password,
                        'url': 'https://solucionfactible.com/ws/services/Timbrado?wsdl',
                    }
                
                cfdi = base64.b64decode(self.cfdi_nomina)#self.cfdi_nomina.decode('utf-8')
                print(cfdi)
                sign = eformat._mx_cfdi_solfact_sign(self.move_id, pac_info, cfdi)
                
                if not sign.get('cfdi_signed'):
                    raise UserError(_(sign))
                filename = ('%s-%s-Nomina-%s.xml' % (
                self.employee_id.name, str(self.number), '1.2')).replace('/', '')
                attach_id = self.env['ir.attachment'].create({
                    'name': filename,
                    'res_id': self.id,
                    'res_model': self._name,
                    'datas': base64.encodestring(sign.get('cfdi_signed')),
                    #'datas_fname': filename,
                    'description': 'Nomina mexicana 1.2',
                    })

            elif pac == 'sw':
                if self.company_id.mx_cfdi_pac_test_env:
                    pac_info = {
                            'username': self.company_id.mx_cfdi_pac_username,#'demo',#
                            'password': self.company_id.mx_cfdi_pac_password,#'123456789',#
                            'login_url': 'https://services.test.sw.com.mx/security/authenticate',
                            'sign_url': 'https://services.test.sw.com.mx/cfdi33/stamp/v3/b64',
                            'cancel_url': 'https://services.test.sw.com.mx/cfdi33/cancel/csd',
                    }
                else:
                    if not self.company_id.mx_cfdi_pac_username or not self.company_id.mx_cfdi_pac_password:
                        return {
                            'errors': [_("The username and/or password are missing.")]
                        }

                    pac_info = {
                        'username': self.company_id.mx_cfdi_pac_username,
                        'password': self.company_id.mx_cfdi_pac_password,
                        'login_url': 'https://services.sw.com.mx/security/authenticate',
                        'sign_url': 'https://services.sw.com.mx/cfdi33/stamp/v3/b64',
                        'cancel_url': 'https://services.sw.com.mx/cfdi33/cancel/csd',
                    }

                # Retrieve a valid token.
                pac_info.update(eformat._mx_cfdi_get_sw_token(pac_info))
                cfdi = base64.b64decode(self.cfdi_nomina)#self.cfdi_nomina.decode('utf-8')
                print(cfdi)
                sign = eformat._mx_cfdi_sw_sign(invoice, pac_info, cfdi)
                print(sign)
            else:
                pac_info = eformat._mx_cfdi_get_finkok_credentials(invoice)

            if not sign.get('cfdi_signed'):
                    raise UserError(_(sign))
            filename = ('%s-%s-Nomina-%s.xml' % (
            self.employee_id.name, str(self.number), '1.2')).replace('/', '')
            #raise UserError(_(sign.get('cfdi_signed')))
            attach_id = self.env['ir.attachment'].create({
                    'name': filename,
                    'res_id': self.id,
                    'res_model': self._name,
                    'datas': base64.encodestring(sign.get('cfdi_signed')),
                    #'datas_fname': filename,
                    'description': 'Nomina mexicana 1.2',
                    })

            #for inv in self:
                
                #res = response.resultados
                #msg = getattr(res[0] if res else response, 'mensaje', None)
                #code = getattr(res[0] if res else response, 'status', None)
                #xml_signed = getattr(res[0] if res else response, 'cfdiTimbrado', None)
                #if msg == 'La operación se completó con éxito.':
            if sign.get('cfdi_signed'):
                record.message_post(
                    body=_('El CFDI fue timbrado correctamente'),
                    attachment_ids=[attach_id.id])
                #folio_fiscal = getattr(res[0] if res else response, 'uuid', None)
                #original_string = getattr(res[0] if res else response, 'cadenaOriginal', None)
                #self.cfdi_nomina = getattr(res[0] if res else response, 'cfdiTimbrado', None)#base64.b64encode(resultado.xml.encode())
                #data_cfdi = {
                #        'cfdi_folio_fiscal': folio_fiscal,
                #        'cfdi_cadena_original': original_string,
                #    }
                #self.write(data_cfdi)
                return True
                    
                #inv._mx_cfdi_post_sign_process(
                #    xml_signed.encode('utf-8') if xml_signed else None, code, msg)
            #pac_params_ids = self.env['params.pac'].search([
            #    ('method_type', '=', 'firmar'),
            #    ('company_id', '=', record.company_id.id),
            #    ('active', '=', True)], limit=1)
            #if not pac_params_ids:
            #    raise ValidationError(_(
            #        'No tienes parametros del PAC configurados'))
            #pac_usr = pac_params_ids.user
            #pac_pwd = pac_params_ids.password
            #pac_url = pac_params_ids.url_webservice
            #client = Client(pac_url, cache=None)
            #xml = [self.cfdi_nomina.decode('utf-8')]
            #resultado = client.service.stamp(xml, pac_usr, pac_pwd)
            #if resultado.Incidencias:
            #    code = getattr(resultado.Incidencias[0][0], 'CodigoError',
            #                   None)
            #    msg = getattr(resultado.Incidencias[0][0],
            #                  'MensajeIncidencia' if code != '301' else 'ExtraInfo', None)  # noqa
            #    raise ValidationError(_(' %s - %s ' % (code, msg)))

            #if not resultado.Incidencias or None:
            #    folio_fiscal = resultado.UUID or False

            #    original_string = invoice._create_original_str(resultado)
            #    self.cfdi_nomina = base64.b64encode(resultado.xml.encode())
            #    data_cfdi = {
            #        'cfdi_folio_fiscal': folio_fiscal,
            #        'cfdi_cadena_original': original_string,
            #    }
            #    self.write(data_cfdi)

    def set_sign_data(self):
        invoice_obj = self.env['account.move']
        for payroll in self:
            company = payroll.company_id
            #certificate_id = self.company_id.certificate_id
            certificate_ids = self.company_id.mx_cfdi_certificate_ids
            certificate_id = certificate_ids.sudo().get_valid_certificate()
            if not certificate_id:
                raise ValidationError(_(
                    'No tienes definido certificado para esta compañia !'))
            version = '3.3'#invoice_obj.mx_cfdi_get_pac_version()
            xml = base64.decodebytes(payroll.cfdi_nomina)#decodestring(payroll.cfdi_nomina)
            xml = fromstring(xml)

            cadena = invoice_obj.mx_cfdi_generate_cadena(CFDI_XSLT_CADENA, xml)
            #cadena = invoice_obj.generate_cadena_original(
                #xml, {'path_cadena': CFDI_XSLT_CADENA})
            sello = certificate_id.sudo().get_encrypted_cadena(cadena)
            tree = xml#objectify.fromstring(xml)
            tree.attrib['Sello'] = sello
            xml = etree.tostring(
                tree, pretty_print=True,
                xml_declaration=True, encoding='UTF-8')
            self.cfdi_nomina = base64.b64encode(xml)

    @api.model
    def _get_xml_etree(self):
        self.ensure_one()
        cfdi = base64.decodebytes(self.cfdi_nomina)
        return objectify.fromstring(cfdi)

    @api.model
    def _get_stamp_data(self, cfdi):
        self.ensure_one()
        if not hasattr(cfdi, 'Complemento'):
            return None
        attribute = 'tfd:TimbreFiscalDigital[1]'
        namespace = {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'}
        node = cfdi.Complemento.xpath(attribute, namespaces=namespace)
        return node[0] if node else None

class HrPayslipLine(models.Model):
    _inherit = 'hr.payslip.line'

    @api.onchange('salary_rule_id')
    def onchange_salary_rule_id(self):
        print("****************************** regla de salario *******************************")
        print(self.salary_rule_id)
        if self.salary_rule_id:
            self.name = self.salary_rule_id.name
            self.code = self.salary_rule_id.code

class HrPayslipRun(models.Model):
    _inherit = 'hr.payslip.run'

    def action_validate(self):
        print("************************* nominas ******************")
        print(self.slip_ids)
        for slip in self.slip_ids:
            slip._onchange_employee()
            slip.compute_sheet()
            print(slip.employee_id.name)

        return super().action_validate()

    def action_payslips_done(self):
        self.ensure_one()
        for payslip in self.slip_ids.filtered(lambda p: p.state == 'draft'):
            payslip._onchange_employee()
            try:
                payslip.source_resource = self.source_resource
                payslip.action_payslip_done()
            except ValidationError as ex:
                payslip.message_post(body=ex.name)

    source_resource = fields.Selection([
        ('IP', 'Propio'),
        ('IF', 'Federal'),
        ('IM', 'Mixto')],
        help='Si este valor es agreado sera asignado en todas las nominas señaladas.')
