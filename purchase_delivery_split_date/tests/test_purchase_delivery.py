# Copyright 2014-2016 Numérigraphe SARL
# Copyright 2017 ForgeFlow, S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from freezegun import freeze_time

from odoo import Command
from odoo.fields import Datetime
from odoo.tests import Form

from odoo.addons.purchase_stock.tests.common import PurchaseTestCommon


class TestDeliverySingle(PurchaseTestCommon):
    # The tests also create contacts and pricelists, and change operation types
    _test_user_groups = PurchaseTestCommon._test_user_groups + (
        "base.group_partner_manager",
        "purchase.group_purchase_manager",
        "stock.group_stock_manager",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.product_model = cls.env["product.product"]

        # Create products:
        cls.p1 = cls.product1 = cls.product_model.create(
            {
                "name": "Test Product 1",
                "type": "consu",
                "default_code": "PROD1",
                "standard_price": 10,
            }
        )
        cls.p2 = cls.product2 = cls.product_model.create(
            {
                "name": "Test Product 2",
                "type": "consu",
                "default_code": "PROD2",
                "standard_price": 10,
            }
        )
        cls.p3 = cls.product2 = cls.product_model.create(
            {
                "name": "Test Product 3",
                "type": "consu",
                "default_code": "PROD3",
                "standard_price": 10,
            }
        )
        cls.service_1 = cls.product_model.create(
            {
                "name": "Test Service 1",
                "type": "service",
                "default_code": "SERV1",
                "standard_price": 20,
            }
        )

        # Two dates which we can use to test the features:
        cls.date_sooner = "2015-01-01"
        cls.date_later = "2015-12-13"
        cls.date_3rd = "2015-12-31"

        cls.po = cls.env["purchase.order"].create(
            {
                "partner_id": cls.vendor.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": cls.p1.id,
                            "uom_id": cls.p1.uom_id.id,
                            "name": cls.p1.name,
                            "price_unit": cls.p1.standard_price,
                            "date_planned": cls.date_sooner,
                            "product_qty": 42.0,
                        },
                    ),
                    Command.create(
                        {
                            "product_id": cls.p2.id,
                            "uom_id": cls.p2.uom_id.id,
                            "name": cls.p2.name,
                            "price_unit": cls.p2.standard_price,
                            "date_planned": cls.date_sooner,
                            "product_qty": 12.0,
                        },
                    ),
                    Command.create(
                        {
                            "product_id": cls.p1.id,
                            "uom_id": cls.p1.uom_id.id,
                            "name": cls.p1.name,
                            "price_unit": cls.p1.standard_price,
                            "date_planned": cls.date_sooner,
                            "product_qty": 1.0,
                        },
                    ),
                ],
            }
        )

    def test_01_check_single_date(self):
        """Tests with single date."""
        self.assertEqual(
            len(self.po.picking_ids),
            0,
            "There must not be pickings for the PO when draft",
        )
        self.po.button_confirm()
        self.assertEqual(
            len(self.po.picking_ids),
            1,
            "There must be 1 picking for the PO when confirmed",
        )
        self.assertEqual(
            str(self.po.picking_ids[0].scheduled_date)[:10],
            self.date_sooner,
            "The picking must be planned at the expected date",
        )

    def test_02_adding_line(self):
        # A modification on line product quantity will recompute the
        # date_planned field with the seller (supplierinfo) lead time
        # Check if the original date planned is kept if new date_planned is before

        # We first add a seller to the product
        self.env["product.supplierinfo"].create(
            {
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.p1.product_tmpl_id.id,
            }
        )
        # Set today earlier as planned date
        today = "2015-12-01"
        self.po.date_order = today

        self.po.order_line[0].date_planned = self.date_later

        # Then change the line quantity
        with freeze_time(today):
            self.po.order_line[0].product_qty = 43.0

        # We check the later planned date is kept
        self.assertEqual(
            Datetime.to_datetime("2015-12-13"), self.po.order_line[0].date_planned
        )

    def test_03_check_multiple_dates(self):
        """Tests changing the date of the first line."""
        self.po.order_line[0].date_planned = self.date_later
        self.assertEqual(
            len(self.po.picking_ids),
            0,
            "There must not be pickings for the PO when draft",
        )
        self.po.button_confirm()
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            f"There must be 2 pickings for the PO when confirmed. "
            f"{len(self.po.picking_ids)} found",
        )

        sorted_pickings = sorted(self.po.picking_ids, key=lambda x: x.scheduled_date)
        self.assertEqual(
            str(sorted_pickings[0].scheduled_date)[:10],
            self.date_sooner,
            "The first picking must be planned at the soonest date",
        )
        self.assertEqual(
            str(sorted_pickings[1].scheduled_date)[:10],
            self.date_later,
            "The second picking must be planned at the latest date",
        )

    def test_04_purchase_line_date_change(self):
        self.po.order_line[0].date_planned = self.date_later
        self.po.button_confirm()
        moves = self.env["stock.move"].search(
            [("purchase_line_id", "=", self.po.order_line[0].id)]
        )
        line = self.po.order_line[0]
        line.write({"date_planned": self.date_3rd})
        self.assertEqual(moves.date.strftime("%Y-%m-%d"), self.date_3rd)

    def test_05_group_multiple_picking_same_date(self):
        """Check multiple picking with same planned date are also merged

        This can happen if another module changes the picking planned date
        before the _check_split_pickings is being called from the write method.
        """
        self.po.order_line[0].date_planned = self.date_later
        self.po.button_confirm()
        moves = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        pickings = moves.mapped("picking_id")
        self.assertEqual(len(pickings), 2)
        pickings[1].scheduled_date = pickings[0].scheduled_date
        self.po.order_line[0].date_planned = self.date_sooner
        self.assertEqual(len(moves.mapped("picking_id")), 1)
        self.assertEqual(len(pickings.filtered(lambda r: r.state == "cancel")), 1)

    def test_purchase_line_time_change_nosplit_picking(self):
        self.po.button_confirm()
        line1 = self.po.order_line[0]
        line1.write({"date_planned": Datetime.add(line1.date_planned, minutes=1)})
        self.assertEqual(
            len(self.po.picking_ids),
            1,
            "There must be 1 picking when I change the time",
        )

    def test_06_purchase_line_date_change_split_picking(self):
        self.po.button_confirm()
        line1 = self.po.order_line[0]
        line2 = self.po.order_line[1]
        move1 = self.env["stock.move"].search([("purchase_line_id", "=", line1.id)])
        move2 = self.env["stock.move"].search([("purchase_line_id", "=", line2.id)])

        # Check when date is put later
        line1.write({"date_planned": self.date_later})
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            "There must be 2 pickings when I change the date",
        )
        self.assertEqual(move1.date.strftime("%Y-%m-%d"), self.date_later)
        self.assertEqual(move2.date.strftime("%Y-%m-%d"), self.date_sooner)
        self.assertNotEqual(move1.picking_id, move2.picking_id)
        line2.write({"date_planned": self.date_later})
        self.assertEqual(
            move1.picking_id,
            move2.picking_id,
            "If I change the other line to the same date as the first, "
            "both moves must be in the same picking",
        )
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            "There must be 2 picking as line3 is still sooner",
        )
        # Check move is well assigned
        self.assertEqual("assigned", move2.picking_id.state)
        self.assertTrue(move2.move_line_ids)
        # Now check when date is put sooner
        line1.write({"date_planned": self.date_sooner})
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            "There must be 2 pickings when I change the date",
        )
        self.assertEqual(move1.date.strftime("%Y-%m-%d"), self.date_sooner)
        self.assertEqual(move2.date.strftime("%Y-%m-%d"), self.date_later)
        self.assertNotEqual(move1.picking_id, move2.picking_id)
        line2.write({"date_planned": self.date_sooner})
        self.assertEqual(
            move1.picking_id,
            move2.picking_id,
            "If I change the other line to the same date as the first, "
            "both moves must be in the same picking",
        )
        self.assertEqual(
            len(self.po.picking_ids),
            1,
            "There must be 1 picking",
        )

    def test_07_purchase_line_created_after_confirm(self):
        """Check new line created when order is confirmed.

        When a new line is added on an already `purchased` order
        If it is planned for a non yet existing date in the purchase, a
        new picking should be created.

        """
        self.po.button_confirm()
        self.assertEqual(self.po.state, "purchase")
        new_date = "2016-01-30"
        moves_before = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_before.mapped("picking_id")), 1)
        self.po.order_line = [
            Command.create(
                {
                    "product_id": self.p3.id,
                    "uom_id": self.p3.uom_id.id,
                    "name": self.p3.name,
                    "price_unit": self.p3.standard_price,
                    "date_planned": new_date,
                    "product_qty": 2.0,
                },
            ),
        ]
        moves_after = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_after.mapped("picking_id")), 2)

    def test_08_purchase_line_date_change_tz_aware(self):
        """Check that the grouping  is time zone aware.

        Datetime are always stored in utc in the database.

        """
        self.po.order_line[2].unlink()
        self.po.button_confirm()
        line1 = self.po.order_line[0]
        line2 = self.po.order_line[1]
        brussels_context = {
            "tz": "Europe/Brussels",
        }
        self.assertEqual(len(self.po.picking_ids), 1)
        line1.with_context(**brussels_context).write(
            {"date_planned": "2021-05-05 03:00:00"}
        )
        self.assertEqual(len(self.po.picking_ids), 2)
        # Time difference of at least +1 so  should be same day (1 picking)
        line2.with_context(**brussels_context).write(
            {"date_planned": "2021-05-04 23:00:00"}
        )
        self.assertEqual(len(self.po.picking_ids), 1)

        utc_context = {
            "tz": "Etc/UTC",
        }
        # No time difference so will be another day (2 pickings)
        line1.with_context(**utc_context).write({"date_planned": "2021-05-05 03:00:00"})
        self.assertEqual(len(self.po.picking_ids), 2)
        line2.with_context(**utc_context).write({"date_planned": "2021-05-04 23:00:00"})
        self.assertEqual(len(self.po.picking_ids), 2)

    def test_09_create_from_form(self):
        partner_purchase = self.env["res.partner"].create(
            {"name": "Partner 1 of purchase on create from form"}
        )
        has_order_type = "order_type" in self.env["purchase.order"]._fields
        if has_order_type:
            order_type = self.env.ref("purchase_order_type.po_type_regular")
            if order_type.company_id and order_type.company_id != self.company:
                order_type.company_id = self.company
            partner_purchase["purchase_type"] = order_type

        with Form(self.env["purchase.order"]) as purchase_form:
            purchase_form.partner_id = partner_purchase
        self.assertEqual(purchase_form.partner_id, partner_purchase)

    def test_10_po_with_services(self):
        """Test that no empty pickings are created because of service lines."""
        prev_count = self.env["stock.picking"].search_count([])
        self.env["purchase.order.line"].create(
            {
                "order_id": self.po.id,
                "product_id": self.service_1.id,
                "uom_id": self.service_1.uom_id.id,
                "name": self.service_1.name,
                "price_unit": self.service_1.standard_price,
                "date_planned": self.date_later,
                "product_qty": 15.0,
            }
        )
        self.po.button_confirm()
        post_count = self.env["stock.picking"].search_count([])
        new_pickings = post_count - prev_count
        self.assertEqual(new_pickings, 1)

    def test_11_picking_partner_matches_po_partner(self):
        """Ensure all pickings' partner_id matches the PO partner_id."""
        self.po.order_line[0].date_planned = self.date_later
        self.po.button_confirm()
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            f"There must be 2 pickings for the PO when confirmed. "
            f"{len(self.po.picking_ids)} found",
        )
        for picking in self.po.picking_ids:
            self.assertEqual(
                picking.partner_id,
                self.po.partner_id,
                f"Picking {picking.name} partner_id must match the PO partner_id",
            )

    def test_12_picking_partner_matches_po_dest_address(self):
        """Ensure all pickings' partner_id matches the PO dest_address_id (if set)"""
        # purchase.order.line::_prepare_stock_move_vals
        # assigns partner_id using the value from order_id.dest_address_id
        self.po.dest_address_id = self.po.partner_id
        self.po.order_line[0].date_planned = self.date_later
        self.po.button_confirm()
        self.assertEqual(
            len(self.po.picking_ids),
            2,
            f"There must be 2 pickings for the PO when confirmed. "
            f"{len(self.po.picking_ids)} found",
        )
        for picking in self.po.picking_ids:
            self.assertEqual(
                picking.partner_id,
                self.po.dest_address_id,
                f"Picking {picking.name} partner_id must match the PO dest_address_id",
            )

    def test_13_picking_partner_dropship(self):
        """Ensure pickings for dropship PO have the correct partner_id."""
        location_customer = self.env.ref("stock.stock_location_customers")
        dropship_customer = self.env["res.partner"].create(
            {"name": "Dropship Customer"}
        )
        dropship_partner = self.env["res.partner"].create({"name": "Dropship Partner"})
        self.po.dest_address_id = dropship_customer
        self.po.partner_id = dropship_partner
        self.po.button_confirm()
        # Because the module `stock_dropshipping is not a dependency
        # We need to fake a dropshipping PO by changing the destination location
        # On the operation type and the picking and moves.
        self.po.picking_ids.picking_type_id.default_location_dest_id = location_customer
        self.po.picking_ids.location_dest_id = location_customer
        # Change the date to trigger a new picking
        self.po.order_line[0].date_planned = self.date_later
        for picking in self.po.picking_ids:
            self.assertEqual(
                picking.partner_id,
                dropship_partner,
                f"Picking {picking.name} partner_id must match the dropship address",
            )

    def test_14_purchase_line_created_after_confirm_merge_pickings(self):
        """
        If a line is modified and two different moves in different pickings
         are now compatible, the pickings should be merged.

        """
        self.po.button_confirm()
        self.assertEqual(self.po.state, "purchase")
        new_date = "2016-01-30"
        moves_before = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_before.mapped("picking_id")), 1)
        self.po.order_line = [
            (
                0,
                0,
                {
                    "product_id": self.p3.id,
                    "uom_id": self.p3.uom_id.id,
                    "name": self.p3.name,
                    "price_unit": self.p3.standard_price,
                    "date_planned": new_date,
                    "product_qty": 2.0,
                },
            ),
        ]
        moves_after = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_after.mapped("picking_id")), 2)

        po_line = self.po.order_line.filtered(lambda line: line.product_id == self.p3)
        po_line.write({"date_planned": self.date_sooner})

        moves_after = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_after.mapped("picking_id")), 1)
        for move in moves_after:
            self.assertEqual(move.date, Datetime.to_datetime(self.date_sooner))

    def test_15_purchase_line_created_after_confirm_check_dates(self):
        """

        When a new line is added on an already `purchased` order
        If it is planned for a non yet existing date in the purchase, a
        new picking should be created and the previous dates should not be
        modified.

        """
        self.po.button_confirm()
        self.assertEqual(self.po.state, "purchase")
        new_date = "2016-01-30"
        moves_before = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_before.mapped("picking_id")), 1)
        self.po.order_line = [
            (
                0,
                0,
                {
                    "product_id": self.p3.id,
                    "uom_id": self.p3.uom_id.id,
                    "name": self.p3.name,
                    "price_unit": self.p3.standard_price,
                    "date_planned": new_date,
                    "product_qty": 2.0,
                },
            ),
        ]
        moves_after = self.env["stock.move"].search(
            [("purchase_line_id", "in", self.po.order_line.ids)]
        )
        self.assertEqual(len(moves_after.mapped("picking_id")), 2)

        new_move = moves_after.filtered(lambda line: line.product_id == self.p3)
        self.assertEqual(new_move.date, Datetime.to_datetime(new_date))

        for move in moves_after - new_move:
            self.assertEqual(move.date, Datetime.to_datetime(self.date_sooner))

    def test_16_line_added_with_the_date_of_a_receipt(self):
        self.po.button_confirm()
        receipt = self.po.picking_ids
        self.po.order_line = [
            Command.create(
                {
                    "product_id": self.p3.id,
                    "uom_id": self.p3.uom_id.id,
                    "name": self.p3.name,
                    "date_planned": self.date_sooner,
                    "product_qty": 2.0,
                },
            ),
        ]
        self.assertEqual(self.po.picking_ids, receipt)
        self.assertIn(self.p3, receipt.move_ids.product_id)

    def test_17_printed_receipt_is_not_split(self):
        self.po.button_confirm()
        receipt = self.po.picking_ids
        receipt.printed = True
        self.po.order_line[0].date_planned = self.date_later
        self.assertEqual(self.po.picking_ids, receipt)

    def test_18_later_vendor_date_is_applied(self):
        self.env["product.supplierinfo"].create(
            {
                "partner_id": self.vendor.id,
                "product_tmpl_id": self.p1.product_tmpl_id.id,
                "delay": 30,
            }
        )
        self.po.date_order = "2015-12-01"
        with freeze_time("2015-12-01"):
            self.po.order_line[0].product_qty = 43.0
        self.assertEqual(
            self.po.order_line[0].date_planned.date(),
            Datetime.to_datetime("2015-12-31").date(),
        )

    def test_19_two_steps_reception(self):
        """The transfer that follows the receipts is not split by date"""
        warehouse = self.po.picking_type_id.warehouse_id
        warehouse.reception_steps = "two_steps"
        self.po.order_line[0].date_planned = self.date_later
        self.po.button_confirm()
        self.assertEqual(len(self.po.picking_ids), 2)
        receipts = self.po.order_line.move_ids.picking_id
        receipts.move_ids.picked = True
        receipts.button_validate()
        transfers = receipts.move_ids.move_dest_ids.picking_id
        self.assertEqual(len(transfers), 1)

    def _all_receipts(self):
        """Also the cancelled receipts, that are not linked to the order anymore"""
        return self.env["stock.picking"].search([("origin", "=", self.po.name)])

    def test_20_date_change_keeps_the_other_receipts(self):
        self.po.button_confirm()
        receipt = self.po.picking_ids
        other_lines = self.po.order_line[1:]
        self.po.order_line[0].date_planned = self.date_later
        self.assertEqual(other_lines.move_ids.picking_id, receipt)
        self.assertEqual(len(self.po.picking_ids), 2)
        self.assertEqual(self._all_receipts(), self.po.picking_ids)

    def test_21_rescheduled_receipt_stays_in_one_piece(self):
        self.po.button_confirm()
        self.po.picking_ids.scheduled_date = self.date_later
        self.assertEqual(len(self.po.picking_ids), 1)
        for move in self.po.picking_ids.move_ids:
            self.assertEqual(move.date, Datetime.to_datetime(self.date_later))
            self.assertEqual(move.purchase_line_id.date_planned, move.date)
