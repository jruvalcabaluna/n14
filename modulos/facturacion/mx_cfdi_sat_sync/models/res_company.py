# -*- coding: utf-8 -*-

from odoo import models, api, fields, _
from odoo.exceptions import Warning, UserError
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT, DEFAULT_SERVER_DATE_FORMAT

import base64
import time
import subprocess
import tempfile
import logging

from datetime import datetime
from dateutil.relativedelta import relativedelta
from .portal_sat import PortalSAT

from lxml import etree
from xml.dom import minidom

_logger = logging.getLogger(__name__)
from .special_dict import CaselessDictionary

TRY_COUNT = 3
KEY_TO_PEM_CMD = 'openssl pkcs8 -in %s -inform der -outform pem -out %s -passin file:%s'

def convert_key_cer_to_pem(key, password):
    # TODO compute it from a python way
    with tempfile.NamedTemporaryFile('wb', suffix='.key', prefix='edi.mx.tmp.') as key_file, \
            tempfile.NamedTemporaryFile('wb', suffix='.txt', prefix='edi.mx.tmp.') as pwd_file, \
            tempfile.NamedTemporaryFile('rb', suffix='.key', prefix='edi.mx.tmp.') as keypem_file:
        key_file.write(key)
        key_file.flush()
        pwd_file.write(password)
        pwd_file.flush()
        subprocess.call((KEY_TO_PEM_CMD % (key_file.name, keypem_file.name, pwd_file.name)).split())
        key_pem = keypem_file.read()
    return key_pem

class ResCompany(models.Model):
    _inherit = 'res.company'

    last_cfdi_fetch_date = fields.Datetime("Última sincronización")
    use_final_date = fields.Boolean('Usar Fecha Final')
    last_cfdi_final_date = fields.Datetime('Fecha Final')
    l10n_mx_esignature_ids = fields.Many2many('l10n.mx.esignature.certificate', string='Certificado FIEL')
    
    @api.model
    def auto_import_cfdi_invoices(self):
#         for company in self.search([('mx_cfdi_fiel','!=',False),('mx_cfdi_fiel_key','!=',False)]):
        for company in self.search([('l10n_mx_esignature_ids','!=',False)]):
            company.download_cfdi_invoices()        
        return True
    
    @api.model
    def import_current_company_invoice(self):
        self.env.user.company_id.sudo().download_cfdi_invoices()
        return True
    
    def download_cfdi_invoices(self):
        ################ Mensajes ##########################
        msg1 = "Etiqueta no Valida \n\n Valide que la estructura del xml sea correcta para una factura de CFDI v-3.3. \n"

        esignature_ids = self.l10n_mx_esignature_ids
        esignature = esignature_ids.sudo().get_valid_certificate()
        if not esignature:
            raise Warning("Archivos incorrectos no son una FIEL.")
            
        if not esignature.content or not esignature.key or not esignature.password:
            raise Warning("Seleccine los archivos FIEL .cer o FIEL .pem.")

        fiel_cert_data = base64.b64decode(esignature.content)
        fiel_pem_data = convert_key_cer_to_pem(base64.decodestring(esignature.key), esignature.password.encode('UTF-8'))

        opt= {'credenciales':None,'rfc':None, 'uuid': None, 'ano': None, 'mes': None, 'dia': 0, 'intervalo_dias':None, 'fecha_inicial': None, 'fecha_final': None, 'tipo':'t', 'tipo_complemento':'-1', 'rfc_emisor': None, 'rfc_receptor': None, 'sin_descargar':False, 'base_datos': False, 'directorio_fiel' : '', 'archivo_uuids' : '', 'estatus':False}
        today = datetime.utcnow()
        #if self.last_cfdi_fetch_date and self.use_final_date:
        last_import_date = datetime.strptime(str(self.last_cfdi_fetch_date),DEFAULT_SERVER_DATETIME_FORMAT)
        last_import_date - relativedelta(days=2)

        if self.use_final_date:
            last_final_date = datetime.strptime(self.last_cfdi_final_date,DEFAULT_SERVER_DATETIME_FORMAT)
            last_final_date + relativedelta(days=2)  
            fecha_final = last_final_date + relativedelta(days=2) 
        else:
            fecha_final = today + relativedelta(days=2)

        fecha_inicial = last_import_date - relativedelta(days=2)
       
        opt['fecha_inicial'] = fecha_inicial
        opt['fecha_final'] = fecha_final
        #else:
        ano = today.year
        mes = today.month    
        opt['ano']=ano
        opt['mes']=mes
        
        sat = False
        for i in range(TRY_COUNT):
            sat = PortalSAT(opt['rfc'], 'cfdi-descarga', False)
            if sat.login_fiel(fiel_cert_data, fiel_pem_data):
                time.sleep(1)
                break
        invoice_content_receptor, invoice_content_emisor = {}, {}

        if sat and sat.is_connect:
            invoice_content_receptor, invoice_content_emisor = sat.search(opt)
            sat.logout()
        elif sat:
            sat.logout()
        attachment_obj = self.env['ir.attachment']
        invoice_obj = self.env['account.move']
        
        #Supplier
        if invoice_content_receptor:
            uuids = list(invoice_content_receptor.keys())
            attachments = attachment_obj.sudo().search([('cfdi_uuid','in',uuids)])
            exist_uuids = attachments.mapped('cfdi_uuid')
            
            for uuid,data in invoice_content_receptor.items():
                if uuid in exist_uuids:
                    continue
                values = data[0]
                
                xml_content = data[1]
                #tree = etree.fromstring(xml_content)
                if b'xmlns:schemaLocation' in xml_content:
                    xml_content = xml_content.replace(b'xmlns:schemaLocation', b'xsi:schemaLocation')
                try:
                    tree = etree.fromstring(xml_content)
                except Exception as e:
                    _logger.error('error : '+str(e))
                    raise
                try:
                    ns = tree.nsmap
                    ns.update({'re': 'http://exslt.org/regular-expressions'})
                except Exception:
                    ns = {'re': 'http://exslt.org/regular-expressions'}

                xml = minidom.parseString(xml_content)

                suma_traslados = 0
                suma_retenciones = 0
                suma_ieps = 0
                suma_isr = 0
                suma_isr_ret = 0

                try:
                    tag = 'cfdi:Comprobante'
                    # Valida que exista la etiqueta de comprobante
                    comprobante = xml.getElementsByTagName(tag)[0]
                
                #    raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                    tipo = comprobante.getAttribute('TipoDeComprobante')
                    subTotal = comprobante.getAttribute('SubTotal')

                    try:
                    # Valida que haya conceptos en el xml
                        tag2 = tag
                        tag = 'cfdi:Concepto'
                        tag2 =  '%s\%s'%(tag2,tag)
                            # Valida que exista la etiqueta del nodo
                        node = comprobante.getElementsByTagName(tag)
                    except:
                        raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                    for concept in node:
                        if tipo == 'I' or tipo == 'E':
                            try:
                                tag = 'cfdi:Impuestos'
                                taxes = concept.getElementsByTagName(tag)
                            except:
                                pass

                            for tx in taxes:

                                try:
                                    tag = 'cfdi:Traslados'
                                    traslados = tx.getElementsByTagName(tag)
                                except:
                                    pass

                                for tras in traslados:

                                    try:
                                        tag = 'cfdi:Traslado'
                                        traslado = tras.getElementsByTagName(tag)
                                    except:
                                        pass

                                    for tra in traslado:
                                        try:
                                            if tra.getAttribute('Impuesto') == '001':
                                                suma_isr = float(tra.getAttribute('Importe'))

                                            elif tra.getAttribute('Impuesto') == '003':
                                                suma_ieps += float(tra.getAttribute('Importe')) 

                                            else:
                                                suma_traslados += float(tra.getAttribute('Importe'))
                                        except:
                                            pass

                            try:
                                tag = 'cfdi:Retenciones'
                                retenciones = tx.getElementsByTagName(tag)
                            except:
                                pass

                            for rets in retenciones:

                                try:
                                    tag = 'cfdi:Retencion'
                                    retencion = rets.getElementsByTagName(tag)
                                except:
                                    pass

                                for ret in retencion:
                                    try:
                                        if ret.getAttribute('Impuesto') == '001':
                                            suma_isr_ret += float(ret.getAttribute('Importe'))
                                        else:
                                            suma_retenciones += float(ret.getAttribute('Importe'))
                                    except:
                                        pass
                except:
                    pass
                    
                iva = suma_traslados
                ret = suma_retenciones
                isr = suma_isr
                isr_ret = suma_isr_ret
                ieps = suma_ieps
                #raise UserError(_(suma_ieps))
                xml_content = base64.b64encode(xml_content)
                
                ns_url = ns.get('cfdi')
                root_tag = 'Comprobante'
                if ns_url:
                    root_tag = '{'+ns_url+'}Comprobante'
                #Validation to only admit CFDI
                if tree.tag != root_tag:
                    #Invalid invoice file.
                    continue
                receptor_elements = False
                #receptor_elements = tree.xpath('//cfdi:Emisor', namespaces=ns)
                try:
                    receptor_elements = tree.xpath("//*[re:test(local-name(), 'Emisor','i')]", namespaces=ns)
                except Exception:
                	_logger.info("No encontró al emisor")
                #query = "//*[re:test(local-name(), 'Emisor','i')]"
                r_rfc, r_name = '', ''
                if receptor_elements:
                    attrib_dict = CaselessDictionary(dict(receptor_elements[0].attrib))
                    r_rfc = attrib_dict.get('rfc') #receptor_elements[0].get(attrib_dict.get('rfc'))
                    r_name = attrib_dict.get('nombre') #receptor_elements[0].get(attrib_dict.get('nombre'))
                
                cfdi_type = tree.get("TipoDeComprobante",'I')
                if cfdi_type not in ['I','E','P','N','T']:
                    cfdi_type = 'I'
                cfdi_type ='S'+cfdi_type
                filename = uuid + '.xml' #values.get('receptor','')[:10]+'_'+values.get('rfc_receptor')
                vals = dict(
                        name=filename,
                        #datas_fname=filename,
                        type='binary',
                        datas=xml_content,
                        cfdi_uuid=uuid,
                        company_id=self.id,
                        cfdi_type=cfdi_type,
                        rfc_tercero = r_rfc,
                        nombre_tercero = r_name,
                        iva = iva,
                        iva_ret = ret,
                        isr = isr,
                        isr_ret = isr_ret,
                        ieps = ieps,
                        cfdi_subtotal = subTotal,
                        cfdi_total = values.get('total',0.0),
                    )
                if values.get('date_cfdi'):
                    vals.update({'date_cfdi' : values.get('date_cfdi').strftime(DEFAULT_SERVER_DATE_FORMAT)})
                invoice_exist = invoice_obj.search([('mx_cfdi_cfdi_uuid','=',uuid.lower()),('move_type','=','in_invoice')],limit=1)
                if not invoice_exist:
                    invoice_exist = invoice_obj.search([('mx_cfdi_cfdi_uuid','=',uuid.upper()),('move_type','=','in_invoice')],limit=1)
                if invoice_exist:
                    vals.update({'creado_en_odoo' : True})

                attachment_obj.create(vals)
                
        #Customer
        if invoice_content_emisor:
            uuids = list(invoice_content_emisor.keys())
            attachments = attachment_obj.sudo().search([('cfdi_uuid','in',uuids)])
            exist_uuids = attachments.mapped('cfdi_uuid')

            for uuid,data in invoice_content_emisor.items():
                if uuid in exist_uuids:
                    continue
                values = data[0]
                
                xml_content = data[1]
                #tree = etree.fromstring(xml_content)
                if b'xmlns:schemaLocation' in xml_content:
                    xml_content = xml_content.replace(b'xmlns:schemaLocation', b'xsi:schemaLocation')
                try:
                    tree = etree.fromstring(xml_content)
                except Exception as e:
                    _logger.error('error : '+str(e))
                    raise
                try:
                    ns = tree.nsmap
                    ns.update({'re': 'http://exslt.org/regular-expressions'})
                except Exception:
                    ns = {'re': 'http://exslt.org/regular-expressions'}
                xml = minidom.parseString(xml_content)
    
                suma_traslados = 0
                suma_retenciones = 0
                suma_ieps = 0
                suma_isr = 0
                suma_isr_ret = 0

                try:
                    tag = 'cfdi:Comprobante'
                    # Valida que exista la etiqueta de comprobante
                    comprobante = xml.getElementsByTagName(tag)[0]
                
                #    raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                    tipo = comprobante.getAttribute('TipoDeComprobante')
                    subTotal = comprobante.getAttribute('SubTotal')

                    try:
                    # Valida que haya conceptos en el xml
                        tag2 = tag
                        tag = 'cfdi:Concepto'
                        tag2 =  '%s\%s'%(tag2,tag)
                            # Valida que exista la etiqueta del nodo
                        node = comprobante.getElementsByTagName(tag)
                    except:
                        raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                    for concept in node:
                        if tipo == 'I' or tipo == 'E':
                            try:
                                tag = 'cfdi:Impuestos'
                                taxes = concept.getElementsByTagName(tag)
                            except:
                                pass

                            for tx in taxes:

                                try:
                                    tag = 'cfdi:Traslados'
                                    traslados = tx.getElementsByTagName(tag)
                                except:
                                    pass

                                for tras in traslados:

                                    try:
                                        tag = 'cfdi:Traslado'
                                        traslado = tras.getElementsByTagName(tag)
                                    except:
                                        pass

                                    for tra in traslado:
                                        try:
                                            if tra.getAttribute('Impuesto') == '001':
                                                suma_isr = float(tra.getAttribute('Importe'))

                                            elif tra.getAttribute('Impuesto') == '003':
                                                suma_ieps += float(tra.getAttribute('Importe')) 

                                            else:
                                                suma_traslados += float(tra.getAttribute('Importe'))
                                        except:
                                            pass

                            try:
                                tag = 'cfdi:Retenciones'
                                retenciones = tx.getElementsByTagName(tag)
                            except:
                                pass

                            for rets in retenciones:

                                try:
                                    tag = 'cfdi:Retencion'
                                    retencion = rets.getElementsByTagName(tag)
                                except:
                                    pass

                                for ret in retencion:
                                    try:
                                        if ret.getAttribute('Impuesto') == '001':
                                            suma_isr_ret += float(ret.getAttribute('Importe'))
                                        else:
                                            suma_retenciones += float(ret.getAttribute('Importe'))
                                    except:
                                        pass
                except:
                    pass

                iva = suma_traslados
                ret = suma_retenciones
                isr = suma_isr
                isr_ret = suma_isr_ret
                ieps = suma_ieps
                #raise UserError(_(suma_ieps))
                xml_content = base64.b64encode(xml_content)
                
                ns_url = ns.get('cfdi')
                root_tag = 'Comprobante'
                if ns_url:
                    root_tag = '{'+ns_url+'}Comprobante'
                #Validation to only admit CFDI
                if tree.tag != root_tag:
                    #Invalid invoice file.
                    continue
                
#                 emisor_elements = tree.xpath('//cfdi:Receptor', namespaces=tree.nsmap)
#                 e_rfc = emisor_elements[0].get('Rfc')
#                 e_name = emisor_elements[0].get('Nombre')
                try:
                    emisor_elements = tree.xpath("//*[re:test(local-name(), 'Receptor','i')]", namespaces=ns)
                except Exception:
                    _logger.info("No encontró al receptor")
                #query = "//*[re:test(local-name(), 'Emisor','i')]"
                e_rfc, e_name = '', ''
                if emisor_elements:
                    attrib_dict = CaselessDictionary(dict(emisor_elements[0].attrib))
                    
                    e_rfc = attrib_dict.get('rfc') #emisor_elements[0].get(attrib_dict.get('rfc'))
                    e_name = attrib_dict.get('nombre') #emisor_elements[0].get(attrib_dict.get('nombre'))
                    
                cfdi_type = tree.get("TipoDeComprobante",'I')
                if cfdi_type not in ['I','E','P','N','T']:
                    cfdi_type = 'I'
                
                filename = uuid + '.xml' # values.get('emisor')[:10]+'_'+values.get('rfc_emisor')
                vals = dict(
                        name=filename,
                        #datas_fname=filename,
                        type='binary',
                        datas=xml_content,
                        cfdi_uuid=uuid,
                        cfdi_type=cfdi_type,
                        company_id=self.id,
                        rfc_tercero = e_rfc,
                        nombre_tercero = e_name,
                        iva = iva,
                        iva_ret = ret,
                        isr = isr,
                        isr_ret = isr_ret,
                        ieps = ieps,
                        cfdi_subtotal = subTotal,
                        cfdi_total = values.get('total',0.0),
                    )
                if values.get('date_cfdi'):
                    vals.update({'date_cfdi' : values.get('date_cfdi').strftime(DEFAULT_SERVER_DATE_FORMAT)})
                invoice_exist = invoice_obj.search([('mx_cfdi_cfdi_uuid','=',uuid.lower()),('move_type','=','out_invoice')],limit=1)
                if not invoice_exist:
                    invoice_exist = invoice_obj.search([('mx_cfdi_cfdi_uuid','=',uuid.upper()),('move_type','=','out_invoice')],limit=1)
                if invoice_exist:
                    vals.update({'creado_en_odoo' : True})
                    
                attachment_obj.create(vals)
        
        self.write({'last_cfdi_fetch_date':today.strftime(DEFAULT_SERVER_DATETIME_FORMAT)})
        return