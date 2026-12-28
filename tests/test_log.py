import json
import logging
import sys

from conciliador.shared.log import JsonFormatter


def test_erro_no_log_nao_repete_o_conteudo_da_mensagem() -> None:
    received = "conteudo-" + "recebido"
    try:
        raise ValueError(received)
    except ValueError:
        record = logging.LogRecord("x", logging.ERROR, "", 0, "message failed", (), sys.exc_info())
    record.correlation_id = "id-1"
    line = JsonFormatter().format(record)
    assert received not in line
    assert json.loads(line)["correlation_id"] == "id-1"
    assert json.loads(line)["error"] == "ValueError"
