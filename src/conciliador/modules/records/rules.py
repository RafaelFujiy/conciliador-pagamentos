from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Order:
    order_ref: str
    order_date: date
    amount: Decimal
