from datetime import date, timedelta

import pytest

from conciliador.modules.reconciliation.bank_calendar import load_bank_calendar
from conciliador.modules.reconciliation.rules import (
    BankCalendar,
    DateOutsideCalendarError,
    add_business_days,
    is_business_day,
    next_business_day,
)


@pytest.fixture(scope="module")
def calendar() -> BankCalendar:
    return load_bank_calendar()


def test_sexta_antes_do_carnaval_mais_um_dia_util_e_quarta_de_cinzas(
    calendar: BankCalendar,
) -> None:
    assert add_business_days(date(2027, 2, 5), 1, calendar) == date(2027, 2, 10)


def test_repasse_previsto_para_sabado_passa_ao_proximo_dia_util(calendar: BankCalendar) -> None:
    saturday = date(2027, 1, 16)
    assert next_business_day(saturday, calendar) == date(2027, 1, 18)
    assert add_business_days(saturday, 0, calendar) == date(2027, 1, 18)


@pytest.mark.parametrize(
    ("start", "count", "expected"),
    [
        pytest.param(date(2027, 1, 12), 0, date(2027, 1, 12), id="zero em dia útil"),
        pytest.param(date(2027, 1, 12), 2, date(2027, 1, 14), id="meio da semana"),
        pytest.param(date(2027, 1, 16), 1, date(2027, 1, 18), id="sábado mais um"),
        pytest.param(date(2027, 1, 16), 2, date(2027, 1, 19), id="sábado mais dois"),
        pytest.param(date(2027, 11, 13), 1, date(2027, 11, 16), id="sábado antes de feriado"),
        pytest.param(date(2027, 5, 26), 1, date(2027, 5, 28), id="Corpus Christi"),
        pytest.param(date(2027, 3, 25), 1, date(2027, 3, 29), id="sexta-feira da Paixão"),
        pytest.param(date(2026, 12, 30), 1, date(2026, 12, 31), id="último dia útil do ano"),
        pytest.param(date(2026, 12, 31), 1, date(2027, 1, 4), id="virada com fim de semana"),
        pytest.param(date(2027, 12, 31), 1, date(2028, 1, 3), id="feriado no sábado"),
        pytest.param(date(2027, 11, 12), 1, date(2027, 11, 16), id="feriado na segunda"),
    ],
)
def test_soma_dias_uteis(start: date, count: int, expected: date, calendar: BankCalendar) -> None:
    assert add_business_days(start, count, calendar) == expected


@pytest.mark.parametrize(
    ("start", "count"),
    [
        pytest.param(date(2000, 12, 31), 1, id="começa antes"),
        pytest.param(date(2100, 1, 1), 0, id="começa depois"),
        pytest.param(date(2099, 12, 31), 1, id="a soma atravessa o fim"),
    ],
)
def test_recusa_data_fora_do_calendario(start: date, count: int, calendar: BankCalendar) -> None:
    with pytest.raises(DateOutsideCalendarError, match="de 2001-01-01 a 2099-12-31") as error:
        add_business_days(start, count, calendar)
    assert error.value.code == "date_outside_calendar"


def test_aceita_os_dois_limites_do_calendario(calendar: BankCalendar) -> None:
    assert not is_business_day(date(2001, 1, 1), calendar)
    assert is_business_day(date(2099, 12, 31), calendar)


def test_recusa_quantidade_negativa(calendar: BankCalendar) -> None:
    with pytest.raises(ValueError, match="negativa"):
        add_business_days(date(2027, 1, 12), -1, calendar)


def test_a_lista_da_fonte_bate_com_o_calculo_da_pascoa(calendar: BankCalendar) -> None:
    calculated = {day for year in range(2001, 2100) for day in calculated_holidays(year)}
    assert calendar.holidays == calculated


def calculated_holidays(year: int) -> set[date]:
    fixed = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (12, 25)]
    if year >= 2024:  # Lei 14.759/2023: Consciência Negra
        fixed.append((11, 20))
    # Segunda e terça de Carnaval, sexta-feira da Paixão e Corpus Christi.
    movable = [easter(year) + timedelta(days=offset) for offset in (-48, -47, -2, 60)]
    return {date(year, month, day) for month, day in fixed} | set(movable)


def easter(year: int) -> date:
    """Domingo de Páscoa pelo algoritmo gregoriano de Meeus, Jones e Butcher."""
    golden = year % 19
    century, rest = divmod(year, 100)
    correction = (8 * century + 13) // 25
    moon = (19 * golden + century - century // 4 - correction + 15) % 30
    weekday = (32 + 2 * (century % 4) + 2 * (rest // 4) - moon - rest % 4) % 7
    shift = (golden + 11 * moon + 22 * weekday) // 451
    month, day = divmod(moon + weekday - 7 * shift + 114, 31)
    return date(year, month, day + 1)
