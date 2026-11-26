# Copyright 2015-2017 Tecnativa - Pedro M. Baeza
# Copyright 2021 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)
from odoo import Command, fields

from odoo.addons.base.tests.common import BaseCommon


class TestProcurementPurchaseNoGrouping(BaseCommon):
    _test_user_groups = (
        "base.group_system",
        "purchase.group_purchase_user",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env["product.category"].create({"name": "Test category"})
        cls.partner = cls.env["res.partner"].create({"name": "Test partner"})
        cls.product_1 = cls._create_product(
            cls, "Test product 1", cls.category, cls.partner
        )
        cls.product_2 = cls._create_product(
            cls, "Test product 2", cls.category, cls.partner
        )
        cls.location = cls.env.ref("stock.stock_location_stock")
        cls.picking_type = cls.env.ref("stock.picking_type_in")
        cls.origin = "Manual Replenishment"
        cls.prev_orders = cls.env["purchase.order"].search(
            [("origin", "=", cls.origin)]
        )
        cls.stock_location_route = cls.env.ref("purchase_stock.route_warehouse0_buy")
        cls.stock_rule = cls.stock_location_route.rule_ids[0]
        cls.values = {
            # FIXME: Core doesn't find correctly supplier if not recordset
            "company_id": cls.env.user.company_id,
            "date_planned": fields.Datetime.now(),
        }

    def _create_product(self, name, category, partner):
        product = self.env["product.product"].create(
            {
                "name": name,
                "categ_id": category.id,
                "seller_ids": [(0, 0, {"partner_id": partner.id, "min_qty": 1.0})],
            }
        )
        return product

    def _run_procurement(self, product, **extra_values):
        procurement = self.env["stock.rule"].Procurement(
            product,
            1,
            product.uom_id,
            self.location,
            False,
            self.origin,
            self.env.company,
            {**self.values, **extra_values},
        )
        rule = self.env["stock.rule"]._get_rule(
            procurement.product_id, procurement.location_id, procurement.values
        )
        self.stock_rule._run_buy([(procurement, rule)])

    def _set_system_grouping(self, grouping):
        self.env.company.procured_purchase_grouping = grouping

    def _search_purchases(self):
        return self.env["purchase.order"].search(
            [("origin", "=", self.origin), ("id", "not in", self.prev_orders.ids)]
        )

    def test_procurement_grouped_purchase(self):
        self.category.procured_purchase_grouping = "standard"
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(
            len(orders),
            1,
            "Procured purchase orders are not the same",
        )
        self.assertEqual(
            len(orders.order_line),
            2,
            "Procured purchase orders lines are not the same",
        )

    def test_procurement_system_grouped_purchase(self):
        self.category.procured_purchase_grouping = None
        self._set_system_grouping("standard")
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 1, "Procured purchase orders are not the same")
        self.assertEqual(
            len(orders.order_line),
            2,
            "Procured purchase orders lines are the same",
        )

    def test_procurement_no_grouping_line_purchase(self):
        self.category.procured_purchase_grouping = "line"
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 1, "Procured purchase orders are not the same")
        self.assertEqual(
            len(orders.order_line), 3, "Procured purchase orders lines are the same"
        )
        # We are simulating the dropshipping use case, such that when a confirmed sales
        # order modifies a sales order line, it must NOT create an additional purchase
        # order line; instead, it must modify the existing one.
        line_2 = orders.order_line.filtered(lambda x: x.product_id == self.product_2)
        self.assertEqual(line_2.product_uom_qty, 1)
        reference = self.env["stock.reference"].create({"name": "test"})
        orders.write({"reference_ids": [Command.set(reference.ids)]})
        self._run_procurement(self.product_2, reference_ids=orders.reference_ids)
        self.assertEqual(len(orders.order_line), 3)
        lines_2 = orders.order_line.filtered(lambda x: x.product_id == self.product_2)
        self.assertEqual(len(lines_2), 1)
        self.assertEqual(lines_2.product_uom_qty, 2)

    def test_procurement_system_no_grouping_line_purchase(self):
        self.category.procured_purchase_grouping = None
        self._set_system_grouping("line")
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 1, "Procured purchase orders are not the same")
        self.assertEqual(
            len(orders.order_line), 3, "Procured purchase orders lines are the same"
        )

    def test_procurement_no_grouping_order_purchase(self):
        self.category.procured_purchase_grouping = "order"
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(
            len(orders),
            3,
            "Procured purchase orders are the same",
        )
        self.assertEqual(
            len(orders.mapped("order_line")),
            3,
            "Procured purchase orders lines are the same",
        )
        move = self.env["stock.move"].create(
            {
                "product_id": self.product_1.id,
                "uom_id": self.product_1.uom_id.id,
                "location_id": self.location.id,
                "location_dest_id": self.location.id,
            }
        )
        domain = self.stock_rule._make_po_get_domain(
            self.env.company,
            {**self.values, "grouping": "order", "move_dest_ids": move},
            self.partner,
        )
        self.assertIn(("id", "=", -move.id), domain)

    def test_procurement_system_no_grouping_order_purchase(self):
        self.category.procured_purchase_grouping = None
        self._set_system_grouping("order")
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 3, "Procured purchase orders are the same")
        self.assertEqual(
            len(orders.mapped("order_line")),
            3,
            "Procured purchase orders lines are the same",
        )

    def test_procurement_products_same_category(self):
        self.category.procured_purchase_grouping = "product_category"
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        self._run_procurement(self.product_1)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 1)
        self.assertEqual(len(orders.mapped("order_line")), 2)
        domain_no_supplier = self.stock_rule._make_po_get_domain(
            self.env.company,
            {**self.values, "grouping": "product_category"},
            self.partner,
        )
        self.assertFalse(
            any(
                term[0] == "order_line.product_id.categ_id"
                for term in domain_no_supplier
            )
        )
        domain_no_suppinfo = self.stock_rule._make_po_get_domain(
            self.env.company,
            {
                **self.values,
                "grouping": "product_category",
                "supplier": {"delay": 0},
            },
            self.partner,
        )
        self.assertFalse(
            any(
                term[0] == "order_line.product_id.categ_id"
                for term in domain_no_suppinfo
            )
        )

    def test_procurement_system_products_same_category(self):
        self.category.procured_purchase_grouping = None
        self._set_system_grouping("product_category")
        self._run_procurement(self.product_1)
        self._run_procurement(self.product_2)
        self._run_procurement(self.product_1)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 1)
        self.assertEqual(len(orders.mapped("order_line")), 2)

    def test_procurement_products_distinct_category(self):
        self.category.procured_purchase_grouping = "product_category"
        category2 = self.category.copy()
        self._run_procurement(self.product_1)
        self.product_2.categ_id = category2.id
        self._run_procurement(self.product_2)
        self._run_procurement(self.product_1)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 2)

    def test_procurement_system_products_distinct_category(self):
        self.category.procured_purchase_grouping = None
        self._set_system_grouping("product_category")
        category2 = self.category.copy()
        self._run_procurement(self.product_1)
        self.product_2.categ_id = category2.id
        self._run_procurement(self.product_2)
        self._run_procurement(self.product_1)
        orders = self._search_purchases()
        self.assertEqual(len(orders), 2)
