# Copyright 2026 Akretion France (https://www.akretion.com/)
# @author Alexis de Lattre <alexis.delattre@akretion.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    @api.depends(
        "order_id.currency_id",
        "order_id.date_approve",
        "order_id.date_order",
        "order_id.company_id",
        "price_unit",
        "price_subtotal",
        "display_type",
    )
    def _compute_amounts_company_currency(self):
        for line in self:
            price_subtotal_cc = 0.0
            price_unit_cc = 0.0
            order = line.order_id
            if order and not line.display_type:
                date = (
                    order.date_approve
                    and fields.Date.to_date(order.date_approve)
                    or fields.Date.to_date(order.date_order)
                )
                order_cur = order.currency_id
                company = order.company_id
                company_cur = company.currency_id
                price_subtotal_cc = order_cur._convert(
                    line.price_subtotal, company_cur, company, date
                )
                price_unit_cc = order_cur._convert(
                    line.price_unit, company_cur, company, date
                )
            line.price_subtotal_company_currency = price_subtotal_cc
            line.price_unit_company_currency = price_unit_cc

    company_currency_id = fields.Many2one(
        related="order_id.company_id.currency_id", store=True, string="Company Currency"
    )
    price_subtotal_company_currency = fields.Monetary(
        compute="_compute_amounts_company_currency",
        currency_field="company_currency_id",
        string="Subtotal in Company Currency",
        store=True,
    )
    price_unit_company_currency = fields.Float(
        compute="_compute_amounts_company_currency",
        digits="Product Price",
        string="Unit Price in Company Currency",
        store=True,
    )
