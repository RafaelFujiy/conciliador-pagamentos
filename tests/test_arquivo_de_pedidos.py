from datetime import date
from decimal import Decimal

import pytest

from conciliador.modules.ingestion.errors import RejectedFileError
from conciliador.modules.ingestion.read_orders import MAX_LINES, read_orders
from conciliador.modules.ingestion.rules import (
    AcceptedFile,
    Arrival,
    FileKind,
    FileName,
    classify_arrival,
    parse_file_name,
)

DAY = date(2027, 1, 15)
HEADER = "order_ref,order_date,amount"
GOOD_LINE = "order_001,2027-01-15,50.00"


def rejection(content: str | bytes) -> RejectedFileError:
    raw = content if isinstance(content, bytes) else content.encode()
    with pytest.raises(RejectedFileError) as error:
        read_orders(raw, DAY)
    return error.value


@pytest.mark.parametrize("line_break", ["\n", "\r\n"])
def test_le_todas_as_linhas(line_break: str) -> None:
    content = line_break.join([HEADER, GOOD_LINE, "order_002,2027-01-15,0.05", ""])
    orders = read_orders(content.encode(), DAY)
    assert [(o.order_ref, o.order_date, o.amount) for o in orders] == [
        ("order_001", DAY, Decimal("50.00")),
        ("order_002", DAY, Decimal("0.05")),
    ]


def test_so_com_cabecalho_e_dia_sem_movimento() -> None:
    assert read_orders(HEADER.encode(), DAY) == []


@pytest.mark.parametrize(
    "header",
    [
        "",
        "order_ref,amount,order_date",
        "order_ref,order_date",
        f"{HEADER},note",
        f"\ufeff{HEADER}",
    ],
)
def test_recusa_cabecalho_diferente(header: str) -> None:
    error = rejection(f"{header}\n{GOOD_LINE}\n")
    assert error.code == "invalid_header"
    assert error.message == f"linha 1: o cabeçalho precisa ser {HEADER}"


@pytest.mark.parametrize(
    ("line", "code", "field"),
    [
        (",2027-01-15,1.00", "invalid_reference", "order_ref"),
        ("com espaço,2027-01-15,1.00", "invalid_reference", "order_ref"),
        ("nulo\x00,2027-01-15,1.00", "invalid_reference", "order_ref"),
        (f"{'x' * 101},2027-01-15,1.00", "invalid_reference", "order_ref"),
        ("order_002,15/01/2027,1.00", "invalid_date", "order_date"),
        ("order_002,20270115,1.00", "invalid_date", "order_date"),
        ("order_002,2027-02-30,1.00", "invalid_date", "order_date"),
        ("order_002,1799971200,1.00", "invalid_date", "order_date"),
        ("order_002,2027-01-15,10.005", "too_many_decimals", "amount"),
        ("order_002,2027-01-15,10.500", "too_many_decimals", "amount"),
        ("order_002,2027-01-15,", "invalid_amount", "amount"),
        ('order_002,2027-01-15,"10,50"', "invalid_amount", "amount"),
        ("order_002,2027-01-15,1e3", "invalid_amount", "amount"),
        ("order_002,2027-01-15,NaN", "invalid_amount", "amount"),
        ("order_002,2027-01-15, 1.00", "invalid_amount", "amount"),
        ("order_002,2027-01-15,1000000000000.00", "amount_too_large", "amount"),
    ],
)
def test_erro_no_campo_cita_a_linha_e_o_campo(line: str, code: str, field: str) -> None:
    error = rejection(f"{HEADER}\n{GOOD_LINE}\n{line}\n")
    assert error.code == code
    assert error.message.startswith(f"linha 3, campo {field}: ")


@pytest.mark.parametrize("amount", ["0", "0.00", "-1.00"])
def test_recusa_pedido_sem_valor_a_pagar(amount: str) -> None:
    error = rejection(f"{HEADER}\norder_001,2027-01-15,{amount}\n")
    assert error.message == "linha 2, campo amount: use um valor maior que zero"


def test_recusa_pedido_de_outro_dia() -> None:
    error = rejection(f"{HEADER}\norder_001,2027-01-16,1.00\n")
    assert error.code == "date_mismatch"
    assert error.message.startswith("linha 2, campo order_date: ")


def test_recusa_referencia_repetida_e_aponta_a_primeira() -> None:
    error = rejection(f"{HEADER}\n{GOOD_LINE}\norder_002,2027-01-15,1.00\n{GOOD_LINE}\n")
    assert error.message == "linha 4, campo order_ref: referência repetida, já usada na linha 2"


@pytest.mark.parametrize(
    ("line", "code"),
    [
        ("", "wrong_column_count"),
        ("order_002,2027-01-15", "wrong_column_count"),
        ("order_002,2027-01-15,1.00,extra", "wrong_column_count"),
        ('"order_002"x,2027-01-15,1.00', "invalid_csv"),
    ],
)
def test_linha_fora_do_formato_cita_a_linha(line: str, code: str) -> None:
    error = rejection(f"{HEADER}\n{GOOD_LINE}\n{line}\n{GOOD_LINE}\n")
    assert error.code == code
    assert error.message.startswith("linha 3: ")


def test_recusa_texto_fora_de_utf8() -> None:
    error = rejection(f"{HEADER}\n{GOOD_LINE}\npedido_é,2027-01-15,1.00\n".encode("latin-1"))
    assert error.message == "linha 3: o texto não está em UTF-8"


def test_aceita_o_limite_de_linhas_e_recusa_a_seguinte() -> None:
    lines = [f"order_{i},2027-01-15,1.00" for i in range(MAX_LINES + 1)]
    assert len(read_orders("\n".join([HEADER, *lines[:-1]]).encode(), DAY)) == MAX_LINES
    assert rejection("\n".join([HEADER, *lines])).code == "too_many_lines"


def test_motivo_nao_repete_o_conteudo_recebido() -> None:
    received = "conteudo recebido"
    for line in (f"{received},2027-01-15,1", f"a,{received},1", f"a,2027-01-15,{received}"):
        error = rejection(f"{HEADER}\n{line}\n")
        assert received not in error.message
        assert error.__cause__ is None


def test_nome_traz_tipo_data_e_versao() -> None:
    assert parse_file_name("inbox/orders/2027-01-15/v12.csv") == FileName(FileKind.ORDERS, DAY, 12)


@pytest.mark.parametrize(
    "key",
    [
        "inbox/orders/2027-01-15/v0.csv",
        "inbox/orders/2027-01-15/v01.csv",
        "inbox/orders/2027-01-15/v1.csv\n",
        "inbox/orders/2027-02-30/v1.csv",
        "inbox/orders/2027-01-15/v99999.csv",
        "inbox/payouts/2027-01-15/v1.csv",
        "outra/inbox/orders/2027-01-15/v1.csv",
    ],
)
def test_nome_fora_do_padrao_nao_e_reconhecido(key: str) -> None:
    assert parse_file_name(key) is None


@pytest.mark.parametrize(
    ("version", "sha256", "expected"),
    [
        (1, "a", Arrival.OLDER),
        (2, "a", Arrival.REPEATED),
        (2, "b", Arrival.CONFLICTING),
        (3, "a", Arrival.NEWER),
    ],
)
def test_compara_com_o_arquivo_aceito(version: int, sha256: str, expected: Arrival) -> None:
    assert classify_arrival(version, sha256, AcceptedFile(2, "a")) is expected
    assert classify_arrival(version, sha256, None) is Arrival.FIRST
