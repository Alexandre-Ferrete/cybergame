"""Argumentos da linha de comandos e arranque do jogo."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from . import (areas, content, events, intro_content, players, progress, raid, raid_balance, raid_content, review_content,
               roadmap, tag_content, workspace)

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
DEFAULT_AREA = "cyber"          # a área de --resumo-registo
DEFAULT_WEB_PORT = 8765


def port_number(text: str) -> int:
    if not (text.isascii() and text.isdigit() and 1024 <= int(text) <= 65535):
        raise argparse.ArgumentTypeError("a porta tem de ser um número entre 1024 e 65535")
    return int(text)


def load_content(folder: Path):
    """Níveis, raids, relatórios de revisão, intros e etiquetas de uma área."""
    levels = content.load_levels(folder)
    return (levels, raid_content.load_raids(folder), review_content.load_reviews(folder, levels),
            intro_content.load_intros(folder, levels), tag_content.load_tags(folder, levels))


def load_roadmaps(found: list[areas.Area]) -> dict:
    """O mapa do roadmap de cada área. Pode apontar para temas de outras, por isso lê-as todas."""
    known = {}
    for area in found:
        if not area.soon:
            tags = tag_content.load_tags(area.folder, content.load_levels(area.folder))
            known[area.id] = roadmap.themes_of({name: found_tags for name, found_tags in tags.items()
                                                if name not in area.replaced})
    return {area.id: roadmap.load_roadmap(area.folder, area.id, known) for area in found if not area.soon}


def run_web(found: list[areas.Area], states: Path | None, port: int) -> int:
    """Abre todas as áreas num só servidor, cada uma com o seu progresso, para cada jogador."""
    try:
        from .web import game, server, table  # só aqui: o resto do jogo não precisa do FastAPI
    except ModuleNotFoundError as exc:
        print(f"Erro: falta a biblioteca {exc.name}. Corre: pip install -r requirements.txt", file=sys.stderr)
        return 2
    maps = load_roadmaps(found)
    loaded = {area.id: (area, load_content(area.folder)) for area in found if not area.soon}
    main = {name: states / name / "progresso.json" if states else area.state_path
            for name, (area, _content) in loaded.items()}
    shared = next((area.id for area in found if area.common), next(iter(loaded)))
    home = states / "jogadores" if states else main[shared].parent / "jogadores"

    def path_of(player: str, area_id: str) -> Path:
        return roster.state_path(player, area_id, main[area_id])

    def load(player: str) -> dict:
        games = {}
        for name, (area, (levels, raids, reviews, intros, tags)) in loaded.items():
            path = path_of(player, name)
            problem = state_problem(path)
            if problem is not None:
                raise players.PlayerError(problem)
            state, warning = progress.load(path, datetime.now())
            games[name] = game.WebGame(levels, raids, state, path, warning, reviews=reviews, intros=intros,
                                       tags=tags, area=area)
        return games

    try:
        roster = players.Roster(home, datetime.now())
        seats = table.Table(roster, path_of, load)
    except players.PlayerError as exc:
        print(f"Erro no estado: {exc}", file=sys.stderr)
        return 2
    if seats.notice:
        print(f"Aviso: {seats.notice}", file=sys.stderr)
    problem = server.serve(found, seats, port, maps)
    if problem is not None:
        print(f"Erro: {problem}", file=sys.stderr)
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cyberjogo", description="Jogo local para aprender cibersegurança e DevOps."
    )
    parser.add_argument(
        "--web", nargs="?", type=port_number, const=DEFAULT_WEB_PORT, default=None, metavar="PORTA",
        help=f"abre o jogo no browser, só nesta máquina; é o que acontece sem opções (porta: {DEFAULT_WEB_PORT})",
    )
    parser.add_argument("--estados", type=Path, default=None, metavar="PASTA",
                        help="guarda o progresso das áreas nesta pasta, em vez da tua (para experimentar)")
    parser.add_argument("--validar", action="store_true", help="valida o conteúdo e termina, sem abrir o jogo")
    parser.add_argument(
        "--resumo-registo", action="store_true",
        help="mostra o resumo do registo de eventos de uma área e termina, sem abrir o jogo",
    )
    parser.add_argument("--area", default=None, metavar="ID",
                        help=f"com --validar ou --resumo-registo, a área (no resumo, por omissão: {DEFAULT_AREA})")
    parser.add_argument("--conteudo", type=Path, default=None, metavar="PASTA",
                        help="com --validar ou --resumo-registo, outra pasta com os níveis de uma área")
    parser.add_argument("--estado", type=Path, default=None, metavar="FICHEIRO",
                        help="com --resumo-registo, outro ficheiro de progresso")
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


def balance_errors(raids, evidence_rules: bool = False) -> list[str]:
    """Uma linha de erro por problema de equilíbrio de cada cenário."""
    return [
        f"raid {scenario.id}: {problem}"
        for scenario in raids
        for problem in (*raid.balance_problems(scenario),
                        *(raid_balance.evidence_problems(scenario) if evidence_rules else ()))
    ]


def validate(folder: Path, evidence_rules: bool) -> int:
    levels, raids, reviews, intros, tags = load_content(folder)
    errors = balance_errors(raids, evidence_rules)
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


def run(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    playing = not (args.validar or args.resumo_registo)
    if playing and (args.area or args.conteudo or args.estado):
        parser.error("o jogo abre todas as áreas: --area, --conteudo e --estado só se usam com --validar ou "
                     "--resumo-registo (vê --estados)")
    if not playing and (args.web is not None or args.estados is not None):
        parser.error("--web e --estados são para jogar: não se usam com --validar nem com --resumo-registo")
    try:
        found = areas.load_areas(CONTENT)
        if playing:
            return run_web(found, args.estados, args.web or DEFAULT_WEB_PORT)
        playable = {area.id: area for area in found if not area.soon}
        area = playable.get(args.area or DEFAULT_AREA)
        if area is None:
            parser.error(f"área desconhecida: {args.area}. Áreas: {', '.join(playable)}")
        if args.validar and args.conteudo is None and args.area is None:
            code = 0
            for each in playable.values():
                print(f"{each.name}:")
                code = max(code, validate(each.folder, each.evidence_rules))
            for name, sections in load_roadmaps(found).items():
                topics = [topic for section in sections for topic in section.topics]
                if topics:
                    taught = sum(bool(topic.themes) for topic in topics)
                    print(f"Roadmap de {playable[name].name}: {taught} de {len(topics)} tópicos ensinados.")
            return code
        folder = args.conteudo or area.folder
        if args.validar:
            return validate(folder, area.evidence_rules)
        levels = load_content(folder)[0]
    except (content.ContentError, areas.AreaError) as exc:
        print(f"Erro no conteúdo: {exc}", file=sys.stderr)
        return 2
    print_event_summary(levels, args.estado or area.state_path)
    return 0
