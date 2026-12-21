"""Argumentos da linha de comandos e arranque do jogo."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from . import content, events, progress, workspace

DEFAULT_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
DEFAULT_STATE = Path.home() / ".cyberjogo" / "progresso.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cyberjogo", description="Jogo local para aprender cibersegurança."
    )
    parser.add_argument("--conteudo", type=Path, default=DEFAULT_CONTENT, help="pasta com os níveis (.toml)")
    parser.add_argument("--estado", type=Path, default=DEFAULT_STATE, help="ficheiro onde o progresso é guardado")
    parser.add_argument("--validar", action="store_true", help="valida o conteúdo e termina, sem abrir o jogo")
    parser.add_argument(
        "--teste-glifos", action="store_true",
        help="mostra o ecrã de teste de caracteres e cores e termina, sem ler o conteúdo nem o progresso",
    )
    parser.add_argument(
        "--resumo-registo", action="store_true",
        help="mostra o resumo do registo de eventos e termina, sem abrir o jogo",
    )
    parser.add_argument("--sem-animacao", action="store_true", help="arranca o jogo sem animações")
    return parser


def state_problem(path: Path) -> str | None:
    """Diz porque é que o ficheiro de estado não pode ser usado, ou None se puder.

    Pode criar a pasta do ficheiro; não cria, não renomeia nem apaga mais nada.
    """
    if path.is_dir():
        return f"{path} é uma pasta. Indica o caminho de um ficheiro, por exemplo {path / 'progresso.json'}."
    folder = path.parent
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        return f"não foi possível criar a pasta {folder}."
    if not os.access(folder, os.W_OK | os.X_OK):
        return f"a pasta {folder} não permite escrita."
    return None


def print_event_summary(levels, state_path: Path) -> None:
    """Imprime o resumo do registo de eventos. Só lê: não cria nem altera ficheiros."""
    titles = {level.id: level.title for level in levels}
    rows = events.summarise(events.read(workspace.events_file(state_path)))
    print(events.format_summary(rows, titles))


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.teste_glifos:
        from .ui.glyphs import GlyphApp  # só aqui: não lê o conteúdo nem o estado

        GlyphApp().run()
        return 0
    try:
        levels = content.load_levels(args.conteudo)
    except content.ContentError as exc:
        print(f"Erro no conteúdo: {exc}", file=sys.stderr)
        return 2
    if args.validar:
        print(f"Conteúdo válido: {len(levels)} níveis.")
        return 0
    if args.resumo_registo:
        print_event_summary(levels, args.estado)
        return 0

    problem = state_problem(args.estado)
    if problem is not None:
        print(f"Erro no estado: {problem}", file=sys.stderr)
        return 2
    state, warning = progress.load(args.estado, datetime.now())

    from .ui.app import GameApp  # só aqui, para --validar não precisar do Textual

    app = GameApp(levels, state, args.estado, warning)
    if args.sem_animacao:
        app.animations = False
    app.run()
    return 0
