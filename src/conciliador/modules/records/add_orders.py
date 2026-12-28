from uuid import UUID

from psycopg import Connection

from conciliador.shared.errors import DomainError

from .repository import insert_orders
from .rules import Order


class OrdersAlreadyExistError(DomainError):
    def __init__(self, order_refs: set[str]) -> None:
        super().__init__("orders_already_exist", "há pedidos que já foram gravados")
        self.order_refs = order_refs


def add_orders(connection: Connection, file_id: UUID, orders: list[Order]) -> None:
    """Grava na transação de quem chamou. O erro precisa sair dela, para desfazer o que entrou."""
    refused = {order.order_ref for order in orders} - insert_orders(connection, file_id, orders)
    if refused:
        raise OrdersAlreadyExistError(refused)
