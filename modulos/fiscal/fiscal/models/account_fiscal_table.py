
from odoo import api, models, fields, _
from odoo.exceptions import ValidationError
from datetime import date
import calendar

class AccountFiscalTable(models.Model):
    _name = 'account.fiscal.table'
    _description = 'Calculadora fiscal'

    def _get_year(self):
        year_id = self.env['account.fiscal.year'].sudo().search([], order="id desc", limit=1)
        if year_id:
            return year_id.id
        else:
            return False

    name = fields.Char(string='Nombre')
    period = fields.Selection([
        ('m','Mensual'),
        ('a', 'Anual')], string="Tipo de calculo", default='m')
    month = fields.Selection([
            ('1','Enero'),('2','Febrero'),('3','Marzo'),('4','Abril'),
            ('5','Mayo'),('6','Junio'),('7','Julio'),('8','Agosto'),
            ('9','Septiembre'),('10','Octubre'),('11','Noviembre'),('12','Diciembre')], string="Mes", default=str(int(date.today().month)))
    year_id = fields.Many2one('account.fiscal.year', string="Año", default=_get_year)
    isr_type = fields.Selection([
        ('m','Moral'),
        ('f','Física')], string="Tipo persona para calculo", default='m')
    child_ids = fields.One2many('account.fiscal.table.line','isr_table_id','Conceptos fiscales')
    account_ids = fields.Many2many('account.account', 'account_account_table_rel', 'table_id', 'account_id', string='Cuentas contables', help="Cuentas donde se aplica el rubro fiscal")    
    code_id = fields.Many2one('account.fiscal.code','Codigo fiscal')
    adjustment_type = fields.Selection([
        ('a','Acumulable'),
        ('d','Deducible')], string="Tipo de ajuste") 

    def compute_isr(self):
        for child in self.child_ids:
            child.sudo().unlink()

        code_ids = self.env['account.fiscal.code'].sudo().search([('compute_type','=',self.period)])#('type_code','!=','view')])

        for code in code_ids:
            amount = 0.0
            sequence = 0
            parent_id = False
            parent = False
            if code.factor == 'sum':
                factor = '+'
            if code.factor == 'res':
                factor = '-'
            if code.factor == 'mul':
                factor = 'x'
            if code.factor == 'div':
                factor = '/'
            if code.factor == 'none':
                factor = 'Nulo'

            if code.parent_id:
                print("************************************* parent_id ******************************")
                print(self.id)
                print(code.parent_id)
                print(code.parent_id.id)
                parent_id = self.env['account.fiscal.table.line'].sudo().search([('isr_table_id','=',self.id),('code_id','=',code.parent_id.id)], order="id desc", limit=1)
                print(parent_id)
                if parent_id:
                    parent = parent_id.id

            #if parent_id:
            #    sequence = parent_id.sequence# + 1
            #else:
            sequence = code.sequence

            table_line_id = self.env['account.fiscal.table.line'].sudo().search([('isr_table_id','=',self.id),('name','=',code.name)])
            print("*************************************** table_line_id ***********************************")
            if int(self.month) < 10:
                month_str = '0'+self.month
            else:
                month_str = self.month

            daysInMonth= calendar.monthrange(int(self.year_id.name), int(month_str))[1]
            date_init = '01/%s/%s'%(month_str, str(self.year_id.name))
            date_end = '%s/%s/%s'%(daysInMonth, month_str, str(self.year_id.name))

            for account in code.account_ids:
                move_ids = []
                move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','=',account.id)])
                print('moves')
                print(move_ids)
                if len(move_ids) > 0:
                    for move in move_ids:
                        print("****************************** move vals *******************************")
                        print(move.debit)
                        print(move.credit)
                        print(code.code)
                        if code.factor == 'sum' and move.move_id.state != 'draft':
                            amount += move.credit#.debit Correccion 19-03-2021
                            amount += move.debit
                            
                        if code.factor == 'res' and move.move_id.state != 'draft':
                            if code.code:
                                if 'CANCEL' in code.code:
                                    if move.move_id.state == 'cancel':
                                        amount -= move.credit#.debit Correccion 19-03-2021
                                        amount -= move.debit
                                else:
                                    amount -= move.credit#.debit Correccion 19-03-2021
                                    amount -= move.debit
                            else:
                                amount -= move.credit#.debit Correccion 19-03-2021
                                amount -= move.debit

                            
            level_space = code.level + ' - '
            space_count = 1
            while space_count < int(code.level):
                level_space += '....'
                space_count += 1
            print("******************** level%sspace****************************"%(level_space))
            name = level_space + code.name

            if table_line_id:
                print(table_line_id)
                if parent_id:
                    print(parent_id)
                    table_line_id.sudo().write({'parent_id': code.parent_id.id, 'parent_sequence': code.parent_id.sequence, 'sequence': sequence, 'name':name})
                if not parent_id and code.parent_id:
                    table_line_id.sudo().write({'parent_id': code.parent_id.id, 'parent_sequence': code.parent_id.sequence, 'sequence': sequence, 'name':name})

            if not table_line_id:
                
                self.env['account.fiscal.table.line'].sudo().create({
                    'parent_sequence': code.sequence,
                    'parent_id': code.parent_id.id,
                    'line_parent_id': parent,
                    'name':  name,
                    'factor': factor,
                    'amount': amount,
                    'isr_table_id': self.id,
                    'sequence': sequence,
                    'code_id': code.id,
                    })

        return self.action_set_line_value()

    @api.depends('name')
    def name_get(self):
        """
            Nombre con el que se visualiza el documento desde otros documentos
        """
        res = []
        for record in self:
            name = Mes + ' - ' + record.month if record.period + ' - ' + record.year_id.name == 'm' else record.period + ' - ' + record.year_id.name
            res += [(record.id, name)]
        return res

    def action_set_line_value(self):

        line_ids = self.env['account.fiscal.table.line'].sudo().search([('isr_table_id','=',self.id),('level','in',['6','7','8']),('compute_type','=',self.period),('type_code','!=','view')])
        
        value = 0
        value_isr = 0
        month_str = ''
        faai_ids = []
        faai_code_ids = self.env['account.fiscal.code'].sudo().search([('name','=','Factor de Ajuste Anual por Inflacion')])
        for faai in faai_code_ids:
            faai_ids.append(faai.id)
        if int(self.month) < 10:
            month_str = '0' + self.month
        else:
            month_str = self.month

        daysInMonth= calendar.monthrange(int(self.year_id.name), int(month_str))[1]
        date_init = '01/%s/%s'%(month_str, str(self.year_id.name))
        date_end = '%s/%s/%s'%(daysInMonth, month_str, str(self.year_id.name))

        if self.period == 'a':
            date_init = '01/01/%s'%(str(self.year_id.name))
            date_end = '31/12/%s'%(str(self.year_id.name))

        for line in line_ids:   
                amount_isr = 0.0 
                account_isr_ids = []
                state_isr = 'cancel' if 'Canceladas' in line.name else 'posted'
                
                if line.code_id.id in faai_ids:
                    inpc1_id = self.env['account.fiscal.inpc'].sudo().search([], order="id desc", limit=1)

                    fy2 = str(int(self.year_id.name) - 1)
                    inpc2_name = '12/'+fy2
                    inpc2_id = self.env['account.fiscal.inpc'].sudo().search([('fiscalyear','=',fy2),('name','=',inpc2_name)])
                    if not inpc1_id or not inpc2_id:
                        raise ValidationError(_("Favor revisar que las tablas de inpc esten actualizadas"))
                    amount = ( inpc1_id.value / inpc2_id.value ) - 1
                    print("************************ inpc1_id %s valor %s inpc2_id %s valor %s ****************"%(inpc1_id, inpc1_id.value,inpc2_id, inpc2_id.value,))
                    line.amount = round(amount, 4)
                else:
                    if len(line.code_id.account_ids) > 0:
                        for account in line.code_id.account_ids:
                            account_isr_ids.append(account.id)

                        move_isr_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_isr_ids)])
                        for move in move_isr_ids:
                            if move.move_id.state == state_isr:
                                #print("********************* move %s, id %s, debit %s, credit %s*******************************"%(move.move_id.name, move.id, move.debit, move.credit))
                                amount_isr += move.credit
                                amount_isr += move.debit
                    
                    if line.factor == '+':
                        value_isr += amount_isr
                    elif line.factor == '-':
                        value_isr -= amount_isr

        isr_code_id = self.env['account.fiscal.code'].sudo().search([('name','=','Tasa ISR'),('compute_type','=',self.period)])
        
        isr_line = self.env['account.fiscal.table.line'].sudo().search([('code_id','=',isr_code_id.id),('isr_table_id','=',self.id)])
        
        isr_id = self.env['account.fiscal.isr'].search([('month','=',self.month),('year_id','=',self.year_id.id),('limit_down','<=',value_isr),('limit_top','>=',value_isr)])
        print("************************ isr_code_id %s, isr_line %s, isr_id %s , value_str %s ******************"%(isr_code_id,isr_line,isr_id,value_isr))
        if isr_id:
            isr_line.amount = isr_id.percent

        if self.period == 'a':
            parent_ids = []
            date_init = '01/01/%s'%(str(self.year_id.name))
            date_end = '31/12/%s'%(str(self.year_id.name))
            for line in line_ids:   
                amount = 0.0 
                account_ids = []
                state = 'cancel' if 'Canceladas' in line.name else 'posted'
                if len(line.code_id.account_ids) > 0:
                    for account in line.code_id.account_ids:
                        account_ids.append(account.id)

                    move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_ids)])

                    for move in move_ids:
                        if move.move_id.state == state:
                            #print("********************* move %s, id %s, debit %s, credit %s*******************************"%(move.move_id.name, move.id, move.debit, move.credit))
                            if 'Promedio Anual de Deudas' in line.name:
                                
                                amount += abs(move.amount_residual) / int(month_str)
                            else:
                                amount += move.credit
                                amount += move.debit
                
                print("************************ name %s amount%s ********************************"%(line.name, amount))
                if line.factor == '+':
                    value += amount
                elif line.factor == '-':
                    value -= amount

                if line.code_id.id in faai_ids:
                    pass
                else:
                    line.amount = round(amount, 4)
                if line.line_parent_id not in parent_ids:
                    parent_ids.append(line.line_parent_id)

                if 'Promedio Anual de Deudas' in line.name:
                    pad_id = line
                if 'Promedio Anual de los Creditos' in line.name:
                    pac_id = line

            if pad_id.amount > pac_id.amount:
                self.adjustment_type = 'a'
            else:
                self.adjustment_type = 'd'
            
            value = 0
            if len(parent_ids) > 0:
                level_count = 0
                while level_count < 7:
                    print("*************************** parent_ids %s ***************************"%(parent_ids))
                    parents = []
                    for parent in parent_ids:
                        if parent:
                            print("*************************** parent %s, name %s ***************************"%(parent, parent.name))
                            
                            faai_amount = 0    
                            faai_id = False
                            amount = 0
                            child_ids = self.env['account.fiscal.table.line'].sudo().search([('line_parent_id','=',parent.id)])
                                #print("************************************* child_ids %s **************************"%(child_ids))
                            for child in child_ids:
                                print("************************************* child amount %s, factor %s ***********************"%(child.factor, child.amount))
                                if child.factor == '+':
                                    amount += child.amount
                                    value += child.amount
                                elif child.factor == '-':
                                    amount -= child.amount
                                    value -= child.amount

                                if child.code_id.id in faai_ids:
                                    print("************************ amount %s value %s child name %s ********"%(amount, value, child.name))
                                    faai_amount = child.amount
                                    faai_id = child

                            if faai_id:   
                                if faai_id.code_id.id in faai_ids:
                                    amount = amount * faai_amount
                                
                            parent_code_id = self.env['account.fiscal.code'].sudo().search([('name','=','ISR Causado del Periodo')])
                            if parent.code_id.id == parent_code_id.id:            
                                amount = amount - isr_id.limit_down
                                amount = amount * (isr_id.percent / 100)
                                amount = round(amount + isr_id.amount)

                            parent.amount = amount

                            if 'Deducciones Autorizadas Anuales' in parent.name:
                                daa_id = parent
                            if 'Ingresos Acumulables Anuales' in parent.name:
                                iaa_id = parent

                            if parent.line_parent_id not in parents:
                                parents.append(parent.line_parent_id)
                                #parent_ids.remove(parent)

                    parent_ids = parents
                    #print("*************************** parent_ids %s ***************************"%(parent_ids))
                    level_count += 1
            up_code_id = self.env['account.fiscal.code'].sudo().search([('name','=','Utilidad/Perdida Fiscal')])
            up_id = self.env['account.fiscal.table.line'].sudo().search([('code_id','=',up_code_id.id)])
            up_id.write({'amount': iaa_id.amount-daa_id.amount})
        elif self.period == 'm':
            parent_ids = []
            for line in line_ids:   
                amount = 0.0 
                account_ids = []
                state = 'cancel' if 'Canceladas' in line.name else 'posted'
                if len(line.code_id.account_ids) > 0:
                    for account in line.code_id.account_ids:
                        account_ids.append(account.id)

                    move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_ids)])
                    for move in move_ids:
                        if move.move_id.state == state:
                            #print("********************* move %s, id %s, debit %s, credit %s*******************************"%(move.move_id.name, move.id, move.debit, move.credit))
                            amount += move.credit
                            amount -= move.debit
                print("************************ name %s amount%s ********************************"%(line.name, amount))
                if line.factor == '+':
                    value += amount
                elif line.factor == '-':
                    value -= amount

                line.amount = round(amount, 2)
                if line.line_parent_id not in parent_ids:
                    parent_ids.append(line.line_parent_id)
            print("************************************ value %s *******************************"%(value))
            #raise ValidationError(_(value))
            #isr_line = self.env['account.fiscal.table.line'].sudo().search([('name','=','Tasa ISR')])
            #isr_id = self.env['account.fiscal.isr'].search([('month','=',self.month),('year_id','=',self.year_id.id),('limit_down','<=',value),('limit_top','>=',value)])
            #if isr_id:
            #    isr_line.amount = isr_id.percent

            value = 0
            if len(parent_ids) > 0:
                level_count = 0
                while level_count < 7:
                    print("*************************** parent_ids %s ***************************"%(parent_ids))
                    parents = []
                    for parent in parent_ids:
                        if parent:
                            print("*************************** parent %s, name %s ***************************"%(parent, parent.name))
                            
                                
                            amount = 0
                            child_ids = self.env['account.fiscal.table.line'].sudo().search([('line_parent_id','=',parent.id)])
                                #print("************************************* child_ids %s **************************"%(child_ids))
                            for child in child_ids:
                                print("************************************* child amount %s, factor %s ***********************"%(child.factor, child.amount))
                                if child.factor == '+':
                                    amount += child.amount
                                    value += child.amount
                                elif child.factor == '-':
                                    amount -= child.amount
                                    value -= child.amount

                            parent_code_id = self.env['account.fiscal.code'].sudo().search([('name','=','ISR Causado del Periodo')])
                            if parent.code_id.id == parent_code_id.id:            
                                amount = amount - isr_id.limit_down
                                amount = amount * (isr_id.percent / 100)
                                amount = round(amount + isr_id.amount)

                            parent.amount = amount
                            
                            if parent.line_parent_id not in parents:
                                parents.append(parent.line_parent_id)
                                #parent_ids.remove(parent)

                    parent_ids = parents
                    #print("*************************** parent_ids %s ***************************"%(parent_ids))
                    level_count += 1

                #if line.code_id.factor == 'sum':
                #    value += amount
                #if line.code_id.factor == 'res':
                #    value -= amount
                #if line.code_id.factor == 'mul':
                #    value = value * amount
                #if line.code_id.factor == 'div':
                #    value = value / amount
                #print(amount)
                #print(value)
        return True

class AccountFiscalTableLine(models.Model):
    _name = 'account.fiscal.table.line'
    _description = 'Concepto de calculadora fiscal'
    _order = 'parent_sequence, sequence'

    
    def _get_line_value(self):
        for line in self:
            line.result = 0
        # #raise ValidationError(_(line_ids))
        # for line in self:
        #     level = 9 - int(line.level)
        #     level_count = 0
        #     result = 0.0
        #     amount = 0.0
        #     parent = []
        #     parent.append(line.id)
        #     print(parent)
        #     cont = 0
        #     child_ids = []
        #     child_list = {}
        #     month_str = ''
        #     account_ids = []
        #     if int(line.isr_table_id.month) < 10:
        #         month_str = '0' + line.isr_table_id.month
        #     else:
        #         month_str = line.isr_table_id.month

        #     daysInMonth= calendar.monthrange(int(line.isr_table_id.year_id.name), int(month_str))[1]
        #     date_init = '01/%s/%s'%(month_str, str(line.isr_table_id.year_id.name))
        #     date_end = '%s/%s/%s'%(daysInMonth, month_str, str(line.isr_table_id.year_id.name))

        #     if len(line.code_id.account_ids) > 0:
        #         for account in line.code_id.account_ids:
        #             account_ids.append(account.id)

        #         move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_ids)])
        #         for move in move_ids:
        #             if move.move_id.state == 'posted':
        #                 print("********************* move %s, id %s, debit %s, credit %s*******************************"%(move.move_id.name, move.id, move.debit, move.credit))
        #                 amount += move.credit
        #                 amount -= move.debit
            
        #     while level_count < level:
        #         if len(child_ids) > 0:
        #             for child in child_ids:
        #                 print("*************** child %s, nivel %s, padre %s ****************"%(child.name,child.level,line.code_id.name))

        #         elif line.code_id.child_ids:    
        #             for child in line.code_id.child_ids:
        #                 print("**************************** si tiene codigos hijos ********************** nivel %s"%(line.code_id.level))
        #                 print("*************** child %s, nivel %s, padre %s ****************"%(child.name,child.level,line.code_id.name))

        #                 #child_list = {'id': child.id,'level':child.level, 'parent':line.code_id.id}
        #                 #child_ids.append(child_list)
        #                 child_ids.append(child)

        #         level_count += 1
        #     #raise ValidationError(_(child_ids))
        #     if line.name in ['Pago Provisional Mensual', 'ISR Causado del Periodo']:

        #         code_id = self.env['account.fiscal.code'].search([('name','=','Tasa ISR')])
        #         for account in code_id.account_ids:
        #             account_ids.append(account.id)
                
        #         move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_ids)])
        #         for move in move_ids:
        #             if move.move_id.state == 'posted':
        #                 amount += move.credit
        #                 amount -= move.debit
                
        #         isr_id = self.env['account.fiscal.isr'].search([('month','=',line.isr_table_id.month),('year_id','=',line.isr_table_id.year_id.id),('limit_down','<=',amount),('limit_top','>=',amount)])
                
        #         #if isr_id:
        #         #    result = isr_id.percent    
        #         amount = amount - isr_id.limit_down
        #         amount = amount * (isr_id.percent / 100)
        #         amount = amount + isr_id.amount
        #         #raise ValidationError(_(amount))
        #         line.result = amount
        #         return True

        #     if 'Tasa ISR' in line.name:

                
        #         for account in line.code_id.account_ids:
        #             account_ids.append(account.id)
                
        #         move_ids = self.env['account.move.line'].search([('date','>=',date_init),(('date','<=',date_end)),('account_id','in',account_ids)])
        #         for move in move_ids:
        #             if move.move_id.state == 'posted':
        #                 amount += move.credit
        #                 amount -= move.debit
                
        #         isr_id = self.env['account.fiscal.isr'].search([('month','=',line.isr_table_id.month),('year_id','=',line.isr_table_id.year_id.id),('limit_down','<=',amount),('limit_top','>=',amount)])
                
        #         if isr_id:
        #             result = isr_id.percent    
        #         line.result = result
        #         return True
        #     while result == 0.0:
        #         line_ids = self.env['account.fiscal.table.line'].search([('line_parent_id','in',parent)])
        #         print("*************************** line ids ************************")
        #         print(line_ids)
        #         print(line)
        #         print(line.amount)
        #         print(line.name)
        #         if line_ids:

        #             for child in line_ids:
        #                 result += round(child.amount, 2)
                   
        #             if result == 0.0:
        #                 parent = []
        #                 for child in line_ids:
        #                     print("************************************* child ****************************")
        #                     print(child.id)
        #                     parent.append(child.id)


        #             print("****************************** result ***********************")
        #             print(result)
        #             print("***************************** line id ************************")
        #             print(line.id)
        #             print("***************************** parent *******************")
        #             print(parent)

        #         if not line_ids:
        #             if line.amount > 0 or line.amount < 0:
        #                 result = line.amount
        #             else:
        #                 break
        #     #if not line_ids:
        #     #    result = line.amount
        #     line.result = round(result, 2)

    name = fields.Char(string="Nombre")
    parent_id = fields.Many2one('account.fiscal.code','Padre')
    line_parent_id = fields.Many2one('account.fiscal.table.line','Padre')
    parent_sequence = fields.Integer('Secuencia padre')
    factor = fields.Char(string="Factor")
    amount = fields.Float(string="Monto", digits=(20,4))
    result = fields.Float(compute='_get_line_value', string='Resultado')
    isr_table_id = fields.Many2one('account.fiscal.table', string="Calculadora fiscal")
    sequence = fields.Integer('Secuencia')
    code_id = fields.Many2one('account.fiscal.code','Codigo fiscal')
    level = fields.Selection(related="code_id.level",string="Nivel")
    compute_type = fields.Selection(related='code_id.compute_type',string="Tipo de computo")
    type_code = fields.Selection(related="code_id.type_code", string="Tipo de codigo")

class AccountFiscalYear(models.Model):
    _name = 'account.fiscal.year'
    _description = 'Años fiscales'

    name = fields.Char('Año')

class AccountAccount(models.Model):
    _inherit='account.account'

    table_id = fields.Many2many('account.fiscal.table', 'account_fiscal_table_rel', 'account_id', 'table_id', string='Calduladoras Fiscales', help="Rubros fiscales de la cuenta")
    