"""Liga o Alembic ao banco da aplicação. As migrações são SQL; não há modelo de ORM."""

import sys

import psycopg
from alembic import context
from sqlalchemy import create_engine, pool

from conciliador.shared.config import MissingConfigError, load_database_url


def run() -> None:
    try:
        url = load_database_url()
    except MissingConfigError as error:
        sys.exit(str(error))
    # O Alembic só conversa com o banco pelo SQLAlchemy. A conexão continua sendo a do psycopg.
    engine = create_engine(
        "postgresql+psycopg://", creator=lambda: psycopg.connect(url), poolclass=pool.NullPool
    )
    with engine.connect() as connection:
        context.configure(connection=connection)
        with context.begin_transaction():
            context.run_migrations()


run()
