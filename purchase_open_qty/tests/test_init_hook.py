# Copyright 2026 360ERP (<https://www.360erp.com>)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.fields import Command, Datetime
from odoo.tests.common import TransactionCase
from odoo.tools.sql import column_exists

from ..init_hook import pre_init_hook


class TestInitHook(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.unit = cls.env.ref("uom.product_uom_unit")
        cls.dozen = cls.env.ref("uom.product_uom_dozen")
        partner = cls.env["res.partner"].create({"name": "Vendor"})
        product = cls.env["product.product"].create(
            {"name": "Goods", "type": "consu", "uom_id": cls.unit.id}
        )
        service = cls.env["product.product"].create(
            {"name": "Service", "type": "service", "uom_id": cls.unit.id}
        )
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": partner.id,
                "order_line": [
                    Command.create(
                        {
                            "display_type": "line_section",
                            "name": "Section",
                            "product_qty": 0.0,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": product.id,
                            "product_uom_id": cls.dozen.id,
                            "product_qty": 2.0,
                            "price_unit": 1.0,
                            "date_planned": Datetime.now(),
                        }
                    ),
                    Command.create(
                        {
                            "product_id": service.id,
                            "product_uom_id": cls.unit.id,
                            "product_qty": 5.0,
                            "price_unit": 1.0,
                            "date_planned": Datetime.now(),
                        }
                    ),
                ],
            }
        )
        cls.order.button_confirm()
        cls.section_line, cls.goods_line, cls.service_line = cls.order.order_line
        cls.service_line.qty_received = 3.0
        # Make sure the stock move is expressed in a different unit than
        # the purchase line, so that the conversion is covered.
        cls.goods_line.move_ids.write(
            {"product_uom": cls.unit.id, "product_uom_qty": 24.0}
        )

    def test_pre_init_hook(self):
        """The init hook recreates the column with the same values as the compute"""
        lines = self.order.order_line
        self.assertEqual(self.section_line.qty_to_receive, 0.0)
        self.assertEqual(self.goods_line.qty_to_receive, 2.0)
        self.assertEqual(self.service_line.qty_to_receive, 2.0)
        expected = lines.mapped("qty_to_receive")

        # Simulate a database in which the module is not installed yet. DDL is
        # transactional, so the column is restored when the test rolls back.
        self.env.flush_all()
        self.env.cr.execute(
            "ALTER TABLE purchase_order_line DROP COLUMN qty_to_receive"
        )
        pre_init_hook(self.env)
        self.assertTrue(
            column_exists(self.env.cr, "purchase_order_line", "qty_to_receive")
        )
        lines.invalidate_recordset(["qty_to_receive"])
        self.assertEqual(lines.mapped("qty_to_receive"), expected)
