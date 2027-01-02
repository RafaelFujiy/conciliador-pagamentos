from psycopg import Connection
from psycopg.rows import class_row

from .rules import ProviderTerms


def list_terms(connection: Connection, provider: str) -> list[ProviderTerms]:
    """Todos os contratos do provedor. Quem escolhe o vigente é `rules.terms_for_sale`."""
    with connection.cursor(row_factory=class_row(ProviderTerms)) as cursor:
        return cursor.execute(
            """
            select valid_from, fee_percent, payout_business_days
              from provider_terms
             where provider = %s
             order by valid_from
            """,
            [provider],
        ).fetchall()
