# Copyright 2017-2020 Forgeflow S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import logging

_logger = logging.getLogger(__name__)


def post_init_hook(env):
    """Set the department of the requester on the existing purchase requests.

    It is written straight to the database: write() is refused on some of these
    documents, such as the ones under tier validation, and the module could not be
    installed.
    """
    purchase_requests = env["purchase.request"].search([])
    _logger.info(
        "Adding the department to %d purchase requests", len(purchase_requests)
    )
    env.flush_all()
    for requester, requests in purchase_requests.grouped("requested_by").items():
        department = requester.employee_ids[:1].department_id
        params = (department.id or None, requests._ids)
        env.cr.execute(
            "UPDATE purchase_request SET department_id = %s WHERE id IN %s", params
        )
        env.cr.execute(
            "UPDATE purchase_request_line SET department_id = %s "
            "WHERE request_id IN %s",
            params,
        )
    env.invalidate_all()
