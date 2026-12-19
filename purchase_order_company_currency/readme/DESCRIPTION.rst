This module adds fields in company currency on purchase orders and purchase order lines.

On **purchase orders**, it adds:

- **Untaxed in Company Currency** (amount_untaxed_company_currency)
- **Total in Company Currency** (amount_total_company_currency)

On **purchase order lines**, it adds:

- **Subtotal in Company Currency** (price_subtotal_company_currency)
- **Unit Price in Company Currency** (price_unit_company_currency)

For example, if you use the OCA module *purchase_tier_validation*, it is a non-sense to configure a validation step based on the untaxed amount in the purchase order's currency if you purchase in several different currencies. With this module, you will be able to configure the validation step based on the untaxed amount in the company currency.
