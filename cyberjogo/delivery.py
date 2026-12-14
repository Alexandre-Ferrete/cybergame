"""Ficheiro de entrega de um boss de mundo (BOS-02)."""

from pathlib import Path

from .model import Level

ANSWER_HEADING = "## A minha resposta"


def delivery_text(level: Level) -> str:
    """Markdown com o enunciado, os critérios e o espaço para a resposta."""
    if level.kind != "world_boss" or level.boss is None:
        raise ValueError(f"o nível {level.id} não é um boss de mundo")
    criteria = "\n".join(f"- {criterion}" for criterion in level.boss.criteria)
    return (
        f"# {level.title}\n\n"
        f"{level.boss.statement.strip()}\n\n"
        "## Critérios\n\n"
        f"{criteria}\n\n"
        f"{ANSWER_HEADING}\n\n\n"
    )


def write_delivery(path: Path, level: Level) -> bool:
    """Cria o ficheiro de entrega se ainda não existir. Nunca apaga o trabalho do jogador."""
    if path.exists():
        return False
    text = delivery_text(level)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return True
