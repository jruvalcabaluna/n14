# -*- encoding: utf-8 -*-
###########################################################################
#    Module Writen to OpenERP, Open Source Management Solution
#
#    Copyright (c) 2013 Nubus ERP - http://www.nubuserp.com/
#    All Rights Reserved.
#    info Nubus ERP
############################################################################
#    Coded by: 
#             Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
############################################################################
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#

import base64
import requests
from datetime import date, datetime, timedelta
from odoo import _, api, fields, models, tools
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_repr

from lxml.objectify import fromstring
#def create_list_html(array):
#    '''Convert an array of string to a html list.
#    :param array: A list of strings
#    :return: an empty string if not array, an html list otherwise.
#    '''
#    if not array:
#        return ''
#    msg = ''
#    for item in array:
#        msg += '<li>' + item + '</li>'
#    return '<ul>' + msg + '</ul>'

class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends('move_type', 'invoice_date_due', 'invoice_date', 'invoice_payment_term_id', 'invoice_payment_term_id.line_ids')
    def _compute_mx_cfdi_payment_policy(self):
        for move in self:
            if move.is_invoice(include_receipts=True) and move.invoice_date_due and move.invoice_date:
                if move.move_type == 'out_invoice':
                    # In CFDI 3.3 - rule 2.7.1.43 which establish that
                    # invoice payment term should be PPD as soon as the due date
                    # is after the last day of  the month (the month of the invoice date).
                    #if move.invoice_date_due.month > move.invoice_date.month or \
                    #   move.invoice_date_due.year > move.invoice_date.year or \
                    #   len(move.invoice_payment_term_id.line_ids) > 1:  # to be able to force PPD
                    if move.invoice_date_due > move.invoice_date:
                        move.mx_cfdi_payment_policy = 'PPD'
                    else:
                        move.mx_cfdi_payment_policy = 'PUE'
                else:
                    move.mx_cfdi_payment_policy = 'PUE'
            else:
                move.mx_cfdi_payment_policy = False

            if move.invoice_payment_term_id:
                for day in move.invoice_payment_term_id.line_ids:
                    if day.days > 0:
                        #print('Terminos PPD')
                        move.mx_cfdi_payment_policy = 'PPD'
                    else:
                        #print('Terminos PUE')
                        move.mx_cfdi_payment_policy = 'PUE'

            if move.partner_id.property_payment_term_id and not move.invoice_payment_term_id:
                for day in move.partner_id.property_payment_term_id.line_ids:
                    if day.days > 0:
                        print('Terminos en el cliente')
                        move.mx_cfdi_payment_policy = 'PPD'


    @api.model
    def _get_default_invoice_date(self):
        return fields.Date.context_today(self) if self._context.get('default_move_type', 'entry') in self.get_purchase_types(include_receipts=True) else False

    @api.depends('partner_id')
    def _compute_cfdi_values_v1(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        self.ensure_one()
        try:
            for move in self:
                if len(self.mx_cfdi_uuid) == 36:
                    move.mx_cfdi_cfdi_uuid = move.mx_cfdi_uuid#tfd_node.get('UUID')
        except Exception as e1:
            print(e1)
            try:
                for move in self._origin:
                    if len(self.mx_cfdi_uuid) == 36:
                        move.mx_cfdi_cfdi_uuid = move.mx_cfdi_uuid#tfd_node.get('UUID')
            except Exception as e2:
                print(e2)
                pass

    active = fields.Boolean(string="Archivar", default=True)

    invoice_date = fields.Date(string='Invoice/Bill Date', 
        readonly=True, states={'draft': [('readonly', False)], 'posted': [('readonly', False)]}, index=True, copy=False,
        default=_get_default_invoice_date)

    uuid_ext = fields.Boolean(string="Usar UUID externo", default=False,)
    
    mx_cfdi_uuid = fields.Char(string="UUID", store=True, )

    uuid_compute = fields.Boolean(string="Usar UUID externo", default=False,)
        #compute='_compute_cfdi_values_v1')

    #mx_cfdi_cfdi_certificate_id = fields.Many2one('mx_cfdi.certificate',
    #    string='Certificate', copy=False, 
    #    help='The certificate used during the generation of the cfdi.',
    #    compute='_compute_cfdi_values')

    mx_cfdi_cfdi_uuid = fields.Char(string='Folio Fiscal', copy=False, readonly=True,
        help='Folio in electronic invoice, is returned by SAT when send to stamp.',
        compute='_compute_cfdi_values')

    @api.model_create_multi
    def create(self, vals_list):
        
        try:
            if not 'mx_cfdi_usage' in vals_list[0]:
                if not self.partner_id:
                    partner_id = self.env['res.partner'].sudo().search([('id','=',vals_list[0].get('partner_id'))])
                else: 
                    partner_id = self.partner_id.mx_cfdi_usage
                vals_list[0].update({'mx_cfdi_usage': partner_id.mx_cfdi_usage})
                
        except Exception as e:
            print(e)
            try: 
                if not 'mx_cfdi_usage' in vals_list:
                    if not self.partner_id and 'partner_id' in vals_list:
                        partner_id = self.env['res.partner'].sudo().search([('id','=',vals_list.get('partner_id'))])
                    else: 
                        partner_id = self.partner_id.mx_cfdi_usage
                    if partner_id and bool(vals_list):
                        vals_list.update({'mx_cfdi_usage': partner_id.mx_cfdi_usage})

            except Exception as e:
                print(e)
                pass
        print("************************************** vals_list upgrade *******************************************")
        print(vals_list)    
        
        move_ids = super(AccountMove, self).create(vals_list)
        for move_id in move_ids:
            ppolicy = 'PUE'
            for days in move_id.partner_id.property_payment_term_id.line_ids:
                print(days.days)
                if days.days > 1:
                    ppolicy = 'PPD'
            print(ppolicy)
            try:
                usocfdi = move_id.mx_cfdi_usage
                formapago = move_id.invoice_payment_term_id.id

                if move_id.move_type in ['out_invoice','out_refund'] :
                    move_id.write({'mx_cfdi_payment_policy': ppolicy})
                    if not move.mx_cfdi_payment_method_id:
                        move_id.write({'mx_cfdi_payment_method_id': move_id.partner_id.mx_cfdi_payment_method_id.id})

                    if not usocfdi:
                        try:
                            move_id.write({'mx_cfdi_usage': move_id.partner_id.mx_cfdi_usage})
                        except:
                            pass
                            
                    if not formapago:
                        move_id.write({'invoice_payment_term_id': move_id.partner_id.property_payment_term_id.id})

            except Exception as e:
                print(e)
                pass

            if move_id.payment_reference:
                print(move_id.payment_reference)
                if move_id.ref:
                    print(move_id.ref)
                    if move_id.payment_reference == move_id.ref:
                        try:
                            pos_o_id = self.env['pos.order'].search([('name','=',move_id.payment_reference)])
                            print(pos_o_id)
                            if pos_o_id:
                                for payment in pos_o_id.payment_ids:
                                    print("************* pos payment *************")
                                    try:
                                        print(payment.payment_method_id.mx_cfdi_ppd)
                                        if payment.payment_method_id.mx_cfdi_ppd:
                                            print("********* IF **************")
                                            print(move_id.invoice_date_due)
                                            print(date.today() + timedelta(days=1))
                                            date_due = date.today() + timedelta(days=1)
                                            move_id.write({'mx_cfdi_payment_policy': 'PPD', 'mx_cfdi_payment_method_id': payment.payment_method_id.mx_cfdi_payment_method_id.id, 'invoice_date_due': date_due})
                                        else:
                                            print("******** ELSE **********")
                                            move_id.write({'mx_cfdi_payment_policy': 'PUE', 'mx_cfdi_payment_method_id': payment.payment_method_id.mx_cfdi_payment_method_id.id})
                                    except Exception as e:
                                        print(e)
                                        pass
                        except Exception as e:
                            print(e)
                            pass
        return move_ids

    @api.depends('edi_document_ids','uuid_ext')#
    def _compute_cfdi_values(self):
        '''Fill the invoice fields from the cfdi values.
        '''
        #self.ensure_one()
        #print(self)

        def get_node(cfdi_node, attribute, namespaces):
            if hasattr(cfdi_node, 'Complemento'):
                node = cfdi_node.Complemento.xpath(attribute, namespaces=namespaces)
                return node[0] if node else None
            else:
                return None

        #self[0].mx_cfdi_cfdi_uuid = False
        #self[0].mx_cfdi_cfdi_supplier_rfc = False
        #self[0].mx_cfdi_cfdi_customer_rfc = False
        #self[0].mx_cfdi_cfdi_amount = False
        for move in self:
            move.mx_cfdi_cfdi_uuid = False
            move.mx_cfdi_cfdi_supplier_rfc = False
            move.mx_cfdi_cfdi_customer_rfc = False
            move.mx_cfdi_cfdi_amount = False
            cfdi_infos = move._mx_cfdi_decode_cfdi()

            if not cfdi_infos:
                attach_ids = self.env['ir.attachment'].search([('res_model','=','account.move'),('res_id','=',move.id)])
                for attach in attach_ids:
                    print('************ ACCOUNT MOVE - MX CFDI UPGRADE cfdi_infos 179')
                    print(cfdi_infos)
                    print(attach_ids)
                    if '.xml' in attach.name:
                        cfdi_data = base64.decodebytes(attach.with_context(bin_size=False).datas)
                        try:
                            print(cfdi_data)
                            cfdi_node = fromstring(cfdi_data)
                            tfd_node = get_node(
                                cfdi_node,
                                'tfd:TimbreFiscalDigital[1]',
                                {'tfd': 'http://www.sat.gob.mx/TimbreFiscalDigital'},
                            )
                            move.mx_cfdi_cfdi_uuid = ({} if tfd_node is None else tfd_node).get('UUID')
                            move.mx_cfdi_cfdi_supplier_rfc = cfdi_node.Emisor.get('Rfc', cfdi_node.Emisor.get('rfc'))
                            move.mx_cfdi_cfdi_customer_rfc = cfdi_node.Receptor.get('Rfc', cfdi_node.Receptor.get('rfc'))
                            move.mx_cfdi_cfdi_amount = cfdi_node.get('Total', cfdi_node.get('total'))
                        except:
                            move.mx_cfdi_cfdi_uuid = ''#({} if tfd_node is None else tfd_node).get('UUID')
                            move.mx_cfdi_cfdi_supplier_rfc = ''#cfdi_node.Emisor.get('Rfc', cfdi_node.Emisor.get('rfc'))
                            move.mx_cfdi_cfdi_customer_rfc = ''#cfdi_node.Receptor.get('Rfc', cfdi_node.Receptor.get('rfc'))
                            move.mx_cfdi_cfdi_amount = ''#cfdi_node.get('Total', cfdi_node.get('total'))
                        

            else:    
                print('no cfdi_infos')                 
                move.mx_cfdi_cfdi_uuid = cfdi_infos.get('uuid')
                move.mx_cfdi_cfdi_supplier_rfc = cfdi_infos.get('supplier_rfc')
                move.mx_cfdi_cfdi_customer_rfc = cfdi_infos.get('customer_rfc')
                move.mx_cfdi_cfdi_amount = cfdi_infos.get('amount_total')

            if move.uuid_ext:
                print('move.mx_cfdi_uuid')
                print(move.mx_cfdi_uuid)
                if move.mx_cfdi_uuid:
                    print(len(move.mx_cfdi_uuid))
                    if len(move.mx_cfdi_uuid) == 36:
                        print(move.mx_cfdi_cfdi_uuid)
                        move.mx_cfdi_cfdi_uuid = str(move.mx_cfdi_uuid)
                
                
    def mx_cfdi_update_sat_status(self):
        '''Synchronize both systems: Odoo & SAT to make sure the invoice is valid.
        '''
        url = 'https://consultaqr.facturaelectronica.sat.gob.mx/ConsultaCFDIService.svc?wsdl'
        headers = {'SOAPAction': 'http://tempuri.org/IConsultaCFDIService/Consulta', 'Content-Type': 'text/xml; charset=utf-8'}
        template = """<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope xmlns:ns0="http://tempuri.org/" xmlns:ns1="http://schemas.xmlsoap.org/soap/envelope/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
 xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">
   <SOAP-ENV:Header/>
   <ns1:Body>
      <ns0:Consulta>
         <ns0:expresionImpresa>${data}</ns0:expresionImpresa>
      </ns0:Consulta>
   </ns1:Body>
</SOAP-ENV:Envelope>"""
        namespace = {'a': 'http://schemas.datacontract.org/2004/07/Sat.Cfdi.Negocio.ConsultaCfdi.Servicio'}
        for move in self:
            print('supplier_rfc')
            print(move.mx_cfdi_cfdi_supplier_rfc)
            supplier_rfc = move.mx_cfdi_cfdi_supplier_rfc
            print(supplier_rfc)
            customer_rfc = move.mx_cfdi_cfdi_customer_rfc
            print(customer_rfc)
            total = float_repr(move.mx_cfdi_cfdi_amount, precision_digits=move.currency_id.decimal_places)
            uuid = move.mx_cfdi_cfdi_uuid
            print('uuid')
            print(uuid)
            params = '?re=%s&amp;rr=%s&amp;tt=%s&amp;id=%s' % (
                tools.html_escape(tools.html_escape(supplier_rfc or '')),
                tools.html_escape(tools.html_escape(customer_rfc or '')),
                total or 0.0, uuid or '')
            print('params')
            print(params)
            soap_env = template.format(data=params)
            try:
                soap_xml = requests.post(url, data=soap_env, headers=headers, timeout=20)
                response = fromstring(soap_xml.text)
                print(response)
                fetched_status = response.xpath('//a:Estado', namespaces=namespace)
                print(fetched_status)
                status = fetched_status[0] if fetched_status else ''
                print(status)
            except Exception as e:
                move.message_post(body=_("Failure during update of the SAT status: %(msg)s", msg=str(e)))
                continue

            if status == 'Vigente':
                move.mx_cfdi_sat_status = 'valid'
            elif status == 'Cancelado':
                move.mx_cfdi_sat_status = 'cancelled'
            elif status == 'No Encontrado':
                move.mx_cfdi_sat_status = 'not_found'
            else:
                move.mx_cfdi_sat_status = 'none'

    def action_post(self):
        post = super().action_post()
        print('********** POST MX CFDI UPGRADE 273')
        print(post)
        if post:
            print(post.uuid_ext)
            if post.uuid_ext:
                if len(post.mx_cfdi_uuid) == 36:
                    post.mx_cfdi_cfdi_uuid = post.mx_cfdi_uuid
                    post.write({'mx_cfdi_cfdi_uuid': post.mx_cfdi_uuid})
            
        return post

    def action_process_edi_web_services(self):
        act = super(AccountMove, self).action_process_edi_web_services()
        print("***************************************** act %s ************************"%(act))
        for move in self:
            if act:
                if move.edi_state == 'sent':
                    #if move.partner_id.email:
                    print("********************* Generar plantilla de correo **************************")
                    email = move.get_email_template()
                    print("****************** email ****************")
                    #print(email)
                    #if email:
                    if move.move_type == 'entry':
                        move.payment_id.with_context(no_new_invoice=True).message_post(
                                body=_("El documento electronico fue enviado correctamente."),
                            )
                    else:
                        move.with_context(no_new_invoice=True).message_post(
                                body=_("El documento electronico fue enviado correctamente."),
                            )
            if act is None:
                email = move.get_email_template()
        #if self.mx_cfdi_cfdi_uuid:
        #    email = self.get_email_template()
        #    if self.edi_state == 'to_send':
        #        self.sudo().write({'edi_state': 'sent'})

        return act

    def get_email_template(self):
        """ Open a window to compose an email, with the edi invoice template
            message loaded by default
        """
       
        self.ensure_one()
        att = self.env['ir.attachment'] 
        adjuntos = []
        partners = []
        partners.append(self.partner_id.id)
        user = self.env['res.users'].browse(self.env.uid)
             # Agrega los adjuntos al documento

        #report = self.env.ref('account.account_invoices').report_action(self)
        if self.move_type == 'entry':
            pdf = self.env.ref('account.action_report_payment_receipt')._render_qweb_pdf(self.payment_id.ids)
        else:
            pdf = self.env.ref('account.account_invoices')._render_qweb_pdf(self.ids)
        
        print("**************** reporte de factura ***************")
        #print(pdf)
        if pdf:
            fdata = base64.b64encode(pdf[0])
                #print"****************** string ****************** ", res['cfdi_xml']
            data_attach = {
                    'name': self.name+'.pdf',
                    'datas': fdata,
                    #'datas_fname': self.name+'.pdf',
                    'description': 'Informe Electronico',
                    'res_model': 'account.move',
                    'res_id': self.id,
                    'type': 'binary',
                }
            attach = att.create(data_attach)

        adj = att.search([(
            'res_model', '=', 'account.move'), ('res_id', '=', self.ids[0])], order="id", limit=2)
 
        for ad in adj: 
            adjuntos.append(ad.id)
        print("************ adjuntos **********")
        print(adjuntos)

        template = self.env.ref('account.email_template_edi_invoice', False)    
        compose_form = self.env.ref('mail.email_compose_message_wizard_form', False)
            

        ctx = dict(
            default_model='account.move',
            default_res_id=self.id,
            default_use_template=bool(template),
            default_template_id=template and template.id or False,
            default_composition_mode='comment',
            default_attachment_ids= adjuntos,
            mark_invoice_as_sent=True,
            custom_layout="account.mail_template_data_notification_email_account_invoice"
        )

        message = {
            'partner_ids': partners,
        }
        mail = self.env['mail.compose.message'].with_context(ctx).create(message)
        print("************* mail **************")
        #print(mail)
        try:
            if self.partner_id.email:
                print("***************************** Procesando envio de correo *************")
                return mail.sudo().send_mail()
            else:
                return True
        except:
            return True

    def _post(self, soft=True):
        # OVERRIDE
        # Set the electronic document to be posted and post immediately for synchronous formats.
        posted = super()._post(soft=soft)

        if not posted.journal_id.timbrar:
            posted.edi_state = False
            posted.edi_web_services_to_process = False

            for edi in posted.edi_document_ids:
                edi.unlink()    
       
        return posted

    @api.onchange('mx_cfdi_uuid')
    def onchange_mx_cfdi_uuid(self):
        if self.mx_cfdi_uuid:
            if len(self.mx_cfdi_uuid) == 36:
                self.mx_cfdi_cfdi_uuid = self.mx_cfdi_uuid

    @api.onchange('partner_id', 'company_id')
    def _onchange_partner_id(self):
        '''Set the payment bank account on the invoice as the first of the selected partner.
        '''
        if self.partner_id:
            res = super(AccountMove, self)._onchange_partner_id()
            if self.partner_id.mx_cfdi_payment_method_id:
                self.mx_cfdi_payment_method_id = self.partner_id.mx_cfdi_payment_method_id
            if self.partner_id.mx_cfdi_usage:
                try:
                    self.mx_cfdi_usage = self.partner_id.mx_cfdi_usage
                except:
                    pass

            return res



    #@api.onchange('invoice_time')
    #def _onchange_invoice_time(self):
    #    '''Set the payment bank account on the invoice as the first of the selected partner.
    #    '''
    #    time = str(self.invoice_time) + ':59:59'
    #    self.mx_cfdi_time_invoice = time

    #@api.multi
    #def toggle_active(self):
    #    for invoice in self:
    #        if not invoice.active:
    #            invoice.active = True
    #        else:
    #            invoice.active = False

    #@api.multi
    #def _mx_cfdi_retry(self):
    #    '''Try to generate the cfdi attachment and then, sign it.
    #    '''
    #    inv = self
    #    if not inv.journal_id.timbrar:
    #        return False
    #    version = self.mx_cfdi_get_pac_version()
    #    for inv in self:
    #        cfdi_values = inv._mx_cfdi_create_cfdi()
    #        error = cfdi_values.pop('error', None)
    #        cfdi = cfdi_values.pop('cfdi', None)
    #        if error:
                # cfdi failed to be generated
    #            inv.mx_cfdi_pac_status = 'retry'
    #            inv.message_post(body=error, subtype='account.mt_invoice_validated')
    #            continue
            # cfdi has been successfully generated
    #        inv.mx_cfdi_pac_status = 'to_sign'
    #        filename = ('%s-%s-MX-Invoice-%s.xml' % (
    #            inv.journal_id.code, inv.number, version.replace('.', '-'))).replace('/', '')
    #        ctx = self.env.context.copy()
    #        ctx.pop('default_type', False)
    #        inv.mx_cfdi_cfdi_name = filename
    #        attachment_id = self.env['ir.attachment'].with_context(ctx).create({
    #            'name': filename,
    #            'res_id': inv.id,
    #            'res_model': inv._name,
    #            'datas': base64.encodestring(cfdi),
    #            'datas_fname': filename,
    #            'description': 'Mexican invoice',
    #            })
    #        inv.message_post(
    #            body=_('CFDI document generated (may be not signed)'),
    #            attachment_ids=[attachment_id.id],
    #            subtype='account.mt_invoice_validated')
    #        inv._mx_cfdi_sign()


    #@api.multi
    #@api.depends('mx_cfdi_cfdi_name')
    #def _compute_cfdi_values(self):
    #    '''Fill the invoice fields from the cfdi values.
    #    '''
    #    res = super(AccountInvoice, self)._compute_cfdi_values()
    #    for inv in self:
    #        certificate = self.env['mx_cfdi.certificate'].sudo().search([],limit=1, order='id desc')
    #        for certificate in inv.company_id.mx_cfdi_certificate_ids:
    #            inv.mx_cfdi_cfdi_certificate_id = certificate.id
    #        if res is None and inv.uuid_ext:
    #            inv.mx_cfdi_cfdi_uuid = inv.mx_cfdi_uuid
        #return res
