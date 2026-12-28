import re
from dataclasses import dataclass
from datetime import date
from enum import StrEnum


class FileKind(StrEnum):
    ORDERS = "orders"


@dataclass(frozen=True, slots=True)
class FileName:
    kind: FileKind
    reference_date: date
    version: int


@dataclass(frozen=True, slots=True)
class AcceptedFile:
    version: int
    sha256: str


class Arrival(StrEnum):
    """O que o arquivo é, comparado ao aceito do mesmo tipo e data."""

    FIRST = "first"
    REPEATED = "repeated"
    OLDER = "older"
    NEWER = "newer"
    CONFLICTING = "conflicting"


def parse_file_name(object_key: str) -> FileName | None:
    """`inbox/orders/2027-01-15/v1.csv`. Zero à esquerda daria dois nomes à mesma versão."""
    match = re.fullmatch(
        r"inbox/orders/([0-9]{4}-[0-9]{2}-[0-9]{2})/v([1-9][0-9]{0,3})\.csv", object_key
    )
    if not match:
        return None
    try:
        reference_date = date.fromisoformat(match[1])
    except ValueError:
        return None
    return FileName(FileKind.ORDERS, reference_date, int(match[2]))


def classify_arrival(version: int, sha256: str, accepted: AcceptedFile | None) -> Arrival:
    if accepted is None:
        return Arrival.FIRST
    if version > accepted.version:
        return Arrival.NEWER
    if version < accepted.version:
        return Arrival.OLDER
    return Arrival.REPEATED if sha256 == accepted.sha256 else Arrival.CONFLICTING
