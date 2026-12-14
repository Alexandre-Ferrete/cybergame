"""Interface em Textual: aplicação, mapa de níveis, inventário e objetivo semanal.

Aqui não há regras do jogo: os ecrãs só leem o estado e chamam os módulos
`progress`, `rewards`, `weekly` e `workspace`.
"""

import random
from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Header, OptionList, Static
from textual.widgets.option_list import Option

from .. import progress, rewards, weekly, workspace
from ..model import WORLD_NAMES, Level, zone_number
from .lesson import LessonScreen, stars_text
from .worldboss import WorldBossScreen

__all__ = [
    "GameApp", "InventoryScreen", "LessonScreen", "MapScreen", "WeeklyScreen", "WorldBossScreen", "stars_text",
]

KIND_LABEL = {"lesson": "Lição", "zone_boss": "Boss", "world_boss": "Boss de mundo"}
WEEK_STATUS_LABEL = {
    "met": "cumprida",
    "frozen": "protegida por um congelamento",
    "paused": "em pausa",
    "missed": "falhada",
    "repaired": "reparada",
}
HISTORY_SHOWN = 4


def levels_word(count: int) -> str:
    """'nível' quando é só um, 'níveis' nos outros casos (11 e 21 também são plural)."""
    return "nível" if count == 1 else "níveis"


def find_level(levels: list[Level], level_id: str) -> Level | None:
    return next((level for level in levels if level.id == level_id), None)


def owned_levels(levels: list[Level], ids: list, kind: str) -> list[Level]:
    """Níveis do inventário que existem no conteúdo e são do tipo certo; o resto é ignorado."""
    found = (find_level(levels, level_id) for level_id in ids)
    return [level for level in found if level is not None and level.kind == kind]


# --- textos dos ecrãs ---------------------------------------------------------

def summary_text(levels: list[Level], state: dict, warning: str | None) -> str:
    """Resumo no topo do mapa: patente, XP, níveis, semana, título e aviso."""
    xp = state["xp"]
    following = rewards.next_rank(xp)
    if following is None:
        missing = "patente máxima"
    else:
        missing = f"faltam {following[1] - xp} XP para {following[0]}"
    done = sum(progress.is_passed(state, level.id) for level in levels)
    week = weekly.status(state["weekly"])

    week_line = (
        f"Semana: {week['done']}/{week['goal']}  ·  Congelamentos: {week['freezes']}"
        f"  ·  Semanas ativas: {week['active_weeks']}"
    )
    if week["paused"]:
        week_line += "  ·  Pausa"
    lines = [
        f"{rewards.rank(xp)}  ·  XP: {xp} ({missing})  ·  Níveis: {done}/{len(levels)}",
        week_line,
    ]
    title_level = find_level(levels, state.get("active_title"))
    if title_level is not None and title_level.boss is not None and title_level.boss.title:
        lines.append(f"Título: {title_level.boss.title}")
    if levels and done == len(levels):
        lines.append("Concluíste todos os níveis disponíveis. O mundo seguinte ainda não está disponível.")
    if warning:
        lines.append(warning)
    return "\n".join(lines)


def level_status(levels: list[Level], state: dict, level: Level) -> str:
    """Estado de um nível no mapa: estrelas, ✔, ▶ ou –."""
    if progress.is_passed(state, level.id):
        if level.kind == "lesson":
            return stars_text(progress.best_stars(state, level.id))
        return " ✔ "
    if progress.is_unlocked(levels, state, level.id):
        return " ▶ "
    return " – "


def level_line(levels: list[Level], state: dict, level: Level) -> str:
    status = level_status(levels, state, level)
    line = f"{level.number:>3} {status} {level.title} ({KIND_LABEL.get(level.kind, level.kind)})"
    if progress.get_session(state, level) is not None:
        line += "  ·  a meio"
    return line


def _section(title: str, entries: list[str]) -> list[str]:
    return [title, *(entries or ["  (ainda nada)"]), ""]


def title_line(title: str, active: bool) -> str:
    """Linha de um título no inventário; só o ativo leva a marca."""
    return f"  ★ {title}  (título ativo)" if active else f"    {title}"


def inventory_text(levels: list[Level], state: dict, state_path: Path) -> str:
    """Tudo o que o jogador já ganhou, por secções."""
    inventory = state["inventory"]

    cards = []
    for level in owned_levels(levels, inventory["cards"], "lesson"):
        cards.append(f"  Nível {level.number} · {level.title}")
        cards += [f"      {line}" for line in level.reference.strip().splitlines()]

    tools = []
    for level in owned_levels(levels, inventory["tools"], "zone_boss"):
        tools.append(f"  {level.boss.tool}")
        tools.append(f"      Pasta: {workspace.tool_dir(state_path, level)}")

    flags = [f"  {level.boss.flag}  (nível {level.number})"
             for level in owned_levels(levels, inventory["flags"], "zone_boss")]
    nodes = [f"  {level.boss.lab_node}"
             for level in owned_levels(levels, inventory["lab_nodes"], "world_boss")]
    titles = [title_line(level.boss.title, level.id == state.get("active_title"))
              for level in owned_levels(levels, inventory["titles"], "world_boss")]

    lines = (
        _section("CARTÕES DE CONSULTA (um por lição concluída)", cards)
        + _section("FERRAMENTAS (os teus scripts, ganhos nos bosses de zona)", tools)
        + _section("FLAGS", flags)
        + _section("LABORATÓRIO", nodes)
        + _section("TÍTULOS", titles)
    )
    return "\n".join(lines).rstrip()


def weekly_text(weekly_state: dict) -> str:
    """Objetivo semanal, estado da semana aberta e as últimas semanas fechadas."""
    week = weekly.status(weekly_state)
    lines = [
        f"Objetivo: {week['goal']} {levels_word(week['goal'])} por semana",
        f"Feitos esta semana: {week['done']} de {week['goal']}"
        + ("  (objetivo cumprido)" if week["met"] else ""),
    ]
    if week["repair_target"] is not None:
        lines.append(
            f"Reparação: a semana passada falhou. Com {week['repair_target']} "
            f"{levels_word(week['repair_target'])} esta semana, "
            "as semanas seguidas não se perdem."
        )
    lines += [
        "",
        f"Congelamentos: {week['freezes']} de {weekly.MAX_FREEZES}",
        f"  Ganhas 1 a cada {weekly.WEEKS_PER_FREEZE} semanas cumpridas; cada um protege uma semana falhada.",
        f"Semanas seguidas: {week['streak']}",
        "  Só são contadas quando a semana fecha, à segunda-feira.",
        f"Semanas ativas no total: {week['active_weeks']}",
        "Pausa: ligada (as semanas em pausa não contam como falhadas)" if week["paused"] else "Pausa: desligada",
        "",
        "Falhar uma semana nunca retira XP nem o que já ganhaste.",
    ]
    history = weekly_state.get("history", [])[-HISTORY_SHOWN:]
    if history:
        lines += ["", "Últimas semanas:"]
        lines += [
            f"  {entry['week']}: {entry['levels_done']}/{entry['goal']}, "
            f"{WEEK_STATUS_LABEL.get(entry['status'], entry['status'])}"
            for entry in reversed(history)
        ]
    return "\n".join(lines)


# --- ecrãs ----------------------------------------------------------------------

class MapScreen(Screen):
    """Mapa: mundos, zonas e níveis, com o estado de cada um."""

    BINDINGS = [
        Binding("enter", "open", "Entrar", priority=True),
        Binding("i", "inventory", "Inventário"),
        Binding("s", "weekly", "Semana"),
        Binding("q", "app.quit", "Sair"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.summary = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="summary")
        yield OptionList(id="levels")
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_map()

    def on_screen_resume(self) -> None:
        self.refresh_map()

    def refresh_map(self) -> None:
        app = self.app
        app.roll_week()
        self.summary = summary_text(app.levels, app.state, app.warning)
        self.query_one("#summary", Static).update(Text(self.summary))

        options, seen, target = [], set(), None

        def add_header(option_id: str, label: str, style: str) -> None:
            if option_id not in seen:  # um id repetido faria o OptionList rebentar
                seen.add(option_id)
                options.append(Option(Text(label, style=style), id=option_id, disabled=True))

        for level in app.levels:
            world_name = WORLD_NAMES.get(level.world, "")
            world_label = f"Mundo {level.world} · {world_name}" if world_name else f"Mundo {level.world}"
            add_header(f"world-{level.world}", world_label, "bold")
            zone = zone_number(level.number)
            add_header(f"zone-{zone}", f"Zona {zone}", "italic")

            unlocked = progress.is_unlocked(app.levels, app.state, level.id)
            if target is None and unlocked and not progress.is_passed(app.state, level.id):
                target = level.id
            line = level_line(app.levels, app.state, level)
            options.append(Option(Text(line), id=level.id, disabled=not unlocked))

        levels = self.query_one("#levels", OptionList)
        levels.clear_options()
        levels.add_options(options)
        if app.levels:
            levels.highlighted = levels.get_option_index(target or app.levels[0].id)
        levels.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        level = find_level(self.app.levels, event.option.id)
        if level is None:
            return
        screen = WorldBossScreen(level) if level.kind == "world_boss" else LessonScreen(level)
        self.app.push_screen(screen)

    def action_open(self) -> None:
        """Abre o nível realçado. Está no ecrã, e não só na lista, para a tecla aparecer no rodapé."""
        self.query_one("#levels", OptionList).action_select()

    def action_inventory(self) -> None:
        self.app.push_screen(InventoryScreen())

    def action_weekly(self) -> None:
        self.app.push_screen(WeeklyScreen())


class InventoryScreen(Screen):
    """O que o jogador já ganhou: cartões, ferramentas, flags, laboratório e títulos."""

    BINDINGS = [Binding("escape", "back", "Voltar ao mapa")]

    def __init__(self) -> None:
        super().__init__()
        self.text = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Inventário  ·  setas para percorrer", classes="heading")
        with VerticalScroll(id="inventory-scroll"):
            yield Static(id="inventory", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        app = self.app
        self.text = inventory_text(app.levels, app.state, app.state_path)
        self.query_one("#inventory", Static).update(Text(self.text))
        self.query_one("#inventory-scroll").focus()

    def action_back(self) -> None:
        self.dismiss()


class WeeklyScreen(Screen):
    """Objetivo semanal: ver o estado, mudar o objetivo e ligar ou desligar a pausa."""

    BINDINGS = [
        Binding("a", "change_goal(1)", "Objetivo +1"),
        Binding("d", "change_goal(-1)", "Objetivo -1"),
        Binding("p", "toggle_pause", "Pausa"),
        Binding("escape", "back", "Voltar ao mapa"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.text = ""

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Objetivo semanal  ·  a semana vai de segunda-feira a domingo", classes="heading")
        with VerticalScroll(id="weekly-scroll"):
            yield Static(id="weekly", markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.app.roll_week()
        self.refresh_text()

    def refresh_text(self) -> None:
        self.text = weekly_text(self.app.state["weekly"])
        self.query_one("#weekly", Static).update(Text(self.text))

    def _changed(self) -> None:
        """Cada alteração é gravada de imediato."""
        progress.save(self.app.state_path, self.app.state)
        self.refresh_text()

    def action_change_goal(self, step: int) -> None:
        weekly_state = self.app.state["weekly"]
        goal = weekly_state["goal"] + step
        if not weekly.MIN_GOAL <= goal <= weekly.MAX_GOAL:
            return
        weekly.set_goal(weekly_state, goal)
        self._changed()

    def action_toggle_pause(self) -> None:
        weekly_state = self.app.state["weekly"]
        weekly.set_paused(weekly_state, not weekly_state["paused"], self.app.clock().date())
        self._changed()

    def action_back(self) -> None:
        self.dismiss()


class GameApp(App):
    TITLE = "Cyberjogo"
    CSS = """
    #summary { padding: 0 2; color: $text-muted; height: auto; }
    #levels { height: 1fr; margin: 1 1 0 1; border: none; }
    .heading { padding: 0 2; text-style: bold; }
    #inventory-scroll, #weekly-scroll { padding: 1 2; height: 1fr; }
    """
    ENABLE_COMMAND_PALETTE = False  # a paleta de comandos do Textual está em inglês

    def __init__(self, levels: list[Level], state: dict, state_path: Path, warning: str | None = None) -> None:
        super().__init__()
        self.levels = levels
        self.state = state
        self.state_path = state_path
        self.warning = warning
        self.clock = datetime.now  # todos os ecrãs obtêm a hora por aqui
        self.rng = random.Random()  # baralha as opções das lições; sem semente fixa

    def action_help_quit(self) -> None:
        """Ctrl+C não fecha o jogo: em vez do aviso em inglês do Textual, diz como sair."""
        self.notify("Para sair do jogo: Ctrl+Q em qualquer ecrã, ou q no mapa.", title="Sair")

    def roll_week(self) -> None:
        """Fecha as semanas que já passaram; só grava se alguma tiver sido fechada."""
        if weekly.roll(self.state["weekly"], self.clock().date()):
            progress.save(self.state_path, self.state)

    def on_mount(self) -> None:
        self.roll_week()
        self.push_screen(MapScreen())
