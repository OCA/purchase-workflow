from odoo import fields
from odoo.tests import Form, TransactionCase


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

        # Skip incoterm assignment when no partner is resolved on the procurement
        empty_values = [
            {
                "supplier": {},
                "procurement_partner": self.env["res.partner"],
                "date_planned": fields.Datetime.to_string(fields.Datetime.now()),
                "reference_ids": self.env["stock.reference"],
            }
        ]
        empty_po_vals = stock_rule._prepare_purchase_order(
            self.env.company,
            ["Test Origin"],
            empty_values,
        )
        self.assertFalse(empty_po_vals.get("partner_id"))
        self.assertNotIn("incoterm_id", empty_po_vals)

        # Empty recordset supplier
        empty_record_values = [
            {
                "supplier": self.env["product.supplierinfo"],
                "procurement_partner": self.env["res.partner"],
                "date_planned": fields.Datetime.to_string(fields.Datetime.now()),
                "date_order": fields.Datetime.to_string(fields.Datetime.now()),
                "reference_ids": self.env["stock.reference"],
            }
        ]
        empty_record_po_vals = stock_rule._prepare_purchase_order(
            self.env.company,
            ["Test Origin"],
            empty_record_values,
        )
        self.assertFalse(empty_record_po_vals.get("partner_id"))
        self.assertNotIn("incoterm_id", empty_record_po_vals)

    def test_automated_po_creation(self):
        with Form(self.po_model) as po_form:
            po_form.partner_id = self.partner
        auto_po = po_form.save()
        self.assertEqual(auto_po.incoterm_id, self.partner.purchase_incoterm_id)
        self.assertEqual(
            auto_po.incoterm_address_id, self.partner.purchase_incoterm_address_id
        )
        self.assertEqual(
            auto_po.incoterm_location, self.partner.purchase_incoterm_location
        )

        # Commercial incoterm fields propagate from parent to child contacts
        child = self.partner_obj.create(
            {
                "name": "Child Contact",
                "parent_id": self.partner.id,
            }
        )
        self.assertEqual(child.purchase_incoterm_id, self.incoterm)
        self.assertEqual(child.purchase_incoterm_address_id, self.incoterm_address)
        self.assertEqual(child.purchase_incoterm_location, "Test Location")

    def test_user_override_preserved(self):
        custom_incoterm = self.env.ref("account.incoterm_FCA")
        po_with_custom = self.po_model.create(
            {
                "partner_id": self.partner.id,
                "incoterm_id": custom_incoterm.id,
            }
        )
        self.assertEqual(po_with_custom.incoterm_id, custom_incoterm)
