"""Interface em Textual: mapa de níveis e ecrã de lição."""

import random
from datetime import datetime
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.screen import Screen
from textual.widgets import Footer, Header, Input, OptionList, Static
from textual.widgets.option_list import Option

from .. import grading, progress
from ..model import Level

KIND_LABEL = {"lesson": "Lição", "zone_boss": "Boss", "world_boss": "Boss de mundo"}
MAX_STARS = 3


def stars_text(count: int) -> str:
    return "★" * count + "☆" * (MAX_STARS - count)


class MapScreen(Screen):
    """Lista de níveis, com o estado de cada um."""

    BINDINGS = [Binding("q", "app.quit", "Sair")]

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
        done = sum(progress.is_passed(app.state, level.id) for level in app.levels)
        summary = f"XP: {app.state['xp']}    Níveis concluídos: {done}/{len(app.levels)}"
        if app.warning:
            summary += f"\n{app.warning}"
        self.query_one("#summary", Static).update(Text(summary))

        options, next_index = [], None
        for index, level in enumerate(app.levels):
            unlocked = progress.is_unlocked(app.levels, app.state, level.id)
            passed = progress.is_passed(app.state, level.id)
            if passed:
                status = stars_text(progress.best_stars(app.state, level.id))
            elif unlocked:
                status = " ▶ "
            else:
                status = " – "
            if unlocked and not passed and next_index is None:
                next_index = index
            label = f"{level.number:>3}  {status}  Mundo {level.world} · {level.title}  ({KIND_LABEL[level.kind]})"
            options.append(Option(Text(label), id=level.id, disabled=not unlocked))

        levels = self.query_one("#levels", OptionList)
        levels.clear_options()
        levels.add_options(options)
        levels.highlighted = next_index if next_index is not None else 0
        levels.focus()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        level = next(lv for lv in self.app.levels if lv.id == event.option.id)
        self.app.push_screen(LessonScreen(level))


class LessonScreen(Screen):
    """Uma lição: cartões de teoria, exercícios e resultado."""

    BINDINGS = [
        Binding("enter", "advance", "Continuar"),
        Binding("escape", "leave", "Sair da lição"),
    ]

    def __init__(self, level: Level) -> None:
        super().__init__()
        self.level = level
        self.phase = "card"
        self.card_index = 0
        self.queue = list(range(len(level.exercises)))  # índices por responder
        self.missed: set[int] = set()                   # falhados pelo menos uma vez
        self.shown_items: tuple[str, ...] = ()          # itens baralhados (tipo order)

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static(id="where")
        with VerticalScroll(id="scroll"):
            yield Static(id="title", markup=False)
            yield Static(id="body", markup=False)
            yield Static(id="feedback")
        yield OptionList(id="options")
        yield Input(id="answer")
        yield Static(id="hint")
        yield Footer()

    def on_mount(self) -> None:
        if self.level.cards:
            self.show_card()
        else:
            self.show_question()

    # --- apresentação -----------------------------------------------------

    def _set(self, where: str, title: str, body: str, hint: str) -> None:
        self.query_one("#where", Static).update(Text(f"Nível {self.level.number} · {self.level.title} · {where}"))
        self.query_one("#title", Static).update(title)
        self.query_one("#body", Static).update(body)
        self.query_one("#hint", Static).update(Text(hint))
        self.query_one("#feedback", Static).update("")
        self.query_one("#options", OptionList).display = False
        self.query_one("#answer", Input).display = False
        self.set_focus(None)

    def show_card(self) -> None:
        card = self.level.cards[self.card_index]
        self.phase = "card"
        self._set(
            f"Teoria {self.card_index + 1}/{len(self.level.cards)}",
            card.title,
            card.text.strip(),
            "Enter para continuar",
        )

    def show_question(self) -> None:
        exercise = self.level.exercises[self.queue[0]]
        self.phase = "question"
        where = f"Exercícios por resolver: {len(self.queue)}"
        options = self.query_one("#options", OptionList)
        answer = self.query_one("#answer", Input)

        if exercise.type in ("choice", "truefalse"):
            self._set(where, exercise.prompt, "", "Setas para escolher, Enter para responder")
            labels = exercise.options if exercise.type == "choice" else ("Verdadeiro", "Falso")
            options.clear_options()
            options.add_options([Option(Text(label)) for label in labels])
            options.highlighted = 0
            options.display = True
            options.focus()
            return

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

    # --- respostas --------------------------------------------------------

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if self.phase != "question":
            return
        exercise = self.level.exercises[self.queue[0]]
        given = event.option_index if exercise.type == "choice" else event.option_index == 0
        self.resolve(grading.grade(exercise, given))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if self.phase != "question" or not event.value.strip():
            return
        exercise = self.level.exercises[self.queue[0]]
        if exercise.type == "order":
            given = grading.parse_order(event.value, self.shown_items)
            if given is None:
                count = len(self.shown_items)
                self.query_one("#hint", Static).update(
                    Text(f"Usa cada número de 1 a {count} uma só vez, separados por espaços.")
                )
                return
        else:
            given = event.value
        self.resolve(grading.grade(exercise, given))

    def resolve(self, correct: bool) -> None:
        index = self.queue.pop(0)
        exercise = self.level.exercises[index]
        message = Text()
        if correct:
            message.append("Certo.", style="bold green")
        else:
            self.missed.add(index)
            self.queue.append(index)  # volta a aparecer no fim
            message.append("Errado. ", style="bold red")
            message.append(f"Resposta certa: {grading.correct_answer_text(exercise)}")
        if exercise.explanation:
            message.append(f"\n{exercise.explanation.strip()}")

        self.phase = "feedback"
        self.query_one("#options", OptionList).display = False
        self.query_one("#answer", Input).display = False
        self.set_focus(None)
        self.query_one("#feedback", Static).update(message)
        self.query_one("#hint", Static).update(Text("Enter para continuar"))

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
        total = len(self.level.exercises)
        first_try = total - len(self.missed)
        score = grading.ratio(first_try, total)
        earned = grading.stars(score)
        gained = progress.record_result(self.app.state, self.level.id, score, earned, datetime.now())
        progress.save(self.app.state_path, self.app.state)

        lines = [f"Acertaste {first_try} de {total} à primeira ({score:.0%}).", ""]
        if earned:
            lines.append(f"Nível concluído: {stars_text(earned)}   XP ganho: {gained}")
            if earned < 2:
                lines.append(f"Com {grading.TWO_STAR_RATIO:.0%} ou mais ganhas a segunda estrela.")
        else:
            lines.append(f"Precisas de {grading.PASS_RATIO:.0%} para passar. Revê a teoria e tenta de novo.")
        if self.level.links:
            lines += ["", f"Para aprofundar ({self.level.roadmap}, roadmap.sh):"]
            lines += [f"  {link.label}: {link.url}" for link in self.level.links]

        self.phase = "done"
        self._set("Resultado", "Fim da lição", "\n".join(lines), "Enter para voltar ao mapa")


class GameApp(App):
    TITLE = "Cyberjogo"
    CSS = """
    #summary, #where, #hint { padding: 0 2; color: $text-muted; }
    #scroll { padding: 1 2; height: 1fr; }
    #title { text-style: bold; margin-bottom: 1; }
    #feedback { margin-top: 1; }
    #levels { height: 1fr; margin: 1 2; }
    #options { height: auto; max-height: 10; margin: 0 2; }
    #answer { margin: 0 2; }
    """

    def __init__(self, levels: list[Level], state: dict, state_path: Path, warning: str | None = None) -> None:
        super().__init__()
        self.levels = levels
        self.state = state
        self.state_path = state_path
        self.warning = warning

    def on_mount(self) -> None:
        self.push_screen(MapScreen())
