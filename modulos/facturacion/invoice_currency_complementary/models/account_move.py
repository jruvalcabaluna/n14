
from odoo import api, models, fields, _
from datetime import timedelta
from odoo.exceptions import UserError

class AccountMove(models.Model):
    _inherit = 'account.move'

    def action_correct_amounts(self):
        for move in self:
            reconciled = False
            for line in move.line_ids:
                if line.reconciled:
                    reconciled = True
            for line in move.line_ids:
                print("Estado de conciliación de la linea: " + str(line.reconciled))
                if not reconciled:
                    cont = 0
                    date = line.date
                    print(date)
                    curr_at_date = False

                    while cont < 10:
                        curr_at_date = self.env['res.currency.rate'].search([('name','=',str(date))])
                        print(curr_at_date)
                        if curr_at_date:
                            break
                        date = date + timedelta(days=1)
                        cont += 1
                    
                    tasa = round(1 / curr_at_date[0].rate,2)
                    ac = abs(line.amount_currency)
                    debit = abs(line.debit)
                    credit = abs(line.credit) 

                    print('Amount currency: ' + str(ac) + ', debito: ' + str(debit) + ', Credito: ' + str(credit))
                    if ac > 0:
                        print("Amount currency mayor que 0")              
                        if debit > 0:
                            if debit == ac:
                                print("Debit mayor que 0")
                                print('date: ' + str(line.date) + ' debit: ' + str(line.debit) + ', amount currency: ' + str(line.amount_currency) + ', currency: ' + str(line.currency_id.name))
                                self._cr.execute("update account_move_line set debit = %s, balance = %s, amount_residual = %s, tax_base_amount = %s where id = %s"%(line.debit * tasa, line.balance * tasa, line.amount_residual * tasa, line.tax_base_amount * tasa, line.id))
                                #line.with_context(check_move_validity=False).write({'debit': line.debit * tasa, 'balance': line.balance * tasa, 'amount_residual': line.amount_residual * tasa})
                                
                        if credit > 0:
                            print("Credit mayor que 0")
                            if credit == ac:
                                print('date: ' + str(line.date) + ' credit: ' + str(line.credit) + ', amount currency: ' + str(line.amount_currency) + ', currency: ' + str(line.currency_id.name))
                                self._cr.execute("update account_move_line set credit = %s, balance = %s, amount_residual = %s, tax_base_amount = %s where id = %s"%(line.credit * tasa, line.balance * tasa, line.amount_residual * tasa, line.tax_base_amount * tasa, line.id))
                                #line.with_context(check_move_validity=False).write({'credit': line.credit * tasa , 'balance': line.balance * tasa, 'amount_residual': line.amount_residual * tasa})
                
            print("************************** Poliza corregida **************************************")
            print("Poliza N°" + move.name)


    def action_set_complementary(self):
        for move in self:
            company_curr = move.company_id.currency_id
            print(company_curr)
            line_ids = self.env['account.move.line'].search([('currency_id','!=',company_curr.id)])
            print(line_ids)
            move_ids = []
            complementary_amount = 0
            for line in line_ids:
                curr = line.amount_currency
                print("****************************** Cur amt **********************************")
                print(curr)
                if curr < 0:
                    curr = curr * -1
                if curr > 0:
                    if abs(line.debit) > 0:
                        complementary_amount = abs(curr - line.debit)
                    if abs(line.credit) > 0:
                        complementary_amount = abs(curr - line.credit)

                if line.move_id.id not in move_ids and complementary_amount == 0:
                    move_ids.append(line.move_id.id)

            move_ids = self.env['account.move'].search([('id','in',move_ids),('state','=','posted')])
            print(move_ids)
            tasa = 1
            move_id = False

        for move in move_ids:
            #if move.state == 'posted':
            #    move.button_cancel()

            reconciled = False
            for line in move.line_ids:
                if line.reconciled:
                    reconciled = True
            for line in move.line_ids:
                print("Estado de conciliación de la linea: " + str(line.reconciled))
                if not reconciled:
                    cont = 0
                    date = line.date
                    print(date)
                    curr_at_date = False

                    while cont < 10:
                        curr_at_date = self.env['res.currency.rate'].search([('name','=',str(date))])
                        print(curr_at_date)
                        if curr_at_date:
                            break
                        date = date + timedelta(days=1)
                        cont += 1
                    
                    tasa = round(1 / curr_at_date[0].rate,2)
                    ac = abs(line.amount_currency)
                    debit = abs(line.debit)
                    credit = abs(line.credit) 
                    print('Amount currency: ' + str(ac) + ', debito: ' + str(debit) + ', Credito: ' + str(credit))
                    if ac > 0:
                        print("Amount currency mayor que 0")              
                        if debit > 0:
                            if debit == ac:
                                print("Debit mayor que 0")
                                print('date: ' + str(line.date) + ' debit: ' + str(line.debit) + ', amount currency: ' + str(line.amount_currency) + ', currency: ' + str(line.currency_id.name))
                                self._cr.execute("update account_move_line set debit = %s, balance = %s, amount_residual = %s, tax_base_amount = %s where id = %s"%(line.debit * tasa, line.balance * tasa, line.amount_residual * tasa, line.tax_base_amount * tasa, line.id))
                                #line.with_context(check_move_validity=False).write({'debit': line.debit * tasa, 'balance': line.balance * tasa, 'amount_residual': line.amount_residual * tasa})
                                
                        if credit > 0:
                            print("Credit mayor que 0")
                            if credit == ac:
                                print('date: ' + str(line.date) + ' credit: ' + str(line.credit) + ', amount currency: ' + str(line.amount_currency) + ', currency: ' + str(line.currency_id.name))
                                self._cr.execute("update account_move_line set credit = %s, balance = %s, amount_residual = %s, tax_base_amount = %s where id = %s"%(line.credit * tasa, line.balance * tasa, line.amount_residual * tasa, line.tax_base_amount * tasa, line.id))
                                #line.with_context(check_move_validity=False).write({'credit': line.credit * tasa , 'balance': line.balance * tasa, 'amount_residual': line.amount_residual * tasa})
                
            print("************************** Poliza corregida **************************************")
            print("Poliza N°" + move.name)
            for line in move.line_ids:
                print('Fecha: ' + str(line.date) + ' debito: ' + str(line.debit) + ' credito: ' + str(line.credit) + ', amount currency: ' + str(line.amount_currency) + ', currency: ' + str(line.currency_id.name))
            
            #if move.state == 'draft':
            #    try:
            #        move.action_post()
            #    except Exception as e:
            #        print(e)
            #        dsum = 0
            #        csum = 0
            #        dids = []
            #        cids = []

            #        if move.state == 'posted':
            #            move.button_cancel()

            #        for line in move.line_ids:
            #            debit = abs(line.debit)
            #            credit = abs(line.credit)
            #            if debit > 0:
            #                dids.append(line)
            #                dsum += debit
            #            if credit > 0:
            #                cids.append(line)
            #                csum += credit 

            #            if csum != dsum:
            #                if len(cids) > len(dids):
            #                    for line in dids:
            #                        if line.debit < 0:
            #                            csum = csum * -1
            #                        line.with_context(check_move_validity=False).write({'debit': csum})
            #                if len(dids) > len(cids):
            #                    for line in dids:
            #                        if line.credit < 0:
            #                            dsum = dsum * -1
            #                        line.with_context(check_move_validity=False).write({'debit': csum})

            #        move.action_post()



            print(len(move_ids))
            #raise UserError(_(move_ids))
        return True

class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    complementary_amount = fields.Float(string="Monto complementario")#, compute="_get_complementary_amount")

    # def _get_complementary_amount(self):
    #     for record in self:        
    #         curr = record.amount_currency
    #         print("****************************** Cur amt **********************************")
    #         print(curr)
    #         if curr < 0:
    #             curr = curr * -1
    #         if curr > 0:
    #             if abs(record.debit) > 0:
    #                 record.complementary_amount = abs(curr - record.debit)
    #             if abs(record.credit) > 0:
    #                 record.complementary_amount = abs(curr - record.credit)
    #         else:
    #             record.complementary_amount = 0
     
