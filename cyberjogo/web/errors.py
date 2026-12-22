"""Erros que o jogo mostra ao jogador na interface web."""


class GameError(Exception):
    """Pedido que o jogo recusa. `status` é o código HTTP que o servidor devolve."""

    def __init__(self, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.status = status
