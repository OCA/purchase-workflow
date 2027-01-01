# Author: Damien Crier
# Copyright 2017 Camptocamp SA
# Copyright 2017-23 ForgeFlow S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import api, models


class StockRule(models.Model):
    _inherit = "stock.rule"

    @api.model
    def _skip_procurement(self, procurement):
        if self._is_subcontracted_service(
            procurement.product_id, procurement.company_id
        ):
            return procurement.product_uom.is_zero(procurement.product_qty)
        return super()._skip_procurement(procurement)

    @api.model
    def _is_subcontracted_service(self, product_id, company=False):
        # The flag is company dependent: read it in the procurement's company
        if company:
            product_id = product_id.with_company(company)
        return (
            product_id.type == "service" and product_id.property_subcontracted_service
        )

    @api.model
    def _get_rule(self, product_id, location_id, values):
        company = values.get("company_id") or location_id.company_id
        if self._is_subcontracted_service(product_id, company):
            warehouse = values.get("warehouse_id") or location_id.warehouse_id
            rule = warehouse.subcontracting_service_proc_rule_id
            if rule:
                return rule
        return super()._get_rule(product_id, location_id, values)
