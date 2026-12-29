# Copyright 2026 KMEE (https://www.kmee.com.br)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.exceptions import ValidationError
from odoo.tests import new_test_user, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestPurchaseTierValidationRfqNumber(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.keep_name_po = False
        cls.env.company.auto_attachment_rfq = False
        cls.reviewer = new_test_user(
            cls.env,
            name="PO Reviewer",
            login="po_tier_reviewer",
            groups="purchase.group_purchase_manager",
        )
        cls.buyer = new_test_user(
            cls.env,
            name="PO Buyer",
            login="po_tier_buyer",
            groups="purchase.group_purchase_user",
        )
        cls.env["tier.definition"].create(
            {
                "model_id": cls.env["ir.model"]._get("purchase.order").id,
                "review_type": "individual",
                "reviewer_id": cls.reviewer.id,
                "definition_domain": "[]",
            }
        )
        cls.vendor = cls.env["res.partner"].create({"name": "Test Vendor"})
        cls.product = cls.env["product.product"].create({"name": "Test Product"})

    def _create_order(self):
        return self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_qty": 1,
                            "price_unit": 10.0,
                        },
                    )
                ],
            }
        )

    def test_confirm_validated_order_renumbers(self):
        order = self._create_order()
        rfq_name = order.name
        self.assertRegex(rfq_name, "RFQ")
        order.request_validation()
        order.with_user(self.reviewer).validate_tier()
        self.assertEqual(order.validation_status, "validated")
        self.assertEqual(order.state, "draft")
        # need_validation has no depends: drop the cache, as a new request would
        order.invalidate_recordset()
        order.with_user(self.buyer).button_confirm()
        self.assertEqual(order.state, "purchase")
        self.assertEqual(order.rfq_number, rfq_name)
        self.assertNotEqual(order.name, rfq_name)
        self.assertEqual(order.name, order.po_number)
        self.assertRegex(order.name, "^P")
        self.assertNotRegex(order.name, "RFQ")

    def test_other_fields_still_blocked_under_validation(self):
        order = self._create_order()
        order.request_validation()
        with self.assertRaises(ValidationError):
            order.write({"partner_ref": "Changed under validation"})

    def test_rename_outside_confirm_blocked(self):
        order = self._create_order()
        order.request_validation()
        with self.assertRaises(ValidationError):
            order.write({"name": "X"})
        order.with_user(self.reviewer).validate_tier()
        self.assertEqual(order.validation_status, "validated")
        self.assertEqual(order.state, "draft")
        with self.assertRaises(ValidationError):
            order.write({"name": "X"})

    def test_confirm_without_tier_requirement_renumbers(self):
        self.env["tier.definition"].search([]).unlink()
        order = self._create_order()
        rfq_name = order.name
        order.button_confirm()
        self.assertEqual(order.state, "purchase")
        self.assertEqual(order.rfq_number, rfq_name)
        self.assertEqual(order.name, order.po_number)
        self.assertNotEqual(order.name, rfq_name)
