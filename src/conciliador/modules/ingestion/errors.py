from conciliador.shared.errors import DomainError


class RejectedFileError(DomainError):
    """Erro permanente. A mensagem é o motivo guardado em `import_files`."""


def at_line(line: int, message: str, *, field: str | None = None) -> str:
    """A linha é a do arquivo aberto em um editor: o cabeçalho é a linha 1."""
    place = f"linha {line}, campo {field}" if field else f"linha {line}"
    return f"{place}: {message}"
