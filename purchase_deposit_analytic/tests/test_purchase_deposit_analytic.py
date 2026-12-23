# Copyright 2023 Ecosoft Co., Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).

from odoo.addons.purchase_deposit.tests.test_purchase_deposit import TestPurchaseDeposit


class TestPurchaseDepositAnalytic(TestPurchaseDeposit):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.plan = cls.env["account.analytic.plan"].create({"name": "Plan A"})
        cls.analytic_account_1 = cls.env["account.analytic.account"].create(
            {"name": "Analytic 1", "plan_id": cls.plan.id}
        )
        cls.analytic_account_2 = cls.env["account.analytic.account"].create(
            {"name": "Analytic 2", "plan_id": cls.plan.id}
        )
        cls.wizard_model = cls.env["purchase.advance.payment.inv"].with_context(
            active_id=cls.po.id,
            active_ids=cls.po.ids,
            active_model="purchase.order",
        )

    def test_default_analytic_distribution(self):
        distribution = {str(self.analytic_account_1.id): 100}
        self.po.order_line.analytic_distribution = distribution
        defaults = self.wizard_model.default_get(["analytic_distribution"])
        self.assertEqual(defaults.get("analytic_distribution"), distribution)

    def test_no_default_analytic_distribution_when_lines_differ(self):
        self.po.order_line.analytic_distribution = {
            str(self.analytic_account_1.id): 100
        }
        self.po.order_line.copy(
            {
                "order_id": self.po.id,
                "analytic_distribution": {str(self.analytic_account_2.id): 100},
            }
        )
        defaults = self.wizard_model.default_get(["analytic_distribution"])
        self.assertFalse(defaults.get("analytic_distribution"))

    def test_create_deposit_with_analytic(self):
        self.po.button_confirm()
        distribution = {
            str(self.analytic_account_1.id): 60,
            str(self.analytic_account_2.id): 40,
        }
        wizard = self.wizard_model.create(
            {
                "advance_payment_method": "percentage",
                "amount": 10.0,
                "deposit_account_id": self.account_deposit.id,
                "analytic_distribution": distribution,
            }
        )
        wizard.create_invoices()
        deposit_line = self.po.order_line.filtered("is_deposit")
        self.assertEqual(deposit_line.analytic_distribution, distribution)
        bill_line = deposit_line.invoice_lines
        self.assertEqual(bill_line.analytic_distribution, distribution)

    def _create_deposit(self, distribution):
        wizard = self.wizard_model.create(
            {
                "advance_payment_method": "percentage",
                "amount": 10.0,
                "deposit_account_id": self.account_deposit.id,
                "analytic_distribution": distribution,
            }
        )
        wizard.create_invoices()
        return self.po.order_line.filtered("is_deposit")

    def test_default_ignores_deposit_lines(self):
        distribution = {str(self.analytic_account_1.id): 100}
        self.po.order_line.analytic_distribution = distribution
        self.po.button_confirm()
        self._create_deposit({str(self.analytic_account_2.id): 100})
        defaults = self.wizard_model.default_get(["analytic_distribution"])
        self.assertEqual(defaults.get("analytic_distribution"), distribution)

    def test_create_deposit_without_analytic(self):
        self.env["account.analytic.distribution.model"].create(
            {
                "partner_id": self.po.partner_id.id,
                "analytic_distribution": {str(self.analytic_account_1.id): 100},
            }
        )
        self.po.button_confirm()
        deposit_line = self._create_deposit(False)
        self.assertFalse(deposit_line.analytic_distribution)
