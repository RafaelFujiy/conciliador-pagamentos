from datetime import date
from uuid import UUID

from psycopg import Connection
from psycopg.rows import class_row

from .rules import AcceptedFile, FileKind, FileName


def lock_day(connection: Connection, kind: FileKind, reference_date: date) -> None:
    """Outro arquivo do mesmo tipo e data espera aqui. O fim da transação solta a trava."""
    connection.execute(
        "select pg_advisory_xact_lock(hashtextextended(%s, 0))",
        [f"import_files:{kind}:{reference_date}"],
    )


def find_accepted(
    connection: Connection, kind: FileKind, reference_date: date
) -> AcceptedFile | None:
    with connection.cursor(row_factory=class_row(AcceptedFile)) as cursor:
        return cursor.execute(
            """
            select version, sha256
              from import_files
             where kind = %s and reference_date = %s and status = 'accepted'
             order by version desc
             limit 1
            """,
            [kind, reference_date],
        ).fetchone()


def insert_accepted(connection: Connection, object_key: str, name: FileName, sha256: str) -> UUID:
    [row] = connection.execute(
        """
        insert into import_files (object_key, kind, reference_date, version, sha256, status)
        values (%s, %s, %s, %s, %s, 'accepted')
        returning id
        """,
        [object_key, name.kind, name.reference_date, name.version, sha256],
    )
    file_id: UUID = row[0]
    return file_id


def insert_rejected(
    connection: Connection,
    object_key: str,
    name: FileName | None,
    sha256: str | None,
    reason: str,
) -> None:
    connection.execute(
        """
        insert into import_files
               (object_key, kind, reference_date, version, sha256, status, rejection_reason)
        values (%s, %s, %s, %s, %s, 'rejected', %s)
        on conflict (object_key, sha256, rejection_reason) where status = 'rejected' do nothing
        """,
        [
            object_key,
            name and name.kind,
            name and name.reference_date,
            name and name.version,
            sha256,
            reason,
        ],
    )
