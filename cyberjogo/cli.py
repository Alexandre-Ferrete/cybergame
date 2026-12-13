"""Argumentos da linha de comandos e arranque do jogo."""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from . import content, progress

DEFAULT_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
DEFAULT_STATE = Path.home() / ".cyberjogo" / "progresso.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cyberjogo", description="Jogo local para aprender cibersegurança."
    )
    parser.add_argument("--conteudo", type=Path, default=DEFAULT_CONTENT, help="pasta com os níveis (.toml)")
    parser.add_argument("--estado", type=Path, default=DEFAULT_STATE, help="ficheiro onde o progresso é guardado")
    parser.add_argument("--validar", action="store_true", help="valida o conteúdo e termina, sem abrir o jogo")
    return parser


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        levels = content.load_levels(args.conteudo)
    except content.ContentError as exc:
        print(f"Erro no conteúdo: {exc}", file=sys.stderr)
        return 2
    if args.validar:
        print(f"Conteúdo válido: {len(levels)} níveis.")
        return 0

    state, warning = progress.load(args.estado, datetime.now())

    from .ui.app import GameApp  # só aqui, para --validar não precisar do Textual

    GameApp(levels, state, args.estado, warning).run()
    return 0
