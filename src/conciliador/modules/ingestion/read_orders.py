import csv
import io
from collections.abc import Iterator
from datetime import date

from pydantic import ValidationError

from conciliador.contracts.orders_file import OrderLine

from .errors import RejectedFileError, at_line

MAX_LINES = 20_000
HEADER = list(OrderLine.model_fields)
FIRST_LINE = 2


def read_orders(content: bytes, reference_date: date) -> list[OrderLine]:
    """Todas as linhas, ou o primeiro erro encontrado. O item `i` está na linha `i + 2`."""
    rows = _rows(_decode(content))
    if next(rows, None) != HEADER:
        raise RejectedFileError(
            "invalid_header", at_line(1, f"o cabeçalho precisa ser {','.join(HEADER)}")
        )
    orders: list[OrderLine] = []
    line_by_ref: dict[str, int] = {}
    for line, row in enumerate(rows, start=FIRST_LINE):
        if len(orders) == MAX_LINES:
            raise RejectedFileError("too_many_lines", f"o arquivo passa de {MAX_LINES} linhas")
        order = _parse(line, row)
        if order.order_date != reference_date:
            raise RejectedFileError(
                "date_mismatch",
                at_line(line, "a data difere da data no nome do arquivo", field="order_date"),
            )
        if order.order_ref in line_by_ref:
            first = line_by_ref[order.order_ref]
            raise RejectedFileError(
                "duplicate_reference",
                at_line(line, f"referência repetida, já usada na linha {first}", field="order_ref"),
            )
        line_by_ref[order.order_ref] = line
        orders.append(order)
    return orders


def _decode(content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as error:
        line = content.count(b"\n", 0, error.start) + 1
        raise RejectedFileError(
            "invalid_encoding", at_line(line, "o texto não está em UTF-8")
        ) from None


def _rows(text: str) -> Iterator[list[str]]:
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    try:
        yield from reader
    except csv.Error:
        raise RejectedFileError(
            "invalid_csv", at_line(reader.line_num, "as aspas ou o tamanho do campo são inválidos")
        ) from None


def _parse(line: int, row: list[str]) -> OrderLine:
    if len(row) != len(HEADER):
        raise RejectedFileError(
            "wrong_column_count", at_line(line, f"esperadas {len(HEADER)} colunas, há {len(row)}")
        )
    try:
        return OrderLine.model_validate(dict(zip(HEADER, row, strict=True)))
    except ValidationError as error:
        first = error.errors(include_input=False, include_url=False)[0]
        raise RejectedFileError(
            first["type"], at_line(line, first["msg"], field=str(first["loc"][0]))
        ) from None
