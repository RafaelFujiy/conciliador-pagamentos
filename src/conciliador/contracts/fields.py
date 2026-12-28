"""Campos que se repetem nos arquivos: referência, data e valor.

As mensagens dizem a regra e nunca o conteúdo recebido, porque viram motivo de rejeição.
"""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BeforeValidator
from pydantic_core import PydanticCustomError

# numeric(14,2) guarda 12 dígitos inteiros.
MAX_INTEGER_DIGITS = 12


def _reference(value: str) -> str:
    if not re.fullmatch(r"[!-~]{1,100}", value):
        raise PydanticCustomError(
            "invalid_reference", "use de 1 a 100 letras, números ou sinais, sem espaço nem acento"
        )
    return value


def _business_date(value: str) -> date:
    error = PydanticCustomError("invalid_date", "use uma data existente, no formato AAAA-MM-DD")
    # `fromisoformat` também aceita 20270115 e 2027-W02-5.
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise error
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise error from None


def _money(value: str) -> Decimal:
    # `Decimal` também aceita 1e3, NaN e 1_000.
    match = re.fullmatch(r"-?([0-9]+)(?:\.([0-9]+))?", value)
    if not match:
        raise PydanticCustomError("invalid_amount", "use só números e ponto, como 10.05")
    integer, decimals = match.groups(default="")
    if len(decimals) > 2:
        raise PydanticCustomError("too_many_decimals", "use no máximo duas casas decimais")
    if len(integer) > MAX_INTEGER_DIGITS:
        raise PydanticCustomError("amount_too_large", "valor acima do limite")
    return Decimal(value)


def _positive(value: str) -> Decimal:
    amount = _money(value)
    if amount <= 0:
        raise PydanticCustomError("amount_not_positive", "use um valor maior que zero")
    return amount


Reference = Annotated[str, BeforeValidator(_reference)]
BusinessDate = Annotated[date, BeforeValidator(_business_date)]
PositiveMoney = Annotated[Decimal, BeforeValidator(_positive)]
