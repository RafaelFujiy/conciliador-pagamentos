from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from conciliador.modules.reconciliation.rules import (
    NoTermsInForceError,
    ProviderTerms,
    expected_fee,
    sao_paulo_date,
    terms_for_sale,
)

OLD = ProviderTerms(date(2027, 1, 1), fee_percent=Decimal("5"), payout_business_days=1)
NEW = ProviderTerms(date(2027, 3, 1), fee_percent=Decimal("4"), payout_business_days=2)


def test_venda_as_23h30_da_vespera_usa_o_contrato_antigo() -> None:
    sold_at = datetime(2027, 3, 1, 2, 30, tzinfo=UTC)  # 28/02, 23h30 em São Paulo
    terms = terms_for_sale(sold_at, [NEW, OLD])
    assert terms == OLD
    assert expected_fee(Decimal("80.00"), terms) == Decimal("4.00")


def test_venda_a_meia_noite_usa_o_contrato_novo() -> None:
    sold_at = datetime(2027, 3, 1, 3, 0, tzinfo=UTC)
    assert terms_for_sale(sold_at, [OLD, NEW]) == NEW


def test_recusa_venda_anterior_ao_primeiro_contrato() -> None:
    sold_at = datetime(2027, 1, 1, 2, 30, tzinfo=UTC)
    with pytest.raises(NoTermsInForceError, match="2026-12-31") as error:
        terms_for_sale(sold_at, [OLD, NEW])
    assert error.value.code == "no_terms_in_force"


def test_a_data_respeita_o_horario_de_verao_antigo() -> None:
    # Em janeiro de 2019 São Paulo estava em UTC-2. Um desconto fixo de 3 horas daria dia 15.
    assert sao_paulo_date(datetime(2019, 1, 16, 2, 30, tzinfo=UTC)) == date(2019, 1, 16)


def test_recusa_instante_sem_fuso() -> None:
    with pytest.raises(ValueError, match="fuso"):
        sao_paulo_date(datetime(2027, 3, 1, 2, 30))  # noqa: DTZ001


@pytest.mark.parametrize(
    ("amount", "percent", "expected"),
    [
        ("0.05", "5", "0.00"),
        ("80.00", "5", "4.00"),
        ("0.10", "5", "0.01"),  # 0,005: meio para cima
        ("0.50", "5", "0.03"),  # 0,025: o arredondamento bancário daria 0,02
        ("0.09", "5", "0.00"),  # 0,0045
        ("100.00", "2.99", "2.99"),
    ],
)
def test_taxa_em_centavos_com_meio_para_cima(amount: str, percent: str, expected: str) -> None:
    terms = ProviderTerms(date(2027, 1, 1), Decimal(percent), payout_business_days=1)
    fee = expected_fee(Decimal(amount), terms)
    assert str(fee) == expected
