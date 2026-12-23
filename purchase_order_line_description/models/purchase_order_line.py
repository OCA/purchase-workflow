# Copyright 2015 Alex Comba - Agile Business Group
# Copyright 2017 Tecnativa - vicent.cubells@tecnativa.com
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    def _get_product_purchase_description(self, product_lang):
        name = super()._get_product_purchase_description(product_lang)
        if product_lang.description_purchase:
            name = product_lang.description_purchase
        return name

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move=move)
        # Odoo prepends the product name when the description doesn't contain it:
        # keep the description of the order line
        if res.get("display_type") == "product" and not self.is_downpayment:
            res["name"] = self.name
        return res
