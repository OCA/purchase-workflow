# Copyright 2017-19 Tecnativa - David Vidal
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import models


class ProductProduct(models.Model):
    _inherit = "product.product"

    def _get_last_po_seller_info(self, partner_id=False, company_id=False):
        res = super()._get_last_po_seller_info(
            partner_id=partner_id, company_id=company_id
        )
        if res:
            last_line = self._get_last_po_line(
                partner_id=partner_id, company_id=company_id
            )
            if last_line:
                res.update(
                    {
                        field: last_line[field]
                        for field in self.env[
                            "purchase.order.line"
                        ]._get_multiple_discount_field_names()
                    }
                )
        return res
