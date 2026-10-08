# Copyright 2019 Tecnativa - David Vidal
# Copyright 2022 Tecnativa - Pilar Vargas
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from unittest.mock import patch

from odoo.tests import Form, TransactionCase


class TestPurchaseOrderLineInput(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create(
            {"name": "Test", "purchase_general_discount": 10.0}
        )
        cls.product = cls.env["product.product"].create(
            {"name": "test_product", "type": "service"}
        )
        order_form = Form(cls.env["purchase.order"])
        order_form.partner_id = cls.partner
        with order_form.order_line.new() as line_form:
            line_form.product_id = cls.product
            line_form.product_qty = 1
            line_form.price_unit = 1000.00
        cls.order = order_form.save()
        cls.View = cls.env["ir.ui.view"]

    def test_01_default_partner_discount(self):
        self.order.onchange_partner_id()
        self.assertEqual(
            self.order.general_discount, self.partner.purchase_general_discount
        )

    def test_02_sale_order_values(self):
        self.order.general_discount = 10
        self.order.action_update_general_discount()
        self.assertEqual(self.order.order_line.price_subtotal, 900.00)

    def test_03_get_view_set_default_line_discount_value(self):
        company = self.order.company_id
        company.purchase_general_discount_field = "discount"
        po_form_view_xmlid = "purchase_order_general_discount.purchase_order_form"
        with Form(self.order, po_form_view_xmlid) as order_form:
            order_form.general_discount = 8
            with order_form.order_line.edit(0) as line_form:
                self.assertEqual(line_form.discount, 8)
            order_form.general_discount = 10
            with order_form.order_line.edit(0) as line_form:
                self.assertEqual(line_form.discount, 10)

    def test_04_get_purchase_discount_fields(self):
        Company = self.env["res.company"]
        fields = Company._get_purchase_discount_fields()
        self.assertIn(("discount", "Discount"), fields)

        po_line_model = type(self.env["purchase.order.line"])
        patched_fields = {
            **po_line_model._fields,
            "discount2": True,
            "discount3": True,
        }
        with patch.object(po_line_model, "_fields", patched_fields):
            fields_with_triple = Company._get_purchase_discount_fields()
            self.assertIn(("discount", "Discount"), fields_with_triple)
            self.assertIn(("discount2", "Discount 2"), fields_with_triple)
            self.assertIn(("discount3", "Discount 3"), fields_with_triple)

    def test_05_get_view_without_form_or_order_line(self):
        PurchaseOrder = self.env["purchase.order"]
        # Non-form views should be returned without modifying order_line context.
        arch, _view = PurchaseOrder._get_view(view_type="list")
        self.assertEqual(arch.tag, "list")

        # Form views without an order_line field should be returned unchanged.
        form_without_lines = self.View.create(
            {
                "name": "purchase.order.form.no.lines",
                "model": "purchase.order",
                "type": "form",
                "arch": "<form><field name='partner_id'/></form>",
            }
        )
        arch, _view = PurchaseOrder._get_view(
            view_id=form_without_lines.id, view_type="form"
        )
        self.assertFalse(arch.xpath("//field[@name='order_line']"))
