from odoo import Command, fields

from odoo.addons.stock.tests.test_report import TestReportsCommon


class TestReportForecast(TestReportsCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.company.purchase_manual_delivery = True
        cls.partner = cls.env["res.partner"].create({"name": "Test Vendor"})
        # Purchase Orders
        cls.po1 = cls.env["purchase.order"].create(
            {
                "partner_id": cls.partner.id,
            }
        )
        cls.po1_line1 = cls.env["purchase.order.line"].create(
            {
                "order_id": cls.po1.id,
                "product_id": cls.product.id,
                "uom_id": cls.product.uom_id.id,
                "name": cls.product.name,
                "price_unit": cls.product.standard_price,
                "date_planned": fields.Datetime.now(),
                "product_qty": 42.0,
            }
        )

    def test_report_forecast(self):
        """PO quantities without deliveries are mentioned on the forecast report"""
        self.po1.button_confirm()
        # Create delivery for a part of the ordered quantity
        wizard = (
            self.env["create.stock.picking.wizard"]
            .with_context(
                active_model="purchase.order",
                active_id=self.po1.id,
                active_ids=self.po1.ids,
            )
            .create({})
        )
        wizard.fill_lines(self.po1.order_line)
        # Transfer a quantity of 12
        wizard.line_ids.qty = 12
        wizard.create_stock_picking()
        picking = self.po1.picking_ids
        picking.move_line_ids.quantity = 12
        picking.button_validate()

        # Create an unvalidated picking with a quantity of 23
        wizard.line_ids.qty = 23
        wizard.create_stock_picking()

        # Checks the report.
        _report_values, docs, _lines = self.get_report_forecast(
            product_template_ids=self.product_template.ids
        )
        product_data = docs["product"][self.product.id]
        self.assertEqual(
            self.sum_dicts(docs["product"], "no_delivery_purchase_qty")["in"], 7
        )
        self.assertEqual(self.sum_dicts(docs["product"], "qty")["in"], 7)
        self.assertEqual(product_data["quantity_on_hand"], 12)
        self.assertEqual(product_data["virtual_available"], 35)
        self.assertEqual(
            product_data["no_delivery_purchase_orders"],
            [{"id": self.po1.id, "name": self.po1.name}],
        )

    def test_report_forecast_multi_company(self):
        """POs of another company are not mentioned on the forecast report"""
        self.po1.button_confirm()
        company2 = self.env["res.company"].create({"name": "Other Company"})
        company2.purchase_manual_delivery = True
        po2 = (
            self.env["purchase.order"]
            .with_company(company2)
            .create(
                {
                    "partner_id": self.partner.id,
                    "company_id": company2.id,
                    "order_line": [
                        Command.create(
                            {
                                "product_id": self.product.id,
                                "uom_id": self.product.uom_id.id,
                                "name": self.product.name,
                                "price_unit": self.product.standard_price,
                                "date_planned": fields.Datetime.now(),
                                "product_qty": 10.0,
                            }
                        )
                    ],
                }
            )
        )
        po2.with_company(company2).button_confirm()
        self.assertTrue(po2.order_line.pending_to_receive)

        _report_values, docs, _lines = self.get_report_forecast(
            product_template_ids=self.product_template.ids
        )
        product_data = docs["product"][self.product.id]
        self.assertEqual(
            self.sum_dicts(docs["product"], "no_delivery_purchase_qty")["in"], 42
        )
        self.assertEqual(
            product_data["no_delivery_purchase_orders"],
            [{"id": self.po1.id, "name": self.po1.name}],
        )
