"""Interface em Textual: aplicação, mapa de níveis, inventário e objetivo semanal.

Aqui não há regras do jogo: os ecrãs só leem o estado e chamam os módulos
`progress`, `rewards`, `weekly`, `workspace` e `events`. A casca (mapa e painéis)
tem o aspeto de uma consola de SOC, com as cores de `theme`.
"""

import random
from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.strip import Strip
from textual.widgets import Footer, Header, OptionList, Static
from textual.widgets.option_list import Option

from .. import events, progress, results, rewards, weekly, workspace
from ..areas import say, world_name as area_world
from ..model import WORLD_NAMES, Level, zone_number
from . import theme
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
    "missed": "não cumprida",
    "repaired": "reparada",
}
HISTORY_SHOWN = 4
MAP_LINE_WIDTH = 76  # colunas úteis da lista de níveis num terminal de 80
IDLE_LINE = "Pausa automática: não há níveis por concluir.\n  Estas semanas não contam como não cumpridas."
ALL_DONE_IDLE_LINE = "Concluíste todos os níveis. Pausa automática até haver níveis novos."
MAP_LEGEND = "◉ ▶ disponível · ○ – bloqueado · ● ★ feito · ◇ boss · ◆ ✔ boss feito"
ZONE_RULE = "─" * 40  # traço que separa as zonas no caminho de nós
# Nós do caminho (V7.9): lição concluída, disponível e bloqueada; boss concluído e por concluir.
LESSON_NODES = {"done": "●", "available": "◉", "locked": "○"}
BOSS_NODES = {"done": "◆", "open": "◇"}


def levels_word(count: int) -> str:
    """'nível' quando é só um, 'níveis' nos outros casos (11 e 21 também são plural)."""
    return "nível" if count == 1 else "níveis"


def find_level(levels: list[Level], level_id: str) -> Level | None:
    return next((level for level in levels if level.id == level_id), None)


def session_level(levels: list[Level], state: dict) -> Level | None:
    """O nível que tem uma sessão a meio utilizável, se houver."""
    return next((level for level in levels if progress.get_session(state, level) is not None), None)


def owned_levels(levels: list[Level], ids: list, kind: str) -> list[Level]:
    """Níveis do inventário que existem no conteúdo e são do tipo certo; o resto é ignorado."""
    found = (find_level(levels, level_id) for level_id in ids)
    return [level for level in found if level is not None and level.kind == kind]


# --- textos dos ecrãs ---------------------------------------------------------

def summary_text(levels: list[Level], state: dict, warning: str | None,
                 save_error: str | None = None, notice: str | None = None) -> str:
    """Resumo no topo do mapa: patente, XP, níveis, semana, título e avisos."""
    xp = state["xp"]
    following = rewards.next_rank(xp)
    if following is None:
        missing = "patente máxima"
    else:
        missing = f"faltam {following[1] - xp} XP para {say(following[0])}"
    done = sum(progress.is_passed(state, level.id) for level in levels)
    week = weekly.status(state["weekly"])

    week_line = f"Semana: {week['done']}/{week['goal']}"
    if week["met"]:
        week_line += " (objetivo cumprido)"
    week_line += f"  ·  Congelamentos: {week['freezes']}  ·  Semanas ativas: {week['active_weeks']}"
    if week["paused"]:
        week_line += "  ·  Pausa"
    lines = [
        f"{say(rewards.rank(xp))}  ·  XP: {xp} ({missing})  ·  Níveis: {done}/{len(levels)}",
        week_line,
    ]
    title_level = find_level(levels, state.get("active_title"))
    if title_level is not None and title_level.boss is not None and title_level.boss.title:
        lines.append(f"Título: {title_level.boss.title}")
    all_done = bool(levels) and done == len(levels)
    if all_done and week["idle"]:
        lines.append(ALL_DONE_IDLE_LINE)  # uma linha só, para a lista de níveis ficar com mais espaço
    elif all_done:
        lines.append("Concluíste todos os níveis disponíveis. O mundo seguinte ainda não está disponível.")
    elif week["idle"]:
        lines.append(IDLE_LINE)
    for extra in (warning, save_error, notice):
        if extra:
            lines.append(extra)
    return "\n".join(lines)


def session_notice(session: Level) -> str:
    """Aviso antes de abrir outro nível com uma sessão a meio."""
    return (
        f"«{session.title}» está a meio e perde-se se responderes a uma pergunta de outro nível. "
        "Enter outra vez para abrir na mesma."
    )


def locked_notice(levels: list[Level], state: dict) -> str:
    """Aviso de nível bloqueado: diz qual é o primeiro nível ainda por concluir."""
    first = next((level for level in levels if not progress.is_passed(state, level.id)), None)
    if first is None:
        return "Bloqueado."
    return f"Bloqueado: conclui primeiro o nível {first.number}."


def level_status(levels: list[Level], state: dict, level: Level) -> str:
    """Estado de um nível no mapa: estrelas, ✔, ▶ ou –."""
    if progress.is_passed(state, level.id):
        if level.kind == "lesson":
            return stars_text(progress.best_stars(state, level.id))
        return " ✔ "
    if progress.is_unlocked(levels, state, level.id):
        return " ▶ "
    return " – "


def level_node(levels: list[Level], state: dict, level: Level) -> tuple[str, str]:
    """Nó do nível no caminho do mapa e o estilo com que é desenhado."""
    passed = progress.is_passed(state, level.id)
    if level.kind != "lesson":  # boss de zona ou de mundo: nó em losango, sempre em destaque
        if passed:
            return BOSS_NODES["done"], theme.style("safe", bold=True)
        return BOSS_NODES["open"], theme.style("threat", bold=True)
    if passed:
        return LESSON_NODES["done"], theme.style("safe")
    if progress.is_unlocked(levels, state, level.id):
        return LESSON_NODES["available"], theme.style("current", bold=True)
    return LESSON_NODES["locked"], theme.style("frame")


def fit(text: str, width: int) -> str:
    """O texto, cortado com reticências se não couber na largura dada."""
    return text if len(text) <= width else text[: max(width - 1, 0)].rstrip() + "…"


def level_line(levels: list[Level], state: dict, level: Level) -> str:
    """Linha do nível no mapa, a começar pelo nó. Um título demasiado comprido é cortado para a linha não partir."""
    node, _ = level_node(levels, state, level)
    start = f"{node} {level.number:>2} {level_status(levels, state, level)} "
    end = f" ({KIND_LABEL.get(level.kind, level.kind)})"
    if progress.get_session(state, level) is not None:
        end += " · a meio"
    return start + fit(level.title, MAP_LINE_WIDTH - len(start) - len(end)) + end


def level_text(levels: list[Level], state: dict, level: Level) -> Text:
    """A linha do nível com o nó colorido; os bosses ficam a negrito."""
    line = level_line(levels, state, level)
    node, node_style = level_node(levels, state, level)
    text = Text(line, style="bold" if level.kind != "lesson" else "")
    text.stylize(node_style, 0, len(node))
    return text


def ticket_text(levels: list[Level], state: dict, level: Level) -> str:
    """Painel do pedido do nível realçado: o que é, quanto tempo leva e se já se pode abrir."""
    kind = KIND_LABEL.get(level.kind, level.kind)
    duration = f" · cerca de {level.minutes} min" if level.minutes > 0 else ""
    if level.format == "case":
        lines = [f"PEDIDO #{level.ticket:03d} · {kind}{duration}", level.hook.strip()]
    else:
        lines = [f"Nível {level.number} · {kind}{duration}", level.title]
    if not progress.is_unlocked(levels, state, level.id):
        lines.append(locked_notice(levels, state))
    elif progress.get_session(state, level) is not None:
        lines.append("A meio: Enter retoma onde ficaste.")
    elif progress.is_passed(state, level.id):
        lines.append("Concluído. Enter para repetir.")
    else:
        lines.append("Enter para começar.")
    return "\n".join(lines)


def ticket_render(text: str) -> Text:
    """O texto do pedido com as cores da paleta: cabeçalho em destaque, aviso de bloqueio como ameaça."""
    lines = text.split("\n")
    rendered = Text(lines[0], style=theme.style("current", bold=True))
    for line in lines[1:-1]:
        rendered.append("\n" + line, style=theme.style("text"))
    last = lines[-1]
    if len(lines) > 1:
        rendered.append("\n" + last, style=theme.style("threat" if last.startswith("Bloqueado") else "safe"))
    return rendered


def next_level_index(level_indexes: list[int], current: int | None, step: int) -> int | None:
    """Índice da linha de nível seguinte (step 1) ou anterior (step -1); None nas pontas.

    `level_indexes` são as posições das linhas de nível na lista, por ordem; os cabeçalhos ficam de fora.
    """
    if current is None:
        return level_indexes[0] if level_indexes else None
    if step > 0:
        return next((index for index in level_indexes if index > current), None)
    return next((index for index in reversed(level_indexes) if index < current), None)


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
        if level.links:
            cards.append("      Para aprofundar:")
            cards += [f"        {link.label}: {link.url}" for link in level.links]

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
        f"Objetivo: {week['goal']} {levels_word(week['goal'])} por semana  (+ ou → aumenta, - ou ← diminui)",
        f"Feitos esta semana: {week['done']} de {week['goal']}"
        + ("  (objetivo cumprido)" if week["met"] else ""),
    ]
    if week["boss_week"]:
        lines.append("  A entrega do boss de mundo valeu o objetivo desta semana.")
    if week["idle"]:
        lines.append(IDLE_LINE)
    if week["repair_target"] is not None:
        lines.append(
            f"Reparação: a semana passada não foi cumprida. Com {week['repair_target']} "
            f"{levels_word(week['repair_target'])} esta semana, ou com a entrega de um boss de mundo, "
            "as semanas seguidas não se perdem."
        )
    lines += [
        "",
        f"Congelamentos: {week['freezes']} de {weekly.MAX_FREEZES}",
        f"  Ganhas 1 a cada {weekly.WEEKS_PER_FREEZE} semanas cumpridas; protege 1 semana não cumprida.",
        f"Semanas seguidas: {week['streak']}",
        "  Só são contadas quando a semana fecha, à segunda-feira.",
        f"Semanas ativas no total: {week['active_weeks']}",
        "Pausa: ligada (as semanas em pausa não contam como não cumpridas)" if week["paused"] else "Pausa: desligada",
        "",
        "Entregar um boss de mundo vale o objetivo inteiro da semana.",
        "Uma semana não cumprida nunca retira XP nem o que já ganhaste.",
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


# --- lista de níveis --------------------------------------------------------------

class HeaderOption(Option):
    """Cabeçalho de mundo ou de zona: desativado e nunca desenhado como realçado."""


class LevelList(OptionList):
    """OptionList do mapa que mostra o realce também num nível bloqueado.

    O OptionList desenha uma opção desativada sempre com o mesmo estilo, mesmo
    quando é a realçada; aqui a linha realçada de um nível bloqueado ganha um
    estilo próprio (definido no CSS da aplicação).
    """

    COMPONENT_CLASSES = OptionList.COMPONENT_CLASSES | {"level-list--locked-highlighted"}

    def render_line(self, y: int) -> Strip:
        index = self.highlighted
        if index is None:
            return super().render_line(y)
        option = self.options[index]
        if not option.disabled or isinstance(option, HeaderOption):
            return super().render_line(y)
        try:
            option_index, line_offset = self._lines[self.scroll_offset.y + y]
        except IndexError:
            return super().render_line(y)
        if option_index != index:
            return super().render_line(y)
        style = self.get_visual_style(
            "option-list--option", "option-list--option-disabled", "level-list--locked-highlighted"
        )
        return self._get_option_render(option, style)[line_offset]


# --- ecrãs ----------------------------------------------------------------------

class MapScreen(Screen):
    """Mapa: mundos, zonas e níveis, com o estado de cada um."""

    BINDINGS = [
        Binding("enter", "open", "Entrar", priority=True),
        # As setas param também nos níveis bloqueados (o OptionList salta as opções desativadas).
        Binding("up", "move(-1)", show=False, priority=True),
        Binding("down", "move(1)", show=False, priority=True),
        Binding("i", "inventory", "Inventário"),
        Binding("s", "weekly", "Semana"),
        Binding("r", "raid", "Raid"),
        Binding("q", "app.quit", "Sair"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.summary = ""
        self.ticket = ""
        self.pending_level: str | None = None  # nível à espera de um segundo Enter (ver _opens_at_once)
        self.locked_warning = False  # houve um Enter num nível bloqueado e o realce ainda não mudou

    def compose(self) -> ComposeResult:
        yield Header()
        summary = Static(id="summary")
        summary.border_title = say("Consola do analista")
        yield summary
        levels = LevelList(id="levels")
        levels.border_title = say("Rede do cliente")
        levels.border_subtitle = MAP_LEGEND
        yield levels
        ticket = Static(id="ticket", markup=False)
        ticket.border_title = "Pedido"
        yield ticket
        yield Footer()

    def on_mount(self) -> None:
        # O OptionList não envia OptionHighlighted para opções desativadas: observa-se o realce.
        self.watch(self.query_one("#levels", OptionList), "highlighted", self._highlight_moved, init=False)
        self.refresh_map()

    def _highlight_moved(self) -> None:
        """Mudar o realce atualiza o pedido, tira o aviso de nível bloqueado e desiste do segundo Enter."""
        self.refresh_ticket()
        option = self.query_one("#levels", OptionList).highlighted_option
        left_pending = self.pending_level is not None and (option is None or option.id != self.pending_level)
        if left_pending:
            self.pending_level = None
        if self.locked_warning or left_pending:
            self.locked_warning = False
            self.refresh_summary()

    def action_move(self, step: int) -> None:
        """Passa o realce para a linha de nível seguinte ou anterior, bloqueada ou não; salta os cabeçalhos."""
        levels = self.query_one("#levels", OptionList)
        level_ids = {level.id for level in self.app.levels}
        level_indexes = [index for index, option in enumerate(levels.options) if option.id in level_ids]
        target = next_level_index(level_indexes, levels.highlighted, step)
        if target is not None:
            levels.highlighted = target
            levels.scroll_to_highlight()  # o OptionList só o faz sozinho para opções ativas

    def on_screen_resume(self) -> None:
        self.refresh_map()

    def refresh_map(self) -> None:
        app = self.app
        if app.sync_week():
            app.save_state()
        self.pending_level = None
        self.locked_warning = False
        self.refresh_summary()

        options, seen, target = [], set(), None

        def add_header(option_id: str, label: str, style: str) -> None:
            if option_id not in seen:  # um id repetido faria o OptionList rebentar
                seen.add(option_id)
                options.append(HeaderOption(Text(label, style=style), id=option_id, disabled=True))

        for level in app.levels:
            world_name = area_world(level.world, WORLD_NAMES.get(level.world, ""))
            world_label = f"Mundo {level.world} · {world_name}" if world_name else f"Mundo {level.world}"
            add_header(f"world-{level.world}", f"▌ {world_label}", theme.style("current", bold=True))
            zone = zone_number(level.number)
            add_header(f"zone-{zone}", f"  Zona {zone} {ZONE_RULE}", theme.style("frame", bold=True))

            unlocked = progress.is_unlocked(app.levels, app.state, level.id)
            if target is None and unlocked and not progress.is_passed(app.state, level.id):
                target = level.id
            options.append(Option(level_text(app.levels, app.state, level), id=level.id, disabled=not unlocked))

        levels = self.query_one("#levels", OptionList)
        levels.clear_options()
        levels.add_options(options)
        if app.levels:
            levels.highlighted = levels.get_option_index(target or app.levels[0].id)
        levels.focus()
        self.refresh_ticket()

    def refresh_ticket(self) -> None:
        """Redesenha o painel do pedido com o nível realçado."""
        option = self.query_one("#levels", OptionList).highlighted_option
        level = find_level(self.app.levels, option.id) if option is not None else None
        ticket = self.query_one("#ticket", Static)
        if level is None:
            self.ticket = "Escolhe um nível com as setas."
            ticket.border_title = "Pedido"
            ticket.update(Text(self.ticket, style=theme.style("frame")))
            return
        self.ticket = ticket_text(self.app.levels, self.app.state, level)
        ticket.border_title = "Pedido" if level.format == "case" else "Nível"
        ticket.update(ticket_render(self.ticket))

    def refresh_summary(self) -> None:
        """Redesenha só o resumo; com um nível à espera de confirmação, junta o aviso."""
        app = self.app
        notice = None
        session = session_level(app.levels, app.state)
        if self.pending_level is not None and session is not None:
            notice = session_notice(session)
        elif self.locked_warning:
            notice = locked_notice(app.levels, app.state)
        self.summary = summary_text(app.levels, app.state, app.warning, app.save_error, notice)
        self.query_one("#summary", Static).update(Text(self.summary))

    def _opens_at_once(self, level: Level) -> bool:
        """Só outra lição ou boss de zona, com uma sessão a meio noutro nível, pede um segundo Enter."""
        if level.kind == "world_boss" or self.pending_level == level.id:
            return True
        session = session_level(self.app.levels, self.app.state)
        return session is None or session.id == level.id

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        level = find_level(self.app.levels, event.option.id)
        if level is None:
            return
        if not self._opens_at_once(level):
            self.pending_level = level.id
            self.refresh_summary()
            return
        self.pending_level = None
        self.app.push_screen(self.app.screen_for(level))

    def action_open(self) -> None:
        """Abre o nível realçado. Está no ecrã, e não só na lista, para a tecla aparecer no rodapé."""
        levels = self.query_one("#levels", OptionList)
        index = levels.highlighted
        option = levels.get_option_at_index(index) if index is not None else None
        if option is not None and option.disabled and find_level(self.app.levels, option.id) is not None:
            self.locked_warning = True  # nível bloqueado: não abre, mas diz porquê
            self.pending_level = None
            self.refresh_summary()
            # O aviso ocupa mais uma linha e a lista encolhe: o nível realçado tem de continuar à vista.
            self.call_after_refresh(levels.scroll_to_highlight)
            return
        levels.action_select()

    def action_inventory(self) -> None:
        self.app.push_screen(InventoryScreen())

    def action_weekly(self) -> None:
        self.app.push_screen(WeeklyScreen())

    def action_raid(self) -> None:
        self.app.open_raid()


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
        # priority: as setas não podem ficar na área de texto com deslocamento.
        # As setas vão em ligações à parte e escondidas: juntas com + e -, o rodapé mostrava o menos primeiro.
        Binding("plus", "change_goal(1)", "Objetivo +1", key_display="+ ou →", priority=True),
        Binding("minus", "change_goal(-1)", "Objetivo -1", key_display="- ou ←", priority=True),
        Binding("right", "change_goal(1)", show=False, priority=True),
        Binding("left", "change_goal(-1)", show=False, priority=True),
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
        if self.app.sync_week():
            self.app.save_state()
        self.refresh_text()

    def refresh_text(self) -> None:
        self.text = weekly_text(self.app.state["weekly"])
        self.query_one("#weekly", Static).update(Text(self.text))

    def _changed(self) -> None:
        """Cada alteração é gravada de imediato."""
        self.app.save_state()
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


FRAME = theme.PALETTE["frame"]


class GameApp(App):
    TITLE = "Cyberjogo"
    # Painéis da casca: moldura arredondada na cor `frame`, título na cor `current`.
    CSS = f"""
    #summary {{
        padding: 0 1; color: {theme.PALETTE["text"]}; height: auto;
        border: round {FRAME}; border-title-color: {theme.PALETTE["current"]}; border-title-style: bold;
    }}
    /* A moldura toma o lugar do espaçamento: 80 colunas menos a moldura e a barra dão as 76 de MAP_LINE_WIDTH. */
    #levels {{
        height: 1fr; min-height: 7; padding: 0;
        border: round {FRAME}; border-title-color: {theme.PALETTE["current"]}; border-title-style: bold;
        border-subtitle-color: {FRAME};
    }}
    /* Realce num nível bloqueado: mais apagado do que o de um nível disponível, mas visível. */
    #levels > .level-list--locked-highlighted {{ background: $block-cursor-blurred-background; color: $text-muted; }}
    #ticket {{
        height: auto; max-height: 7; padding: 0 1;
        border: round {FRAME}; border-title-color: {theme.PALETTE["current"]}; border-title-style: bold;
    }}
    .heading {{ padding: 0 2; text-style: bold; }}
    #inventory-scroll, #weekly-scroll {{ padding: 1 2; height: 1fr; }}
    """
    ENABLE_COMMAND_PALETTE = False  # a paleta de comandos do Textual está em inglês

    def __init__(self, levels: list[Level], state: dict, state_path: Path, warning: str | None = None,
                 tags: dict | None = None) -> None:
        super().__init__()
        self.levels = levels
        self.state = state
        self.state_path = state_path
        self.warning = warning
        self.clock = datetime.now  # todos os ecrãs obtêm a hora por aqui
        self.rng = random.Random()  # baralha as opções das lições; sem semente fixa
        self.save_error: str | None = None  # frase para o jogador enquanto a última gravação tiver falhado
        self.results = results.Recorder(state_path, tags or {}, self.clock())  # para a ficha do personagem
        self.events_path = workspace.events_file(state_path)  # registo de eventos local (V7.6)
        self.animations = True  # `--sem-animacao` desliga
        self.survey_enabled = True  # as três perguntas de uma tecla no fim de cada nível
        self.raids: list = []  # cenários do raid jogável (V8.9)
        self.raid_round = 0  # raids terminados nesta execução; escolhe o perfil por rotação
        self.start_raid = False  # `--raid`: abre o draft logo a seguir ao mapa

    def action_help_quit(self) -> None:
        """Ctrl+C não fecha o jogo: em vez do aviso em inglês do Textual, diz como sair."""
        self.notify("Para sair do jogo: Ctrl+Q em qualquer ecrã, ou q no mapa.", title="Sair")

    def save_state(self) -> bool:
        """Grava o estado. Se não der, avisa o jogador e o jogo continua com o estado em memória."""
        try:
            progress.save(self.state_path, self.state)
        except OSError:
            self.save_error = (
                f"Não foi possível gravar o progresso em {self.state_path}. "
                "O jogo continua, mas o que fizeres pode perder-se ao sair: "
                "verifica o espaço em disco e as permissões."
            )
            self.notify(self.save_error, title="Progresso não gravado", severity="error")
            return False
        self.save_error = None
        return True

    def sync_week(self) -> bool:
        """Fecha as semanas que já passaram e acerta a pausa automática. Não grava.

        Devolve True se alguma semana foi fechada ou se a pausa automática mudou.
        """
        weekly_state = self.state["weekly"]
        was_idle = weekly_state["idle"]
        idle = progress.all_done(self.levels, self.state)
        closed = weekly.set_idle(weekly_state, idle, self.clock().date())
        return bool(closed) or weekly_state["idle"] != was_idle

    def record_event(self, kind: str, level_id: str | None = None, **fields) -> None:
        """Acrescenta um evento ao registo. Um erro ao escrever é ignorado: o registo nunca estraga o jogo."""
        try:
            events.append(self.events_path, events.make_event(self.clock(), kind, level_id, **fields))
        except OSError:
            pass

    def screen_for(self, level: Level) -> Screen:
        """O ecrã que joga o nível: boss de mundo, formato novo (`case`) ou formato de sempre."""
        from .case import CaseScreen  # importado aqui: o resto da interface não depende do formato novo

        if level.kind == "world_boss":
            return WorldBossScreen(level)
        if level.format == "case":
            return CaseScreen(level)
        return LessonScreen(level)

    def open_raid(self) -> bool:
        """Abre o draft do primeiro cenário do raid, com o perfil da rotação (V8.9)."""
        if not self.raids:
            self.notify("Não há raids no conteúdo.", title="Raid")
            return False
        from .raid import RaidDraftScreen  # importado aqui: o resto da interface não depende do raid

        self.push_screen(RaidDraftScreen(self.raids[0], self.raid_round))
        return True

    def open_next(self, level: Level) -> bool:
        """Troca o ecrã atual pelo nível seguinte, se existir e estiver desbloqueado."""
        ids = [candidate.id for candidate in self.levels]
        if level.id not in ids:
            return False
        position = ids.index(level.id) + 1
        if position >= len(self.levels):
            return False
        following = self.levels[position]
        if not progress.is_unlocked(self.levels, self.state, following.id):
            return False
        self.switch_screen(self.screen_for(following))
        return True

    def on_mount(self) -> None:
        self.record_event("app_start")
        if self.sync_week():
            self.save_state()
        self.push_screen(MapScreen())
        if self.start_raid:
            self.open_raid()
