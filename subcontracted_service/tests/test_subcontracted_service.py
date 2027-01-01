# Author: Damien Crier
# Copyright 2017 Camptocamp SA
# Copyright 2017-23 ForgeFlow S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import Command, fields

from odoo.addons.base.tests.common import BaseCommon

from ..init_hook import create_warehouse_stock_rules


class TestSubcontractedService(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.stock_rule_obj = cls.env["stock.rule"]
        cls.obj_warehouse = cls.env["stock.warehouse"]

        # 1. create a supplier
        cls.supplier = cls.env["res.partner"].create({"name": "Test Supplier"})

        # 2. create a service product unconfigured
        cls.pdt_service = cls.env["product.product"].create(
            {
                "name": "Service Subcontracted",
                "type": "service",
                "seller_ids": [
                    Command.create(
                        {
                            "partner_id": cls.supplier.id,
                            "price": 100.0,
                        }
                    )
                ],
            }
        )
        # 3. create a test warehouse
        cls.test_wh = cls.obj_warehouse.create(
            {
                "name": "Test WH",
                "code": "T",
            }
        )
        cls.reference = cls.env["stock.reference"].create({"name": "TEST-REF"})

    def _run_procurement(self, product, rule_obj=None):
        rule_obj = rule_obj or self.stock_rule_obj
        values = {
            "warehouse_id": self.test_wh,
            "company_id": self.test_wh.company_id,
            "date_planned": fields.Datetime.now(),
            "reference_ids": self.reference,
        }
        rule_obj.run(
            [
                rule_obj.Procurement(
                    product,
                    1,
                    product.uom_id,
                    self.test_wh.lot_stock_id,
                    "test",
                    "test",
                    self.test_wh.company_id,
                    values,
                ),
            ]
        )

    def _check_po_line(self):
        po_line = self.env["purchase.order.line"].search(
            [("product_id", "=", self.pdt_service.id)]
        )
        self.assertEqual(len(po_line), 1)
        self.assertEqual(po_line.product_qty, 1)
        self.assertEqual(po_line.product_uom_id, self.pdt_service.uom_id)
        self.assertEqual(po_line.partner_id, self.supplier)
        self.assertEqual(po_line.order_id.reference_ids, self.reference)
        self.assertEqual(po_line.company_id, self.test_wh.company_id)

    def test_wh_stock_rule(self):
        """Tests if the procurement rule for subcontracting services is
        assigned properly to the warehouse."""
        rule = self.test_wh.subcontracting_service_proc_rule_id
        self.assertTrue(
            rule, "Subcontracting Service Rule not assigned to the Warehouse."
        )
        self.assertEqual(rule.action, "buy")
        self.assertEqual(
            rule.picking_type_id.warehouse_id, self.test_wh, "Rule wrongly configured."
        )
        self.assertEqual(rule.location_dest_id, self.test_wh.lot_stock_id)

    def test_post_init_hook(self):
        """The hook does not duplicate the rule of a configured warehouse
        and creates it for one that has none."""
        rule = self.test_wh.subcontracting_service_proc_rule_id
        self.test_wh.subcontracting_service_proc_rule_id = False
        create_warehouse_stock_rules(self.env)
        new_rule = self.test_wh.subcontracting_service_proc_rule_id
        self.assertTrue(new_rule)
        self.assertNotEqual(new_rule, rule)
        create_warehouse_stock_rules(self.env)
        self.assertEqual(self.test_wh.subcontracting_service_proc_rule_id, new_rule)

    def test_service_not_subcontracted_skipped(self):
        """A service that is not subcontracted does not trigger a purchase."""
        self._run_procurement(self.pdt_service)
        po_line = self.env["purchase.order.line"].search(
            [("product_id", "=", self.pdt_service.id)]
        )
        self.assertFalse(po_line)

    def test_subcontracted_service_procurement(self):
        """Test if the subcontracting service procurement rule is correctly
        assigned when creating a procurement for a subcontracted service
        product."""
        self.pdt_service.property_subcontracted_service = True
        self._run_procurement(self.pdt_service)
        self._check_po_line()

    def test_subcontracted_service_procurement2(self):
        """Same without any route on the product."""
        self.pdt_service.property_subcontracted_service = True
        self.pdt_service.route_ids = False
        self._run_procurement(self.pdt_service)
        self._check_po_line()

    def test_subcontracted_service_procurement_company(self):
        """The flag is read in the procurement's company, not the active one."""
        company = self.test_wh.company_id
        other_company = self.env["res.company"].create({"name": "Other Company"})
        self.pdt_service.with_company(company).property_subcontracted_service = True
        rule_obj = self.stock_rule_obj.with_company(other_company)
        self._run_procurement(self.pdt_service.with_env(rule_obj.env), rule_obj)
        self._check_po_line()
