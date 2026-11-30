# Copyright 2017 ForgeFlow S.L.
#   (http://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo import api, fields, models


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    @api.depends("order_line.qty_to_invoice")
    def _compute_qty_to_invoice(self):
        """The order's qty_to_invoice is derived from its lines"""
        for po in self:
            po.qty_to_invoice = sum(po.order_line.mapped("qty_to_invoice"))

    @api.depends("invoice_status")
    def _compute_pending_qty_to_invoice(self):
        """Any non-zero quantity to bill, also negative (needs a refund)"""
        for po in self:
            po.pending_qty_to_invoice = po.invoice_status == "to invoice"

    @api.depends("order_line.qty_to_receive")
    def _compute_qty_to_receive(self):
        """The order's qty_to_receive is derived from its lines"""
        for po in self:
            qties = po.order_line.mapped("qty_to_receive")
            po.pending_qty_to_receive = any(qty > 0.0 for qty in qties)
            po.qty_to_receive = sum(qties)

    @api.model
    def _search_pending_qty_to_receive(self, operator, value):
        """Search orders with a quantity to receive.

        We don't need to handle value `False` as the framework rewrites it
        to `not in {True}`, then negates the result.
        """
        if operator != "in" or set(value) != {True}:
            return NotImplemented
        return [("order_line.qty_to_receive", ">", 0.0)]

    @api.model
    def _search_pending_qty_to_invoice(self, operator, value):
        if operator != "in" or set(value) != {True}:
            return NotImplemented
        return [("invoice_status", "=", "to invoice")]

    qty_to_invoice = fields.Float(
        compute="_compute_qty_to_invoice",
        string="Qty to Bill",
        default=0.0,
    )
    # Deprecated: use invoice_status == "to invoice" ("Waiting Bills")
    pending_qty_to_invoice = fields.Boolean(
        compute="_compute_pending_qty_to_invoice",
        search="_search_pending_qty_to_invoice",
        string="Pending Qty to Bill (deprecated)",
        help="Deprecated, use the Billing Status 'Waiting Bills' instead.",
    )
    qty_to_receive = fields.Float(
        compute="_compute_qty_to_receive",
        string="Qty to Receive",
        default=0.0,
    )
    pending_qty_to_receive = fields.Boolean(
        compute="_compute_qty_to_receive",
        search="_search_pending_qty_to_receive",
        string="Pending Qty to Receive",
    )
