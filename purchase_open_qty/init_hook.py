# Copyright 2017 ForgeFlow S.L.
#   (http://www.forgeflow.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

import logging

from odoo.tools.sql import column_exists, create_column

logger = logging.getLogger(__name__)


def pre_init_hook(env):
    """
    The objective of this hook is to speed up the installation
    of the module on an existing Odoo instance.
    """
    store_field_qty_to_receive(env)


def store_field_qty_to_receive(env):
    if column_exists(env.cr, "purchase_order_line", "qty_to_receive"):
        return
    logger.info("Creating field qty_to_receive on purchase_order_line")
    create_column(
        env.cr, "purchase_order_line", "qty_to_receive", "numeric", "Qty to Receive"
    )
    logger.info("Computing values for field qty_to_receive on purchase_order_line")
    # Mirrors PurchaseOrderLine._compute_qty_to_receive, including the
    # conversion of the stock moves' quantities into the line's unit.
    env.cr.execute(
        """
        UPDATE purchase_order_line pol
        SET qty_to_receive =
            CASE
                WHEN (
                    SELECT pt.type
                    FROM product_product pp
                    JOIN product_template pt ON pt.id = pp.product_tmpl_id
                    WHERE pp.id = pol.product_id
                ) = 'service' THEN pol.product_qty - pol.qty_received
                ELSE COALESCE((
                    SELECT SUM(sm.product_uom_qty * sm_uom.factor / pol_uom.factor)
                    FROM stock_move sm
                    JOIN uom_uom sm_uom ON sm_uom.id = sm.product_uom
                    JOIN uom_uom pol_uom ON pol_uom.id = pol.product_uom_id
                    WHERE sm.purchase_line_id = pol.id
                      AND sm.state NOT IN ('cancel', 'done')
                ), 0)
            END
        """
    )
