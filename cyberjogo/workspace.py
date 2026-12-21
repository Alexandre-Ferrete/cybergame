"""Caminhos dos ficheiros de trabalho do jogador, ao lado do ficheiro de estado.

Funções puras: calculam caminhos, não criam nada.
"""

from pathlib import Path

from .model import Level


def tool_dir(state_path: Path, level: Level) -> Path:
    """Pasta com os scripts do jogador para um nível (a caixa de ferramentas de um boss)."""
    return state_path.parent / "trabalho" / level.id


def code_file(state_path: Path, level: Level, index: int) -> Path:
    """Ficheiro do exercício code que está na posição index (base 0) do nível."""
    if not 0 <= index < len(level.exercises) or level.exercises[index].type != "code":
        raise ValueError(f"o exercício {index} do nível {level.id} não é do tipo code")
    function = level.exercises[index].function
    return tool_dir(state_path, level) / f"ex{index + 1:02d}_{function}.py"


def events_file(state_path: Path) -> Path:
    """Registo de eventos, ao lado do ficheiro de estado (V7.6)."""
    return state_path.parent / "eventos.jsonl"


def delivery_file(state_path: Path, level: Level) -> Path:
    """Ficheiro onde o jogador escreve a resposta a um boss de mundo."""
    return state_path.parent / "entregas" / f"{level.id}.md"
