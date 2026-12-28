"""Linha do arquivo de pedidos. A ordem dos campos é a ordem das colunas."""

from pydantic import BaseModel, ConfigDict

from conciliador.contracts.fields import BusinessDate, PositiveMoney, Reference


class OrderLine(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    order_ref: Reference
    order_date: BusinessDate
    amount: PositiveMoney
