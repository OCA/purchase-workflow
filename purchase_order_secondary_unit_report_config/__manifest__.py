# Copyright 2026 Quartile (https://www.quartile.co)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Purchase Order Secondary Unit Report Config",
    "summary": "Apply the secondary unit report settings to purchase orders",
    "version": "18.0.1.0.0",
    "category": "Purchase",
    "license": "AGPL-3",
    "website": "https://github.com/OCA/purchase-workflow",
    "author": "Quartile, Odoo Community Association (OCA)",
    "depends": [
        "purchase_order_secondary_unit",
        "product_secondary_unit_report_config",
    ],
    "data": [
        "security/purchase_order_secondary_unit_report_config_groups.xml",
        "views/purchase_portal_templates.xml",
        "reports/purchase_order_templates.xml",
        "reports/purchase_quotation_templates.xml",
    ],
    "maintainers": ["yostashiro", "aungkokolin1997"],
    "installable": True,
    "auto_install": True,
}
