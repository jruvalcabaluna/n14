# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError
import base64
import xml.etree.ElementTree as etree
from xml.dom import minidom

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'
    
    cfdi_uuid = fields.Char("CFDI UUID", copy=False)
    #cfdi_type = fields.Selection([('E','Emisor'),('R','Receptor')],"CFDI Invoice Type", copy=False)
    cfdi_type = fields.Selection([
    ('I', 'Facturas de clientes'), #customer invoice, Emisor.RFC=myself.VAT, Customer invoice
    ('SI', 'Facturas de proveedor'), #Emisor.RFC!=myself.VAT, Supplier bill
    ('E', 'Notas de crédito clientes'), #customer credit note, Emisor.RFC=myself.VAT, Customer credit note
    ('SE', 'Notas de crédito proveedor'), #Emisor.RFC!=myself.VAT, Supplier credit note
    ('P', 'REP de clientes'), #Emisor.RFC=myself.VAT, Customer payment receipt
    ('SP', 'REP de proveedores'), #Emisor.RFC!=myself.VAT, Supplier payment receipt
    ('N', 'Nominas de empleados'), #currently we shall not do anythong with this type of cfdi, Customer Payslip
    ('SN', 'Nómina propia'), #currently we shall not do anythong with this type of cfdi, Supplier Payslip
    ('T', 'Factura de traslado cliente'), #currently we shall not do anythong with this type of cfdi, WayBill Customer
    ('ST', 'Factura de traslado proveedor'),], #currently we shall not do anythong with this type of cfdi, WayBill Supplier                
    "Tipo de comprobante", 
    copy=False)

    date_cfdi = fields.Date('Fecha')
    rfc_tercero = fields.Char("RFC tercero")
    nombre_tercero = fields.Char("Nombre tercero")
    iva = fields.Float("IVA")
    iva_ret = fields.Float("Retenciones IVA")
    isr = fields.Float("ISR")
    isr_ret = fields.Float("Retenciones ISR")
    ieps = fields.Float("IEPS")
    cfdi_subtotal = fields.Float("SubTotal")
    cfdi_total = fields.Float("Importe")
    creado_en_odoo = fields.Boolean("Creado en el sistema", copy=False)

    def get_document(self):
        attachments = self.env['ir.attachment'].search([('cfdi_type','=','SI'),('res_id','=',False)], limit=1)
        for record in attachments:
            inv = self.env['account.move'].search([('move_type','=','in_invoice'),('reference','=',record.cfdi_uuid)], limit=1)
            if inv:
                record.res_model = 'account.move'
                record.res_id = inv.id
                inv.comment = 'Total del xml: ' + str(record.cfdi_total)
                inv.date_invoice = record.date_cfdi
        
        return True
            #raise UserError(_(inv))

    def action_post_movement(self):
        for rec in self:
            if rec.creado_en_odoo:
                return True

            productos = []
            inv_type = 'in_invoice'
            supplier = False
            customer = False
            journal_id = False

            if rec.cfdi_type in ['N','SN','T','ST']:
                return True

            if rec.cfdi_type == 'I':
                rinv_type = 'out_invoice'
                customer = True
                supplier = False
                journal_id = self._context.get('journal_id')

            if rec.cfdi_type == 'SI':
                rinv_type = 'in_invoice'
                supplier = True
                customer = False
                journal_id = self._context.get('credit_journal_id')

            if rec.cfdi_type == 'E':
                inv_type = 'out_refund'
                customer = True
                supplier = False
                journal_id = self._context.get('supplier_journal_id')

            if rec.cfdi_type == 'SE':
                inv_type = 'in_refund'
                supplier = True
                customer = False
                journal_id = self._context.get('credit_supplier_journal_id')

            if rec.cfdi_type == 'P':
                customer = True
                supplier = False


            if rec.cfdi_type == 'SP': 
                supplier = True   
                customer = False  
                        
            try:
                xml = etree.fromstring(base64.decodestring(rec.datas))
                xml = minidom.parseString(base64.decodestring(rec.datas))
                print(base64.decodestring(rec.datas))
            except:
                return False
            #raise UserError(_(base64.decodestring(rec.datas)))
            print(xml)
            comprobante = False
            c_fecha = False
            emisor = False
            uuid = False
            refund_invoice_id = False
            try:
                tag = 'cfdi:Comprobante'
                    # Valida que exista la etiqueta de comprobante
                comprobante = xml.getElementsByTagName(tag)[0]
                
                #    raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                tipo = comprobante.getAttribute('TipoDeComprobante')
                subTotal = comprobante.getAttribute('SubTotal')
                c_fecha = comprobante.getAttribute('Fecha')

                if rec.cfdi_type in ['SI','SE']:
                    try:
                        tag = 'cfdi:CfdiRelacionado'
                        relacionados = xml.getElementsByTagName(tag)[0]
                        for relacionado in relacionados:
                            uuid_rel = relacionado.getAttribute('UUID')
                            refund_invoice_id = self.env['account.move'].search([('mx_cfdi_uuid','=',uuid_rel)])

                    except Exception as e:
                        print(e)
                        pass 

                try:
                    e_tag = 'cfdi:Emisor'
                    emisor = xml.getElementsByTagName(e_tag)[0]

                    e_name = emisor.getAttribute('Nombre')
                    e_rfc = emisor.getAttribute('Rfc')
                    e_regimen = emisor.getAttribute('RegimenFiscal')

                except Exception as e:
                    print(e)
                    pass


                try:
                    r_tag = 'cfdi:Receptor'
                    receptor = xml.getElementsByTagName(r_tag)[0]

                    r_name = emisor.getAttribute('Nombre')
                    r_rfc = emisor.getAttribute('Rfc')
                    r_uso = emisor.getAttribute('UsoCFDI')

                except Exception as e:
                    print(e)
                    pass

                try:
                    t_tag = 'tfd:TimbreFiscalDigital'
                    timbre = xml.getElementsByTagName(t_tag)[0]

                    uuid = timbre.getAttribute('UUID')
                
                except Exception as e:
                    print(e)
                    pass

                try:
                    # # Valida que haya conceptos en el xml
                    #     tag2 = tag
                    tag = 'cfdi:Concepto'
                    #     tag2 =  '%s\%s'%(tag2,tag)
                    #         # Valida que exista la etiqueta del nodo
                    node = comprobante.getElementsByTagName(tag)
                    print('Nodo producto')
                    print(node)
                    for concept in node:
                        cps = concept.getAttribute('ClaveProdServ')
                        cantidad = float(concept.getAttribute('Cantidad'))
                        descuento = 0
                        try:
                            precio = float(concept.getAttribute('ValorUnitario'))
                        except:
                            precio = float(concept.getAttribute('Importe'))

                        try:
                            descuento = float(concept.getAttribute('Descuento'))
                        except:
                            pass

                        if descuento > 0:
                            descuento = (float(descuento) / float(precio)) * 100
                            
                        tax_ids = []
                        descripcion = concept.getAttribute('Descripcion')
                        cps_id = self.env['product.unspsc.code'].search([('code','=',cps)])
                        print(concept)
                        print('codigo sat')
                        print(cps_id.id)
                        product_id = self.env['product.product'].search([('unspsc_code_id','=',cps_id.id)], order="id", limit=1)

                        if not product_id:
                            product_id = self.env['product.product'].create({'name': cps_id.name, 'unspsc_code_id': cps_id.id})
                        
                        try:
                            tag = 'cfdi:Impuestos'
                            impuestos = concept.getElementsByTagName(tag)
                            for impuesto in impuestos:
                                try:
                                    tag = 'cfdi:Traslados'
                                    trasladados = impuesto.getElementsByTagName(tag)
                                    for trasladado in trasladados:
                                        tag = 'cfdi:Traslado'
                                        traslados = trasladado.getElementsByTagName(tag)
                                        for traslado in traslados:
                                            tax_amount = float(traslado.getAttribute('TasaOCuota')) * 100
                                            type_tax_use = 'sale'
                                            if rec.cfdi_type in ['in_invoice','in_refund']:
                                                type_tax_use = 'purchase'

                                            tax_id = self.env['account.tax'].search([('amount','=',tax_amount),('type_tax_use','=',type_tax_use)])
                                            if tax_id:
                                                tax_ids.append(tax_id.id)
                                            print(traslado)

                                except Exception as e:
                                    print(e)
                                    pass

                                try:
                                    tag = 'cfdi:Retenidos'
                                    retenidos = impuesto.getElementsByTagName(tag)
                                    for retenido in retenidos:
                                        tag = 'cfdi:Retenido'
                                        iretenidos = retenido.getElementsByTagName(tag)
                                        for iretenido in iretenidos:
                                            tax_amount = float(iretenido.getAttribute('TasaOCuota')) * 100
                                            type_tax_use = 'sale'
                                            if rec.cfdi_type in ['in_invoice','in_refund']:
                                                type_tax_use = 'purchase'

                                            tax_id = self.env['account.tax'].search([('amount','=',tax_amount),('type_tax_use','=',type_tax_use)])
                                            if tax_id:
                                                tax_ids.append(tax_id.id)
                                            print(iretenido)

                                except Exception as e:
                                    print(e)
                                    pass

                                print(tax_ids)

                        except Exception as e:
                            print(e)
                            pass

                        productos.append((0,0,{'product_id': product_id.id, 'name': descripcion, 'quantity': cantidad, 'price_unit': precio, 'account_id': product_id.categ_id.property_account_expense_categ_id.id, 'discount': descuento, 'tax_ids':  [(6, 0, tax_ids)]}))
                        
                    print(productos)

                except Exception as e:
                    print(e)
                    pass
                    #     raise UserError(_('''Error!\n%s Etiqueta: %s'''%(msg1,tag)))

                #for concept in node:
                    #try:
                    #    tag = 'cfdi:Impuestos'
                    #    taxes = concept.getElementsByTagName(tag)
                    #except Exception as e:
                    #    print(e)
                    #    pass

                    #for tx in taxes:

                    #             try:
                    #                 tag = 'cfdi:Traslados'
                    #                 traslados = tx.getElementsByTagName(tag)
                    #             except:
                    #                 pass

                    #             for tras in traslados:

                    #                 try:
                    #                     tag = 'cfdi:Traslado'
                    #                     traslado = tras.getElementsByTagName(tag)
                    #                 except:
                    #                     pass

                    #                 for tra in traslado:
                    #                     try:
                    #                         if tra.getAttribute('Impuesto') == '001':
                    #                             suma_isr = float(tra.getAttribute('Importe'))

                    #                         elif tra.getAttribute('Impuesto') == '003':
                    #                             suma_ieps += float(tra.getAttribute('Importe')) 

                    #                         else:
                    #                             suma_traslados += float(tra.getAttribute('Importe'))
                    #                     except:
                    #                         pass

                    #         try:
                    #             tag = 'cfdi:Retenciones'
                    #             retenciones = tx.getElementsByTagName(tag)
                    #         except:
                    #             pass

                    #         for rets in retenciones:

                    #             try:
                    #                 tag = 'cfdi:Retencion'
                    #                 retencion = rets.getElementsByTagName(tag)
                    #             except:
                    #                 pass

                    #             for ret in retencion:
                    #                 try:
                    #                     if ret.getAttribute('Impuesto') == '001':
                    #                         suma_isr_ret += float(ret.getAttribute('Importe'))
                    #                     else:
                    #                         suma_retenciones += float(ret.getAttribute('Importe'))
                    #                 except:
                    #                     pass
            except Exception as e:
                print(e)
                pass

            
            if emisor:
                e_contact = self.env['res.partner'].search([('vat','=',e_rfc)])
                if not e_contact:
                    try:
                        regimen_id = self.env['account.fiscal.position'].search([('mx_cfdi_code','=',e_regimen)]).id
                    except:
                        regimen_id = False

                    try:
                        e_contact = self.env['res.partner'].sudo().create({
                            'customer_rank': customer,
                            'supplier_rank': supplier,
                            'name': e_name,
                            'vat': e_rfc,
                            'property_account_position_id': regimen_id,})
                    except:
                        e_contact = self.env['res.partner'].sudo().create({
                            'customer_rank': customer,
                            'supplier_rank': supplier,
                            'name': e_name,
                            'comment': e_rfc,
                            'property_account_position_id': regimen_id,})
                try:
                    inv_vals = {'move_type': inv_type, 'partner_id': e_contact.id, 'invoice_date': c_fecha, 'mx_cfdi_uuid': uuid, 'uuid_ext': True,'invoice_line_ids': productos}
                    print(inv_vals)
                    if journal_id:
                        inv_vals.update({'journal_id': journal_id})

                    if rec.cfdi_type in ['SI','SE']:
                        if refund_invoice_id:
                            inv_vals.update({'refund_invoice_id': refund_invoice_id.id})

                    if uuid:
                        inv = self.env['account.move'].search([('mx_cfdi_uuid','=',uuid)])
                    if not inv and uuid:
                        inv = self.env['account.move'].sudo().create(inv_vals)
                        print(inv)
                except Exception as e:
                    inv = False
                    print(e)

                if inv:
                    inv.ensure_one()
                    print(inv)
                    print(productos)
                    if not rec.creado_en_odoo:
                        rec.write({'res_model':'account.move', 'res_id':inv.id, 'creado_en_odoo': True})
                    print('Si se creo la factura')
                    if inv.amount_total == 0.0:
                        print('Factura en 0')
                        print(productos)
                        for producto in productos:
                            print('Creando productos')
                            print(producto)
                            try:
                                producto.update({'move_id': inv.id})
                            except:
                                producto[2].update({'move_id': inv.id})
                            #new_line = self.env['account.move.line'].with_context(check_move_validity=False, skip_account_move_synchronization=True).create(producto)
                            #new_line.recompute_tax_line = True
                            #new_line._get_fields_onchange_balance(force_computation=True)
                            print(producto)
                            #inv._compute_base_line_taxes(new_line)
                    inv._onchange_invoice_line_ids()
                    #inv._recompute_tax_lines()
                    #inv._recompute_dynamic_lines()
                    #inv.update_lines_tax_exigibility()

            print('Factura '+str(inv))
            return True
            #raise UserError(_(inv))