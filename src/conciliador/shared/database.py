"""Conexão com o PostgreSQL."""

import psycopg

CONNECT_TIMEOUT_SECONDS = 5


def connect(url: str) -> psycopg.Connection:
    """Só há transação dentro de `connection.transaction()`, aberta pelo caso de uso.

    Sem `autocommit`, a primeira consulta abriria uma, e o bloco viraria só um ponto de retorno.
    """
    return psycopg.connect(url, autocommit=True, connect_timeout=CONNECT_TIMEOUT_SECONDS)
