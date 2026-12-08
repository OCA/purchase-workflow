from odoo import fields
from odoo.tests.common import TransactionCase


class TestPurchasePartnerIncoterm(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_obj = cls.env["res.partner"]
        cls.po_model = cls.env["purchase.order"]
        cls.incoterm_model = cls.env["account.incoterms"]

        # Create dummy incoterm
        cls.incoterm = cls.incoterm_model.create(
            {
                "code": "EXW",
                "name": "EX WORKS",
            }
        )

        # Create an address for incoterm
        cls.incoterm_address = cls.partner_obj.create(
            {
                "name": "Incoterm Address",
            }
        )

        # Create a partner with incoterm details
        cls.partner = cls.partner_obj.create(
            {
                "name": "Test Partner",
                "purchase_incoterm_id": cls.incoterm.id,
                "purchase_incoterm_address_id": cls.incoterm_address.id,
                "purchase_incoterm_location": "Test Location",
            }
        )

        # Create a purchase order
        cls.purchase_order = cls.po_model.create(
            {
                "partner_id": cls.partner.id,
            }
        )

    def test_onchange_partner_id(self):
        # Trigger the onchange method
        self.purchase_order.onchange_partner_id()
        # Check if the incoterm fields are set correctly
        self.assertEqual(
            self.purchase_order.incoterm_id, self.partner.purchase_incoterm_id
        )
        self.assertEqual(
            self.purchase_order.incoterm_address_id,
            self.partner.purchase_incoterm_address_id,
        )
        self.assertEqual(
            self.purchase_order.incoterm_location,
            self.partner.purchase_incoterm_location,
        )

    def test_prepare_purchase_order_from_stock_rule_sets_incoterm_fields(self):
        product = self.env["product.product"].create(
            {
                "name": "Product Test",
                "type": "consu",
            }
        )
        supplier = self.env["product.supplierinfo"].create(
            {
                "partner_id": self.partner.id,
                "product_tmpl_id": product.product_tmpl_id.id,
                "min_qty": 1.0,
                "delay": 1,
                "price": 10.0,
            }
        )
        stock_rule = self.env["stock.rule"].search(
            [
                ("action", "=", "buy"),
                ("company_id", "=", self.env.company.id),
                ("picking_type_id", "!=", False),
            ],
            limit=1,
        )
        self.assertTrue(stock_rule, "Expected at least one buy stock rule")

        values = [
            {
                "supplier": supplier._get_seller_info(),
                "procurement_partner": self.partner,
                "date_planned": fields.Datetime.to_string(fields.Datetime.now()),
                "reference_ids": self.env["stock.reference"],
            }
        ]
        po_vals = stock_rule._prepare_purchase_order(
            self.env.company,
            ["Test Origin"],
            values,
        )

        self.assertEqual(po_vals.get("incoterm_id"), self.incoterm.id)
        self.assertEqual(po_vals.get("incoterm_address_id"), self.incoterm_address.id)
        self.assertEqual(po_vals.get("incoterm_location"), "Test Location")

    def test_prepare_purchase_order_from_stock_rule_without_partner(self):
        stock_rule = self.env["stock.rule"].search(
            [
                ("action", "=", "buy"),
                ("company_id", "=", self.env.company.id),
                ("picking_type_id", "!=", False),
            ],
            limit=1,
        )
        self.assertTrue(stock_rule, "Expected at least one buy stock rule")

        values = [
            {
                "supplier": {},
                "procurement_partner": self.env["res.partner"],
                "date_planned": fields.Datetime.to_string(fields.Datetime.now()),
                "reference_ids": self.env["stock.reference"],
            }
        ]
        po_vals = stock_rule._prepare_purchase_order(
            self.env.company,
            ["Test Origin"],
            values,
        )

        self.assertFalse(po_vals.get("partner_id"))
        self.assertNotIn("incoterm_id", po_vals)
        self.assertNotIn("incoterm_address_id", po_vals)
        self.assertNotIn("incoterm_location", po_vals)

    def test_commercial_fields_sync_to_child_contact(self):
        commercial_fields = self.partner_obj._commercial_fields()
        self.assertIn("purchase_incoterm_id", commercial_fields)
        self.assertIn("purchase_incoterm_address_id", commercial_fields)
        self.assertIn("purchase_incoterm_location", commercial_fields)

        child_contact = self.partner_obj.create(
            {
                "name": "Child Contact",
                "parent_id": self.partner.id,
            }
        )
        self.assertEqual(
            child_contact.purchase_incoterm_id, self.partner.purchase_incoterm_id
        )
        self.assertEqual(
            child_contact.purchase_incoterm_address_id,
            self.partner.purchase_incoterm_address_id,
        )
        self.assertEqual(
            child_contact.purchase_incoterm_location,
            self.partner.purchase_incoterm_location,
        )

        child_po = self.po_model.create({"partner_id": child_contact.id})
        self.assertEqual(child_po.incoterm_id, self.partner.purchase_incoterm_id)
        self.assertEqual(
            child_po.incoterm_address_id, self.partner.purchase_incoterm_address_id
        )
        self.assertEqual(
            child_po.incoterm_location, self.partner.purchase_incoterm_location
        )

    def test_automated_po_creation(self):
        auto_po = self.po_model.create({"partner_id": self.partner.id})
        self.assertEqual(auto_po.incoterm_id, self.partner.purchase_incoterm_id)
        self.assertEqual(
            auto_po.incoterm_address_id, self.partner.purchase_incoterm_address_id
        )
        self.assertEqual(
            auto_po.incoterm_location, self.partner.purchase_incoterm_location
        )

    def test_user_override_preserved(self):
        custom_incoterm = self.env.ref("account.incoterm_FCA")
        po_with_custom = self.po_model.create(
            {
                "partner_id": self.partner.id,
                "incoterm_id": custom_incoterm.id,
            }
        )
        self.assertEqual(po_with_custom.incoterm_id, custom_incoterm)

    def test_create_without_partner_id_in_vals(self):
        po = self.po_model.with_context(default_partner_id=self.partner.id).create({})
        self.assertEqual(po.partner_id, self.partner)
        self.assertFalse(po.incoterm_address_id)
