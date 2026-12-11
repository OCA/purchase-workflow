# Copyright 2026 Akretion France (https://www.akretion.com/)
# @author Alexis de Lattre <alexis.delattre@akretion.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.depends(
        "currency_id",
        "date_approve",
        "date_order",
        "company_id",
        "amount_untaxed",
        "amount_total",
    )
    def _compute_amounts_company_currency(self):
        for order in self:
            order_cur = order.currency_id
            date = (
                order.date_approve
                and fields.Date.to_date(order.date_approve)
                or fields.Date.to_date(order.date_order)
            )
            company = order.company_id
            company_cur = company.currency_id
            order.amount_untaxed_company_currency = order_cur._convert(
                order.amount_untaxed, company_cur, company, date
            )
            order.amount_total_company_currency = order_cur._convert(
                order.amount_total, company_cur, company, date
            )

    company_currency_id = fields.Many2one(
        related="company_id.currency_id", store=True, string="Company Currency"
    )
    amount_untaxed_company_currency = fields.Monetary(
        compute="_compute_amounts_company_currency",
        currency_field="company_currency_id",
        string="Untaxed in Company Currency",
        store=True,
    )
    # The field below became native in odoo 18 (field 'amount_total_cc')
    amount_total_company_currency = fields.Monetary(
        compute="_compute_amounts_company_currency",
        currency_field="company_currency_id",
        string="Total in Company Currency",
        store=True,
    )
