"""Lê o calendário versionado que vai dentro do pacote."""

import tomllib
from importlib.resources import files

from .rules import BankCalendar


def load_bank_calendar() -> BankCalendar:
    text = files(__package__).joinpath("bank_holidays.toml").read_text(encoding="utf-8")
    data = tomllib.loads(text)
    return BankCalendar(
        first_day=data["first_day"],
        last_day=data["last_day"],
        holidays=frozenset(holiday["date"] for holiday in data["holidays"]),
    )
