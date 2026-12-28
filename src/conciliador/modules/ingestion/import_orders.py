import hashlib
from dataclasses import dataclass
from enum import StrEnum
from typing import assert_never

from psycopg import Connection

from conciliador.contracts.orders_file import OrderLine
from conciliador.modules.records import Order, OrdersAlreadyExistError, add_orders
from conciliador.shared.storage import ObjectTooLargeError, Storage

from . import repository
from .errors import RejectedFileError, at_line
from .read_orders import FIRST_LINE, read_orders
from .rules import Arrival, FileName, classify_arrival, parse_file_name

MAX_BYTES = 5 * 1024 * 1024


class ImportStatus(StrEnum):
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    IGNORED = "ignored"


@dataclass(frozen=True, slots=True)
class ImportResult:
    status: ImportStatus
    error_code: str | None = None


def import_orders(connection: Connection, storage: Storage, object_key: str) -> ImportResult:
    """Grava o arquivo inteiro ou só a rejeição. Falha de banco ou de S3 sobe para a fila repetir.

    O arquivo é lido e validado antes da transação, que fica curta e não espera o S3.
    """
    name = parse_file_name(object_key)
    sha256 = None
    try:
        if name is None:
            raise RejectedFileError(
                "invalid_name", "o nome precisa ser inbox/orders/AAAA-MM-DD/vN.csv"
            )
        content = _read(storage, object_key)
        sha256 = hashlib.sha256(content).hexdigest()
        lines = read_orders(content, name.reference_date)
        with connection.transaction():
            return ImportResult(_save(connection, object_key, name, sha256, lines))
    except RejectedFileError as error:
        with connection.transaction():
            repository.insert_rejected(connection, object_key, name, sha256, error.message)
        return ImportResult(ImportStatus.REJECTED, error.code)


def _read(storage: Storage, object_key: str) -> bytes:
    try:
        return storage.read(object_key, max_bytes=MAX_BYTES)
    except ObjectTooLargeError:
        raise RejectedFileError("file_too_large", "o arquivo passa de 5 MB") from None


def _save(
    connection: Connection, object_key: str, name: FileName, sha256: str, lines: list[OrderLine]
) -> ImportStatus:
    # A trava vem antes da consulta: quem esperou precisa ver o que o outro gravou.
    repository.lock_day(connection, name.kind, name.reference_date)
    accepted = repository.find_accepted(connection, name.kind, name.reference_date)
    arrival = classify_arrival(name.version, sha256, accepted)
    match arrival:
        case Arrival.REPEATED | Arrival.OLDER:
            return ImportStatus.IGNORED
        case Arrival.CONFLICTING:
            raise RejectedFileError(
                "version_conflict",
                f"a versão {name.version} já foi aceita com outro conteúdo; envie uma versão nova",
            )
        case Arrival.NEWER:
            raise RejectedFileError(
                "replacement_not_supported",
                "já existe uma versão aceita, e a troca de versão ainda não existe",
            )
        case Arrival.FIRST:
            file_id = repository.insert_accepted(connection, object_key, name, sha256)
            orders = [Order(line.order_ref, line.order_date, line.amount) for line in lines]
            try:
                add_orders(connection, file_id, orders)
            except OrdersAlreadyExistError as error:
                raise _already_imported(orders, error.order_refs) from error
            return ImportStatus.ACCEPTED
        case _:
            assert_never(arrival)


def _already_imported(orders: list[Order], order_refs: set[str]) -> RejectedFileError:
    line = next(
        line for line, order in enumerate(orders, start=FIRST_LINE) if order.order_ref in order_refs
    )
    return RejectedFileError(
        "reference_already_imported",
        at_line(line, "referência já importada em outra data", field="order_ref"),
    )
