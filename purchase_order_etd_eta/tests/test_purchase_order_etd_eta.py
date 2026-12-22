# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from datetime import timedelta

from odoo import fields
from odoo.fields import Command

from odoo.addons.base.tests.common import BaseCommon


class TestPurchaseOrderEtdEta(BaseCommon):
    _test_user_groups = None

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.vendor = cls.env["res.partner"].create({"name": "Test Vendor"})
        cls.product = cls.env["product.product"].create({"name": "Test Product"})

    def _create_po(self, **values):
        po_vals = {
            "partner_id": self.vendor.id,
            "date_planned": fields.Datetime.now(),
            "order_line": [
                Command.create(
                    {
                        "name": self.product.name,
                        "product_id": self.product.id,
                        "product_qty": 1.0,
                        "price_unit": 100.0,
                    }
                )
            ],
        }
        po_vals.update(values)
        return self.env["purchase.order"].create(po_vals)

    def test_purchase_order_etd_eta_fields(self):
        etd = fields.Date.today()
        eta = fields.Date.today() + timedelta(days=7)
        note = "Ship ASAP"
        po = self._create_po(
            date_etd=etd,
            date_eta=eta,
            shipping_schedule_note=note,
        )
        self.assertEqual(po.date_etd, etd)
        self.assertEqual(po.date_eta, eta)
        self.assertEqual(po.shipping_schedule_note, note)

    def test_config_settings_hide_expected_arrival(self):
        settings = self.env["res.config.settings"].create(
            {"hide_expected_arrival_when_eta": True}
        )
        self.assertTrue(settings.hide_expected_arrival_when_eta)
        self.assertTrue(self.env.company.hide_expected_arrival_when_eta)
        settings.hide_expected_arrival_when_eta = False
        self.assertFalse(self.env.company.hide_expected_arrival_when_eta)

    def test_display_expected_arrival(self):
        po = self._create_po()
        self.assertTrue(po.display_expected_arrival())
        po.company_id.hide_expected_arrival_when_eta = True
        self.assertTrue(po.display_expected_arrival())
        po.date_eta = fields.Date.today()
        self.assertFalse(po.display_expected_arrival())
        po.date_planned = False
        po.company_id.hide_expected_arrival_when_eta = False
        self.assertFalse(po.display_expected_arrival())

    def test_reports_etd_eta_and_hide_expected_arrival(self):
        po = self._create_po(
            date_etd=fields.Date.today(),
            date_eta=fields.Date.today() + timedelta(days=3),
            shipping_schedule_note="TBD next week",
        )
        po.button_confirm()
        for report in (
            "purchase.report_purchaseorder",
            "purchase.report_purchasequotation",
        ):
            html = (
                self.env["ir.actions.report"]
                ._render_qweb_html(report, po.ids)[0]
                .decode()
            )
            self.assertIn("ETD:", html)
            self.assertIn("ETA:", html)
            self.assertIn("Shipping Schedule Note:", html)
            self.assertIn("TBD next week", html)

        self.env.company.hide_expected_arrival_when_eta = True
        html_po = (
            self.env["ir.actions.report"]
            ._render_qweb_html("purchase.report_purchaseorder", po.ids)[0]
            .decode()
        )
        self.assertNotIn("Expected Arrival:", html_po)

        self.env.company.hide_expected_arrival_when_eta = False
        html_po_visible = (
            self.env["ir.actions.report"]
            ._render_qweb_html("purchase.report_purchaseorder", po.ids)[0]
            .decode()
        )
        self.assertIn("Expected Arrival:", html_po_visible)
