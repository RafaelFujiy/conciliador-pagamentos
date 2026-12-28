"""Base dos erros de regra."""


class DomainError(Exception):
    """`code` é estável e vai para o log. A mensagem é para pessoas e não repete o dado recebido."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
