# Copyright 2015 Alex Comba - Agile Business Group
# Copyright 2017 Tecnativa - vicent.cubells@tecnativa.com
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import fields
from odoo.tests import Form

from odoo.addons.base.tests.common import BaseCommon


class TestPurchaseOrderLineDescription(BaseCommon):
    # Since 20.0, BaseCommon runs the tests with a new user that has only
    # these groups. A purchase user is needed to create purchase orders.
    _test_user_groups = ("base.group_user", "purchase.group_purchase_user")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner = cls.env["res.partner"].create(
            {
                "name": "Test partner",
            }
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Product",
                "default_code": "REF-1",
                "standard_price": 10,
                "description_purchase": "description for purchase",
            }
        )
        res_users_purchase_user = cls.env.ref("purchase.group_purchase_user")
        cls.test_user = cls.env["res.users"].create(
            {
                "name": "test",
                "login": "test",
                "group_ids": [(6, 0, [res_users_purchase_user.id])],
            }
        )
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": cls.product.id,
                            "name": cls.product.name,
                            "price_unit": 79.80,
                            "product_qty": 15.0,
                            "uom_id": cls.env.ref("uom.product_uom_unit").id,
                            "date_planned": fields.Date.today(),
                        },
                    )
                ],
            }
        )

    def test_onchange_product_id(self):
        self.assertEqual(self.product.name, self.order.order_line[0].name)
        # Test onchange product
        self.order.order_line[0].sudo().onchange_product_id()
        self.assertEqual(
            self.product.description_purchase, self.order.order_line[0].name
        )

    def test_label_is_the_description(self):
        line = self.order.order_line[0]
        line.sudo().onchange_product_id()
        self.assertEqual(line.label, "description for purchase")
        # Without a description, the label still shows the product
        line.sudo().name = False
        self.assertEqual(line.label, "[REF-1] Product")

    def test_reports_print_description_only(self):
        # The printed order must not start with the product reference and name
        self.order.order_line[0].sudo().onchange_product_id()
        report = self.env["ir.actions.report"]
        for report_name in (
            "purchase.report_purchaseorder",
            "purchase.report_purchasequotation",
        ):
            html = report._render_qweb_html(report_name, self.order.ids)[0].decode()
            self.assertIn("description for purchase", html)
            self.assertNotIn("REF-1", html)

    def test_translated_description(self):
        """PO description rendered in supplier lang."""
        self.env["res.lang"].sudo()._activate_lang("es_ES")
        self.order.partner_id.sudo().lang = "es_ES"
        self.product.sudo().with_context(
            lang="es_ES"
        ).description_purchase = "descripción para compras"
        with Form(self.order.sudo()) as order, order.order_line.new() as line:
            line.product_id = self.product
            self.assertEqual(line.name, "descripción para compras")
