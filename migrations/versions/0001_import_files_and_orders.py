"""Arquivos recebidos e pedidos."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.execute("""
        create table import_files (
            id uuid primary key default uuidv7(),
            object_key text not null,
            -- Vazios quando o nome do arquivo não segue o padrão.
            kind text check (kind in ('orders')),
            reference_date date,
            version integer check (version > 0),
            -- Vazio quando o arquivo foi recusado sem ser lido.
            sha256 text,
            status text not null check (status in ('accepted', 'rejected')),
            rejection_reason text,
            received_at timestamptz not null default now(),

            check ((status = 'rejected') = (rejection_reason is not null)),
            check (
                status = 'rejected'
                or num_nulls(kind, reference_date, version, sha256) = 0
            )
        );

        -- Só o aceito ocupa a versão: o rejeitado pode ser corrigido e reenviado.
        create unique index import_files_accepted_version
            on import_files (kind, reference_date, version)
            where status = 'accepted';

        -- A mesma rejeição entregue duas vezes fica registrada uma vez.
        create unique index import_files_rejection
            on import_files (object_key, sha256, rejection_reason) nulls not distinct
            where status = 'rejected';

        create table orders (
            id uuid primary key default uuidv7(),
            file_id uuid not null references import_files (id),
            order_ref text not null unique,
            order_date date not null,
            amount numeric(14, 2) not null check (amount > 0)
        );
    """)
