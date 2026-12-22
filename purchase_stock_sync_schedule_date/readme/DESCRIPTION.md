When the planned date of a purchase order line is changed, Odoo only
updates the deadline (`date_deadline`) of the related stock moves.

This module also updates the scheduled date (`date`) of the moves, so that
the scheduled date of the incoming picking follows the planned date of the
purchase order.
