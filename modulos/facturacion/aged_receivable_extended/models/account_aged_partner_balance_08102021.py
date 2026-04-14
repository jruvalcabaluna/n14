# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import models, api, fields, _
from odoo.tools.misc import format_date

from dateutil.relativedelta import relativedelta
from itertools import chain


class ReportAccountAgedPartner(models.AbstractModel):
    _inherit = 'account.aged.partner'

    due_balance_amount = fields.Monetary(string='Saldo por vencer')
    due_balance_percent = fields.Float()
    due_balance_total = fields.Float()
    due_amount = fields.Char(string='Saldo vencido')
    invoice_user_id = fields.Many2one('res.users')
    agent_name = fields.Char(group_operator='max')
    invoice_date = fields.Char()
    invoice_date_due = fields.Char()
    invoice_days_to_due = fields.Char()
    invoice_days_due = fields.Char()

    @api.model
    def _get_sql(self):
        options = self.env.context['report_options']
        print("********************* options ****************")
        print(options)
        print(options.get('date').get('date_to'))
        date = str(options.get('date').get('date_to'))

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
                cast(move.invoice_date as character varying) as invoice_date,
                cast(move.invoice_date_due as character varying) as invoice_date_due,
                case when (move.invoice_date_due - cast('%s' as date)) < 0 then '0' else cast(move.invoice_date_due - cast('%s' as date) as character varying) end as invoice_days_to_due,
                case when (cast('%s' as date) - move.invoice_date_due) < 0 then '0' else cast(cast('%s' as date) - move.invoice_date_due as character varying) end as invoice_days_due,
                (sum(move.amount_residual) + sum(move.amount_residual)) as due_balance_total,
                (select sum(mv.amount_residual) from account_move mv where mv.invoice_date_due >= cast('%s' as date) and mv.partner_id = account_move_line.partner_id and mv.id = move.id) as due_balance_amount,
                case sum(move.amount_residual) when 0 then cast(0 as numeric) 
                else cast((sum(move.amount_residual) / (sum(move.amount_residual) + sum(move.amount_residual))) * 100 as numeric) end as due_balance_percent,
                (select sum(mv.amount_residual) from account_move mv where mv.invoice_date_due <= cast('%s' as date) and mv.partner_id = account_move_line.partner_id and mv.id = move.id) as due_amount,
                move.invoice_user_id AS invoice_user_id,
                partner2.name AS agent_name,
                move.move_type AS move_type,
                move.name AS move_name,
                journal.code AS journal_code,
                account.name AS account_name,
                account.code AS account_code,"""%(date,date,date,date,date,date) + ','.join([("""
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
            JOIN res_users users ON users.id = move.invoice_user_id
            JOIN res_partner partner2 ON partner2.id = users.partner_id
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
            GROUP BY account_move_line.id, partner.id, users.id, partner2.id, trust_property.id, journal.id, move.id, account.id,
                     period_table.period_index, currency_table.rate, currency_table.precision
        """).format(
            move_line_fields=self._get_move_line_fields('account_move_line'),
            currency_table=self.env['res.currency']._get_query_currency_table(options),
            period_table=self._get_query_period_table(options),
        )
        print("********************* query ********************")
        print(query)
        params = {
            'account_type': options['filter_account_type'],
            'sign': 1 if options['filter_account_type'] == 'receivable' else -1,
            'date': options['date']['date_to'],
        }
        #print("***************** params ********************")
        #print(params)
        return self.env.cr.mogrify(query, params).decode(self.env.cr.connection.encoding)
    

    ####################################################
    # COLUMNS/LINES
    ####################################################
    @api.model
    def _get_column_details(self, options):
        print("********** options ******************")
        print(options)
        print(self)
        return [
            self._header_column(),
            #self._field_column('report_date'),
            #self._field_column('journal_code', name="Journal"),
            #self._field_column('account_name', name="Account"),
            #self._field_column('expected_pay_date'),
            self._field_column('invoice_date', sortable=True, name="Fecha factura"),
            self._field_column('invoice_date_due', sortable=True, name="Fecha vencimiento"),
            self._field_column('invoice_days_to_due', sortable=True, name="Dias por vencer"),
            self._field_column('invoice_days_due', sortable=True, name="Dias vencida"),
            self._field_column('due_balance_amount', sortable=True),
            #self._field_column('due_balance_percent'),
            self._field_column('due_amount'),
            self._field_column('agent_name', name="Agente"),
            #self._field_column('period0', name=_("As of: %s") % format_date(self.env, options['date']['date_to'])),
            self._field_column('period1', sortable=True),
            self._field_column('period2', sortable=True),
            self._field_column('period3', sortable=True),
            self._field_column('period4', sortable=True),
            self._field_column('period5', sortable=True),
            self._custom_column(  # Avoid doing twice the sub-select in the view
                name=_('Total'),
                classes=['number'],
                formatter=self.format_value,
                getter=(lambda v: v['period0'] + v['period1'] + v['period2'] + v['period3'] + v['period4'] + v['period5']),
                sortable=True,
            ),
        ]

def _show_line(self, report_dict, value_dict, current, options):
        # Don't display an aml report line with all zero amounts.
        all_zero = all(
            self.env.company.currency_id.is_zero(value_dict[f])
            for f in ['due_balance_amount', 'period0', 'period1', 'period2', 'period3', 'period4', 'period5']
        )
        return super()._show_line(report_dict, value_dict, current, options) and not all_zero

