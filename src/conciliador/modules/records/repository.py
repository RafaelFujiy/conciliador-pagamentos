from uuid import UUID

from psycopg import Connection

from .rules import Order


def insert_orders(connection: Connection, file_id: UUID, orders: list[Order]) -> set[str]:
    """Devolve as referências gravadas. Um comando só, e não uma ida ao banco por pedido."""
    rows = connection.execute(
        """
        insert into orders (file_id, order_ref, order_date, amount)
        select %(file_id)s, line.order_ref, line.order_date, line.amount
          from unnest(%(refs)s::text[], %(dates)s::date[], %(amounts)s::numeric[])
               as line (order_ref, order_date, amount)
        on conflict (order_ref) do nothing
        returning order_ref
        """,
        {
            "file_id": file_id,
            "refs": [order.order_ref for order in orders],
            "dates": [order.order_date for order in orders],
            "amounts": [order.amount for order in orders],
        },
    )
    return {order_ref for (order_ref,) in rows}
