# Copyright 2020 ForgeFlow S.L.
# License LGPL-3.0 or later (https://www.gnu.org/licenses/lgpl.html)

from dateutil.relativedelta import relativedelta

from odoo import fields, models


class StockRule(models.Model):
    _inherit = "stock.rule"

    def _prepare_purchase_order(self, company_id, origins, values):
        res = super()._prepare_purchase_order(company_id, origins, values)
        dates = [fields.Datetime.from_string(value["date_planned"]) for value in values]
        values = values[0]
        supplier_info = values.get("supplier") or {}
        partner = supplier_info.get("partner_id") or values.get("procurement_partner")
        if not partner:
            return res
        procurement_date_planned = min(dates)
        schedule_date = procurement_date_planned - relativedelta(
            days=company_id.days_to_purchase
        )
        delay = -1 * supplier_info.get("delay", 0)
        purchase_date = partner.supplier_plan_days(schedule_date, delay)
        res["date_order"] = purchase_date
        return res
