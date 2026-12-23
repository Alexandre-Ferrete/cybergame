"""Ecrã de lição e de boss de zona: cartões, exercícios e resultado."""

import os
import shlex
import random
import subprocess
import threading
from pathlib import Path

from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, OptionList, Static, TextArea
from textual.widgets.option_list import Option
from textual.worker import Worker, WorkerState

from ..areas import say
from .. import events, grading, progress, rewards, runner, weekly, workspace
from ..model import Exercise, Level

MAX_STARS = 3
PRACTICAL_TYPES = ("code", "mission")
TRUEFALSE_LABELS = ("Verdadeiro", "Falso")
RUNNING = "A correr os testes..."


def stars_text(count: int) -> str:
    return "★" * count + "☆" * (MAX_STARS - count)


def open_in_editor(app, path: Path) -> str:
    """Abre o ficheiro no editor do jogador, com a aplicação suspensa.

    Devolve "" se o editor correu, ou a mensagem a mostrar se não foi possível.
    """
    by_hand = f"Abre este ficheiro à mão no teu editor de texto:\n{path}"
    try:
        command = runner.editor_command(path, os.environ)
    except ValueError:
        command = None
    if not command:
        return (
            f"Não há editor configurado. {by_hand}\n"
            f"Por exemplo, noutro separador do terminal: nano {shlex.quote(str(path))}\n"
            "Depois de guardares, volta aqui e carrega em F5.\n"
            "Para o jogo abrir o editor, define uma variável de ambiente antes de o arrancar, por exemplo:\n"
            'CYBERJOGO_EDITOR="nano" ou CYBERJOGO_EDITOR="code -w"'
        )
    launched = True
    try:
        with app.suspend():
            # O erro é apanhado cá dentro: se saísse do bloco, o Textual não repunha o ecrã do jogo.
            try:
                subprocess.run(command, check=False)
            except (OSError, ValueError):
                launched = False
    except (SuspendNotSupported, OSError, ValueError):
        launched = False
    if not launched:
        return f"Não foi possível abrir o editor ({command[0]}) a partir do jogo. {by_hand}"
    return ""


def week_line(state: dict, outcome: dict) -> str:
    """Estado do objetivo semanal, para os ecrãs de resultado."""
    week = weekly.status(state["weekly"])
    noun = "nível" if week["goal"] == 1 else "níveis"  # concorda com o objetivo
    line = f"Semana: {week['done']}/{week['goal']} {noun}"
    if week["met"]:
        line += " · objetivo cumprido"
    if outcome["week_counted"]:
        line += " · este nível contou"
    elif outcome["passed"]:
        line += " · este nível já tinha contado esta semana"
    return line


def rank_line(outcome: dict) -> str | None:
    if outcome["rank_after"] == outcome["rank_before"]:
        return None
    return f"Subiste de patente: {say(outcome['rank_before'])} → {say(outcome['rank_after'])}"


def link_lines(level: Level) -> list[str]:
    if not level.links:
        return []
    lines = ["", f"Para aprofundar ({level.roadmap}, roadmap.sh):"]
    return lines + [f"  {link.label}: {link.url}" for link in level.links]


def first_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[0] if lines else ""


def split_prompt(prompt: str) -> tuple[str, str]:
    """Primeiro parágrafo do enunciado (o único a negrito) e o resto."""
    first, _, rest = prompt.strip().partition("\n\n")
    return first.strip(), rest.strip()


def order_format(count: int) -> str:
    """Como escrever a ordem: grading.parse_order só aceita os algarismos juntos até 9 itens."""
    return "juntos (213) ou separados por espaços (2 1 3)" if count <= 9 else "separados por espaços (2 1 3)"


def pasted_lines_text(count: int) -> str:
    return "1 linha colada" if count == 1 else f"{count} linhas coladas"


def overflow_note(in_question: bool, scrolled: bool) -> str:
    """O que dizer no #hint quando o texto não cabe na zona de deslocamento."""
    if not scrolled:
        return "PgDn: mais texto"
    if in_question:
        return "PgUp: enunciado · PgDn: mais"  # curto, para o #hint caber numa linha a 80 colunas
    return "PgUp volta ao início · PgDn desce"


def needed_first_try(total: int) -> int:
    """Menor número de respostas certas à primeira que chega para passar."""
    return next(n for n in range(total + 1) if grading.ratio(n, total) >= grading.PASS_RATIO)


def star_lines(stars: int, total: int) -> list[str]:
    """O que falta para as estrelas que a lição ainda não tem."""
    lines = []
    if stars < 2:
        if grading.ratio(total - 1, total) >= grading.TWO_STAR_RATIO:
            lines.append(f"Com {grading.TWO_STAR_RATIO:.0%} ou mais à primeira ganhas a segunda estrela.")
        else:
            # Num nível pequeno, uma só falha já fica abaixo do mínimo da segunda estrela.
            lines.append("A segunda estrela exige acertar todos os exercícios à primeira.")
    lines.append("A terceira estrela vem da revisão espaçada, que ainda não está disponível.")
    return lines


def zone_boss_xp_text(xp: int) -> str:
    """O XP de um boss de zona, com a decomposição quando inclui o bónus da primeira tentativa."""
    base, bonus = rewards.ZONE_BOSS_XP, rewards.ZONE_BOSS_FIRST_TRY_BONUS
    if xp == base + bonus:
        return f"{xp} ({base} + {bonus} por passares à primeira tentativa)"
    return str(xp)


def report_text(report: runner.RunReport) -> Text:
    """Resultado de uma execução que não passou: um check por linha, ou a mensagem."""
    text = Text()
    if report.status in ("timeout", "error"):
        text.append("Não foi possível correr os testes.\n", style="bold red")
        text.append(report.message)
    else:
        passed = sum(result.passed for result in report.results)
        text.append(f"Passaram {passed} de {len(report.results)} testes.", style="bold")
        for result in report.results:
            if result.passed:
                text.append(f"\n  ✔ {result.name}", style="green")
            else:
                text.append(f"\n  ✘ {result.name}", style="red")
                # A chamada feita diz ao jogador com que argumentos o teste falhou.
                call = f"{result.call}: " if result.call else ""
                text.append(f"\n      {call}{result.detail}")
    text.append("\nCorrige o ficheiro, guarda-o e carrega em F5 outra vez.")
    return text


class HangingText:
    """Texto em que as linhas indentadas, quando não cabem, continuam alinhadas pela indentação
    (o cartão de consulta e a lista de exercícios falhados, no resultado)."""

    def __init__(self, plain: str) -> None:
        self.plain = plain

    def __str__(self) -> str:
        return self.plain

    def __rich_console__(self, console, options):
        for line in self.plain.split("\n"):
            content = line.lstrip(" ")
            prefix = line[: len(line) - len(content)]
            if content.startswith("- "):
                prefix, content = prefix + "- ", content[2:]  # a continuação alinha pelo texto do item
            if not prefix:
                yield Text(content)
                continue
            row = Table.grid()
            row.add_column(width=len(prefix))
            row.add_column()
            row.add_row(Text(prefix), Text(content))
            yield row


class LessonScreen(Screen):
    """Uma lição ou um boss de zona: cartões de teoria, exercícios e resultado."""

    DEFAULT_CSS = """
    LessonScreen #where, LessonScreen #hint { padding: 0 2; color: $text-muted; }
    /* Fora da zona de deslocamento: o alvo permitido da missão nunca sai do ecrã (MIS-03). */
    LessonScreen #target { padding: 0 2; display: none; }
    /* width 100%: com 1fr, a margem lateral das caixas de resposta encolhia o texto 4 colunas. */
    LessonScreen #scroll { padding: 1 2; width: 100%; height: 1fr; }
    LessonScreen #title { text-style: bold; margin-bottom: 1; }
    /* Vazio, o #feedback não ocupa espaço: só aparece quando tem texto. */
    LessonScreen #feedback { margin-top: 1; display: none; }
    LessonScreen #options { height: auto; max-height: 10; margin: 0 2; }
    LessonScreen #answer { margin: 0 2; }
    LessonScreen #paste { height: 4; margin: 0 2; }
    LessonScreen.-tall #paste { height: 6; }
    LessonScreen.-short.-tight #paste { height: 3; }
    """

    # Num terminal baixo a caixa de colar mostra duas linhas de texto; só fica com uma (classe
    # -tight, posta em _fit_paste) quando o enunciado da missão não coubesse de outro modo.
    VERTICAL_BREAKPOINTS = [(0, "-short"), (30, "-tall")]

    # Fases em que sair com escape abandona o nível a meio (evento level_leave, V7.6).
    LEAVE_PHASES = ("card", "question", "feedback")

    AUTO_FOCUS = ""  # o foco é sempre escolhido pelo ecrã, conforme o tipo de exercício

    BINDINGS = [
        Binding("enter", "advance", "Continuar"),
        Binding("f2", "hint", "Pista"),
        Binding("f4", "editor", "Editor"),
        Binding("f5", "check", "Verificar"),
        Binding("f8", "skip", "Saltar"),
        Binding("left", "previous_card", "Cartão anterior"),
        Binding("escape", "leave", "Sair"),
        Binding("up", "scroll(-1)", show=False),
        Binding("down", "scroll(1)", show=False),
        Binding("pageup", "scroll(-10)", show=False, priority=True),
        Binding("pagedown", "scroll(10)", show=False, priority=True),
    ]

    def __init__(self, level: Level) -> None:
        super().__init__()
        self.level = level
        self.phase = "card"
        self.card_index = 0
        self.queue = list(range(len(level.exercises)))  # índices por responder
        self.missed: set[int] = set()                   # falhados ou saltados pelo menos uma vez
        self.shown_items: tuple[str, ...] = ()          # itens baralhados (tipo order)
        self.shown_options: tuple[int, ...] = ()        # índices originais das opções, pela ordem no ecrã (choice)
        self.code_path: Path | None = None              # ficheiro do exercício code em curso
        self.last_report: runner.RunReport | None = None
        self.hints_shown = 0
        self.outcome: dict | None = None
        self.checks_running = False                     # há uma execução de testes em curso
        self._check_worker: Worker | None = None        # o worker dessa execução
        self._check_cancel: threading.Event | None = None  # posto para terminar essa execução já
        self._note = Text()                             # última mensagem do exercício prático em curso
        self._resumed = False                           # a próxima pergunta é a primeira de uma retoma
        self._hint = ""                                 # texto do #hint, sem a nota de texto que não cabe
        self._hint_shown = ""                           # texto que está no #hint
        self._follow = ""                               # o que manter à vista: "message", "end" ou nada
        self.survey_index = 0                           # pergunta final mostrada (fase "survey")
        self.survey_answers: dict[str, int] = {}        # respostas às perguntas finais, por pergunta

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="where")
        yield Static(id="target")
        with VerticalScroll(id="scroll", can_focus=False):
            yield Static(id="title")
            yield Static(id="body")
            yield Static(id="feedback")
        yield OptionList(id="options")
        yield Input(id="answer")
        # soft_wrap: uma linha colada mais larga do que a caixa parte-se, sem barra horizontal a tapar o texto.
        yield TextArea(id="paste", soft_wrap=True, show_line_numbers=False)
        yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        # As medidas do texto só estão certas depois de cada layout: é aí que o ecrã se acerta.
        self.screen_layout_refresh_signal.subscribe(self, self._settle)
        session = progress.get_session(self.app.state, self.level)
        self.app.record_event("level_start", self.level.id, format=self.level.format, resumed=session is not None)
        self.start(session)

    def start(self, session: dict | None) -> None:
        """Primeiro ecrã do nível: retoma a sessão a meio, ou começa pelos cartões."""
        if session is not None:
            # Retoma a tentativa interrompida: sem cartões, com a fila guardada.
            self.queue = list(session["queue"])
            self.missed = set(session["missed"])
            self._resumed = True
            if self.queue:
                self.show_question()
            else:
                self.finish()
        elif self.level.cards:
            self.show_card()
        else:
            self.show_question()

    # --- apresentação -----------------------------------------------------

    def _enter_phase(self, phase: str) -> None:
        self.phase = phase
        self.refresh_bindings()  # o Footer só mostra as teclas que se aplicam

    def _scroll(self) -> VerticalScroll:
        return self.query_one("#scroll", VerticalScroll)

    def _set_hint(self, hint: str) -> None:
        """Muda o texto do #hint (a nota sobre o texto que não cabe é acrescentada à parte)."""
        self._hint = hint
        self._write_hint()
        # Para o caso de o texto novo ser igual ao anterior e não haver layout nenhum.
        self.call_after_refresh(self._settle)

    def _write_hint(self) -> bool:
        """Escreve o #hint, com a nota de PgDn e PgUp se o texto não couber. Devolve True se mudou."""
        scroll = self._scroll()
        parts = [self._hint]
        if scroll.max_scroll_y > 0:
            parts.insert(0, overflow_note(self.phase == "question", scroll.scroll_y > 0))
        text = " · ".join(part for part in parts if part)
        if text == self._hint_shown:
            return False
        self._hint_shown = text
        self.query_one("#hint", Static).update(Text(text))
        return True

    def _settle(self, _screen: Screen | None = None) -> None:
        """Depois de cada layout, com o texto já medido: põe à vista o que tem de se ver e
        acerta o #hint. Se o #hint mudar de altura há outro layout e isto corre outra vez."""
        if not self.is_attached:
            return
        if self._fit_paste():
            return  # a altura da caixa mudou: há outro layout e isto corre outra vez
        scroll = self._scroll()
        if self._follow == "end":
            scroll.scroll_to(y=scroll.max_scroll_y, animate=False, immediate=True)
        elif self._follow == "message":
            self._reveal_feedback()
        self._write_hint()

    def _fit_paste(self) -> bool:
        """Num terminal baixo, encolhe a caixa de colar para uma linha de texto só quando o
        enunciado não cabe com a caixa de duas linhas. Devolve True se a altura mudou."""
        paste = self.query_one("#paste", TextArea)
        if not paste.display or not self.has_class("-short"):
            return False
        scroll = self._scroll()
        feedback = self.query_one("#feedback", Static)
        # Só o enunciado conta: as mensagens e as pistas não fazem a caixa mudar de tamanho.
        statement = scroll.virtual_size.height - (feedback.outer_size.height + 1 if feedback.display else 0)
        roomy_view = scroll.size.height - (1 if self.has_class("-tight") else 0)
        tight = statement > roomy_view
        if tight == self.has_class("-tight"):
            return False
        self.set_class(tight, "-tight")
        return True

    def _set_feedback(self, text: Text) -> None:
        """Escreve o #feedback, que só ocupa espaço quando tem texto."""
        feedback = self.query_one("#feedback", Static)
        feedback.update(text)
        feedback.display = bool(text.plain.strip())

    def _reveal_feedback(self) -> None:
        """Desloca o texto só o necessário para a mensagem ficar à vista (toda, ou o início dela
        se for mais alta do que a zona de texto). Se já está à vista, não mexe."""
        scroll = self._scroll()
        region = self.query_one("#feedback", Static).virtual_region
        view = scroll.scrollable_content_region.height
        lowest = max(region.y + min(region.height, view) - view, 0)
        wanted = min(max(round(scroll.scroll_y), lowest), region.y)
        if wanted != round(scroll.scroll_y):
            scroll.scroll_to(y=wanted, animate=False, immediate=True)

    def _hide_inputs(self) -> None:
        self.query_one("#options", OptionList).display = False
        self.query_one("#answer", Input).display = False
        self.query_one("#paste", TextArea).display = False
        self.set_focus(None)

    def _set(self, where: str, title: str, body: str, hint: str, hanging: bool = False) -> None:
        self.query_one("#where", Static).update(Text(f"Nível {self.level.number} · {self.level.title} · {where}"))
        self.query_one("#title", Static).update(Text(title))
        self.query_one("#body", Static).update(HangingText(body) if hanging else Text(body))
        self._set_feedback(Text())
        self.query_one("#target", Static).display = False
        self.remove_class("-tight")
        self._hide_inputs()
        self._follow = ""
        self._scroll().scroll_home(animate=False)
        self._set_hint(hint)

    def show_card(self) -> None:
        card = self.level.cards[self.card_index]
        self._enter_phase("card")
        self._set(
            f"Teoria {self.card_index + 1}/{len(self.level.cards)}",
            card.title,
            card.text.strip(),
            "Enter para continuar" + (" · ← cartão anterior" if self.card_index else ""),
        )
        self._record_screen("card", self.card_index)

    def show_question(self) -> None:
        index = self.queue[0]
        exercise = self.level.exercises[index]
        self.code_path = None
        self.last_report = None
        self.hints_shown = 0
        self.shown_options = ()
        self._note = Text()
        self._enter_phase("question")
        where = f"Exercícios por resolver: {len(self.queue)}"
        if self._resumed:
            # Só na primeira pergunta de uma tentativa retomada (curto, para caber numa linha).
            where = f"A retomar · por resolver: {len(self.queue)}"
            self._resumed = False
        if exercise.type in ("choice", "truefalse"):
            self._show_options(exercise, where)
        elif exercise.type == "code":
            self._show_code(index, exercise, where)
        elif exercise.type == "mission":
            self._show_mission(exercise, where)
        else:
            self._show_written(exercise, where)
        self._record_screen("question", index)

    def _record_screen(self, name: str, index: int | None = None) -> None:
        """Regista no registo de eventos o ecrã que acabou de ser mostrado (V7.6)."""
        fields = {} if index is None else {"index": index}
        self.app.record_event("screen", self.level.id, name=name, **fields)

    def _show_options(self, exercise: Exercise, where: str) -> None:
        self._set(where, exercise.prompt, "", "Setas para escolher · Enter para responder")
        if exercise.type == "choice":
            # Ordem nova de cada vez, para a posição da opção certa não se decorar.
            count = len(exercise.options)
            self.shown_options = tuple(self.app.rng.sample(range(count), count))
            labels = [exercise.options[original] for original in self.shown_options]
        else:
            labels = list(TRUEFALSE_LABELS)
        options = self.query_one("#options", OptionList)
        options.clear_options()
        options.add_options([Option(Text(label)) for label in labels])
        # Nenhuma opção realçada: um Enter a mais não responde por engano.
        options.highlighted = None
        options.display = True
        options.focus()

    def _show_written(self, exercise: Exercise, where: str) -> None:
        answer = self.query_one("#answer", Input)
        if exercise.type == "order":
            shown = list(exercise.items)
            while tuple(shown) == exercise.items:
                random.shuffle(shown)
            self.shown_items = tuple(shown)
            body = "\n".join(f"{n}. {item}" for n, item in enumerate(shown, start=1))
            self._set(where, exercise.prompt, body, "Escreve os números pela ordem certa e carrega em Enter")
            answer.placeholder = f"os números {order_format(len(shown))}"
        else:
            self._set(where, exercise.prompt, "", "Escreve a resposta e carrega em Enter")
            answer.placeholder = "a tua resposta"
        answer.value = ""
        answer.display = True
        answer.focus()

    def _show_code(self, index: int, exercise: Exercise, where: str) -> None:
        self.code_path = workspace.code_file(self.app.state_path, self.level, index)
        runner.ensure_file(self.code_path, exercise)
        title, rest = split_prompt(exercise.prompt)
        steps = (
            f"O teu ficheiro:\n{self.code_path}\n\n"
            "Escreve o código nesse ficheiro e guarda-o. Depois carrega em F5 para correr os testes.\n"
            "O jogo não mostra o que o teu código escreve com print(): "
            "para veres esse texto, experimenta o ficheiro no teu próprio terminal."
        )
        self._set(where, title, "\n\n".join(part for part in (rest, steps) if part), "")
        self._set_practice_hint(exercise)

    def _show_mission(self, exercise: Exercise, where: str) -> None:
        title, rest = split_prompt(exercise.prompt)
        steps = "" if exercise.patterns else "Quando tiveres feito a tarefa, carrega em F5 para confirmar."
        self._set(where, title, "\n\n".join(part for part in (rest, steps) if part), "")
        target = self.query_one("#target", Static)
        target.update(Text(f"Onde podes fazer esta tarefa: {exercise.target}"))
        target.display = True
        if exercise.patterns:
            paste = self.query_one("#paste", TextArea)
            paste.load_text("")
            paste.display = True
            paste.focus()
        self._set_practice_hint(exercise)

    def _set_practice_hint(self, exercise: Exercise, paste_first: bool = False) -> None:
        if exercise.type == "code":
            keys = [RUNNING] if self.checks_running else ["F4 editor", "F5 corre testes"]
        elif exercise.patterns:
            pasted = self.query_one("#paste", TextArea).text
            if pasted.strip():
                # A caixa pode mostrar só uma linha: a contagem confirma que a colagem entrou toda.
                start = pasted_lines_text(len(pasted.splitlines()))
            elif paste_first:
                start = "Cola primeiro o resultado na caixa"
            else:
                start = "Cola o resultado na caixa"
            keys = [start, "F5 valida"]
        else:
            keys = ["F5 confirma"]
        if exercise.hints:
            keys.append(f"F2 pista ({self.hints_shown}/{len(exercise.hints)})")
        # O F8 (saltar) já está no Footer: fora daqui, o #hint cabe numa linha a 80 colunas.
        self._set_hint(" · ".join(keys))

    def _show_practice_feedback(self, exercise: Exercise, follow: str = "end") -> None:
        """Mostra a última mensagem e as pistas já pedidas (que ficam sempre visíveis).

        `follow` diz o que fica à vista: "end" o fim do texto (a pista nova) e "message"
        o início da mensagem (o relatório dos testes ou a colagem errada), deslocando o
        texto só se o enunciado e a mensagem não couberem os dois.
        """
        text = Text()
        text.append_text(self._note)
        for number, hint in enumerate(exercise.hints[: self.hints_shown], start=1):
            if text:
                text.append("\n\n" if number == 1 else "\n")
            text.append(f"Pista {number}: ", style="bold yellow")
            text.append(hint.strip())
        self._set_feedback(text)
        self._follow = follow  # só depois de o texto novo estar medido é que se sabe para onde deslocar
        self._set_practice_hint(exercise)

    def action_scroll(self, lines: int) -> None:
        self._follow = ""  # a partir daqui manda o jogador
        self._scroll().scroll_relative(y=lines, animate=False, immediate=True)

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        """O #hint acompanha o que está na caixa de colar."""
        exercise = self._practical()
        if exercise is not None and exercise.patterns:
            self._set_practice_hint(exercise)

    # --- respostas --------------------------------------------------------

    def _practical(self) -> Exercise | None:
        """O exercício code ou mission em curso, se estiver à espera de resposta."""
        if self.phase != "question" or not self.queue:
            return None
        exercise = self.level.exercises[self.queue[0]]
        return exercise if exercise.type in PRACTICAL_TYPES else None

    def check_action(self, action: str, parameters: tuple) -> bool:
        """As teclas de função só existem nos exercícios code e mission."""
        if action in ("hint", "check", "skip"):
            return self._practical() is not None
        if action == "editor":
            return self._practical() is not None and self.code_path is not None
        if action == "advance":
            return self.phase != "question"
        if action == "previous_card":
            return self.phase == "card" and self.card_index > 0
        return True

    def on_key(self, event) -> None:
        if self.phase == "survey":
            self._survey_key(event)
        else:
            self._phase_key(event)

    def _phase_key(self, event) -> None:
        """Enter numa pergunta de opções sem nenhuma realçada: nada é respondido, só se explica."""
        if event.key != "enter" or self.phase != "question":
            return
        options = self.query_one("#options", OptionList)
        if options.display and options.highlighted is None:
            self._set_hint("Escolhe primeiro uma opção com as setas · Enter para responder")

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if self.phase != "question":
            return
        exercise = self.level.exercises[self.queue[0]]
        position = event.option_index
        if exercise.type == "choice":
            given = self.shown_options[position]  # a correção usa o índice original
            given_text = exercise.options[given]
        else:
            given = position == 0
            given_text = TRUEFALSE_LABELS[position]
        self.resolve(grading.grade(exercise, given), given_text=given_text)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if self.phase != "question" or not event.value.strip():
            return
        exercise = self.level.exercises[self.queue[0]]
        if exercise.type == "order":
            given = grading.parse_order(event.value, self.shown_items)
            if given is None:
                count = len(self.shown_items)
                self._set_hint(f"Usa cada número de 1 a {count} uma só vez, {order_format(count)}.")
                return
            given_text = " → ".join(given)
        else:
            given = event.value
            given_text = event.value.strip()
        self.resolve(grading.grade(exercise, given), given_text=given_text)

    def action_hint(self) -> None:
        exercise = self._practical()
        if exercise is None or self.hints_shown >= len(exercise.hints):
            return
        self.hints_shown += 1
        self._show_practice_feedback(exercise)

    def action_editor(self) -> None:
        exercise = self._practical()
        if exercise is None or self.code_path is None:
            return
        recreated = runner.ensure_file(self.code_path, exercise)
        problem = open_in_editor(self.app, self.code_path)
        message = problem or "Editor fechado. Carrega em F5 para correr os testes."
        if recreated:
            message = f"O ficheiro tinha desaparecido e foi criado de novo com o esqueleto.\n{message}"
        self._note = Text(message)
        self._show_practice_feedback(exercise)

    def action_check(self) -> None:
        exercise = self._practical()
        if exercise is None:
            return
        if exercise.type == "code":
            if self.checks_running:
                return
            if runner.ensure_file(self.code_path, exercise):
                # Não vale a pena correr os testes sobre o esqueleto acabado de criar.
                self._note = Text(
                    "O ficheiro tinha desaparecido e foi criado de novo com o esqueleto:\n"
                    f"{self.code_path}\n"
                    "Escreve nele o teu código, guarda-o e carrega em F5 outra vez."
                )
                self._show_practice_feedback(exercise)
            else:
                # A execução pode demorar até ao tempo limite: corre numa thread, para o ecrã não ficar preso.
                path = self.code_path
                cancel = threading.Event()
                self.checks_running = True
                self._check_cancel = cancel
                self._check_worker = self.run_worker(
                    lambda: runner.run_checks(path, exercise, cancel=cancel), thread=True, exit_on_error=False
                )
                # O relatório da execução anterior já não vale: sai enquanto a nova corre.
                self._note = Text(RUNNING)
                self._show_practice_feedback(exercise, follow="message")
        elif exercise.confirm:
            if grading.grade(exercise, True):
                self.resolve(True)
        else:
            self._check_paste(exercise)

    def on_worker_state_changed(self, event: Worker.StateChanged) -> None:
        """Fim da execução dos testes, já no ciclo de eventos."""
        worker = event.worker
        if worker is not self._check_worker or not worker.is_finished:
            return  # ainda a correr, ou de um exercício que o jogador já deixou: não conta
        if worker.state == WorkerState.CANCELLED:
            # O Textual cancela o worker ao sair do jogo, mas a thread continua: o evento termina-a.
            self._forget_checks()
            return
        self._check_cancel = None  # acabou por si: não há nada a cancelar
        self._forget_checks()
        exercise = self._practical()
        if exercise is None or exercise.type != "code":
            return
        if worker.state == WorkerState.SUCCESS:
            self.last_report = worker.result
        else:
            self.last_report = runner.RunReport("error", (), "A execução dos testes foi interrompida.")
        if self.last_report.passed:
            self.resolve(True)
        else:
            self._note = report_text(self.last_report)
            self._show_practice_feedback(exercise, follow="message")

    def _forget_checks(self) -> None:
        """Deixa de esperar pela execução em curso: o processo do jogador é terminado e o resultado deitado fora."""
        if self._check_cancel is not None:
            self._check_cancel.set()
            self._check_cancel = None
        self._check_worker = None
        self.checks_running = False

    def _check_paste(self, exercise: Exercise) -> None:
        pasted = self.query_one("#paste", TextArea).text
        if not pasted.strip():
            self._set_practice_hint(exercise, paste_first=True)  # o #feedback fica como estava
            return
        if grading.grade(exercise, pasted):
            self.resolve(True)
            return
        self._note = Text()
        self._note.append("Ainda não é isto. ", style="bold red")
        self._note.append(
            "O texto colado não tem o que a missão pede. Confirma o comando, "
            "cola o resultado completo e carrega em F5 outra vez."
        )
        if self.hints_shown < len(exercise.hints):
            self._note.append(" Se não souberes como, F2 dá uma pista.")
        # Se couber tudo, o enunciado (com o comando a copiar) continua à vista; se não, ganha a mensagem.
        self._show_practice_feedback(exercise, follow="message")

    def action_skip(self) -> None:
        if self._practical() is not None:
            self.resolve(False, skipped=True)

    def resolve(self, correct: bool, skipped: bool = False, given_text: str = "") -> None:
        self._forget_checks()  # um salto a meio de uma execução deita fora o resultado dela
        index = self.queue.pop(0)
        exercise = self.level.exercises[index]
        self.app.record_event(
            "decision", self.level.id, index=index, type=exercise.type, scored=True,
            correct=correct, skipped=skipped,
        )
        if index not in self.missed:  # numa repetição a solução já foi vista: não conta
            self.app.results.add(self.level.id, index, correct, self.app.clock(), self.hints_shown)
        message = Text()
        if correct:
            message.append("Certo.", style="bold green")
        elif skipped and index in self.missed:
            # Segundo salto: sai da fila de vez, para um exercício prático não prender o nível.
            message.append("Exercício saltado pela segunda vez. ", style="bold yellow")
            message.append("Fica como falhado e não volta a aparecer nesta tentativa.")
        else:
            self.missed.add(index)
            self._requeue(index, exercise)
            if skipped:
                message.append("Exercício saltado. ", style="bold yellow")
                message.append(
                    "Conta como falhado à primeira e volta a aparecer no fim. "
                    "Se o saltares outra vez, fica como falhado de vez."
                )
        if not correct and not skipped:
            message.append("Errado.", style="bold red")
            if given_text:
                message.append(f"\nRespondeste: {given_text}")
            message.append(f"\nResposta certa: {grading.correct_answer_text(exercise)}")
        # Nem a explicação nem a solução são mostradas a quem salta.
        if exercise.explanation and not skipped:
            message.append(f"\n{exercise.explanation.strip()}")
        message.append_text(self._extra_feedback(exercise, skipped))

        self._enter_phase("feedback")
        self._hide_inputs()
        self.query_one("#target", Static).display = False
        self._set_feedback(message)
        self._follow = "end"
        self._set_hint("Enter para continuar")
        # Guardar a meio (PRG-05): a tentativa pode ser retomada a partir daqui.
        # Se a gravação falhar, a aplicação avisa e a resposta conta em memória.
        progress.save_session(self.app.state, self.level.id, self.queue, sorted(self.missed), self.app.clock())
        self.app.save_state()
        self._record_screen("feedback", index)

    def _requeue(self, index: int, exercise: Exercise) -> None:
        """Põe de volta na fila um exercício falhado ou saltado: no formato antigo, no fim."""
        self.queue.append(index)

    def _extra_feedback(self, exercise: Exercise, skipped: bool) -> Text:
        """Texto a acrescentar ao feedback depois da explicação (nada no formato antigo)."""
        return Text()

    # --- progressão -------------------------------------------------------

    def action_advance(self) -> None:
        if self.phase == "card":
            self.card_index += 1
            if self.card_index < len(self.level.cards):
                self.show_card()
            else:
                self.show_question()
        elif self.phase == "feedback":
            if self.queue:
                self.show_question()
            else:
                self.finish()
        elif self.phase == "survey":
            self._next_survey_question()  # enter salta a pergunta, sem registar nada
        elif self.phase == "done":
            self.dismiss()

    def action_previous_card(self) -> None:
        if self.phase == "card" and self.card_index > 0:
            self.card_index -= 1
            self.show_card()

    def action_leave(self) -> None:
        if self.phase in self.LEAVE_PHASES:
            self.app.record_event("level_leave", self.level.id)
        self.dismiss()

    def on_unmount(self) -> None:
        """Sair do ecrã ou do jogo com testes a correr termina-os logo, sem esperar pelo tempo limite."""
        self._forget_checks()

    def finish(self) -> None:
        """Fim da tentativa: regista e grava o resultado, faz as perguntas finais e mostra-o."""
        self._record_result()
        if self.app.survey_enabled:
            self.survey_index = 0
            self.survey_answers = {}
            self.show_survey()
        else:
            self.show_result()

    def _record_result(self) -> None:
        state = self.app.state
        is_boss = self.level.kind == "zone_boss"
        total = len(self.level.exercises)
        score = self.final_score()
        now = self.app.clock()
        if is_boss:
            self.outcome = rewards.record_zone_boss(state, self.level.id, score, score >= grading.PASS_RATIO, now)
        else:
            self.outcome = rewards.record_lesson(state, self.level.id, score, grading.stars(score), now)
        self.app.sync_week()  # pausa automática quando já não há níveis por concluir
        progress.clear_session(state)
        self.app.save_state()
        self.code_path = None
        self.app.record_event(
            "level_end", self.level.id, passed=self.outcome["passed"], score=score,
            first_try=total - len(self.missed), total=total,
        )

    def final_score(self) -> float:
        total = len(self.level.exercises)
        return grading.ratio(total - len(self.missed), total)

    # --- perguntas finais (V7.10) -------------------------------------------

    def show_survey(self) -> None:
        _, question = events.SURVEY_QUESTIONS[self.survey_index]
        count = len(events.SURVEY_QUESTIONS)
        self._enter_phase("survey")
        self._set(
            f"Pergunta final {self.survey_index + 1}/{count}",
            question,
            "Responde com uma tecla de 1 a 5: 1 = nada, 5 = muito.\n"
            "A resposta fica só neste computador e não muda nada no jogo.",
            "1 a 5 responde · Enter salta · Esc volta ao mapa",
        )
        self._record_screen("survey", self.survey_index)

    def _survey_key(self, event) -> None:
        if event.key not in ("1", "2", "3", "4", "5"):
            return
        event.stop()
        name, _ = events.SURVEY_QUESTIONS[self.survey_index]
        value = int(event.key)
        self.survey_answers[name] = value
        self.app.record_event("survey", self.level.id, question=name, value=value)
        self._next_survey_question()

    def _next_survey_question(self) -> None:
        self.survey_index += 1
        if self.survey_index < len(events.SURVEY_QUESTIONS):
            self.show_survey()
        else:
            self.show_result()

    # --- resultado ----------------------------------------------------------

    def show_result(self) -> None:
        is_boss = self.level.kind == "zone_boss"
        self._enter_phase("done")
        self._set(
            "Resultado",
            "Fim do boss" if is_boss else "Fim da lição",
            "\n".join(self._result_lines(self.final_score())),
            "Enter para voltar ao mapa",
            hanging=True,
        )
        self._record_screen("result")

    def _result_lines(self, score: float) -> list[str]:
        outcome = self.outcome
        is_boss = self.level.kind == "zone_boss"
        total = len(self.level.exercises)
        first_try = total - len(self.missed)
        lines = [f"Acertaste {first_try} de {total} à primeira ({score:.0%}).", ""]

        if outcome["passed"]:
            if is_boss:
                lines.append(f"Boss derrotado.   XP ganho: {zone_boss_xp_text(outcome['xp'])}")
                if outcome["first_time"] and outcome["xp"] <= rewards.ZONE_BOSS_XP:
                    lines.append(
                        f"O bónus de {rewards.ZONE_BOSS_FIRST_TRY_BONUS} XP é só para quem passa à primeira tentativa."
                    )
            else:
                lines.append(f"Lição concluída: {stars_text(outcome['stars'])}   XP ganho: {outcome['xp']}")
                lines += star_lines(outcome["stars"], total)
            if outcome["xp"] == 0:
                lines.append("Sem XP novo: só ganhas XP quando melhoras o teu melhor resultado.")
        else:
            lines += self._missing_lines(first_try, total)

        # A semana e a patente vêm antes do loot: o cartão de consulta pode ser comprido.
        lines += ["", week_line(self.app.state, outcome)]
        rank_up = rank_line(outcome)
        if rank_up:
            lines.append(rank_up)
        loot = self._loot_lines()
        if loot:
            lines += ["", "Novo no teu inventário (tecla i no mapa):"] + loot
        return lines + link_lines(self.level)  # também para quem não passou, que é quem mais precisa

    def _missing_lines(self, first_try: int, total: int) -> list[str]:
        """O que faltou para passar e o que convém rever."""
        missing = needed_first_try(total) - first_try
        noun = "exercício" if missing == 1 else "exercícios"
        lines = [
            f"Não passaste: precisas de {grading.PASS_RATIO:.0%} à primeira. "
            f"Faltou acertar mais {missing} {noun} à primeira.",
            "",
            "Falhaste ou saltaste à primeira:",
        ]
        lines += [f"  - {first_line(self.level.exercises[index].prompt)}" for index in sorted(self.missed)]
        if self.level.kind == "zone_boss":
            lines += ["", "Revê as lições desta zona e tenta de novo."]
        else:
            lines += ["", "Revê a teoria e tenta de novo."]
        return lines

    def _loot_lines(self) -> list[str]:
        lines = []
        boss = self.level.boss
        for item in self.outcome["loot"]:
            if item["kind"] == "card":
                lines.append(f"  Cartão de consulta: {self.level.title}")
                lines += [f"    {line}" for line in self.level.reference.strip().splitlines()]
            elif item["kind"] == "flag" and boss is not None:
                lines.append(f"  Flag: {boss.flag}")
            elif item["kind"] == "tool" and boss is not None:
                lines.append(f"  Ferramenta: {boss.tool}")
                lines.append(f"    Os teus scripts estão em {workspace.tool_dir(self.app.state_path, self.level)}")
        return lines
