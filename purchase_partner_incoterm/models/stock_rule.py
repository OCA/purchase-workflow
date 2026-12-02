# Copyright 2024 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import models


class StockRule(models.Model):
    _inherit = "stock.rule"

    def _prepare_purchase_order(self, company_id, origins, values):
        adapted_values = []
        for val in values:
            v = dict(val)
            supplier = v.get("supplier")
            if isinstance(supplier, models.Model):
                if supplier:
                    if "procurement_partner" not in v:
                        v["procurement_partner"] = supplier.partner_id
                    v["supplier"] = (
                        supplier._get_seller_info()
                        if hasattr(supplier, "_get_seller_info")
                        else {}
                    )
                else:
                    v["supplier"] = {}
            adapted_values.append(v)
        vals = super()._prepare_purchase_order(company_id, origins, values)
        partner_id = vals.get("partner_id")
        if not partner_id:
            return vals
        commercial_partner = (
            self.env["res.partner"].browse(partner_id).commercial_partner_id
        )
        vals["incoterm_id"] = commercial_partner.purchase_incoterm_id.id
        vals["incoterm_address_id"] = commercial_partner.purchase_incoterm_address_id.id
        vals["incoterm_location"] = commercial_partner.purchase_incoterm_location
        return vals
