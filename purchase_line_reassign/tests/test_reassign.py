# Copyright 2019 Alexandre Díaz <alexandre.diaz@tecnativa.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/lgpl).
from odoo import Command, fields
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase


class TestReassign(TransactionCase):
    def test_reassign(self):
        vendor = self.env["res.partner"].create(
            {
                "name": "Vendor Test",
            }
        )
        product = self.env["product.product"].create(
            {
                "name": "Product Test",
            }
        )
        purchase_from = self.env["purchase.order"].create(
            {
                "partner_id": vendor.id,
                "order_line": [
                    Command.create(
                        {
                            "name": "Test Product",
                            "product_id": product.id,
                            "product_qty": 2,
                            "price_unit": 150.00,
                            "date_planned": fields.Datetime.now(),
                            "uom_id": self.env.ref("uom.product_uom_unit").id,
                        },
                    )
                ],
            }
        )
        purchase_to = self.env["purchase.order"].create(
            {
                "partner_id": vendor.id,
            }
        )
        pl_reassign = (
            self.env["purchase.order.line.reassign.wiz"]
            .with_context(active_ids=purchase_from.order_line.ids)
            .create(
                {
                    "purchase_order_id": purchase_to.id,
                }
            )
        )
        pl_reassign.action_apply()
        self.assertFalse(len(purchase_from.order_line))
        self.assertTrue(len(purchase_to.order_line))

        vendor2 = self.env["res.partner"].create({"name": "Vendor Test 2"})
        purchase_other = self.env["purchase.order"].create(
            {
                "partner_id": vendor2.id,
                "order_line": [
                    Command.create(
                        {
                            "name": "Test Product",
                            "product_id": product.id,
                            "product_qty": 1,
                            "price_unit": 100.00,
                            "date_planned": fields.Datetime.now(),
                            "uom_id": self.env.ref("uom.product_uom_unit").id,
                        }
                    )
                ],
            }
        )
        with self.assertRaises(ValidationError):
            self.env["purchase.order.line.reassign.wiz"].with_context(
                active_ids=(purchase_to.order_line + purchase_other.order_line).ids
            ).create({"purchase_order_id": purchase_from.id})
