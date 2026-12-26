"""Argumentos da linha de comandos e arranque do jogo."""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from . import (areas, content, events, intro_content, progress, raid, raid_balance, raid_content, review_content,
               roadmap, tag_content, workspace)

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
DEFAULT_AREA = "cyber"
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
    known = {area.id: roadmap.themes_of(tag_content.load_tags(area.folder, content.load_levels(area.folder)))
             for area in found if not area.soon}
    return {area.id: roadmap.load_roadmap(area.folder, area.id, known) for area in found if not area.soon}


def run_web(found: list[areas.Area], states: Path | None, port: int) -> int:
    """Abre todas as áreas num só servidor, cada uma com o seu progresso."""
    try:
        from .web import game, server  # só aqui: o resto do jogo não precisa do FastAPI
    except ModuleNotFoundError as exc:
        print(f"Erro: falta a biblioteca {exc.name}. Corre: pip install -r requirements.txt", file=sys.stderr)
        return 2
    games = {}
    maps = load_roadmaps(found)
    for area in found:
        if area.soon:
            continue
        levels, raids, reviews, intros, tags = load_content(area.folder)
        path = states / area.id / "progresso.json" if states else area.state_path
        problem = state_problem(path)
        if problem is not None:
            print(f"Erro no estado: {problem}", file=sys.stderr)
            return 2
        state, warning = progress.load(path, datetime.now())
        games[area.id] = game.WebGame(levels, raids, state, path, warning, reviews=reviews, intros=intros,
                                      tags=tags, area=area)
    problem = server.serve(found, games, port, maps)
    if problem is not None:
        print(f"Erro: {problem}", file=sys.stderr)
        return 2
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cyberjogo", description="Jogo local para aprender cibersegurança e DevOps."
    )
    parser.add_argument("--area", default=None, metavar="ID",
                        help=f"área a jogar no terminal ou a validar (por omissão: {DEFAULT_AREA})")
    parser.add_argument("--conteudo", type=Path, default=None, help="pasta com os níveis (.toml) de uma área")
    parser.add_argument("--estado", type=Path, default=None,
                        help="ficheiro onde o progresso é guardado, na versão de terminal")
    parser.add_argument("--estados", type=Path, default=None, metavar="PASTA",
                        help="com --web, guarda o progresso das áreas nesta pasta, em vez da tua (para experimentar)")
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
        help=f"abre o jogo no browser, com todas as áreas, só nesta máquina (porta por omissão: {DEFAULT_WEB_PORT})",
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


def balance_errors(raids, evidence_rules: bool = False) -> list[str]:
    """Uma linha de erro por problema de equilíbrio de cada cenário."""
    return [
        f"raid {scenario.id}: {problem}"
        for scenario in raids
        for problem in (*raid.balance_problems(scenario),
                        *(raid_balance.evidence_problems(scenario) if evidence_rules else ()))
    ]


def requested_round(raids, wanted: str, folder: Path) -> tuple[int, str | None]:
    """Posição do perfil pedido com --raid no primeiro cenário, ou a linha de erro."""
    if not raids:
        return 0, f"Erro no conteúdo: não há raids em {folder / raid_content.RAIDS_DIR}."
    if not wanted:
        return 0, None
    ids = [profile.id for profile in raids[0].profiles]
    if wanted not in ids:
        return 0, f"Erro: perfil de raid desconhecido: {wanted}. Perfis válidos: {', '.join(ids)}."
    return ids.index(wanted), None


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
    if args.teste_glifos:
        from .ui.glyphs import GlyphApp  # só aqui: não lê o conteúdo nem o estado

        GlyphApp().run()
        return 0
    if args.web is not None and (args.area or args.conteudo or args.estado):
        parser.error("--web abre todas as áreas: não se usa com --area, --conteudo ou --estado (vê --estados)")
    if args.estados is not None and args.web is None:
        parser.error("--estados só se usa com --web")
    try:
        found = areas.load_areas(CONTENT)
        playable = {area.id: area for area in found if not area.soon}
        area = playable.get(args.area or DEFAULT_AREA)
        if area is None:
            parser.error(f"área desconhecida: {args.area}. Áreas: {', '.join(playable)}")
        if args.web is not None:
            return run_web(found, args.estados, args.web)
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
        levels, raids, _reviews, _intros, tags = load_content(folder)
    except (content.ContentError, areas.AreaError) as exc:
        print(f"Erro no conteúdo: {exc}", file=sys.stderr)
        return 2
    state_path = args.estado or area.state_path
    if area.browser_only and args.conteudo is None and not args.resumo_registo:
        print(f"Erro: {area.name} usa laboratórios e só se joga no browser. Corre: python -m cyberjogo --web",
              file=sys.stderr)
        return 2
    if args.resumo_registo:
        print_event_summary(levels, state_path)
        return 0

    start_round = 0
    if args.raid is not None:
        start_round, error = requested_round(raids, args.raid, folder)
        if error is not None:
            print(error, file=sys.stderr)
            return 2

    problem = state_problem(state_path)
    if problem is not None:
        print(f"Erro no estado: {problem}", file=sys.stderr)
        return 2
    state, warning = progress.load(state_path, datetime.now())

    from .ui.app import GameApp  # só aqui, para --validar não precisar do Textual

    areas.use(area)
    app = GameApp(levels, state, state_path, warning, tags)
    if args.sem_animacao:
        app.animations = False
    app.raids = raids
    app.start_raid = args.raid is not None
    app.raid_round = start_round
    app.run()
    return 0
