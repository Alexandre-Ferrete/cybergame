"""Consola de SOC: ecrã dos níveis no formato case (pedidos e auditorias) e ecrã de referência.

O CaseScreen herda do LessonScreen tudo o que é comum (exercícios code e mission, gravação a
meio, retoma, pontuação, registo de eventos e perguntas finais) e muda a apresentação: palpite
de abertura, respostas de um toque, painéis com moldura e, nos bosses, o confronto visível.
As cores vêm só de theme e os desenhos (barras, diagramas, pista, emblema) só de art.
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Input, OptionList, Static, TextArea

from ..areas import say
from .. import art, grading, progress, rewards
from ..model import Exercise, Level
from . import theme
from .lesson import TRUEFALSE_LABELS, LessonScreen, first_line, link_lines, needed_first_try, stars_text, week_line

FLASH_SECONDS = 0.3              # duração máxima de uma animação; nunca atrasa o texto
STATUS_BAR_WIDTH = 20
FINDINGS_BAR_WIDTH = 16
DEFAULT_HOST = "analista@soc:~$"
MAX_FAILED_PROMPTS = 3           # enunciados falhados listados num resultado que não passou
OPTION_TYPES = ("choice", "truefalse")
TRUEFALSE_LETTERS = {"v": 0, "f": 1}
MARK_SYMBOLS = {"right": "✔", "correct": "✔", "wrong": "✘", "chosen": "▶", "": " "}
MARK_COLOURS = {"right": "safe", "correct": "safe", "wrong": "threat", "chosen": "current"}


# --- texto (funções puras) ----------------------------------------------------------

def masked_flag(flag: str) -> str:
    """A flag tapada: o interior de FLAG{...} trocado por ▒, um por carácter."""
    if flag.startswith("FLAG{") and flag.endswith("}"):
        return "FLAG{" + "▒" * (len(flag) - 6) + "}"
    return "▒" * len(flag)


def terminal_lines(exercise: Exercise) -> list[str]:
    """O terminal simulado de um exercício shell: o guião já corrido e o prompt à espera."""
    host = exercise.host or say(DEFAULT_HOST)
    lines = []
    for command in exercise.commands:
        lines.append(f"{host} {command.input}")
        lines += command.output.strip("\n").splitlines()
    return lines + [host]


def solved_terminal_lines(exercise: Exercise) -> list[str]:
    """O terminal depois de uma resposta certa: com o comando esperado e o result, se houver."""
    lines = terminal_lines(exercise)
    host = lines.pop()
    if exercise.expect == "command":
        lines.append(f"{host} {exercise.answers[0]}")
    lines += exercise.result.strip("\n").splitlines()
    return lines + [host]


def reference_text(level: Level) -> str:
    """Tudo o que a referência mostra: os cartões, o cartão de consulta e as ligações."""
    parts = [f"{card.title}\n{card.text.strip()}" for card in level.cards]
    if level.reference.strip():
        parts.append(f"Cartão de consulta\n{level.reference.strip()}")
    links = link_lines(level)
    if links:
        parts.append("\n".join(links).strip("\n"))
    return "\n\n".join(parts)


def findings_count(total: int, queue, missed) -> int:
    """Exercícios que já saíram da fila e não estão em missed."""
    return sum(1 for index in range(total) if index not in queue and index not in missed)


def side_by_side(left: list[str], right: list[Text]) -> list[Text]:
    """Junta o emblema (à esquerda) e as linhas de estado do boss (à direita), linha a linha."""
    width = max((len(line) for line in left), default=0)
    lines = []
    for number in range(max(len(left), len(right))):
        line = Text()
        if width:
            shown = left[number] if number < len(left) else ""
            line.append(shown.ljust(width) + "   ", style=theme.style("threat"))
        if number < len(right):
            line.append_text(right[number])
        lines.append(line)
    return lines


def join_lines(lines: list[Text]) -> Text:
    return Text("\n").join(lines)


# --- ecrã de referência -------------------------------------------------------------

class ReferenceScreen(Screen):
    """Os cartões, o cartão de consulta e as ligações do nível, para consultar a meio (F1)."""

    DEFAULT_CSS = """
    ReferenceScreen #reference { padding: 0 1; margin: 0 1; height: 1fr; }
    ReferenceScreen #reference-hint { padding: 0 2; color: $text-muted; }
    """

    AUTO_FOCUS = "#reference"

    BINDINGS = [
        Binding("escape", "close", "Voltar"),
        Binding("f1", "close", "Voltar", show=False, priority=True),
        Binding("ctrl+r", "close", "Voltar", show=False, priority=True),
    ]

    def __init__(self, level: Level) -> None:
        super().__init__()
        self.level = level
        self.text = reference_text(level)

    def compose(self) -> ComposeResult:
        with VerticalScroll(id="reference"):
            yield Static(Text(self.text), id="reference-text")
        yield Static(Text("Setas ou PgDn para ler · Esc, F1 ou Ctrl+R voltam ao pedido"), id="reference-hint")
        yield Footer()

    def on_mount(self) -> None:
        panel = self.query_one("#reference", VerticalScroll)
        panel.styles.border = ("round", theme.PALETTE["frame"])
        panel.border_title = f"Referência · {self.level.title}"

    def action_close(self) -> None:
        self.dismiss()


# --- ecrã dos níveis case -----------------------------------------------------------

class CaseScreen(LessonScreen):
    """Um pedido (lição) ou uma auditoria (boss de zona) no formato da consola de SOC."""

    DEFAULT_CSS = """
    CaseScreen #status { padding: 0 1; height: 1; }
    CaseScreen #where { display: none; }
    CaseScreen #encounter { height: auto; padding: 0 1; margin: 0 1; display: none; }
    CaseScreen VerticalScroll#scroll { padding: 0 1; margin: 0 1; }
    CaseScreen #evidence { padding: 0 1; margin-bottom: 1; display: none; }
    CaseScreen #choices, CaseScreen #checks, CaseScreen #art { margin-top: 1; display: none; }
    CaseScreen #status.-flash { text-style: bold reverse; }
    """

    LEAVE_PHASES = ("guess", "question", "feedback")

    BINDINGS = [
        Binding("f1", "reference", "Referência", priority=True),
        Binding("ctrl+r", "reference", "Referência", show=False, priority=True),
    ]

    def __init__(self, level: Level) -> None:
        super().__init__(level)
        self.guess_choice: int | None = None
        self.guess_done = False
        self.choice_marks: tuple[str, ...] = ()
        self.streak = 0
        self._choice_labels: tuple[str, ...] = ()   # opções em #choices, pela ordem no ecrã
        self._chosen: int | None = None             # posição escolhida na pergunta em curso
        self._resume_notice = False                 # #status diz "A retomar" (primeira pergunta retomada)
        self._flashing = False                      # a linha escolhida está a piscar

    # --- contas que o ecrã mostra ---------------------------------------------------

    @property
    def progress_total(self) -> int:
        return len(self.level.exercises) + 1

    @property
    def progress_done(self) -> int:
        return int(self.guess_done) + len(self.level.exercises) - len(self.queue)

    @property
    def misses_allowed(self) -> int:
        total = len(self.level.exercises)
        return total - needed_first_try(total)

    @property
    def findings(self) -> int:
        return findings_count(len(self.level.exercises), self.queue, self.missed)

    def _is_boss(self) -> bool:
        return self.level.kind == "zone_boss"

    # --- composição -----------------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Static(id="status")
        yield Static(id="encounter")
        yield Static(id="where")
        yield Static(id="target")
        with VerticalScroll(id="scroll", can_focus=False):
            yield Static(id="title")
            yield Static(id="evidence")
            yield Static(id="body")
            yield Static(id="choices")
            yield Static(id="checks")
            yield Static(id="feedback")
            yield Static(id="art")
        yield OptionList(id="options")  # herdado; nunca é mostrado neste formato
        yield Input(id="answer")
        yield TextArea(id="paste", soft_wrap=True, show_line_numbers=False)
        yield Static(id="hint")
        yield Footer()

    def _frame(self, selector: str, title: str = "") -> None:
        """Painel com moldura da paleta e título."""
        widget = self.query_one(selector)
        widget.styles.border = ("round", theme.PALETTE["frame"])
        widget.styles.border_title_color = theme.PALETTE["current"]
        if title:
            widget.border_title = title

    def start(self, session: dict | None) -> None:
        self.query_one("#options", OptionList).display = False
        self._frame("#scroll", self.level.title)
        self._frame("#evidence", "Evidência")
        if self._is_boss():
            self._frame("#encounter", self.level.title)
            self.query_one("#encounter", Static).display = True
        if session is None:
            self.show_guess()
            return
        # Retoma: sem palpite, com a fila e os falhados guardados (secção 9.4).
        self.queue = list(session["queue"])
        self.missed = set(session["missed"])
        self.guess_done = True
        self._resumed = True
        if self.queue:
            self.show_question()
        else:
            self.finish()

    # --- escrita no ecrã ------------------------------------------------------------

    def _write(self, selector: str, text: Text) -> None:
        """Escreve num Static da consola, que só ocupa espaço quando tem texto."""
        widget = self.query_one(selector, Static)
        widget.update(text)
        widget.display = bool(text.plain.strip())

    def _set(self, where: str, title: str, body: str, hint: str, hanging: bool = False) -> None:
        super()._set(where, title, body, hint, hanging)
        self.query_one("#body", Static).display = bool(body.strip())  # vazio, não ocupa linhas
        for selector in ("#evidence", "#choices", "#checks", "#art"):
            self._write(selector, Text())
        self.choice_marks = ()
        self._choice_labels = ()
        self._chosen = None

    def _refresh_status(self) -> None:
        done, total = self.progress_done, self.progress_total
        text = Text()
        text.append(f"PEDIDO #{self.level.ticket:03d}", style=theme.style("current", bold=True))
        text.append("  ")
        text.append(art.progress_bar(done, total, STATUS_BAR_WIDTH), style=theme.style("safe"))
        text.append(f" {done}/{total}   XP {self.app.state['xp']}   Seguidas {self.streak}")
        if self._resume_notice:
            text.append("   A retomar", style=theme.style("current", bold=True))
        self.query_one("#status", Static).update(text)

    def _refresh_encounter(self, reveal: bool = False) -> None:
        """O painel do confronto: emblema, achados, intruso, erros e a flag (tapada até ao fim)."""
        if not self._is_boss():
            return
        boss = self.level.boss
        total = len(self.level.exercises)
        misses, allowed = len(self.missed), self.misses_allowed
        findings = Text(f"Achados {self.findings}/{total} ")
        findings.append(art.progress_bar(self.findings, total, FINDINGS_BAR_WIDTH), style=theme.style("safe"))
        track = Text(say("Intruso "))
        track.append(art.track_line(misses, allowed), style=theme.style("threat"))
        track.append(f"   Erros {misses}/{allowed}")
        flag = Text("Flag ")
        if reveal:
            flag.append(boss.flag, style=theme.style("safe", bold=True))
        else:
            flag.append(masked_flag(boss.flag), style=theme.style("frame"))
        lines = [findings, track, flag]
        if misses > allowed:
            lines.append(Text(f"Esta tentativa já não passa dos {grading.PASS_RATIO:.0%}: treina ou sai com Esc.",
                              style=theme.style("threat", bold=True)))
        elif self._current_type() == "code":
            lines.append(Text("Golpe final: F4 abre o código, F5 corre os testes.",
                              style=theme.style("current", bold=True)))
        emblem = list(art.emblem_lines(boss.emblem)) if boss.emblem else []
        self.query_one("#encounter", Static).update(join_lines(side_by_side(emblem, lines)))

    def _current_type(self) -> str:
        """Tipo do exercício a que se está a responder ("" fora da fase "question")."""
        if self.phase != "question" or not self.queue:
            return ""
        return self.level.exercises[self.queue[0]].type

    def _render_choices(self) -> None:
        """As opções numeradas, com a marca de cada uma (e a cor, que não é a única pista)."""
        lines = []
        marks = self.choice_marks or ("",) * len(self._choice_labels)
        for position, (label, mark) in enumerate(zip(self._choice_labels, marks)):
            style = theme.style(MARK_COLOURS[mark], bold=True) if mark else ""
            if self._flashing and position == self._chosen:
                style += " reverse"
            lines.append(Text(f" {MARK_SYMBOLS[mark]} {position + 1}  {label}", style=style.strip()))
        self._write("#choices", join_lines(lines))

    def _render_checks(self, exercise: Exercise) -> None:
        """Lista dos checks de um code: · por correr, … a correr, ✔ e ✘ depois de uma execução."""
        if exercise.type != "code":
            self._write("#checks", Text())
            return
        report = self.last_report
        results = {}
        if report is not None and report.status in ("passed", "failed"):
            results = {result.name: result.passed for result in report.results}
        text = Text("Testes", style=theme.style("frame", bold=True))
        for check in exercise.checks:
            if self.checks_running:
                mark, style = "…", theme.style("current")
            elif check.name in results:
                mark, style = ("✔", theme.style("safe")) if results[check.name] else ("✘", theme.style("threat"))
            else:
                mark, style = "·", theme.style("frame")
            text.append("\n")
            text.append(f"  {mark} ", style=style)
            text.append(check.name)
        self._write("#checks", text)

    def _show_evidence(self, title: str, lines: list[str]) -> None:
        self.query_one("#evidence", Static).border_title = title
        self._write("#evidence", Text("\n".join(lines)))

    def _show_art(self, diagram) -> None:
        if diagram is None:
            self._write("#art", Text())
        else:
            self._write("#art", Text("\n".join(art.diagram_lines(diagram)), style=theme.style("current")))

    def _flash(self) -> None:
        """Pisca a linha escolhida e a barra de progresso; o texto já está certo antes disto."""
        if not self.app.animations:
            return
        self._flashing = True
        self._render_choices()
        self.query_one("#status", Static).add_class("-flash")
        self.set_timer(FLASH_SECONDS, self._end_flash)

    def _end_flash(self) -> None:
        if not self.is_attached:
            return
        self._flashing = False
        self.query_one("#status", Static).remove_class("-flash")
        if self._choice_labels:
            self._render_choices()

    # --- palpite de abertura --------------------------------------------------------

    def show_guess(self) -> None:
        guess = self.level.guess
        self._enter_phase("guess")
        self._set("Palpite", guess.prompt, self.level.hook,
                  f"Tecla 1 a {len(guess.options)} para escolher · não conta para a nota · F1 referência")
        self._choice_labels = tuple(guess.options)
        self._render_choices()
        self._refresh_status()
        self._refresh_encounter()
        self._record_screen("guess")

    def _choose_guess(self, position: int) -> None:
        guess = self.level.guess
        self.guess_choice = position
        self.guess_done = True
        self._chosen = position
        self._enter_phase("feedback")
        self.choice_marks = tuple("chosen" if p == position else "" for p in range(len(guess.options)))
        self._render_choices()
        self._set_feedback(Text(f"{guess.consequences[position].strip()}\n{guess.teach.strip()}"))
        self._show_art(guess.diagram)
        self._follow = "message"
        self._set_hint("Enter para começar o pedido")
        self._refresh_status()
        self.app.record_event("decision", self.level.id, index=-1, type="guess", scored=False,
                              correct=None, skipped=False, option=position)
        self._record_screen("feedback")
        self._flash()

    # --- perguntas ------------------------------------------------------------------

    def show_question(self) -> None:
        resuming = self._resumed
        super().show_question()
        self._resume_notice = resuming
        exercise = self.level.exercises[self.queue[0]]
        if exercise.evidence and exercise.type != "shell":
            self._show_evidence("Evidência", exercise.evidence.strip("\n").splitlines())
        self._render_checks(exercise)
        self._refresh_status()
        self._refresh_encounter()

    def _show_options(self, exercise: Exercise, where: str) -> None:
        if exercise.type == "choice":
            count = len(exercise.options)
            hint = f"Tecla 1 a {count} para responder · F1 referência"
        else:
            hint = "1 ou V: verdadeiro · 2 ou F: falso · F1 referência"
        self._set(where, exercise.prompt, "", hint)
        if exercise.type == "choice":
            # Ordem nova de cada vez, para a posição da opção certa não se decorar.
            self.shown_options = tuple(self.app.rng.sample(range(count), count))
            self._choice_labels = tuple(exercise.options[original] for original in self.shown_options)
        else:
            self._choice_labels = TRUEFALSE_LABELS
        self._render_choices()

    def _show_written(self, exercise: Exercise, where: str) -> None:
        if exercise.type != "shell":
            super()._show_written(exercise, where)
            return
        if exercise.expect == "command":
            hint, placeholder = "Escreve o comando e carrega em Enter", "o comando"
        else:
            hint, placeholder = "Escreve a resposta e carrega em Enter", "a tua resposta"
        self._set(where, exercise.prompt, "", hint + " · F1 referência")
        self._show_evidence("Terminal simulado", terminal_lines(exercise))
        answer = self.query_one("#answer", Input)
        answer.placeholder = placeholder
        answer.value = ""
        answer.display = True
        answer.focus()

    def _show_practice_feedback(self, exercise: Exercise, follow: str = "end") -> None:
        super()._show_practice_feedback(exercise, follow)
        self._render_checks(exercise)

    # --- respostas ------------------------------------------------------------------

    def _phase_key(self, event) -> None:
        """Respostas de um toque: os números escolhem a opção; no verdadeiro/falso também V e F."""
        if self.phase == "guess":
            position = self._key_position(event.key, len(self.level.guess.options), letters=False)
            if position is not None:
                event.stop()
                self._choose_guess(position)
        elif self._current_type() in OPTION_TYPES:
            truefalse = self._current_type() == "truefalse"
            position = self._key_position(event.key, len(self._choice_labels), letters=truefalse)
            if position is not None:
                event.stop()
                self._answer_option(position)

    @staticmethod
    def _key_position(key: str, count: int, letters: bool) -> int | None:
        if letters and key in TRUEFALSE_LETTERS:
            return TRUEFALSE_LETTERS[key]
        if len(key) == 1 and key.isdigit() and 1 <= int(key) <= count:
            return int(key) - 1
        return None

    def _answer_option(self, position: int) -> None:
        exercise = self.level.exercises[self.queue[0]]
        if exercise.type == "choice":
            given = self.shown_options[position]  # a correção usa o índice original
            given_text = exercise.options[given]
        else:
            given = position == 0
            given_text = TRUEFALSE_LABELS[position]
        self._chosen = position
        self.resolve(grading.grade(exercise, given), given_text=given_text)

    def _right_position(self, exercise: Exercise) -> int:
        if exercise.type == "choice":
            return self.shown_options.index(exercise.answer)
        return 0 if exercise.answer else 1

    def _requeue(self, index: int, exercise: Exercise) -> None:
        """Num boss, um erro volta à fila logo antes do code, para o código ser o último passo."""
        if self._is_boss() and exercise.type != "code":
            for position, queued in enumerate(self.queue):
                if self.level.exercises[queued].type == "code":
                    self.queue.insert(position, index)
                    return
        self.queue.append(index)

    def _extra_feedback(self, exercise: Exercise, skipped: bool) -> Text:
        if skipped or not exercise.teach.strip():
            return Text()
        return Text(f"\n{exercise.teach.strip()}")

    def resolve(self, correct: bool, skipped: bool = False, given_text: str = "") -> None:
        index = self.queue[0]
        exercise = self.level.exercises[index]
        first_try = index not in self.missed
        chosen = self._chosen
        super().resolve(correct, skipped, given_text)
        if not correct:
            self.streak = 0
        elif first_try:
            self.streak += 1
        self._resume_notice = False
        if exercise.type in OPTION_TYPES and chosen is not None:
            marks = [""] * len(self._choice_labels)
            if correct:
                marks[chosen] = "right"
            else:
                marks[chosen] = "wrong"
                marks[self._right_position(exercise)] = "correct"
            self.choice_marks = tuple(marks)
            self._render_choices()
        if not skipped:
            self._show_art(exercise.diagram)
        if exercise.type == "shell" and correct and exercise.result.strip():
            self._show_evidence("Terminal simulado", solved_terminal_lines(exercise))
        self._render_checks(exercise)
        self._follow = "message"  # a primeira linha do feedback fica à vista
        self._refresh_status()
        self._refresh_encounter()
        self._flash()

    # --- teclas ---------------------------------------------------------------------

    def check_action(self, action: str, parameters: tuple) -> bool:
        if action == "reference":
            return self.phase in self.LEAVE_PHASES and bool(self.level.cards or self.level.reference.strip())
        if action == "previous_card":
            return False
        if action == "advance" and self.phase == "guess":
            return False  # o palpite responde-se com um número
        return super().check_action(action, parameters)

    def action_reference(self) -> None:
        if not self.check_action("reference", ()):
            return
        self._record_screen("reference")
        self.app.push_screen(ReferenceScreen(self.level))

    def action_advance(self) -> None:
        if self.phase == "guess":
            return
        if self.phase == "done":
            # Num nível passado, Enter abre o pedido seguinte; se não houver, volta ao mapa.
            if not (self.outcome["passed"] and self.app.open_next(self.level)):
                self.dismiss()
            return
        super().action_advance()

    # --- resultado ------------------------------------------------------------------

    def _next_level(self) -> Level | None:
        ids = [level.id for level in self.app.levels]
        position = ids.index(self.level.id) + 1
        return self.app.levels[position] if position < len(ids) else None

    def show_result(self) -> None:
        passed = self.outcome["passed"]
        following = self._next_level()
        opens_next = passed and following is not None and progress.is_unlocked(
            self.app.levels, self.app.state, following.id)
        if self._is_boss():
            title = say("Auditoria concluída" if passed else "Auditoria por concluir")
        else:
            title = "Pedido resolvido" if passed else "Pedido por resolver"
        hint = "Enter abre o pedido seguinte · Esc volta ao mapa" if opens_next else "Enter volta ao mapa"
        self._enter_phase("done")
        self._set("Resultado", title, "\n".join(self._case_result_lines(following)), hint, hanging=True)
        self._refresh_status()
        self._refresh_encounter(reveal=passed)
        self._record_screen("result")

    def _case_result_lines(self, following: Level | None) -> list[str]:
        """O resultado em poucas linhas: nota, recompensa, semana, loot e o pedido seguinte."""
        outcome = self.outcome
        total = len(self.level.exercises)
        first_try = total - len(self.missed)
        lines = [f"Acertaste {first_try} de {total} à primeira ({self.final_score():.0%})."]
        if outcome["passed"]:
            lines.append(self._reward_line())
            if self._is_boss():
                lines.append(f"Flag: {self.level.boss.flag}   Ferramenta: {self.level.boss.tool}")
        else:
            lines += self._failed_lines(first_try, total)
        lines.append(week_line(self.app.state, outcome))
        if outcome["rank_after"] != outcome["rank_before"]:
            lines.append(f"Subiste de patente: {say(outcome['rank_before'])} → {say(outcome['rank_after'])}")
        loot = self._loot_names()
        if loot:
            lines.append(f"Novo no inventário (tecla i no mapa): {', '.join(loot)}")
        if outcome["passed"] and following is not None:
            lines += ["", f"A seguir: {following.teaser.strip() or following.title}"]
        return lines

    def _reward_line(self) -> str:
        xp = self.outcome["xp"]
        if self._is_boss():
            base, bonus = rewards.ZONE_BOSS_XP, rewards.ZONE_BOSS_FIRST_TRY_BONUS
            line = f"{say('Auditoria passada.')}   +{xp} XP"
            if xp == base + bonus:
                line += f" ({base} + {bonus} por passares à primeira tentativa)"
        else:
            line = f"Estrelas: {stars_text(self.outcome['stars'])}   +{xp} XP"
        if xp == 0:
            line += " (só ganhas XP quando melhoras o teu melhor resultado)"
        return line

    def _failed_lines(self, first_try: int, total: int) -> list[str]:
        missing = needed_first_try(total) - first_try
        noun = "exercício" if missing == 1 else "exercícios"
        failed = sorted(self.missed)
        lines = [f"Não passaste: precisas de {grading.PASS_RATIO:.0%} à primeira. "
                 f"Faltou acertar mais {missing} {noun} à primeira."]
        lines += [f"  - {first_line(self.level.exercises[index].prompt)}" for index in failed[:MAX_FAILED_PROMPTS]]
        if len(failed) > MAX_FAILED_PROMPTS:
            lines.append(f"  e mais {len(failed) - MAX_FAILED_PROMPTS}. Podes repetir este nível a partir do mapa.")
        return lines

    def _loot_names(self) -> list[str]:
        names = {"card": "cartão de consulta", "flag": "flag", "tool": "ferramenta"}
        return [names[item["kind"]] for item in self.outcome["loot"] if item["kind"] in names]
