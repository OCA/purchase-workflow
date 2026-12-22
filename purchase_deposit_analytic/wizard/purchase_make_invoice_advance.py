# Copyright 2023 Ecosoft Co., Ltd. (http://ecosoft.co.th)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class PurchaseAdvancePaymentInv(models.TransientModel):
    _inherit = "purchase.advance.payment.inv"

    analytic_distribution = fields.Json()
    analytic_precision = fields.Integer(
        store=False,
        default=lambda self: self.env["decimal.precision"].precision_get(
            "Percentage Analytic"
        ),
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
    )

    @api.model
    def default_get(self, field_list):
        """Default the analytic distribution when every product line of the
        order shares the same one"""
        res = super().default_get(field_list)
        active_id = self.env.context.get("active_id")
        order = self.env["purchase.order"].browse(active_id).exists()
        if not order:
            return res
        res["company_id"] = order.company_id.id
        distributions = order.order_line.filtered(
            lambda line: not line.display_type and not line.is_deposit
        ).mapped("analytic_distribution")
        if distributions and all(dist == distributions[0] for dist in distributions):
            res["analytic_distribution"] = distributions[0] or False
        return res

    def _prepare_advance_purchase_line(self, order, product, tax_ids, amount):
        res = super()._prepare_advance_purchase_line(order, product, tax_ids, amount)
        # Also when empty, so that no analytic distribution model applies
        res["analytic_distribution"] = self.analytic_distribution
        return res
