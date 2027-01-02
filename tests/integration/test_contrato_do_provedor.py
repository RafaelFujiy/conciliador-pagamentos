"""Contratos lidos do PostgreSQL e escolhidos pela regra."""

from datetime import UTC, date, datetime
from decimal import Decimal

import psycopg
import pytest

from conciliador.modules.reconciliation.repository import list_terms
from conciliador.modules.reconciliation.rules import ProviderTerms, expected_fee, terms_for_sale

OLD = ProviderTerms(date(2027, 1, 1), fee_percent=Decimal("5"), payout_business_days=1)
NEW = ProviderTerms(date(2027, 3, 1), fee_percent=Decimal("4"), payout_business_days=2)


def add_terms(connection: psycopg.Connection, provider: str, terms: ProviderTerms) -> None:
    connection.execute(
        """
        insert into provider_terms (provider, valid_from, fee_percent, payout_business_days)
        values (%s, %s, %s, %s)
        """,
        [provider, terms.valid_from, terms.fee_percent, terms.payout_business_days],
    )


@pytest.mark.parametrize(
    ("sold_at", "expected", "fee"),
    [
        pytest.param(datetime(2027, 3, 1, 2, 30, tzinfo=UTC), OLD, "4.00", id="23h30 da véspera"),
        pytest.param(datetime(2027, 3, 1, 3, 0, tzinfo=UTC), NEW, "3.20", id="meia-noite"),
    ],
)
def test_troca_de_contrato_vale_a_partir_da_meia_noite_de_sao_paulo(
    connection: psycopg.Connection, sold_at: datetime, expected: ProviderTerms, fee: str
) -> None:
    add_terms(connection, "provider_a", NEW)
    add_terms(connection, "provider_a", OLD)
    terms = terms_for_sale(sold_at, list_terms(connection, "provider_a"))
    assert terms == expected
    assert expected_fee(Decimal("80.00"), terms) == Decimal(fee)


def test_o_banco_recusa_dois_contratos_com_o_mesmo_inicio(connection: psycopg.Connection) -> None:
    add_terms(connection, "provider_a", OLD)
    same_start = ProviderTerms(OLD.valid_from, NEW.fee_percent, NEW.payout_business_days)
    with pytest.raises(psycopg.errors.UniqueViolation):
        add_terms(connection, "provider_a", same_start)
    assert list_terms(connection, "provider_a") == [OLD]


def test_cada_provedor_tem_os_proprios_contratos(connection: psycopg.Connection) -> None:
    other = ProviderTerms(OLD.valid_from, NEW.fee_percent, NEW.payout_business_days)
    add_terms(connection, "provider_a", OLD)
    add_terms(connection, "provider_b", other)
    assert list_terms(connection, "provider_a") == [OLD]
    assert list_terms(connection, "provider_b") == [other]


def test_o_banco_guarda_o_percentual_sem_arredondar(connection: psycopg.Connection) -> None:
    precise = ProviderTerms(OLD.valid_from, Decimal("2.995"), payout_business_days=0)
    add_terms(connection, "provider_a", precise)
    assert list_terms(connection, "provider_a") == [precise]


@pytest.mark.parametrize(("percent", "days"), [("-0.01", 1), ("100.01", 1), ("NaN", 1), ("5", -1)])
def test_o_banco_recusa_taxa_ou_prazo_impossivel(
    connection: psycopg.Connection, percent: str, days: int
) -> None:
    with pytest.raises(psycopg.errors.CheckViolation):
        add_terms(connection, "provider_a", ProviderTerms(OLD.valid_from, Decimal(percent), days))
