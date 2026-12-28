"""Prazo em dias úteis."""

from dataclasses import dataclass
from datetime import date, timedelta
from typing import ClassVar

SATURDAY = 5
ONE_DAY = timedelta(days=1)


class DomainError(Exception):
    """Mora aqui porque regra pura não importa `shared`."""

    code: ClassVar[str]


class DateOutsideCalendarError(DomainError):
    code = "date_outside_calendar"


@dataclass(frozen=True, slots=True)
class BankCalendar:
    first_day: date
    last_day: date
    holidays: frozenset[date]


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
