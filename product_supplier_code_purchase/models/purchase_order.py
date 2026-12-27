# Copyright 2015-17 ForgeFlow, S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models
from odoo.exceptions import AccessError


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    product_supplier_code = fields.Char(
        compute="_compute_product_supplier_code", store=True, readonly=False
    )

    @api.depends("partner_id", "product_id")
    def _compute_product_supplier_code(self):
        for line in self:
            code = ""
            supplier_info = line.product_id.seller_ids.filtered(
                lambda s, line=line: (
                    s.product_id == line.product_id and s.partner_id == line.partner_id
                )
            )
            if supplier_info:
                code = supplier_info[0].product_code or ""
            else:
                supplier_info = line.product_id.seller_ids.filtered(
                    lambda s, line=line: (
                        s.product_tmpl_id == line.product_id.product_tmpl_id
                        and s.partner_id == line.partner_id
                    )
                )
                if supplier_info:
                    code = supplier_info[0].product_code or ""
            line.product_supplier_code = code


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    def button_confirm(self):
        orders = self.filtered(lambda order: order.state in ("draft", "sent"))
        res = super().button_confirm()
        for order in orders:
            order._update_supplier_code()
        return res

    def _update_supplier_code(self):
        for order in self:
            partner = (
                order.partner_id
                if not order.partner_id.parent_id
                else order.partner_id.parent_id
            )
            for line in order.order_line:
                if not line.product_id:
                    continue
                if partner in line.product_id.seller_ids.mapped("partner_id"):
                    seller_info = line.product_id._select_seller(
                        partner_id=line.partner_id,
                        quantity=line.product_qty,
                        date=order.date_order and order.date_order.date(),
                        uom_id=line.uom_id,
                    )
                    seller = seller_info.get("supplierinfo")
                else:
                    seller = order._create_supplierinfo_from_line(line)
                if seller:
                    try:
                        seller.product_code = line.product_supplier_code
                    except AccessError:
                        break

    def _create_supplierinfo_from_line(self, line):
        """Add the order vendor to the product's supplier list from the line."""
        partner = (
            self.partner_id
            if not self.partner_id.parent_id
            else self.partner_id.parent_id
        )
        price = line.price_unit
        template_uom = line.product_id.product_tmpl_id.uom_id
        if line.uom_id != template_uom:
            price = line.uom_id._compute_price(price, template_uom)
        return (
            self.env["product.supplierinfo"]
            .sudo()
            .create(
                {
                    "partner_id": partner.id,
                    "product_id": line.product_id.id,
                    "product_tmpl_id": line.product_id.product_tmpl_id.id,
                    "sequence": max(
                        line.product_id.seller_ids.mapped("sequence") or [0]
                    )
                    + 1,
                    "min_qty": 1.0,
                    "price": price,
                    "currency_id": line.currency_id.id,
                    "discount": line.discount,
                    "delay": 0,
                    "company_id": self.company_id.id,
                    "product_code": line.product_supplier_code,
                }
            )
        )
