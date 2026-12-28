"""Contratos do provedor."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""
        create table provider_terms (
            id uuid primary key default uuidv7(),
            provider text not null,
            -- Não há data de fim: o contrato vale até a véspera do início do seguinte.
            valid_from date not null,
            -- Sem casas fixas: numeric(5, 2) arredondaria em silêncio uma taxa de 2,995%.
            fee_percent numeric not null check (fee_percent between 0 and 100),
            payout_business_days integer not null check (payout_business_days >= 0),

            unique (provider, valid_from)
        );
    """)
