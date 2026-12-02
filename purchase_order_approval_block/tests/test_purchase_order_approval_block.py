# Copyright 2017 ForgeFlow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import time

from odoo.tests.common import TransactionCase
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT


class TestPurchaseOrderApprovalBlock(TransactionCase):
    def setUp(self):
        super().setUp()
        # company
        self.company1 = self.env["res.company"].create({"name": "Test Company"})
        self.env = self.env(
            context=dict(
                self.env.context,
                test_base_exception=True,
                allowed_company_ids=[self.company1.id],
            )
        )
        self.users_obj = self.env["res.users"]
        self.po_obj = self.env["purchase.order"]
        self.po_block_obj = self.env["purchase.approval.block.reason"]
        # groups
        self.group_purchase_user = self.env.ref("purchase.group_purchase_user")
        self.group_purchase_manager = self.env.ref("purchase.group_purchase_manager")
        # Partner
        self.partner1 = self.env["res.partner"].create(
            {"name": "Partner 1", "email": "partner1@example.com"}
        )
        # Products
        product_obj = self.env["product.product"]
        uom_unit = self.env.ref("uom.product_uom_unit")
        self.product1 = product_obj.create(
            {
                "name": "Storage Box",
                "standard_price": 14.0,
                "list_price": 15.8,
                "type": "consu",
                "weight": 0.01,
                "uom_id": uom_unit.id,
                "default_code": "E-COM08",
                "description_sale": "Blue plastic bin for flexible office storage",
            }
        )
        self.product2 = product_obj.create(
            {
                "name": "Pedal Bin",
                "standard_price": 10.0,
                "list_price": 47.0,
                "type": "consu",
                "weight": 0.01,
                "uom_id": uom_unit.id,
                "default_code": "E-COM10",
                "description_sale": "Soft-close pedal bin for office use",
            }
        )
        self.product3 = product_obj.create(
            {
                "name": "Conference Chair",
                "standard_price": 28.0,
                "list_price": 33.0,
                "type": "consu",
                "weight": 0.01,
                "uom_id": uom_unit.id,
                "default_code": "E-COM12",
            }
        )
        # Create users
        self.user1_id = self._create_user(
            "user_1", [self.group_purchase_user], self.company1
        )
        self.user2_id = self._create_user(
            "user_2", [self.group_purchase_manager], self.company1
        )
        # Create a PO Block Reason
        self._create_block_reason()

    def _create_block_reason(self):
        self.po_approval_block_reason = self.po_block_obj.create(
            {"name": "Needs Permission", "description": "Permission to validate"}
        )

    def _create_user(self, login, groups, company):
        """Create a user."""
        group_ids = [group.id for group in groups]
        user = self.users_obj.with_context(no_reset_password=True).create(
            {
                "name": "Purchase User",
                "login": login,
                "password": "test",
                "email": "test@yourcompany.com",
                "company_id": company.id,
                "company_ids": [(4, company.id)],
                "group_ids": [(6, 0, group_ids)],
            }
        )
        return user.id

    def _create_purchase(self, line_products):
        """Create a purchase order.
        ``line_products`` is a list of tuple [(product, qty)]
        """
        lines = []
        for product, qty in line_products:
            line_values = {
                "name": product.name,
                "product_id": product.id,
                "product_qty": qty,
                "product_uom_id": product.uom_id.id,
                "price_unit": 100,
                "date_planned": time.strftime(DEFAULT_SERVER_DATETIME_FORMAT),
            }
            lines.append((0, 0, line_values))
        purchase = self.po_obj.create(
            {
                "partner_id": self.partner1.id,
                "order_line": lines,
                "company_id": self.company1.id,
            }
        )
        return purchase
