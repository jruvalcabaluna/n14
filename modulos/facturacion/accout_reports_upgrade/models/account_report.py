# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# Coded by: Jose de Jesus Ruvalcaba Luna (jruvalcaba.luna@hotmail.com)
#
##########################################################################

from odoo import models, api, fields, _
from odoo.tools.misc import format_date
from datetime import date

from dateutil.relativedelta import relativedelta
from itertools import chain

class AccountMove(models.Model):
    _inherit = 'account.move'

    def _get_diff(self):
        for move in self:
            if (date.today() - move.invoice_date_due).days > 0: 
                move.day_diff = (date.today() - move.invoice_date_due).days
                if (date.today() - move.invoice_date_due).days < 31:
                    move.due_stage = '1' 
                elif (date.today() - move.invoice_date_due).days < 61:
                    move.due_stage = '2' 
                elif (date.today() - move.invoice_date_due).days < 91:
                    move.due_stage = '3' 
                elif (date.today() - move.invoice_date_due).days < 121:
                    move.due_stage = '4' 
                else:
                    move.due_stage = '5' 
            else:
                move.day_diff = '0'

    day_diff = fields.Char(compute="_get_diff",string='Dias vencidos')
    due_stage = fields.Selection([
        ('0','0'),('1','1 - 30'),('2','31 - 60'),('3','61 - 90'),('4','91 - 120'),('5','121+')], 'Etapa', default='0')

class ReportAccountAgedPartner(models.AbstractModel):
    _inherit = 'account.aged.partner'

    inv_ref = fields.Char('Referencia',group_operator='max')
    due_date = fields.Date('Vencimiento')
    user_id = fields.Many2one('res.users',string='Comercial')
    due_days = fields.Char('Dias vencidos',group_operator='max')

    @api.model
    def _get_sql(self):
        options = self.env.context['report_options']
        query = ("""
            SELECT
                {move_line_fields},
                account_move_line.partner_id AS partner_id,
                partner.name AS partner_name,
                COALESCE(trust_property.value_text, 'normal') AS partner_trust,
                COALESCE(account_move_line.currency_id, journal.currency_id) AS report_currency_id,
                account_move_line.payment_id AS payment_id,
                COALESCE(account_move_line.date_maturity, account_move_line.date) AS report_date,
                account_move_line.expected_pay_date AS expected_pay_date,
                move.invoice_date_due AS due_date,
                move.invoice_date - move.invoice_date_due as due_days,
                move.ref AS inv_ref,
                move.invoice_user_id AS user_id,
                move.move_type AS move_type,
                move.name AS move_name,
                journal.code AS journal_code,
                account.name AS account_name,
                account.code AS account_code,""" + ','.join([("""
                CASE WHEN period_table.period_index = {i}
                THEN %(sign)s * ROUND((
                    account_move_line.balance - COALESCE(SUM(part_debit.amount), 0) + COALESCE(SUM(part_credit.amount), 0)
                ) * currency_table.rate, currency_table.precision)
                ELSE 0 END AS period{i}""").format(i=i) for i in range(6)]) + """
            FROM account_move_line
            JOIN account_move move ON account_move_line.move_id = move.id
            JOIN account_journal journal ON journal.id = account_move_line.journal_id
            JOIN account_account account ON account.id = account_move_line.account_id
            JOIN res_partner partner ON partner.id = account_move_line.partner_id
            LEFT JOIN ir_property trust_property ON (
                trust_property.res_id = 'res.partner,'|| account_move_line.partner_id
                AND trust_property.name = 'trust'
                AND trust_property.company_id = account_move_line.company_id
            )
            JOIN {currency_table} ON currency_table.company_id = account_move_line.company_id
            LEFT JOIN LATERAL (
                SELECT part.amount, part.debit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date)s
            ) part_debit ON part_debit.debit_move_id = account_move_line.id
            LEFT JOIN LATERAL (
                SELECT part.amount, part.credit_move_id
                FROM account_partial_reconcile part
                WHERE part.max_date <= %(date)s
            ) part_credit ON part_credit.credit_move_id = account_move_line.id
            JOIN {period_table} ON (
                period_table.date_start IS NULL
                OR COALESCE(account_move_line.date_maturity, account_move_line.date) <= DATE(period_table.date_start)
            )
            AND (
                period_table.date_stop IS NULL
                OR COALESCE(account_move_line.date_maturity, account_move_line.date) >= DATE(period_table.date_stop)
            )
            WHERE account.internal_type = %(account_type)s
            GROUP BY account_move_line.id, partner.id, trust_property.id, journal.id, move.id, account.id,
                     period_table.period_index, currency_table.rate, currency_table.precision
        """).format(
            move_line_fields=self._get_move_line_fields('account_move_line'),
            currency_table=self.env['res.currency']._get_query_currency_table(options),
            period_table=self._get_query_period_table(options),
        )
        params = {
            'account_type': options['filter_account_type'],
            'sign': 1 if options['filter_account_type'] == 'receivable' else -1,
            'date': options['date']['date_to'],
        }

        return self.env.cr.mogrify(query, params).decode(self.env.cr.connection.encoding)
    
    
