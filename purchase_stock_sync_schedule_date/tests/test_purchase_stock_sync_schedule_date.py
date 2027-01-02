# Copyright 2024 Akretion (https://www.akretion.com).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from datetime import timedelta

from odoo import fields
from odoo.tests import TransactionCase


class TestPurchaseStockSyncScheduleDate(TransactionCase):
    def test_picking_scheduled_date(self):
        po = self.env.ref("purchase_stock.purchase_order_8")
        new_date = fields.Datetime.now() + timedelta(days=15)
        po.date_planned = fields.Datetime.to_string(new_date)
        po.onchange_date_planned()
        self.assertEqual(po.date_planned, po.order_line[0].date_planned)
        self.assertEqual(po.date_planned, po.picking_ids[0].scheduled_date)
