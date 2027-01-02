# Copyright 2019 Ecosoft Co., Ltd. (http://ecosoft.co.th)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import api, fields, models
from odoo.exceptions import UserError


class WorkAcceptance(models.Model):
    _name = "work.acceptance"
    _inherit = ["mail.thread", "mail.activity.mixin", "portal.mixin"]
    _description = "Work Acceptance"
    _order = "id desc"

    name = fields.Char(required=True, index=True, copy=False, default="New")
    date_due = fields.Datetime(
        string="Due Date",
        required=True,
    )
    date_receive = fields.Datetime(
        string="Received Date",
        default=fields.Datetime.now,
        required=True,
    )
    date_accept = fields.Datetime(string="Accepted Date", readonly=True)
    invoice_ref = fields.Char(string="Invoice Reference", copy=False)
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Vendor",
        required=True,
        change_default=True,
        tracking=True,
    )
    responsible_id = fields.Many2one(
        comodel_name="res.users",
        string="Responsible Person",
        default=lambda self: self.env.user,
        required=True,
        change_default=True,
        tracking=True,
    )
    currency_id = fields.Many2one(
        comodel_name="res.currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
        readonly=True,
    )
    state = fields.Selection(
        selection=[("draft", "Draft"), ("accept", "Accepted"), ("cancel", "Cancelled")],
        string="Status",
        readonly=True,
        index=True,
        copy=False,
        default="draft",
        tracking=True,
    )
    wa_line_ids = fields.One2many(
        comodel_name="work.acceptance.line",
        inverse_name="wa_id",
        string="Work Acceptance Lines",
    )
    notes = fields.Text()
    product_id = fields.Many2one(
        comodel_name="product.product",
        related="wa_line_ids.product_id",
        string="Product",
        readonly=False,
    )
    user_id = fields.Many2one(
        comodel_name="res.users",
        string="Work Acceptance Representative",
        default=lambda self: self.env.user,
        index=True,
        tracking=True,
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        default=lambda self: self.env.company,
        required=True,
        index=True,
    )
    purchase_id = fields.Many2one(
        comodel_name="purchase.order", string="Purchase Order", readonly=True
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = (
                    self.env["ir.sequence"].next_by_code("work.acceptance") or "/"
                )
        return super().create(vals_list)

    def button_accept(self, force=False):
        if self.env.context.get("manual_date_accept"):
            wizard = self.env.ref(
                "purchase_work_acceptance.view_work_accepted_date_wizard"
            )
            return {
                "name": self.env._("Select Accept Date"),
                "type": "ir.actions.act_window",
                "view_mode": "form",
                "res_model": "work.accepted.date.wizard",
                "views": [(wizard.id, "form")],
                "view_id": wizard.id,
                "target": "new",
            }
        self._unlink_zero_quantity()
        date_accept = force or fields.Datetime.now()
        self.write({"state": "accept", "date_accept": date_accept})
        self._update_qty_received()

    def button_draft(self):
        wa_ids = self.env["stock.picking"].search_count([("wa_id", "in", self.ids)])
        if wa_ids:
            raise UserError(
                self.env._(
                    "Unable set to draft this work acceptance. "
                    "You must first cancel the related receipts."
                )
            )
        self.write({"state": "draft"})
        self._update_qty_received()

    def button_cancel(self):
        self.write({"state": "cancel"})
        self._update_qty_received()

    def _update_qty_received(self):
        """Services have no receipt: their received qty is the accepted one.
        Lines received by stock moves are left to the receipts."""
        lines = self.wa_line_ids.purchase_line_id.filtered(
            lambda line: line.qty_received_method == "manual"
        )
        for line in lines:
            line.qty_received = line.qty_accepted

    def _unlink_zero_quantity(self):
        wa_line_zero_quantity = self.wa_line_ids.filtered(
            lambda wa_line: wa_line.product_uom.is_zero(wa_line.product_qty)
        )
        wa_line_zero_quantity.unlink()

    def _get_valid_wa(self, doctype, order_id):
        """Get unused work acceptance records for invoice or picking validation.

        Args:
            doctype (str): Document type ('invoice' or 'picking')
            order_id (int): Purchase order ID

        Returns:
            recordset: Valid work acceptance records that haven't been used
        """
        WorkAcceptance = self.env["work.acceptance"]

        # Early return if no order_id
        if not order_id:
            return WorkAcceptance

        # Get all accepted WAs for this PO in one query
        domain = [
            ("state", "=", "accept"),
            ("purchase_id", "=", order_id),
        ]
        all_wa = WorkAcceptance.search(domain)

        # Return early if no WAs found
        if not all_wa:
            return WorkAcceptance

        # Prefetch related records to avoid N+1 queries
        order = self.env["purchase.order"].browse(order_id)
        if doctype == "invoice":
            used_wa = order.invoice_ids.filtered(
                lambda inv: inv.state in ("draft", "posted")
            ).mapped("wa_id")
        elif doctype == "picking":
            used_wa = order.picking_ids.mapped("wa_id")
        else:
            return all_wa
        return all_wa - used_wa


class WorkAcceptanceLine(models.Model):
    _name = "work.acceptance.line"
    _description = "Work Acceptance Line"
    _order = "id"

    name = fields.Text(string="Description", required=True)
    product_qty = fields.Float(string="Quantity", required=True, digits="Product Unit")
    product_id = fields.Many2one(comodel_name="product.product", required=True)
    product_uom = fields.Many2one(
        comodel_name="uom.uom", string="Product Unit", required=True
    )
    price_unit = fields.Float(string="Unit Price", required=True)
    price_subtotal = fields.Monetary(compute="_compute_amount", string="Subtotal")
    wa_id = fields.Many2one(
        comodel_name="work.acceptance",
        string="WA Reference",
        index=True,
        required=True,
        ondelete="cascade",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner",
        related="wa_id.partner_id",
        string="Partner",
        readonly=True,
    )
    responsible_id = fields.Many2one(
        comodel_name="res.users",
        related="wa_id.responsible_id",
        string="Responsible Person",
        readonly=True,
    )
    currency_id = fields.Many2one(
        related="wa_id.currency_id", string="Currency", readonly=True
    )
    date_due = fields.Datetime(
        related="wa_id.date_due", string="Due Date", readonly=True
    )
    date_receive = fields.Datetime(
        related="wa_id.date_receive", string="Received Date", readonly=True
    )
    date_accept = fields.Datetime(
        related="wa_id.date_accept", string="Accepted Date", readonly=True
    )
    purchase_line_id = fields.Many2one(
        comodel_name="purchase.order.line",
        string="Purchase Order Line",
        ondelete="set null",
        index=True,
        readonly=False,
    )

    @api.depends("price_unit", "product_qty")
    def _compute_amount(self):
        for line in self:
            line.price_subtotal = line.product_qty * line.price_unit
