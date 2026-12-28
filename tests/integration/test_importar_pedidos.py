"""Importação com o PostgreSQL e o S3 do Moto, sem passar pela fila."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from time import monotonic, sleep
from typing import TYPE_CHECKING
from uuid import uuid4

import boto3
import psycopg
import pytest
from botocore.exceptions import ClientError
from psycopg.pq import TransactionStatus

from conciliador.modules.ingestion import ImportResult, ImportStatus, import_orders
from conciliador.modules.ingestion.import_orders import MAX_BYTES
from conciliador.shared.database import connect
from conciliador.shared.storage import S3Storage

if TYPE_CHECKING:
    from mypy_boto3_s3 import S3Client

HEADER = "order_ref,order_date,amount\n"
KEY = "inbox/orders/2027-01-15/v1.csv"
KEY_V2 = "inbox/orders/2027-01-15/v2.csv"
KEY_NEXT_DAY = "inbox/orders/2027-01-16/v1.csv"
THREE_ORDERS = (
    HEADER + "order_001,2027-01-15,50.00\norder_002,2027-01-15,80.00\norder_003,2027-01-15,120.00\n"
)
ACCEPTED = ImportResult(ImportStatus.ACCEPTED)
IGNORED = ImportResult(ImportStatus.IGNORED)

type Row = tuple[object, ...]


@dataclass(frozen=True)
class Inbox:
    s3: S3Client
    storage: S3Storage
    connection: psycopg.Connection

    def upload(self, content: str | bytes, key: str = KEY) -> None:
        body = content if isinstance(content, bytes) else content.encode()
        self.s3.put_object(Bucket=self.storage.bucket, Key=key, Body=body)

    def receive(self, content: str | bytes, key: str = KEY) -> ImportResult:
        self.upload(content, key)
        return import_orders(self.connection, self.storage, key)

    def files(self) -> list[Row]:
        return self.connection.execute(
            "select object_key, status, rejection_reason from import_files order by id"
        ).fetchall()

    def orders(self) -> list[Row]:
        return self.connection.execute(
            "select order_ref, order_date, amount from orders order by order_ref"
        ).fetchall()


@pytest.fixture
def inbox(aws: boto3.Session, aws_endpoint: str, connection: psycopg.Connection) -> Inbox:
    s3 = aws.client("s3", endpoint_url=aws_endpoint)
    bucket = f"test-{uuid4().hex}"
    s3.create_bucket(Bucket=bucket)
    return Inbox(s3, S3Storage(s3, bucket), connection)


def test_arquivo_valido_grava_os_tres_pedidos_e_fica_aceito(inbox: Inbox) -> None:
    assert inbox.receive(THREE_ORDERS) == ACCEPTED
    assert inbox.files() == [(KEY, "accepted", None)]
    day = date(2027, 1, 15)
    assert inbox.orders() == [
        ("order_001", day, Decimal("50.00")),
        ("order_002", day, Decimal("80.00")),
        ("order_003", day, Decimal("120.00")),
    ]


def test_erro_na_linha_3_nao_grava_nenhum_pedido_e_cita_linha_e_campo(inbox: Inbox) -> None:
    bad = THREE_ORDERS.replace("80.00", "oitenta")
    assert inbox.receive(bad) == ImportResult(ImportStatus.REJECTED, "invalid_amount")
    assert inbox.orders() == []
    assert inbox.files() == [
        (KEY, "rejected", "linha 3, campo amount: use só números e ponto, como 10.05")
    ]


def test_arquivo_rejeitado_e_corrigido_com_o_mesmo_nome_e_aceito(inbox: Inbox) -> None:
    inbox.receive(THREE_ORDERS.replace("80.00", "oitenta"))
    assert inbox.receive(THREE_ORDERS) == ACCEPTED
    assert [status for _, status, _ in inbox.files()] == ["rejected", "accepted"]
    assert len(inbox.orders()) == 3


@pytest.mark.parametrize("content", [THREE_ORDERS, HEADER + "order_001,2027-01-15,1.005\n"])
def test_segunda_entrega_do_mesmo_arquivo_nao_muda_nada(inbox: Inbox, content: str) -> None:
    inbox.receive(content)
    before = (inbox.files(), inbox.orders())
    inbox.receive(content)
    assert (inbox.files(), inbox.orders()) == before


def test_arquivo_so_com_cabecalho_e_aceito_como_dia_sem_movimento(inbox: Inbox) -> None:
    assert inbox.receive(HEADER) == ACCEPTED
    assert inbox.files() == [(KEY, "accepted", None)]
    assert inbox.orders() == []


@pytest.mark.parametrize(
    ("content", "code", "reason"),
    [
        (HEADER.encode() + b"x" * MAX_BYTES, "file_too_large", "o arquivo passa de 5 MB"),
        (
            "pedido,data,valor\n",
            "invalid_header",
            "linha 1: o cabeçalho precisa ser order_ref,order_date,amount",
        ),
        (
            HEADER.encode() + "pedido_é,2027-01-15,1.00\n".encode("latin-1"),
            "invalid_encoding",
            "linha 2: o texto não está em UTF-8",
        ),
        (
            HEADER + "order_001,2027-01-15,10.005\n",
            "too_many_decimals",
            "linha 2, campo amount: use no máximo duas casas decimais",
        ),
    ],
)
def test_conteudo_invalido_e_rejeitado_com_motivo(
    inbox: Inbox, content: str | bytes, code: str, reason: str
) -> None:
    assert inbox.receive(content) == ImportResult(ImportStatus.REJECTED, code)
    assert inbox.files() == [(KEY, "rejected", reason)]
    assert inbox.orders() == []


def test_arquivo_grande_demais_nao_e_baixado(inbox: Inbox) -> None:
    class Body:
        def __enter__(self) -> Body:
            return self

        def __exit__(self, *_: object) -> None: ...

        def read(self) -> bytes:
            pytest.fail("o corpo foi lido")

    class Client:
        def get_object(self, **_: str) -> dict[str, object]:
            return {"ContentLength": MAX_BYTES + 1, "Body": Body()}

    storage = S3Storage(Client(), "bucket")  # type: ignore[arg-type] # só o método usado
    result = import_orders(inbox.connection, storage, KEY)
    assert result == ImportResult(ImportStatus.REJECTED, "file_too_large")


def test_mesma_versao_com_outro_conteudo_e_rejeitada(inbox: Inbox) -> None:
    inbox.receive(THREE_ORDERS)
    before = inbox.orders()
    result = inbox.receive(THREE_ORDERS.replace("80.00", "81.00"))
    assert result == ImportResult(ImportStatus.REJECTED, "version_conflict")
    assert inbox.orders() == before


def test_versao_menor_que_a_aceita_e_ignorada(inbox: Inbox) -> None:
    inbox.receive(THREE_ORDERS, KEY_V2)
    assert inbox.receive(HEADER) == IGNORED
    assert inbox.files() == [(KEY_V2, "accepted", None)]


def test_versao_maior_e_rejeitada_enquanto_nao_existe_a_troca(inbox: Inbox) -> None:
    """Provisório: o card 3.4 troca este teste pelo da substituição."""
    inbox.receive(THREE_ORDERS)
    before = inbox.orders()
    result = inbox.receive(HEADER, KEY_V2)
    assert result == ImportResult(ImportStatus.REJECTED, "replacement_not_supported")
    assert inbox.orders() == before


def test_referencia_de_outra_data_rejeita_o_arquivo_inteiro(inbox: Inbox) -> None:
    inbox.receive(THREE_ORDERS)
    before = inbox.orders()
    content = HEADER + "order_004,2027-01-16,1.00\norder_002,2027-01-16,1.00\n"
    result = inbox.receive(content, KEY_NEXT_DAY)
    assert result == ImportResult(ImportStatus.REJECTED, "reference_already_imported")
    assert inbox.orders() == before
    assert inbox.files()[1:] == [
        (
            KEY_NEXT_DAY,
            "rejected",
            "linha 3, campo order_ref: referência já importada em outra data",
        )
    ]


def test_o_s3_e_lido_sem_transacao_aberta(inbox: Inbox) -> None:
    class Spy:
        status: TransactionStatus | None = None

        def read(self, key: str, *, max_bytes: int) -> bytes:
            self.status = inbox.connection.info.transaction_status
            return THREE_ORDERS.encode()

    spy = Spy()
    assert import_orders(inbox.connection, spy, KEY) == ACCEPTED
    assert spy.status is TransactionStatus.IDLE


def test_objeto_ausente_sobe_para_a_fila_repetir(inbox: Inbox) -> None:
    with pytest.raises(ClientError):
        import_orders(inbox.connection, inbox.storage, KEY)
    assert inbox.files() == []


def test_processo_morto_antes_de_confirmar_nao_deixa_nada(inbox: Inbox, database_url: str) -> None:
    """Uma trava na tabela para a importação depois de gravar o arquivo e antes dos pedidos."""
    inbox.upload(THREE_ORDERS)
    with (
        connect(database_url) as blocker,
        connect(database_url) as victim,
        ThreadPoolExecutor() as pool,
        blocker.transaction(),
    ):
        blocker.execute("lock table orders in share mode")
        running = pool.submit(import_orders, victim, inbox.storage, KEY)
        wait_for_lock(inbox.connection, "relation")
        inbox.connection.execute("select pg_terminate_backend(%s)", [victim.info.backend_pid])
        with pytest.raises(psycopg.OperationalError):
            running.result(timeout=10)
    assert (inbox.files(), inbox.orders()) == ([], [])
    assert import_orders(inbox.connection, inbox.storage, KEY) == ACCEPTED


@pytest.mark.parametrize(
    ("second", "expected"),
    [
        (THREE_ORDERS, IGNORED),
        (HEADER, ImportResult(ImportStatus.REJECTED, "version_conflict")),
    ],
)
def test_duas_importacoes_simultaneas_da_mesma_data(
    inbox: Inbox, database_url: str, second: str, expected: ImportResult
) -> None:
    """A segunda chega com a primeira ainda aberta: espera a trava e vê o que ela gravou."""

    def run(content: str) -> ImportResult:
        with connect(database_url) as connection:
            return import_orders(connection, Fixed(content.encode()), KEY)

    with connect(database_url) as blocker, ThreadPoolExecutor() as pool:
        with blocker.transaction():
            blocker.execute("lock table orders in share mode")
            first_run = pool.submit(run, THREE_ORDERS)
            wait_for_lock(inbox.connection, "relation")
            second_run = pool.submit(run, second)
            wait_for_lock(inbox.connection, "advisory")
            assert not second_run.done()
        assert first_run.result(timeout=10) == ACCEPTED
        assert second_run.result(timeout=10) == expected
    assert [status for _, status, _ in inbox.files()].count("accepted") == 1
    assert len(inbox.orders()) == 3


def test_a_trava_e_por_data(inbox: Inbox, database_url: str) -> None:
    with connect(database_url) as other, other.transaction():
        assert import_orders(other, Fixed(HEADER.encode()), KEY) == ACCEPTED
        assert import_orders(inbox.connection, Fixed(HEADER.encode()), KEY_NEXT_DAY) == ACCEPTED


@pytest.mark.parametrize(
    "statement",
    [
        "insert into orders (file_id, order_ref, order_date, amount)"
        " select id, 'order_009', reference_date, 0 from import_files",
        "insert into orders (file_id, order_ref, order_date, amount)"
        " select id, 'order_001', reference_date, 1 from import_files",
        "insert into import_files (object_key, kind, reference_date, version, sha256, status)"
        " select object_key, kind, reference_date, version, 'outro', status from import_files",
        "insert into import_files (object_key, status) values ('x', 'accepted')",
        "insert into import_files (object_key, status) values ('x', 'rejected')",
    ],
)
def test_o_banco_recusa_o_que_o_codigo_nao_deveria_gravar(inbox: Inbox, statement: str) -> None:
    inbox.receive(THREE_ORDERS)
    with pytest.raises(psycopg.IntegrityError):
        inbox.connection.execute(statement.encode())


@dataclass(frozen=True)
class Fixed:
    content: bytes

    def read(self, key: str, *, max_bytes: int) -> bytes:
        return self.content


def wait_for_lock(connection: psycopg.Connection, kind: str) -> None:
    """Espera alguém do banco deste teste parar em uma trava do tipo pedido."""
    deadline = monotonic() + 10
    while monotonic() < deadline:
        waiting = connection.execute(
            "select 1 from pg_stat_activity"
            " where datname = current_database() and wait_event_type = 'Lock' and wait_event = %s",
            [kind],
        ).fetchone()
        if waiting:
            return
        sleep(0.02)
    pytest.fail(f"ninguém esperou por uma trava {kind}")
