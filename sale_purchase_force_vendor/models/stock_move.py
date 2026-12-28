# Copyright 2022 Tecnativa - Víctor Martínez
# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import models


class StockMove(models.Model):
    _inherit = "stock.move"

    def _prepare_procurement_values(self):
        """Inject the preferred vendor in case of an MTO that first creates the OUT
        move.
        """
        res = super()._prepare_procurement_values()
        # Get all chained moves to get sale line
        moves = self.browse(list(self._rollup_move_dests({self.id})))
        move_sale = moves.filtered("sale_line_id")[:1]
        if move_sale.sale_line_id.vendor_id:
            res_order_line = move_sale.sale_line_id._prepare_procurement_values()
            res.update({"supplierinfo_id": res_order_line["supplierinfo_id"]})
            if not self.product_id.sudo().seller_ids:
                # The warehouse Buy route is filtered out for products without a
                # vendor, and the forced vendor's supplierinfo is not stored.
                warehouse = res.get("warehouse_id") or self.location_id.warehouse_id
                res["route_ids"] = (
                    res.get("route_ids") or self.env["stock.route"]
                ) | warehouse.buy_pull_id.route_id
        return res
