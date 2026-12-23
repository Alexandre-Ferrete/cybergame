"""Ecrãs do raid jogável (especificação da fase 2, V8.10): draft, raid e ecrã final.

O jogador age sobre a rede simulada de um cliente e o atacante avança no fim de cada
turno. Do draft até ao último turno nada é marcado como certo ou errado: os ecrãs só
mostram o que cada ação revelou ou mudou. As regras vêm todas de `cyberjogo.raid`;
aqui só se lê o estado e se escreve texto. As cores vêm só de `theme`, os textos são
escritos com markup=False e o estado é sempre dado por glifo e palavra, nunca só pela cor.
Este módulo não importa `ui/app.py` nem lê ou grava o progresso do jogador.
"""

import textwrap

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Static

from ..areas import say
from .. import events, raid
from . import theme

STATE_GLYPHS = {"unknown": "·", "clean": "○", "suspect": "◉", "compromised": "×", "isolated": "◇"}
STATE_WORDS = {"unknown": "por ver", "clean": "limpo", "suspect": "suspeito",
               "compromised": "comprometido", "isolated": "isolado"}
STATE_COLOURS = {"unknown": "frame", "clean": "safe", "suspect": "threat",
                 "compromised": "threat", "isolated": "current"}
OUTCOME_LABELS = {"contido": "CONTIDO", "contido_com_perdas": "CONTIDO COM PERDAS",
                  "comprometido": "COMPROMETIDO"}
OUTCOME_COLOURS = {"contido": "safe", "contido_com_perdas": "current", "comprometido": "threat"}
BEST_PLAY_REASONS = {"blocked": "travou o atacante", "delayed": "atrasou o atacante",
                     "resolved": "resolveu o que o atacante deixou"}

NETWORK_COLUMNS = 3
NAME_WIDTH = 10            # DEVICE_NAME_MAX_CHARS de raid_content
ACTION_ROWS = 6            # duas colunas de seis ações (ACTION_KEYS tem doze teclas)
LOG_SHOWN = 2              # linhas do registo desenhadas
OPENING_LINE = "Turno 1. O atacante age no fim de cada turno, sem pressa e sem sorte."
NO_AP_NOTICE = "Não chegam os PA deste turno para essa ação. Enter termina o turno."
USED_NOTICE = "Essa contenção já foi feita."
MORE_MARKER = "▼ há mais: cima e baixo"

FRAME = theme.PALETTE["frame"]
CURRENT = theme.PALETTE["current"]
TEXT = theme.PALETTE["text"]


# --- texto (funções puras) ----------------------------------------------------------

def styled(text: str, colour: str, bold: bool = False) -> Text:
    return Text(text, style=theme.style(colour, bold=bold))


def join_lines(lines) -> Text:
    return Text("\n").join(lines)


def ap_meter(ap: int, total: int) -> str:
    """Um ● por ponto de ação que resta e um ○ por ponto gasto."""
    return "●" * ap + "○" * max(total - ap, 0)


def key_ranges(keys: str) -> str:
    """Teclas por ordem de ACTION_KEYS, com as seguidas juntas: "1-6", "1-3 5 7-9 a-c"."""
    groups, previous = [], ""
    for key in raid.ACTION_KEYS:
        if key not in keys:
            previous = ""
        elif previous and previous.isdigit() == key.isdigit():
            groups[-1] += key
            previous = key
        else:
            groups.append(key)
            previous = key
    return " ".join(" ".join(group) if len(group) < 3 else f"{group[0]}-{group[-1]}" for group in groups)


def state_cell(name: str, state: str) -> Text:
    """Um equipamento: glifo, nome e a palavra inteira do estado, na cor do estado."""
    colour = STATE_COLOURS[state]
    cell = styled(f"{STATE_GLYPHS[state]} ", colour, bold=True)
    cell.append(f"{name:<{NAME_WIDTH}} ", style=theme.style("text"))
    cell.append(say(STATE_WORDS[state]), style=theme.style(colour, bold=state != "unknown"))
    return cell


def grid(cells: list[Text], columns: int, width: int) -> Text:
    """Células em linhas de `columns`, cada uma com `width` colunas."""
    rows = []
    for start in range(0, len(cells), columns):
        row = Text()
        for cell in cells[start:start + columns]:
            padded = cell.copy()
            padded.pad_right(max(width - padded.cell_len, 1))
            row.append_text(padded)
        row.rstrip()
        rows.append(row)
    return join_lines(rows)


def network_text(scenario, states: dict, width: int) -> Text:
    cells = [state_cell(device.name, states[device.id]) for device in scenario.devices]
    return grid(cells, NETWORK_COLUMNS, max(width // NETWORK_COLUMNS, 1))


def status_text(state, profile_name: str) -> Text:
    scenario = state.scenario
    text = styled(scenario.title, "current", bold=True)
    text.append(f" · Turno {state.turn}/{scenario.turns} · ", style=theme.style("text"))
    text.append("PA ", style=theme.style("text"))
    text.append(ap_meter(state.ap, scenario.action_points), style=theme.style("safe", bold=True))
    text.append(" · ", style=theme.style("text"))
    text.append(profile_name, style=theme.style("threat"))
    return text


def action_entry(key: str, action, status: str, label_width: int, compact: bool = False) -> Text:
    """Uma ação: tecla, label, custo e, se já foi feita, `feito`. As indisponíveis vão apagadas.

    `compact` só é usado quando as duas colunas não cabem: uma ação feita mostra só `feito`.
    """
    dim = status in ("no_ap", "used")
    entry = styled(key, "frame" if dim else "current", bold=not dim)
    rest = f" {action.label:<{label_width}}"
    if status != "used" or not compact:
        rest += f" {action.cost} PA"
    if status == "used":
        rest += " feito"
    entry.append(rest, style=theme.style("frame" if dim else "text"))
    entry.rstrip()
    return entry


def column_entries(slots: list, compact: bool = False) -> list[Text]:
    """As entradas de uma coluna, com os labels alinhados; uma ranhura None fica vazia."""
    shown = [slot for slot in slots if slot is not None]
    label_width = max((len(action.label) for _key, action, _status in shown), default=0)
    return [Text() if slot is None else action_entry(*slot, label_width, compact) for slot in slots]


def two_columns(left: list[Text], right: list[Text], width: int) -> Text | None:
    """Junta as duas colunas lado a lado, ou None se não couberem em `width`."""
    left_width = max((entry.cell_len for entry in left), default=0)
    right_width = max((entry.cell_len for entry in right), default=0)
    gap = next((gap for gap in (3, 2, 1) if left_width + gap + right_width <= width), None)
    if gap is None:
        return None
    lead = " " if left_width + gap + right_width < width else ""  # afasta da moldura quando há espaço
    rows = []
    for row, entry in enumerate(left):
        line = Text(lead) + entry
        if row < len(right) and right[row].cell_len:
            line.pad_right(left_width - line.cell_len + gap)
            line.append_text(right[row])
        rows.append(line)
    return join_lines(rows)


def actions_text(slots: list, width: int) -> Text:
    """As ações em duas colunas de seis, cada uma na posição da sua tecla.

    `slots` tem uma entrada por ação do raid: (tecla, ação, estado) ou None para uma ação
    "locked" (a posição fica reservada). Se as duas colunas não couberem em `width`, as
    ações feitas deixam de mostrar o custo; se mesmo assim não couberem, vão numa só
    coluna. Nenhum label é cortado.
    """
    for compact in (False, True):
        joined = two_columns(column_entries(slots[:ACTION_ROWS], compact),
                             column_entries(slots[ACTION_ROWS:], compact), width)
        if joined is not None:
            return joined
    return join_lines(entry for entry in column_entries(slots) if entry.cell_len)


def log_entries(state, notice: str) -> list[tuple[str, str]]:
    """As linhas do registo do turno em curso, como (origem, texto) (V8.10).

    No turno 1, uma linha de abertura. Depois, o que se viu do fim do turno anterior,
    as ações do jogador neste turno e, no fim, o aviso.
    """
    turn = state.turn
    if turn == 1:
        entries = [("system", say(OPENING_LINE))]
    else:
        entries = [("attacker", entry.text) for entry in state.log
                   if entry.turn == turn - 1 and entry.source == "attacker"]
        if not entries:
            entries = [("system", f"Turno {turn - 1}: {say('nada de novo na rede.')}")]
    entries += [("player", entry.text) for entry in state.log
                if entry.turn == turn and entry.source == "player"]
    if notice:
        entries.append(("notice", notice))
    return entries


LOG_MARKS = {"system": ("·", "frame"), "attacker": ("▲", "threat"), "player": ("▶", "text"),
             "notice": ("·", "current")}


def log_text(entries: list[tuple[str, str]]) -> Text:
    lines = []
    for source, text in entries[-LOG_SHOWN:]:
        mark, colour = LOG_MARKS[source]
        line = styled(f"{mark} ", colour, bold=True)
        line.append(text, style=theme.style(colour if source != "player" else "text"))
        lines.append(line)
    return join_lines(lines)


def evidence_title(label: str, turn: int, position: int, count: int) -> str:
    title = f"Evidência · {label} · turno {turn}"
    return f"{title} · {position}/{count}" if count > 1 else title


def raid_hint(keys: str, browse: bool, scroll: bool) -> str:
    """As teclas que fazem alguma coisa agora: ações disponíveis, fim do turno, setas e saída."""
    parts = [f"{key_ranges(keys)} agir", "Enter fim do turno"] if keys else ["Sem PA: Enter fim do turno"]
    if browse and scroll:
        parts.append("setas percorrem")
    elif browse:
        parts.append("setas mudam a evidência")
    elif scroll:
        parts.append("cima e baixo deslocam")
    parts.append("Esc sair")
    return " · ".join(parts)


def control_lines(key: str, control, picked: bool, width: int) -> list[Text]:
    """Um controlo do draft: tecla, ● ou ○, nome e texto, partidos em linhas de `width`."""
    head = f"{key} {'●' if picked else '○'} {control.name}:"
    lines = textwrap.wrap(f"{head} {control.text}", width=max(width, len(head) + 1),
                          subsequent_indent="  ", break_long_words=False)
    colour = "current" if picked else "text"
    first = styled(head, colour, bold=True)
    first.append(lines[0][len(head):], style=theme.style(colour))
    return [first] + [styled(line, colour) for line in lines[1:]]


def controls_text(scenario, picked: tuple, width: int) -> Text:
    """Os controlos em duas colunas: a primeira metade à esquerda, a segunda à direita."""
    gap = 2
    column = max((width - gap) // 2, 1)
    blocks = [control_lines(str(number), control, control.id in picked, column)
              for number, control in enumerate(scenario.controls, start=1)]
    half = (len(blocks) + 1) // 2
    left = [line for block in blocks[:half] for line in block]
    right = [line for block in blocks[half:] for line in block]
    rows = []
    for row in range(max(len(left), len(right))):
        line = left[row].copy() if row < len(left) else Text()
        if row < len(right):
            line.pad_right(column + gap - line.cell_len)
            line.append_text(right[row])
        rows.append(line)
    return join_lines(rows)


def draft_hint(picked: tuple, scenario) -> str:
    count = len(scenario.controls)
    keys = f"1 a {count}"
    missing = raid.DRAFT_SIZE - len(picked)
    if missing > 0:
        word = say("controlo") if missing == 1 else say("controlos")
        return f"{keys} escolhe ou tira · falta escolher {missing} {word} · Esc volta ao mapa"
    picked_keys = " ou ".join(str(number) for number, control in enumerate(scenario.controls, start=1)
                              if control.id in picked)
    return f"Enter começa o raid · {picked_keys} {say('tira um controlo')} · Esc volta ao mapa"


def profile_text(profile) -> Text:
    text = styled(profile.name, "threat", bold=True)
    for tactic in profile.tactics:
        text.append(f"\n▲ {tactic}", style=theme.style("text"))
    return text


# --- textos do ecrã final -------------------------------------------------------------

def by_id(items) -> dict:
    return {item.id: item for item in items}


def outcome_text(summary, profile, controls, turn: int, turns: int) -> Text:
    colour = OUTCOME_COLOURS[summary.outcome]
    text = styled(f"◆ {say(OUTCOME_LABELS[summary.outcome])}", colour, bold=True)
    text.append(f" · Fim no turno {turn} de {turns}", style=theme.style("text"))
    text.append(f"\n{say('Contra')}: {profile.name} · {say('Controlos')}: {' + '.join(control.name for control in controls)}",
                style=theme.style("text"))
    return text


def damage_text(summary) -> Text:
    text = styled(f"Dano: {summary.damage}", "threat" if summary.damage else "safe", bold=True)
    for loss in summary.losses:
        text.append(f"\n  × {loss}", style=theme.style("text"))
    return text


def debt_text(summary) -> Text:
    if not summary.debt:
        return styled("Nada ficou por resolver.", "safe", bold=True)
    text = styled("Por resolver:", "current", bold=True)
    for item in summary.debt:
        text.append(f"\n  · {item}", style=theme.style("text"))
    return text


def best_play_line(best_play, scenario) -> str:
    kind, item_id, reason = best_play
    if kind == "action":
        name = by_id(scenario.actions)[item_id].label
    elif kind == "control":
        name = by_id(scenario.controls)[item_id].name
    else:
        return "Melhor jogada: " + say("Nenhuma jogada travou, atrasou ou resolveu um passo do atacante.")
    return f"Melhor jogada: {name}, que {say(BEST_PLAY_REASONS[reason])}."


def weakness_line(weakness, scenario, profile) -> str:
    kind, item_id = weakness
    if kind == "step":
        return f"{say('Falha exposta')}: {by_id(profile.steps)[item_id].weakness}"
    if kind == "action":
        return f"{say('Falha exposta')}: {by_id(scenario.actions)[item_id].loss}"
    return say("Falha exposta") + ": " + say("Nenhuma. O atacante não avançou e nada se perdeu.")


def summary_text(summary, scenario, profile) -> Text:
    text = styled(best_play_line(summary.best_play, scenario), "safe" if summary.best_play[0] != "none" else "frame")
    colour = "threat" if summary.weakness[0] != "none" else "frame"
    text.append("\n" + weakness_line(summary.weakness, scenario, profile), style=theme.style(colour))
    return text


def move_line(row, previous_move: str) -> str:
    """O que o atacante fez num turno, para a linha do tempo.

    Um "blocked" a seguir a outro "blocked" não repete o passo: diz só que continuou travado.
    """
    if row.move == "advanced":
        return f"▲ {row.step_text}"
    if row.move == "delayed":
        return f"◇ Atrasado: {row.step_text}"
    if previous_move == "blocked":
        return "◆ Continuou travado."
    return f"◆ Travado: {row.step_text}"


def wrapped(text: str, width: int, indent: str) -> str:
    """O texto partido em linhas de `width`, com as linhas seguintes recuadas."""
    return "\n".join(textwrap.wrap(text, width=max(width, len(indent) + 10), subsequent_indent=indent,
                                    break_long_words=False)) or text


def timeline_text(summary, width: int) -> Text:
    """Uma entrada por turno: o que o atacante fez e, a seguir a `Tu:`, o que o jogador viu."""
    lines = []
    previous_move = ""
    for row in summary.timeline:
        colour = {"advanced": "threat", "delayed": "current", "blocked": "safe"}[row.move]
        line = styled(f"T{row.turn} ", "current", bold=True)
        line.append(wrapped(move_line(row, previous_move), width - 3, "     "), style=theme.style(colour))
        previous_move = row.move
        seen = "; ".join(row.seen) if row.seen else "nada"
        line.append("\n" + wrapped(f"   Tu: {seen}", width, "       "), style=theme.style("text"))
        lines.append(line)
    return join_lines(lines)


def survey_text(index: int) -> Text:
    _name, question = events.SURVEY_QUESTIONS[index]
    text = styled(f"Pergunta {index + 1}/{len(events.SURVEY_QUESTIONS)}: {question}", "current", bold=True)
    text.append("\n1 = nada, 5 = muito. Fica só neste computador e não muda nada no jogo.",
                style=theme.style("text"))
    return text


def end_hint(phase: str) -> str:
    if phase == "survey":
        return "1 a 5 responde · Enter salta · cima e baixo deslocam · Esc volta ao mapa"
    return "Enter joga com o perfil seguinte · cima e baixo deslocam · Esc volta ao mapa"


# --- ecrãs ----------------------------------------------------------------------------

class RaidDraftScreen(Screen):
    """Draft: o perfil do atacante e a escolha de dois controlos antes do raid."""

    DEFAULT_CSS = f"""
    RaidDraftScreen {{ layout: vertical; }}
    RaidDraftScreen #draft-briefing {{ height: auto; padding: 0 1; color: {TEXT}; }}
    RaidDraftScreen #draft-profile {{
        height: auto; padding: 0 0 0 1; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold;
    }}
    RaidDraftScreen #draft-controls {{
        height: auto; padding: 0 1; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold;
    }}
    RaidDraftScreen #draft-hint {{ height: auto; padding: 0 1; color: {FRAME}; }}
    """

    CHROME = 4  # colunas da moldura e do espaçamento de #draft-controls

    def __init__(self, scenario, round_index: int = 0) -> None:
        super().__init__()
        self.scenario = scenario
        self.round_index = round_index
        self.profile = raid.profile_for_round(scenario, round_index)
        self.picked: tuple[str, ...] = ()

    def compose(self) -> ComposeResult:
        yield Static(id="draft-briefing", markup=False)
        profile = Static(id="draft-profile", markup=False)
        profile.border_title = say("Perfil do atacante")
        yield profile
        yield Static(id="draft-controls", markup=False)
        yield Static(id="draft-hint", markup=False)

    def on_mount(self) -> None:
        self.app.record_event("raid_start", self.scenario.id, profile=self.profile.id)
        briefing = styled(self.scenario.title, "current", bold=True)
        briefing.append("\n" + self.scenario.briefing, style=theme.style("text"))
        self.query_one("#draft-briefing", Static).update(briefing)
        self.query_one("#draft-profile", Static).update(profile_text(self.profile))
        self.refresh_draft()

    def on_resize(self) -> None:
        self.refresh_draft()

    def refresh_draft(self) -> None:
        controls = self.query_one("#draft-controls", Static)
        controls.border_title = f"{say('Controlos')} · escolhe {raid.DRAFT_SIZE} ({len(self.picked)}/{raid.DRAFT_SIZE})"
        width = max(self.app.size.width - self.CHROME, 20)
        controls.update(controls_text(self.scenario, self.picked, width))
        self.query_one("#draft-hint", Static).update(Text(draft_hint(self.picked, self.scenario)))

    def toggle(self, position: int) -> None:
        control = self.scenario.controls[position]
        if control.id in self.picked:
            chosen = set(self.picked) - {control.id}
        elif len(self.picked) < raid.DRAFT_SIZE:
            chosen = set(self.picked) | {control.id}
        else:
            return
        self.picked = tuple(item.id for item in self.scenario.controls if item.id in chosen)
        self.refresh_draft()

    def on_key(self, event) -> None:
        key = event.key
        if key.isdigit() and 1 <= int(key) <= len(self.scenario.controls):
            event.stop()
            self.toggle(int(key) - 1)
        elif key == "enter":
            event.stop()
            if len(self.picked) == raid.DRAFT_SIZE:
                for index, control_id in enumerate(self.picked):
                    self.app.record_event("raid_draft", self.scenario.id, control=control_id, index=index)
                self.app.switch_screen(RaidScreen(self.scenario, self.profile.id, self.picked, self.round_index))
        elif key == "escape":
            event.stop()
            self.app.record_event("raid_leave", self.scenario.id)
            self.dismiss()


class EvidencePanel(VerticalScroll):
    """Painel da evidência: põe ▼ no rodapé da moldura enquanto o conteúdo não couber."""

    def on_resize(self) -> None:
        self.update_marker()

    def update_marker(self) -> None:
        marker = MORE_MARKER if self.max_scroll_y > 0 else ""
        if self.border_subtitle != marker:
            self.border_subtitle = marker
            screen = self.screen
            if isinstance(screen, RaidScreen):
                screen.refresh_hint()


class RaidScreen(Screen):
    """O raid: a rede, a evidência, as ações e o registo, turno a turno."""

    DEFAULT_CSS = f"""
    RaidScreen {{ layout: vertical; }}
    RaidScreen #raid-status {{ height: 1; padding: 0 1; text-wrap: nowrap; text-overflow: clip; }}
    RaidScreen #raid-network {{ height: auto; padding: 0 1; }}
    RaidScreen #raid-evidence {{
        height: 1fr; min-height: 3; padding: 0 1; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold; border-subtitle-color: {CURRENT};
        scrollbar-size-vertical: 0;
    }}
    RaidScreen #raid-evidence-text {{ height: auto; color: {TEXT}; }}
    RaidScreen #raid-intel {{ height: auto; margin-top: 1; color: {CURRENT}; }}
    RaidScreen #raid-log {{ height: auto; max-height: 4; padding: 0 1; }}
    RaidScreen #raid-actions {{
        height: auto; padding: 0; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold;
    }}
    RaidScreen #raid-hint {{ height: 1; padding: 0 1; color: {FRAME}; text-wrap: nowrap; text-overflow: clip; }}
    """

    CHROME = 2  # colunas da moldura das ações e do espaçamento da rede

    def __init__(self, scenario, profile_id: str, draft, round_index: int = 0) -> None:
        super().__init__()
        self.scenario = scenario
        self.profile = by_id(scenario.profiles)[profile_id]
        self.state = raid.new_raid(scenario, profile_id, draft)
        self.actions = raid.raid_actions(scenario, draft)
        self.round_index = round_index
        self.evidence_index: int | None = None
        self.notice = ""
        self.log_lines: tuple[str, ...] = tuple(text for _source, text in log_entries(self.state, ""))

    def compose(self) -> ComposeResult:
        yield Static(id="raid-status", markup=False)
        yield Static(id="raid-network", markup=False)
        with EvidencePanel(id="raid-evidence", can_focus=False):
            yield Static(id="raid-evidence-text", markup=False)
            yield Static(id="raid-intel", markup=False)
        yield Static(id="raid-log", markup=False)
        actions = Static(id="raid-actions", markup=False)
        actions.border_title = "Ações (tecla, custo em PA)"
        yield actions
        yield Static(id="raid-hint", markup=False)

    def on_mount(self) -> None:
        self.refresh_all()

    def on_resize(self) -> None:
        self.refresh_all()

    # --- desenho ------------------------------------------------------------------

    def refresh_all(self) -> None:
        state = self.state
        width = max(self.app.size.width - self.CHROME, 20)
        self.query_one("#raid-status", Static).update(status_text(state, self.profile.name))
        self.query_one("#raid-network", Static).update(
            network_text(self.scenario, raid.visible_states(state), width))
        self.refresh_evidence()
        entries = log_entries(state, self.notice)
        self.log_lines = tuple(text for _source, text in entries)
        self.query_one("#raid-log", Static).update(log_text(entries))
        slots = []
        for key, action in zip(raid.ACTION_KEYS, self.actions):
            status = raid.action_status(state, action.id)
            slots.append(None if status == "locked" else (key, action, status))
        self.query_one("#raid-actions", Static).update(actions_text(slots, width))
        self.refresh_hint()

    def refresh_evidence(self) -> None:
        panel = self.query_one("#raid-evidence", EvidencePanel)
        body = self.query_one("#raid-evidence-text", Static)
        intel = self.query_one("#raid-intel", Static)
        findings = self.state.findings
        if self.evidence_index is None:
            panel.border_title = "Briefing"
            body.update(Text(self.scenario.briefing))
            intel.update("")
            intel.display = False
        else:
            finding = findings[self.evidence_index]
            label, evidence, note = raid.finding_text(self.scenario, finding)
            panel.border_title = evidence_title(label, finding.turn, self.evidence_index + 1, len(findings))
            body.update(Text(evidence))
            intel.update(Text(f"Intel: {note}"))
            intel.display = True
        panel.call_after_refresh(panel.update_marker)

    def refresh_hint(self) -> None:
        keys = "".join(key for key, action in zip(raid.ACTION_KEYS, self.actions)
                       if raid.action_status(self.state, action.id) == "available")
        overflows = bool(self.query_one("#raid-evidence", EvidencePanel).border_subtitle)
        hint = raid_hint(keys, len(self.state.findings) > 1, overflows)
        self.query_one("#raid-hint", Static).update(Text(hint))

    # --- teclas -------------------------------------------------------------------

    def on_key(self, event) -> None:
        key = event.key
        if key in raid.ACTION_KEYS:
            event.stop()
            self.press_action(raid.ACTION_KEYS.index(key))
        elif key == "enter":
            event.stop()
            self.end_turn()
        elif key in ("left", "right"):
            event.stop()
            self.browse(-1 if key == "left" else 1)
        elif key in ("up", "down"):
            event.stop()
            panel = self.query_one("#raid-evidence", EvidencePanel)
            panel.scroll_relative(y=-1 if key == "up" else 1, animate=False)
        elif key == "escape":
            event.stop()
            self.app.record_event("raid_leave", self.scenario.id)
            self.dismiss()

    def press_action(self, position: int) -> None:
        if position >= len(self.actions):
            return
        action = self.actions[position]
        status = raid.action_status(self.state, action.id)
        if status == "no_ap":
            self.notice = NO_AP_NOTICE
        elif status == "used":
            self.notice = USED_NOTICE
        elif status == "available":
            self.state = raid.act(self.state, action.id)
            self.notice = ""
            self.app.record_event("raid_action", self.scenario.id, turn=self.state.turn, action=action.id,
                                  type=action.kind, ap=self.state.ap)
            if action.kind == "investigate":
                self.evidence_index = len(self.state.findings) - 1
                self.query_one("#raid-evidence", EvidencePanel).scroll_home(animate=False)
        else:
            return
        self.refresh_all()

    def end_turn(self) -> None:
        before = self.state
        self.state = raid.end_turn(before)
        self.notice = ""
        self.app.record_event("raid_turn", self.scenario.id, turn=before.turn,
                              attacker=self.state.history[-1].move, ap=before.ap)
        if self.state.finished:
            self.app.switch_screen(RaidEndScreen(self.state, self.round_index))
            return
        self.refresh_all()

    def browse(self, step: int) -> None:
        if self.evidence_index is None:
            return
        target = min(max(self.evidence_index + step, 0), len(self.state.findings) - 1)
        if target != self.evidence_index:
            self.evidence_index = target
            self.query_one("#raid-evidence", EvidencePanel).scroll_home(animate=False)
            self.refresh_evidence()


class RaidEndScreen(Screen):
    """Fim do raid: desfecho, dano, dívida, resumo, linha do tempo e as três perguntas."""

    DEFAULT_CSS = f"""
    RaidEndScreen {{ layout: vertical; }}
    RaidEndScreen #end-scroll {{ height: 1fr; padding: 0 1; scrollbar-size-vertical: 0; }}
    RaidEndScreen #end-outcome {{ height: auto; }}
    RaidEndScreen #end-damage, RaidEndScreen #end-debt {{ height: auto; margin-top: 1; }}
    RaidEndScreen #end-summary {{ height: auto; margin-top: 1; }}
    RaidEndScreen #end-timeline {{
        height: auto; margin-top: 1; padding: 0 1; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold;
    }}
    RaidEndScreen #end-network {{
        height: auto; padding: 0 1; border: round {FRAME};
        border-title-color: {CURRENT}; border-title-style: bold;
    }}
    RaidEndScreen #end-survey {{ height: auto; padding: 0 1; border: round {CURRENT}; }}
    RaidEndScreen #end-hint {{ height: auto; padding: 0 1; color: {FRAME}; }}
    """

    CHROME = 6  # colunas do espaçamento do ecrã e da moldura da linha do tempo e da rede

    def __init__(self, state, round_index: int = 0) -> None:
        super().__init__()
        self.state = state
        self.round_index = round_index
        self.summary = raid.summary(state)
        self.phase = "done"
        self.survey_index = 0
        self.survey_answers: dict[str, int] = {}

    @property
    def scenario(self):
        return self.state.scenario

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="end-scroll", can_focus=False):
            yield Static(id="end-outcome", markup=False)
            yield Static(id="end-damage", markup=False)
            yield Static(id="end-debt", markup=False)
            yield Static(id="end-summary", markup=False)
            timeline = Static(id="end-timeline", markup=False)
            timeline.border_title = say("Linha do tempo: o atacante e o que viste")
            yield timeline
            network = Static(id="end-network", markup=False)
            network.border_title = say("A rede como estava de facto")
            yield network
        yield Static(id="end-survey", markup=False)
        yield Static(id="end-hint", markup=False)

    def on_mount(self) -> None:
        summary, scenario = self.summary, self.scenario
        profile = by_id(scenario.profiles)[self.state.profile]
        self.app.record_event("raid_end", scenario.id, profile=profile.id, outcome=summary.outcome,
                              damage=summary.damage, debt=len(summary.debt))
        self.app.raid_round = self.round_index + 1
        controls = [control for control in scenario.controls if control.id in self.state.draft]
        self.query_one("#end-outcome", Static).update(
            outcome_text(summary, profile, controls, self.state.turn, scenario.turns))
        self.query_one("#end-damage", Static).update(damage_text(summary))
        self.query_one("#end-debt", Static).update(debt_text(summary))
        self.query_one("#end-summary", Static).update(summary_text(summary, scenario, profile))
        self.refresh_network()
        if self.app.survey_enabled:
            self.phase = "survey"
        self.refresh_survey()

    def on_resize(self) -> None:
        self.refresh_network()

    def refresh_network(self) -> None:
        """A linha do tempo e a rede, que dependem da largura do ecrã."""
        width = max(self.app.size.width - self.CHROME, 20)
        self.query_one("#end-timeline", Static).update(timeline_text(self.summary, width))
        states = raid.device_states(self.state)
        self.query_one("#end-network", Static).update(network_text(self.scenario, states, width))

    def refresh_survey(self) -> None:
        survey = self.query_one("#end-survey", Static)
        if self.phase == "survey":
            survey.update(survey_text(self.survey_index))
            survey.display = True
        else:
            survey.update("")
            survey.display = False
        self.query_one("#end-hint", Static).update(Text(end_hint(self.phase)))

    def next_question(self) -> None:
        self.survey_index += 1
        if self.survey_index >= len(events.SURVEY_QUESTIONS):
            self.phase = "done"
        self.refresh_survey()

    def on_key(self, event) -> None:
        key = event.key
        if key in ("up", "down"):
            event.stop()
            self.query_one("#end-scroll", VerticalScroll).scroll_relative(y=-1 if key == "up" else 1,
                                                                          animate=False)
        elif key == "escape":
            event.stop()
            self.dismiss()
        elif self.phase == "survey" and key in ("1", "2", "3", "4", "5"):
            event.stop()
            name, _question = events.SURVEY_QUESTIONS[self.survey_index]
            self.survey_answers[name] = int(key)
            self.app.record_event("survey", self.scenario.id, question=name, value=int(key))
            self.next_question()
        elif key == "enter":
            event.stop()
            if self.phase == "survey":
                self.next_question()
            else:
                self.app.switch_screen(RaidDraftScreen(self.scenario, self.round_index + 1))
