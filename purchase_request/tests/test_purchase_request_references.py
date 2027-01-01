from odoo import Command, fields
from odoo.exceptions import UserError
from odoo.tests import TransactionCase


class TestPurchaseRequestReferences(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.request_model = cls.env["purchase.request"]
        cls.wizard = cls.env["purchase.request.line.make.purchase.order"]
        cls.first, cls.second = cls.env["stock.reference"].create(
            [{"name": "Reference A"}, {"name": "Reference B"}]
        )
        cls.vendor = cls.env["res.partner"].create({"name": "Reference Test Vendor"})
        cls.product = cls.env["product.product"].create(
            {"name": "Reference Test Product", "purchase_request": True}
        )

    def _request(self, references=None, state="approved"):
        return self.request_model.create(
            {
                "state": state,
                "reference_ids": [Command.set(references.ids)] if references else [],
                "line_ids": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_qty": 2,
                            "product_uom_id": self.product.uom_id.id,
                            "estimated_cost": 10,
                            "date_required": fields.Date.today(),
                        }
                    )
                ],
            }
        )

    def _make_rfq(self, requests, existing=None):
        wizard = self.wizard.with_context(
            active_model=requests._name, active_ids=requests.ids
        ).create(
            {
                "supplier_id": self.vendor.id,
                "purchase_order_id": existing.id if existing else False,
            }
        )
        wizard.make_purchase_order()
        return requests.line_ids.purchase_lines.order_id

    def test_new_rfq_uses_references_when_first_request_is_unlinked(self):
        references = self.first | self.second
        requests = self._request() | self._request(references)
        self.assertEqual(self._make_rfq(requests).reference_ids, references)

    def test_new_rfq_without_references_remains_unlinked(self):
        self.assertFalse(self._make_rfq(self._request()).reference_ids)

    def test_mixed_references_are_rejected(self):
        requests = self._request(self.first) | self._request(self.second)
        with self.assertRaisesRegex(UserError, "same stock references"):
            self.wizard.get_items(requests.line_ids.ids)
        self.assertFalse(requests.line_ids.purchase_lines)

    def test_existing_rfq_inherits_references_and_retains_them_on_reuse(self):
        order = self.env["purchase.order"].create({"partner_id": self.vendor.id})
        for request in self._request(self.first) | self._request(self.first):
            self.assertEqual(self._make_rfq(request, order), order)
            self.assertEqual(order.reference_ids, self.first)

    def test_existing_rfq_with_different_references_is_rejected(self):
        order = self.env["purchase.order"].create(
            {
                "partner_id": self.vendor.id,
                "reference_ids": [Command.link(self.second.id)],
            }
        )
        request = self._request(self.first)
        with self.assertRaisesRegex(UserError, "same stock references"):
            self._make_rfq(request, order)
        self.assertEqual(order.reference_ids, self.second)
        self.assertFalse(order.order_line)

    def test_procurement_creates_and_reuses_requests_by_exact_reference_set(self):
        company = self.env.company
        picking_type = self.request_model._default_picking_type()
        route = self.env["stock.route"].create({"name": "Reference Test Route"})
        rule = self.env["stock.rule"].create(
            {
                "name": "Reference Test Rule",
                "action": "buy",
                "company_id": company.id,
                "route_id": route.id,
                "picking_type_id": picking_type.id,
                "location_dest_id": picking_type.default_location_dest_id.id,
            }
        )
        references = self.first | self.second
        values = {"company_id": company, "reference_ids": references}
        procurement = rule.Procurement(
            self.product,
            1,
            self.product.uom_id,
            rule.location_dest_id,
            "Reference Test Procurement",
            "Reference Test Procurement",
            company,
            values,
        )

        rule.create_purchase_request((procurement, rule))
        request = self.request_model.search([("origin", "=", procurement.origin)])
        self.assertEqual(len(request), 1)
        self.assertEqual(request.reference_ids, references)
        request.line_ids.estimated_cost = 10
        rule.create_purchase_request((procurement, rule))
        self.assertEqual(len(request.line_ids), 2)

        values["reference_ids"] = self.first
        rule.create_purchase_request((procurement, rule))
        other_request = self.request_model.search(
            [("origin", "=", procurement.origin), ("id", "!=", request.id)]
        )
        self.assertEqual(other_request.reference_ids, self.first)
        other_request.line_ids.estimated_cost = 10

        empty_request = self._request(state="draft")
        del values["reference_ids"]
        rule.create_purchase_request((procurement, rule))
        self.assertFalse(empty_request.reference_ids)
        self.assertEqual(len(empty_request.line_ids), 2)
        self.assertEqual(len(other_request.line_ids), 1)
        self.assertEqual(len(request.line_ids), 2)
