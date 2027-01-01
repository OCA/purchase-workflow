# Copyright 2026 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests import Form, tagged

from .common import TestPurchaseSecondaryUnitCommon


@tagged("-at_install", "post_install")
class TestProductTemplateSecondaryUnit(TestPurchaseSecondaryUnitCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.attribute = cls.env["product.attribute"].create(
            {
                "name": "Size",
                "create_variant": "always",
                "value_ids": [
                    Command.create({"name": "S"}),
                    Command.create({"name": "M"}),
                ],
            }
        )
        cls.template = cls.env["product.template"].create(
            {
                "name": "Template with variants",
                "uom_id": cls.product_uom_kg.id,
                "uom_po_id": cls.product_uom_kg.id,
                "attribute_line_ids": [
                    Command.create(
                        {
                            "attribute_id": cls.attribute.id,
                            "value_ids": [Command.set(cls.attribute.value_ids[:1].ids)],
                        }
                    )
                ],
            }
        )
        cls.box = cls.env["product.secondary.unit"].create(
            {
                "name": "Box 10",
                "uom_id": cls.product_uom_unit.id,
                "factor": 10,
                "product_tmpl_id": cls.template.id,
            }
        )

    def test_template_unit_reaches_variants(self):
        with Form(self.template) as template_form:
            template_form.purchase_secondary_uom_id = self.box
        self.template.attribute_line_ids.value_ids = self.attribute.value_ids
        self.assertEqual(
            [
                variant.purchase_secondary_uom_id
                for variant in self.template.product_variant_ids
            ],
            [self.box, self.box],
        )
        order_form = Form(self.env["purchase.order"])
        order_form.partner_id = self.partner
        with order_form.order_line.new() as line:
            line.product_id = self.template.product_variant_ids[-1]
            self.assertEqual(line.secondary_uom_id, self.box)

    def test_unit_of_one_variant_not_used_by_others(self):
        self.template.attribute_line_ids.value_ids = self.attribute.value_ids
        variant, other_variant = self.template.product_variant_ids
        variant.purchase_secondary_uom_id = self.box
        no_unit = self.box.browse()
        order_form = Form(self.env["purchase.order"])
        order_form.partner_id = self.partner
        for product, unit in ((variant, self.box), (other_variant, no_unit)):
            with order_form.order_line.new() as line:
                line.product_id = product
                self.assertEqual(line.secondary_uom_id, unit)

    def test_supplierinfo_unit_of_one_variant_not_used_by_others(self):
        self.template.attribute_line_ids.value_ids = self.attribute.value_ids
        variant, other_variant = self.template.product_variant_ids
        variant.purchase_secondary_uom_id = self.box
        no_unit = self.box.browse()
        for product, unit in ((variant, self.box), (other_variant, no_unit)):
            supplierinfo_form = Form(
                self.env["product.supplierinfo"].with_context(
                    default_product_id=product.id,
                    default_product_tmpl_id=self.template.id,
                )
            )
            self.assertEqual(supplierinfo_form.secondary_uom_id, unit)
