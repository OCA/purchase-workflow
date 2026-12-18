# Copyright 2018 Tecnativa - Sergio Teruel
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import api, fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    purchase_secondary_uom_id = fields.Many2one(
        comodel_name="product.secondary.unit",
        string="Default secondary unit for purchases",
        compute="_compute_purchase_secondary_uom_id",
        inverse="_inverse_purchase_secondary_uom_id",
        help="In order to set a value, please first add at least one record"
        " in 'Secondary Unit of Measure'",
        domain="[('product_tmpl_id', '=', id), ('product_id', '=', False)]",
        store=True,
    )

    @api.depends(
        "product_variant_ids",
        "product_variant_ids.active",
        "product_variant_ids.purchase_secondary_uom_id",
    )
    def _compute_purchase_secondary_uom_id(self):
        self._compute_template_secondary_uom_field("purchase_secondary_uom_id")

    def _inverse_purchase_secondary_uom_id(self):
        self._inverse_template_secondary_uom_field("purchase_secondary_uom_id")

    @api.onchange("purchase_secondary_uom_id")
    def _onchange_purchase_secondary_uom_id(self):
        return self._onchange_template_secondary_uom_field("purchase_secondary_uom_id")

    def _get_template_secondary_uom_fields(self):
        return super()._get_template_secondary_uom_fields() + [
            "purchase_secondary_uom_id"
        ]
