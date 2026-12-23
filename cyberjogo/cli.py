"""Argumentos da linha de comandos e arranque do jogo."""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from . import (content, events, intro_content, progress, raid, raid_content, results, review_content, sheet,
               tag_content, workspace)

DEFAULT_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
DEFAULT_STATE = Path.home() / ".cyberjogo" / "progresso.json"


DEFAULT_WEB_PORT = 8765


def port_number(text: str) -> int:
    if not (text.isascii() and text.isdigit() and 1024 <= int(text) <= 65535):
        raise argparse.ArgumentTypeError("a porta tem de ser um número entre 1024 e 65535")
    return int(text)


def run_web(levels, raids, reviews, intros, tags, state, state_path: Path, warning: str | None, port: int,
            central: int | None = None) -> int:
    try:
        from .web import game, server  # só aqui: o resto do jogo não precisa do FastAPI
    except ModuleNotFoundError as exc:
        print(f"Erro: falta a biblioteca {exc.name}. Corre: pip install -r requirements.txt", file=sys.stderr)
        return 2
    web_game = game.WebGame(levels, raids, state, state_path, warning, reviews=reviews, intros=intros,
                            tags=tags, central=f"http://localhost:{central}/#personagem" if central else None)
    problem = server.serve(web_game, port)
    if problem is not None:
        print(f"Erro: {problem}", file=sys.stderr)
        return 2
    return 0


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
    parser.add_argument(
        "--raid", nargs="?", const="", default=None, metavar="PERFIL",
        help="arranca o jogo e abre logo o draft do raid; PERFIL escolhe o perfil do atacante",
    )
    parser.add_argument(
        "--web", nargs="?", type=port_number, const=DEFAULT_WEB_PORT, default=None, metavar="PORTA",
        help=f"abre o jogo no browser, só nesta máquina (porta por omissão: {DEFAULT_WEB_PORT})",
    )
    parser.add_argument(
        "--ficha", action="store_true",
        help="escreve em JSON a ficha desta área (progresso, atributos e livro) e termina, sem alterar nada",
    )
    parser.add_argument(
        "--central", type=port_number, default=None, metavar="PORTA",
        help="com --web, mostra a ligação para o programa central que está nessa porta",
    )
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
    log = events.read(workspace.events_file(state_path))
    print(events.format_summary(events.summarise(log), titles))
    raid_rows = events.summarise_raids(log)
    if raid_rows:
        print()
        print(events.format_raid_summary(raid_rows))


def balance_errors(raids) -> list[str]:
    """Uma linha de erro por problema de equilíbrio de cada cenário."""
    return [
        f"raid {scenario.id}: {problem}"
        for scenario in raids for problem in raid.balance_problems(scenario)
    ]


def requested_round(raids, args) -> tuple[int, str | None]:
    """Posição do perfil pedido com --raid no primeiro cenário, ou a linha de erro."""
    if not raids:
        return 0, f"Erro no conteúdo: não há raids em {args.conteudo / raid_content.RAIDS_DIR}."
    if not args.raid:
        return 0, None
    ids = [profile.id for profile in raids[0].profiles]
    if args.raid not in ids:
        return 0, f"Erro: perfil de raid desconhecido: {args.raid}. Perfis válidos: {', '.join(ids)}."
    return ids.index(args.raid), None


def print_sheet(levels, state_path: Path, tags, intros) -> int:
    """A ficha da área em JSON (ASCII, para não depender da codificação do terminal)."""
    now = datetime.now()
    state = progress.peek(state_path, now)
    if state is None:
        print(f"Erro no estado: não foi possível ler {state_path}.", file=sys.stderr)
        return 2
    found = results.read(results.results_file(state_path)) or {}
    print(json.dumps(sheet.build(levels, state, found, tags, intros)))
    return 0


def run(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.teste_glifos:
        from .ui.glyphs import GlyphApp  # só aqui: não lê o conteúdo nem o estado

        GlyphApp().run()
        return 0
    try:
        levels = content.load_levels(args.conteudo)
        raids = raid_content.load_raids(args.conteudo)
        reviews = review_content.load_reviews(args.conteudo, levels)
        intros = intro_content.load_intros(args.conteudo, levels)
        tags = tag_content.load_tags(args.conteudo, levels)
    except content.ContentError as exc:
        print(f"Erro no conteúdo: {exc}", file=sys.stderr)
        return 2
    if args.validar:
        errors = balance_errors(raids)
        for error in errors:
            print(f"Erro no conteúdo: {error}", file=sys.stderr)
        if errors:
            return 2
        print(f"Conteúdo válido: {len(levels)} níveis.")
        if raids:
            print(f"Raids válidos: {len(raids)}.")
        if reviews:
            print(f"Relatórios de revisão válidos: {len(reviews)}.")
        if intros:
            print(f"Intros válidas: {len(intros)}.")
        if tags:
            print(f"Exercícios com etiqueta: {sum(len(found) for found in tags.values())}.")
        return 0
    if args.ficha:
        return print_sheet(levels, args.estado, tags, intros)
    if args.resumo_registo:
        print_event_summary(levels, args.estado)
        return 0

    start_round = 0
    if args.raid is not None:
        start_round, error = requested_round(raids, args)
        if error is not None:
            print(error, file=sys.stderr)
            return 2

    problem = state_problem(args.estado)
    if problem is not None:
        print(f"Erro no estado: {problem}", file=sys.stderr)
        return 2
    state, warning = progress.load(args.estado, datetime.now())

    if args.web is not None:
        return run_web(levels, raids, reviews, intros, tags, state, args.estado, warning, args.web, args.central)

    from .ui.app import GameApp  # só aqui, para --validar não precisar do Textual

    app = GameApp(levels, state, args.estado, warning, tags)
    if args.sem_animacao:
        app.animations = False
    app.raids = raids
    app.start_raid = args.raid is not None
    app.raid_round = start_round
    app.run()
    return 0
