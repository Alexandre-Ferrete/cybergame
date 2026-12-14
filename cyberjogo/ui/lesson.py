"""Ecrã de lição e de boss de zona: cartões, exercícios e resultado."""

import os
import random
import subprocess
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult, SuspendNotSupported
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, OptionList, Static, TextArea
from textual.widgets.option_list import Option

from .. import grading, progress, rewards, runner, weekly, workspace
from ..model import Exercise, Level

MAX_STARS = 3
PRACTICAL_TYPES = ("code", "mission")
TRUEFALSE_LABELS = ("Verdadeiro", "Falso")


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
            "Para o jogo abrir o editor, define uma variável de ambiente antes de o arrancar, por exemplo:\n"
            'CYBERJOGO_EDITOR="code -w"'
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
    return f"Subiste de patente: {outcome['rank_before']} → {outcome['rank_after']}"


def link_lines(level: Level) -> list[str]:
    if not level.links:
        return []
    lines = ["", f"Para aprofundar ({level.roadmap}, roadmap.sh):"]
    return lines + [f"  {link.label}: {link.url}" for link in level.links]


def first_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[0] if lines else ""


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
                text.append(f"\n      {result.detail}")
    text.append("\nCorrige o ficheiro, guarda-o e carrega em F5 outra vez.")
    return text


class LessonScreen(Screen):
    """Uma lição ou um boss de zona: cartões de teoria, exercícios e resultado."""

    DEFAULT_CSS = """
    LessonScreen #where, LessonScreen #hint { padding: 0 2; color: $text-muted; }
    /* width 100%: com 1fr, a margem lateral das caixas de resposta encolhia o texto 4 colunas. */
    LessonScreen #scroll { padding: 1 2; width: 100%; height: 1fr; }
    LessonScreen #title { text-style: bold; margin-bottom: 1; }
    LessonScreen #feedback { margin-top: 1; }
    LessonScreen #options { height: auto; max-height: 10; margin: 0 2; }
    LessonScreen #answer { margin: 0 2; }
    LessonScreen #paste { height: 3; margin: 0 2; }
    LessonScreen.-tall #paste { height: 6; }
    """

    # Num terminal baixo a caixa de colar fica com uma só linha de texto, para o enunciado
    # da missão (com o comando a copiar) caber sem barra de deslocamento ao lado.
    VERTICAL_BREAKPOINTS = [(0, "-short"), (30, "-tall")]

    AUTO_FOCUS = ""  # o foco é sempre escolhido pelo ecrã, conforme o tipo de exercício

    BINDINGS = [
        Binding("enter", "advance", "Continuar"),
        Binding("f2", "hint", "Pista"),
        Binding("f4", "editor", "Editor"),
        Binding("f5", "check", "Verificar"),
        Binding("f8", "skip", "Saltar"),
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
        self._note = Text()                             # última mensagem do exercício prático em curso
        self._checks_pending = False                           # há uma execução de testes pedida

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="where")
        with VerticalScroll(id="scroll", can_focus=False):
            yield Static(id="title")
            yield Static(id="body")
            yield Static(id="feedback")
        yield OptionList(id="options")
        yield Input(id="answer")
        yield TextArea(id="paste", soft_wrap=False, show_line_numbers=False)
        yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        session = progress.get_session(self.app.state, self.level)
        if session is not None:
            # Retoma a tentativa interrompida: sem cartões, com a fila guardada.
            self.queue = list(session["queue"])
            self.missed = set(session["missed"])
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

    def _set_hint(self, hint: str) -> None:
        self.query_one("#hint", Static).update(Text(hint))

    def _hide_inputs(self) -> None:
        self.query_one("#options", OptionList).display = False
        self.query_one("#answer", Input).display = False
        self.query_one("#paste", TextArea).display = False
        self.set_focus(None)

    def _set(self, where: str, title: str, body: str, hint: str) -> None:
        self.query_one("#where", Static).update(Text(f"Nível {self.level.number} · {self.level.title} · {where}"))
        self.query_one("#title", Static).update(Text(title))
        self.query_one("#body", Static).update(Text(body))
        self.query_one("#feedback", Static).update(Text())
        self._set_hint(hint)
        self._hide_inputs()
        self.query_one("#scroll", VerticalScroll).scroll_home(animate=False)

    def show_card(self) -> None:
        card = self.level.cards[self.card_index]
        self._enter_phase("card")
        self._set(
            f"Teoria {self.card_index + 1}/{len(self.level.cards)}",
            card.title,
            card.text.strip(),
            "Enter para continuar",
        )
        self.call_after_refresh(self._hint_card_overflow, self.card_index)

    def _hint_card_overflow(self, card_index: int) -> None:
        """Se o cartão não couber no ecrã, diz como ver o resto."""
        if self.phase != "card" or self.card_index != card_index:
            return
        if self.query_one("#scroll", VerticalScroll).max_scroll_y > 0:
            self._set_hint("Há mais texto: setas ou PgDn mostram o resto · Enter para continuar")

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
        if exercise.type in ("choice", "truefalse"):
            self._show_options(exercise, where)
        elif exercise.type == "code":
            self._show_code(index, exercise, where)
        elif exercise.type == "mission":
            self._show_mission(exercise, where)
        else:
            self._show_written(exercise, where)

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
            answer.placeholder = "por exemplo: 2 1 3"
        else:
            self._set(where, exercise.prompt, "", "Escreve a resposta e carrega em Enter")
            answer.placeholder = "a tua resposta"
        answer.value = ""
        answer.display = True
        answer.focus()

    def _show_code(self, index: int, exercise: Exercise, where: str) -> None:
        self.code_path = workspace.code_file(self.app.state_path, self.level, index)
        runner.ensure_file(self.code_path, exercise)
        body = (
            f"O teu ficheiro:\n{self.code_path}\n\n"
            "Escreve o código nesse ficheiro e guarda-o. Depois carrega em F5 para correr os testes."
        )
        self._set(where, exercise.prompt.strip(), body, "")
        self._set_practice_hint(exercise)

    def _show_mission(self, exercise: Exercise, where: str) -> None:
        body = f"Onde podes fazer esta tarefa: {exercise.target}"
        if not exercise.patterns:
            body += "\n\nQuando tiveres feito a tarefa, carrega em F5 para confirmar."
        self._set(where, exercise.prompt.strip(), body, "")
        self._set_practice_hint(exercise)
        if exercise.patterns:
            paste = self.query_one("#paste", TextArea)
            paste.load_text("")
            paste.display = True
            paste.focus()

    def _set_practice_hint(self, exercise: Exercise, paste_first: bool = False) -> None:
        if exercise.type == "code":
            keys = ["F4 abre o editor", "F5 corre os testes"]
        elif exercise.patterns:
            start = "Cola primeiro o resultado na caixa" if paste_first else "Cola o resultado na caixa"
            keys = [start, "F5 valida"]
        else:
            keys = ["F5 confirma"]
        if exercise.hints:
            keys.append(f"F2 pista ({self.hints_shown}/{len(exercise.hints)})")
        keys.append("F8 salta")
        self._set_hint(" · ".join(keys))

    def _show_practice_feedback(self, exercise: Exercise, scroll_to: str = "end") -> None:
        """Mostra a última mensagem e as pistas já pedidas (que ficam sempre visíveis).

        `scroll_to` diz onde fica o texto: "end" mostra o fim da mensagem, "top" o início dela
        (o relatório dos testes) e "stay" não o desloca (o enunciado continua à vista).
        """
        text = Text()
        text.append_text(self._note)
        for number, hint in enumerate(exercise.hints[: self.hints_shown], start=1):
            if text:
                text.append("\n\n" if number == 1 else "\n")
            text.append(f"Pista {number}: ", style="bold yellow")
            text.append(hint.strip())
        feedback = self.query_one("#feedback", Static)
        feedback.update(text)
        self._set_practice_hint(exercise)
        if scroll_to == "top":
            # Só depois de o texto novo estar medido é que se sabe onde começa.
            self.call_after_refresh(self._scroll_to_feedback)
        elif scroll_to == "end":
            self.query_one("#scroll", VerticalScroll).scroll_end(animate=False)

    def _scroll_to_feedback(self) -> None:
        """Põe o início da mensagem (o relatório dos testes) no cimo da zona de texto."""
        scroll = self.query_one("#scroll", VerticalScroll)
        top = self.query_one("#feedback", Static).virtual_region.y
        scroll.scroll_to(y=top, animate=False)

    def action_scroll(self, lines: int) -> None:
        self.query_one("#scroll", VerticalScroll).scroll_relative(y=lines, animate=False)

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
        return True

    def on_key(self, event) -> None:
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
                self._set_hint(f"Usa cada número de 1 a {count} uma só vez, separados por espaços.")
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
            if self._checks_pending:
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
                # A execução pode demorar: mostra o aviso primeiro e corre depois de o ecrã ser redesenhado.
                self._checks_pending = True
                self._set_hint("A correr os testes, aguarda...")
                self.call_after_refresh(self._run_code)
        elif exercise.confirm:
            if grading.grade(exercise, True):
                self.resolve(True)
        else:
            self._check_paste(exercise)

    def _run_code(self) -> None:
        self._checks_pending = False
        exercise = self._practical()
        if exercise is None or exercise.type != "code" or self.code_path is None:
            return
        self.last_report = runner.run_checks(self.code_path, exercise)
        if self.last_report.passed:
            self.resolve(True)
        else:
            self._note = report_text(self.last_report)
            self._show_practice_feedback(exercise, scroll_to="top")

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
        # O enunciado, com o comando a copiar, tem de continuar à vista.
        self._show_practice_feedback(exercise, scroll_to="stay")

    def action_skip(self) -> None:
        if self._practical() is not None:
            self.resolve(False, skipped=True)

    def resolve(self, correct: bool, skipped: bool = False, given_text: str = "") -> None:
        index = self.queue.pop(0)
        exercise = self.level.exercises[index]
        message = Text()
        if correct:
            message.append("Certo.", style="bold green")
        else:
            self.missed.add(index)
            self.queue.append(index)  # volta a aparecer no fim
        if skipped:
            # Nem a explicação nem a solução são mostradas a quem salta.
            message.append("Exercício saltado. ", style="bold yellow")
            message.append("Conta como falhado à primeira e volta a aparecer no fim.")
        elif not correct:
            message.append("Errado.", style="bold red")
            if given_text:
                message.append(f"\nRespondeste: {given_text}")
            message.append(f"\nResposta certa: {grading.correct_answer_text(exercise)}")
        if exercise.explanation and not skipped:
            message.append(f"\n{exercise.explanation.strip()}")

        self._enter_phase("feedback")
        self._hide_inputs()
        self.query_one("#feedback", Static).update(message)
        self._set_hint("Enter para continuar")
        self.query_one("#scroll", VerticalScroll).scroll_end(animate=False)
        # Guardar a meio (PRG-05): a tentativa pode ser retomada a partir daqui.
        state = self.app.state
        progress.save_session(state, self.level.id, self.queue, sorted(self.missed), self.app.clock())
        progress.save(self.app.state_path, state)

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
        elif self.phase == "done":
            self.dismiss()

    def action_leave(self) -> None:
        self.dismiss()

    def finish(self) -> None:
        state = self.app.state
        is_boss = self.level.kind == "zone_boss"
        total = len(self.level.exercises)
        score = grading.ratio(total - len(self.missed), total)
        now = self.app.clock()
        if is_boss:
            self.outcome = rewards.record_zone_boss(state, self.level.id, score, score >= grading.PASS_RATIO, now)
        else:
            self.outcome = rewards.record_lesson(state, self.level.id, score, grading.stars(score), now)
        progress.clear_session(state)
        progress.save(self.app.state_path, state)

        self.code_path = None
        self._enter_phase("done")
        self._set(
            "Resultado",
            "Fim do boss" if is_boss else "Fim da lição",
            "\n".join(self._result_lines(score)),
            "Enter para voltar ao mapa · setas para deslocar o texto",
        )

    def _result_lines(self, score: float) -> list[str]:
        outcome = self.outcome
        is_boss = self.level.kind == "zone_boss"
        total = len(self.level.exercises)
        first_try = total - len(self.missed)
        lines = [f"Acertaste {first_try} de {total} à primeira ({score:.0%}).", ""]

        if outcome["passed"]:
            if is_boss:
                lines.append(f"Boss derrotado.   XP ganho: {outcome['xp']}")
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
        if outcome["passed"]:
            lines += link_lines(self.level)  # as ligações só aparecem a quem passa
        return lines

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
