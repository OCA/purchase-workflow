import logging

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    if not version:
        return

    cr.execute("""
        SELECT attnum
          FROM pg_attribute
         WHERE attrelid = 'purchase_request'::regclass
           AND attname = 'group_id' AND NOT attisdropped AND attnum > 0
    """)
    column = cr.fetchone()
    if not column:
        return

    # A foreign key that follows the renamed table proves that IDs were preserved.
    cr.execute(
        """
        SELECT 1 FROM pg_constraint
         WHERE contype = 'f' AND convalidated
           AND conrelid = 'purchase_request'::regclass
           AND confrelid = 'stock_reference'::regclass
           AND conkey = ARRAY[%s]::smallint[]
           AND confkey = ARRAY[(SELECT attnum FROM pg_attribute
                                 WHERE attrelid = 'stock_reference'::regclass
                                   AND attname = 'id')]::smallint[]
    """,
        column,
    )
    if not cr.fetchone():
        _logger.warning(
            "Legacy purchase request groups need an explicit stock reference mapping."
        )
        return

    cr.execute("""
        INSERT INTO stock_reference_purchase_request_rel (request_id, reference_id)
        SELECT request.id, request.group_id
          FROM purchase_request AS request
         WHERE request.group_id IS NOT NULL
           AND NOT EXISTS (
               SELECT 1 FROM stock_reference_purchase_request_rel AS link
                WHERE link.request_id = request.id
           )
        ON CONFLICT DO NOTHING
    """)
    _logger.info("Restored %s legacy purchase request references", cr.rowcount)
