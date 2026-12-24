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

    def _compute_label(self):
        super()._compute_label()
        # The core puts the product reference and name before the description:
        # keep only the description, as the printed orders show the label
        for line in self.filtered(lambda line: line.product_id and line.name):
            line.label = line.name
