"""Log em JSON, uma linha por registro."""

import json
import logging
import traceback
from datetime import UTC, datetime

CONTEXT_FIELDS = ("correlation_id", "object_key", "status", "error_code", "queue", "bucket")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        entry |= {name: getattr(record, name) for name in CONTEXT_FIELDS if hasattr(record, name)}
        if record.exc_info and record.exc_info[0]:
            # Sem o texto do erro: o de validação repete o conteúdo da mensagem.
            entry["error"] = record.exc_info[0].__name__
            entry["traceback"] = "".join(traceback.format_tb(record.exc_info[2]))
        return json.dumps(entry, ensure_ascii=False)


def configure_logging() -> None:
    output = logging.StreamHandler()
    output.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[output])
