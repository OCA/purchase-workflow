# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.model
    def _get_under_validation_exceptions(self):
        res = super()._get_under_validation_exceptions()
        # purchase_rfq_number writes these fields in button_confirm before the
        # state changes, while the order is still under validation. Allow it
        # only during confirmation.
        if self.env.context.get("rfq_number_renumbering"):
            res = res + ["name", "rfq_number", "po_number"]
        return res

    def button_confirm(self):
        return super(
            PurchaseOrder, self.with_context(rfq_number_renumbering=True)
        ).button_confirm()
