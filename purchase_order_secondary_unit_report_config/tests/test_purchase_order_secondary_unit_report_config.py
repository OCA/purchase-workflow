# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("post_install", "-at_install")
class TestPurchaseOrderSecondaryUnitReportConfig(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env.user.groups_id |= cls.env.ref("uom.group_uom")
        uom_unit = cls.env.ref("uom.product_uom_unit")
        template = cls.env["product.template"].create(
            {
                "name": "Test Product",
                "uom_id": uom_unit.id,
                "uom_po_id": uom_unit.id,
                "supplier_taxes_id": False,
                "secondary_uom_ids": [
                    Command.create(
                        {"name": "Box 12", "uom_id": uom_unit.id, "factor": 12}
                    )
                ],
            }
        )
        product = template.product_variant_id
        cls.order = cls.env["purchase.order"].create(
            {
                "partner_id": cls.env["res.partner"].create({"name": "Test"}).id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "secondary_uom_id": template.secondary_uom_ids.id,
                            "secondary_uom_qty": 3,
                            "product_qty": 36,
                            "price_unit": 7,
                            "taxes_id": False,
                        }
                    )
                ],
            }
        )
        cls.company = cls.order.company_id

    def _render(self, report_ref):
        html = self.env["ir.actions.report"]._render_qweb_html(
            report_ref, self.order.ids
        )[0]
        return html.decode()

    def test_report_price_display(self):
        """The order report shows the primary price, the secondary one or both."""
        self.assertEqual(self.order.order_line.secondary_uom_price, 84)
        for mode, primary_shown, secondary_shown in (
            ("primary", True, False),
            ("secondary", False, True),
            ("both", True, True),
        ):
            self.company.secondary_uom_price_display_purchase = mode
            html = self._render("purchase.action_report_purchase_order")
            self.assertEqual("7.00" in html, primary_shown, mode)
            self.assertEqual("84.00" in html, secondary_shown, mode)

    def test_report_hide_secondary_qty_column(self):
        """The Second Qty column shows only in primary mode, unless it is hidden."""
        reports = (
            "purchase.action_report_purchase_order",
            "purchase.report_purchase_quotation",
        )
        for report_ref in reports:
            self.assertIn("Second Qty", self._render(report_ref), report_ref)
        self.company.secondary_uom_price_display_purchase = "both"
        for report_ref in reports:
            self.assertNotIn("Second Qty", self._render(report_ref), report_ref)
        self.company.secondary_uom_price_display_purchase = "primary"
        self.company.hide_secondary_uom_column_purchase = True
        for report_ref in reports:
            self.assertNotIn("Second Qty", self._render(report_ref), report_ref)
