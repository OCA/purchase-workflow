# Copyright 2018 Sergio Teruel <sergio.teruel@tecnativa.com>
# Copyright 2018 Carlos Dauden <carlos.dauden@tecnativa.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import exceptions, fields, models


class PurchaseOrderLineReassignWiz(models.TransientModel):
    _name = "purchase.order.line.reassign.wiz"
    _description = "Wizard to reassign purchase order lines to other PO"

    def _default_partner_id(self):
        active_ids = self.env.context.get("active_ids")
        lines = self.env["purchase.order.line"].browse(active_ids)
        partner = lines[:1].order_id.partner_id
        if lines.filtered(
            lambda line: (line.invoice_lines or line.partner_id != partner)
        ):
            raise exceptions.ValidationError(
                self.env._("Selected line/s are invoiced or they have distinct vendors")
            )
        return partner

    purchase_order_id = fields.Many2one(
        comodel_name="purchase.order",
        string="Move to purchase",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Vendor",
        default=lambda self: self._default_partner_id(),
    )
    allow_different_suppliers = fields.Boolean(
        help="Allow selecting orders from other suppliers."
    )

    def _get_line_fields_to_protect(self):
        """Names of the purchase line fields that keep their values when the lines
        are moved to another order.

        Changing the order triggers the recomputation of the price, discount,
        description and planned date from the vendor pricelist, which would
        overwrite the values agreed on the lines being moved.
        """
        line_fields = self.env["purchase.order.line"]._fields
        return [
            field.name
            for field in self.env.registry.field_computed[line_fields["price_unit"]]
        ]

    def action_apply(self):
        active_ids = self.env.context.get("active_ids")
        lines = self.env["purchase.order.line"].browse(active_ids)
        fields_to_protect = [
            lines._fields[name] for name in self._get_line_fields_to_protect()
        ]
        with self.env.protecting(fields_to_protect, lines):
            lines.write({"order_id": self.purchase_order_id.id})
        return lines
