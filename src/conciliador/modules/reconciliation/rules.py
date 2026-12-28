"""Prazo em dias úteis, contrato vigente e taxa esperada."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import ClassVar
from zoneinfo import ZoneInfo

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
SATURDAY = 5
ONE_DAY = timedelta(days=1)
CENT = Decimal("0.01")


class DomainError(Exception):
    """Mora aqui porque regra pura não importa `shared`."""

    code: ClassVar[str]


class DateOutsideCalendarError(DomainError):
    code = "date_outside_calendar"


class NoTermsInForceError(DomainError):
    code = "no_terms_in_force"


@dataclass(frozen=True, slots=True)
class BankCalendar:
    first_day: date
    last_day: date
    holidays: frozenset[date]


@dataclass(frozen=True, slots=True)
class ProviderTerms:
    """Contrato de um provedor. Vale até o dia anterior ao início do seguinte."""

    valid_from: date
    fee_percent: Decimal
    payout_business_days: int


def is_business_day(day: date, calendar: BankCalendar) -> bool:
    if not calendar.first_day <= day <= calendar.last_day:
        raise DateOutsideCalendarError(
            f"{day} está fora do calendário bancário, "
            f"que vai de {calendar.first_day} a {calendar.last_day}"
        )
    return day.weekday() < SATURDAY and day not in calendar.holidays


def next_business_day(day: date, calendar: BankCalendar) -> date:
    """O próprio dia, se for útil; senão, o primeiro dia útil depois dele."""
    while not is_business_day(day, calendar):
        day += ONE_DAY
    return day


def add_business_days(day: date, count: int, calendar: BankCalendar) -> date:
    """Conta a partir do dia seguinte. Sábado mais 0 ou mais 1 dia útil é segunda-feira."""
    if count < 0:
        raise ValueError(f"a quantidade de dias úteis não pode ser negativa: {count}")
    due = next_business_day(day, calendar)
    # Sair do fim de semana ou do feriado já consome o primeiro dia útil.
    remaining = count if due == day else count - 1
    for _ in range(remaining):
        due = next_business_day(due + ONE_DAY, calendar)
    return due


def sao_paulo_date(instant: datetime) -> date:
    if instant.utcoffset() is None:
        raise ValueError(f"o instante precisa ter fuso: {instant.isoformat()}")
    return instant.astimezone(SAO_PAULO).date()


def terms_for_sale(sold_at: datetime, terms: Iterable[ProviderTerms]) -> ProviderTerms:
    """Recebe os contratos de um único provedor, em qualquer ordem."""
    sale_date = sao_paulo_date(sold_at)
    started = [item for item in terms if item.valid_from <= sale_date]
    if not started:
        raise NoTermsInForceError(f"nenhum contrato vigente para a venda de {sale_date}")
    return max(started, key=lambda item: item.valid_from)


def expected_fee(amount: Decimal, terms: ProviderTerms) -> Decimal:
    """Único lugar do sistema que arredonda dinheiro."""
    return (amount * terms.fee_percent / 100).quantize(CENT, rounding=ROUND_HALF_UP)
