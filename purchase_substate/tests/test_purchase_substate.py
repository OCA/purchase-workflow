# Copyright 2019 Akretion Mourad EL HADJ MIMOUNE
# Copyright 2020 Ecosoft (<http://ecosoft.co.th>)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests.common import TransactionCase, new_test_user


class TestBaseSubstate(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        target_draft = cls.env.ref("purchase_substate.target_state_value_draft")
        target_purchase = cls.env.ref("purchase_substate.target_state_value_purchase")
        # Negative sequences take precedence over the substates of the demo data
        cls.substate_under_nego, cls.substate_won, cls.substate_valid_docs = cls.env[
            "base.substate"
        ].create(
            [
                {
                    "name": "In negotiation",
                    "sequence": -3,
                    "target_state_value_id": target_draft.id,
                },
                {
                    "name": "Won",
                    "sequence": -2,
                    "target_state_value_id": target_draft.id,
                },
                {
                    "name": "To validate legal documents",
                    "sequence": -1,
                    "target_state_value_id": target_purchase.id,
                },
            ]
        )
        purchase_user = new_test_user(
            cls.env, login="substate_user", groups="purchase.group_purchase_user"
        )
        cls.substate_test_purchase = cls.env["purchase.order"].with_user(purchase_user)
        cls.partner = cls.env["res.partner"].create({"name": "Test vendor"})
        cls.product = cls.env["product.product"].create({"name": "Test"})

    def test_purchase_order_substate(self):
        po_test1 = self.substate_test_purchase.create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "price_unit": 120.0,
                            "product_qty": 1.5,
                        }
                    )
                ],
            }
        )
        self.assertEqual(po_test1.state, "draft")
        self.assertEqual(po_test1.substate_id, self.substate_under_nego)

        po_test1.substate_id = self.substate_won
        self.assertEqual(po_test1.substate_id, self.substate_won)
        # Block substate not corresponding to draft state
        with self.assertRaises(ValidationError):
            po_test1.substate_id = self.substate_valid_docs
        # Test that validation of purchase order change substate_id
        po_test1.button_confirm()
        self.assertEqual(po_test1.state, "purchase")
        self.assertEqual(po_test1.substate_id, self.substate_valid_docs)

        # Test that substate_id is set to false if
        # there is not substate corresponding to state
        po_test1.button_cancel()
        self.assertEqual(po_test1.state, "cancel")
        self.assertFalse(po_test1.substate_id)
