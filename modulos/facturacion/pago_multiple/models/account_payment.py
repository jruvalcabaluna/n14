# -*- coding: utf-8 -*-

from odoo import models, fields, api, tools, _
from odoo.exceptions import UserError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class AccountPayment(models.Model):
    _inherit = 'account.payment'

    distribution_line_ids = fields.One2many('payment.distribution.line', 'payment_id', string='Partial Inovice Line')
    residual_amount = fields.Float(string="Saldo", readonly=True)

    @api.onchange('amount')
    def onchange_amount_multi(self):
        self.residual_amount = self.amount

    @api.onchange('distribution_line_ids')
    def onchange_distribution(self):
        self.residual_amount = self.amount
        for line in self.distribution_line_ids:
            if line.amount_to_pay > 0:
                self.residual_amount -= line.amount_to_pay

        if self.residual_amount < 0:
            pass#raise UserError(_('No se puede rebasar el monto a pagar, con este movimiento el saldo seria %s'%(self.residual_amount))) 

    @api.model_create_multi
    def create(self, vals_list):
        payment_method = vals_list[0].get('mx_cfdi_payment_method_id')
        payment_id = super(AccountPayment, self).create(vals_list)
        payment_id.write({'mx_cfdi_payment_method_id': payment_method})
        
        return payment_id
        
    @api.onchange('partner_id')
    def onchange_payment_partner_id(self):
        if self.partner_id:
            self.distribution_line_ids = []
            self.get_partner_invoices()

    def get_partner_invoices(self):
        invoices = []
        res = {}
        for payment in self:
            if payment.payment_type == 'inbound':
                #res = {'invoice': 'out_invoice'}#, 'bills': 'in_invoice', 'credit_note': 'in_refund', 'debit_note': 'out_refund'}
                res = ('move_type', '=', 'out_invoice')
        
            elif payment.payment_type == 'outbound':
                #res = {'invoice': 'in_invoice'}
                res = ('move_type', '=', 'in_invoice')
        
        domain = [res, ('amount_residual', '>', 0), ('state', '=', 'posted'), ('partner_id', '=', self.partner_id.id)]
        print(domain)
        #domain = [('type', '=', res[self.invoice_type]), ('state', '=', 'open'), ('partner_id', '=', self.partner_id.id)]
        invoice_ids = self.env['account.move'].search(domain, order="invoice_date_due")
        print(invoice_ids)
        for inv in invoice_ids:
            invoices.append({
                'partner_id': inv.partner_id.id,
                'date_invoice': inv.invoice_date,
                'due_date_invoice': inv.invoice_date_due,
                'residual': inv.amount_residual,
                'invoice_total' : inv.amount_total,
                'invoice_id': inv.id,
                'invoice_num': inv.name,
                'ref': inv.ref,
                'currency_id': inv.currency_id and inv.currency_id.id or False,
                'payment_id': self.id,
            })
        print(len(invoices))
        self.distribution_line_ids = [(0, 0, inv) for inv in invoices]  
        if len(invoices) < 1:
            self.distribution_line_ids = []
            for line in self.distribution_line_ids:
                line.sudo().unlink()
            print(self.distribution_line_ids)
        return True
    
    def action_post(self):
        dist_amount = 0
        ##### Cliente #####
        c_line_id = False
        ##### Proveedor #####
        d_line_id = False

        line_to_reconcile_ids = [] 
        payment_line_ids = []
        credit_lines_ids = []
        debit_lines_ids = []
        for payment in self:
            for line in payment.move_id.line_ids:
                print(line)
                print(payment.payment_type)
                if payment.payment_type == 'inbound':
                    print("********** inbound credit *********")
                    print(line.credit)
                    if line.credit > 0.0:
                        print("*********  si entro c_line_id 98 *************")
                        if line not in credit_lines_ids:
                            c_line_id = line
                            credit_lines_ids.append(line)

                if payment.payment_type == 'outbound':
                    if line.debit > 0.0:
                        if line not in debit_lines_ids:
                            d_line_id = line
                            debit_lines_ids.append(line)
                        

        for line in self.distribution_line_ids:
            if line.amount_to_pay > 0.0:
                dist_amount += line.amount_to_pay

        print('********************************** dist amount ***************************************')
        print(dist_amount)
        if round(self.amount, 2) < round(dist_amount, 2):
            raise UserError(_('¡Atención\nEl monto dispersado a pagar es mayor al monto del pago!\nMonto dispersado %s monto del pago %s'%(str(dist_amount), str(self.amount))))

        d_amt = 0.0
        c_amt = 0.0
        if self.payment_type == 'inbound':
            c_amt = self.amount
            
        if self.payment_type == 'outbound':
            d_amt = self.amount

        res = self.amount - dist_amount

        
        cont = 0
        c_amts = []
        d_amts = []
        for line in self.distribution_line_ids:
            print(line.amount_to_pay)
            if line.amount_to_pay > 0.0:
                print("********* si entro 125 *******")
                deb_amt = 0
                cre_amt = 0

                deb_liq = 0
                cre_liq = 0

                if self.payment_type == 'inbound':
                    name = 'Pago de cliente '
                    deb_amt = line.amount_to_pay
                    cre_liq = line.amount_to_pay

                if self.payment_type == 'outbound':
                    name = 'Pago de proveedor '
                    cre_amt = line.amount_to_pay
                    deb_liq = line.amount_to_pay
                print(" deb_amt")
                print(deb_amt)
                print("cre_liq")
                print(cre_liq)
                print(" deb_amt")
                print(cre_amt)
                print("cre_liq")
                print(deb_liq)
                name += '$ ' + str(line.amount_to_pay) + ' - ' + str(self.partner_id.name) + ' - ' + line.invoice_id.name
                
                dis_line_ids = self.env['account.move.line'].search([('move_id','=',self.move_id.id),('dist_line_id','=',line.id)])
                credit_amt = 0.0
                debit_amt = 0.0
                print("********* len dis_line_ids ************")
                print(len(dis_line_ids))
                if len(dis_line_ids) < 1:
                    #################### Clientes ##########################
                    if self.payment_type == 'inbound':
                        if cont < len(self.distribution_line_ids.filtered(lambda line: line.amount_to_pay > 0.0)): 
                            if cre_liq > 0.0:
                                print("************** cre_liq ************")
                                print(cre_liq)
                                line_to_reconcile = line.invoice_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
                                line_to_reconcile_ids.append(line_to_reconcile.id)
                                payment_line_id = self.env['account.move.line'].with_context(check_move_validity=False, skip_account_move_synchronization=True).create({
                                        'move_id': self.move_id.id,
                                        'currency_id': line.invoice_id.currency_id.id,
                                        'partner_id': self.partner_id.id,
                                        'account_id': self.destination_account_id.id,
                                        'credit': cre_liq,
                                        'debit': deb_liq,
                                        'dist_line_id': line.id,
                                        'name': name
                                    })
                                payment_line_ids.append(payment_line_id.id)
                                print(payment_line_id)
                                cont += 1
                                c_amt -= cre_liq
                                print('********* cre_liq 140 ************')
                                print(cre_liq)
                                print('********* c_amt 140 ************')
                                print(c_amt)
                    #################### Proveedores #######################
                    if self.payment_type == 'outbound':
                        print("********* pago proveedor ***********")
                        print("************** deb_liq ************")
                        print(deb_liq)
                        if cont < len(self.distribution_line_ids.filtered(lambda line: line.amount_to_pay > 0.0)): 
                            if deb_liq > 0.0:
                                line_to_reconcile = line.invoice_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
                                line_to_reconcile_ids.append(line_to_reconcile.id)
                                payment_line_id = self.env['account.move.line'].with_context(check_move_validity=False, skip_account_move_synchronization=True).create({
                                        'move_id': self.move_id.id,
                                        'currency_id': line.invoice_id.currency_id.id,
                                        'partner_id': self.partner_id.id,
                                        'account_id': self.destination_account_id.id,
                                        'credit': cre_liq,
                                        'debit': deb_liq,
                                        'dist_line_id': line.id,
                                        'name': name
                                    })
                                payment_line_ids.append(payment_line_id.id)
                                print(payment_line_id)
                                cont += 1
                                d_amt -= deb_liq
                else:
                    if self.payment_type == 'inbound':
                        if c_amt == line.amount_to_pay:
                            pass
                        else:
                            c_amt = line.amount_to_pay

                    if self.payment_type == 'outbound':
                        if d_amt == line.amount_to_pay:
                            pass
                        else:
                            d_amt = line.amount_to_pay
                    
                    line_to_reconcile = line.invoice_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable'))
                    line_to_reconcile_ids.append(line_to_reconcile.id)
                    print(line.invoice_id.line_ids.filtered(lambda r: not r.reconciled and r.account_id.internal_type in ('payable', 'receivable')))            
                    if self.payment_type == 'inbound':
                        c_amts.append(c_amt)

                        print('****** c_amt 215 *********')
                        print(c_amt)
                        print("******* c_line_id ***********")
                        print(c_line_id)
                    if self.payment_type == 'outbound':
                        d_amts.append(d_amt)
                                

        print("****************** Contador 248 *****************")
        print(cont)
        print("************* c_amt ************")
        print(c_amt)
        print("************ credit_lines_ids")
        print(credit_lines_ids)
        print("************* d_amt ************")
        print(d_amt)
        print("************ debit_lines_ids")
        print(debit_lines_ids)
        print("********** line_to_reconcile_ids")
        print(line_to_reconcile_ids)
        if len(credit_lines_ids) > 1:
            cont = 0
            for line in credit_lines_ids:
                line.sudo().with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': c_amts[cont]})
                payment_line_ids.append(line.id)
                cont += 1
            print("********** line_to_reconcile_ids")
            print(line_to_reconcile_ids)
        elif len(debit_lines_ids) > 1:
            cont = 0
            for line in debit_lines_ids:
                line.sudo().with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': d_amts[cont]})
                payment_line_ids.append(line.id)
                cont += 1
            print("********** line_to_reconcile_ids")
            print(line_to_reconcile_ids)
        else:
            if c_line_id:
                print("******* Cliente *******")
                print(c_line_id)
                print("************* c_amt ************")
                print(c_amt)
                c_line_id.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'credit': c_amt})
                if len(credit_lines_ids) == 1:
                    payment_line_ids.append(c_line_id.id)
            if d_line_id:
                d_line_id.with_context(check_move_validity=False, skip_account_move_synchronization=True).write({'debit': d_amt})
                if len(debit_lines_ids) == 1:
                    payment_line_ids.append(d_line_id.id)

        for payment in self:
            for line in payment.move_id.line_ids:
                print('debit: '+str(line.debit))
                print('credit: '+str(line.credit)) 
                if line.debit == 0 and line.credit == 0:
                    line.unlink()

        pay = super(AccountPayment, self).action_post()
        pos = 0
        print(line_to_reconcile_ids)
        print(payment_line_ids)
        for ltr in line_to_reconcile_ids:
            line_to_rec = self.env['account.move.line'].search([('id','=',ltr)])
            try:
                payment_to_rec = self.env['account.move.line'].search([('id','=',payment_line_ids[pos])])
                print("*********** Cuenta de factura a reconciliar ************************")
                print(line_to_rec)
                print(line_to_rec.account_id)
                print(line_to_rec.debit)
                print(line_to_rec.credit)
                print("*********** Cuenta de pago a reconciliar ************************")
                print(payment_to_rec)
                print(payment_to_rec.account_id)
                print(payment_to_rec.debit)
                print(payment_to_rec.credit)
                
            except Exception as e:
                pass

            try:
                (line_to_rec + payment_to_rec).reconcile()
            except:
                pass
            pos += 1
        
        
        return pay 

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    dist_line_id = fields.Many2one('payment.distribution.line', string="Line de distribución")
