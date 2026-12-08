Glue module between `purchase_tier_validation` and `purchase_rfq_number`.

`purchase_rfq_number` renumbers the order (`name`, `rfq_number` and `po_number`)
in `button_confirm`, before the state changes. If the order has tier reviews,
`base_tier_validation` blocks that write and an already approved order cannot be
confirmed.

This module allows writing those three fields under validation only while the
order is being confirmed. Outside of the confirmation, they remain protected like
any other field.
