# Copyright 2026 Akretion
# @author Guillaume MASSON <guillaume.masson@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    def _is_dropship(self):
        return super()._is_dropship() or self.code == "dropship"
