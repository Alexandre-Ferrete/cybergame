"""Experiência da consola de SOC (especificação, bloco v7): interface.

Testes escritos a partir do bloco "Experiência da consola de SOC (v7)" de
docs/especificacao-fase2.md (V7.6, V7.8 a V7.13, V7.16 e V7.17), com o piloto do Textual.
Os níveis são sintéticos (tests/ui_helpers.py), salvo na última parte, que joga os
níveis 1, 2 e 5 reais com as soluções de referência.

Os módulos novos (`cyberjogo.ui.case`, `cyberjogo.ui.theme`, `cyberjogo.ui.glyphs`,
`cyberjogo.art`, `cyberjogo.events`) são importados dentro dos testes, para que a falta
de um deles faça falhar só os testes que precisam dele.
"""

import ast
import json
import re
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from textual.widgets import Input, Static, TextArea

from cyberjogo import grading, progress
from cyberjogo.ui.app import LessonScreen, MapScreen

from tests import ui_helpers as ui
from tests.ui_helpers import FIXED_NOW, FIXED_STAMP, SIZE, SMALL, UICase

UI_FOLDER = Path(__file__).resolve().parent.parent / "cyberjogo" / "ui"
EVENTS_NAME = "eventos.jsonl"
FIXED_TS = "2026-01-07T10:00:00.000"          # FIXED_NOW com milissegundos (V7.6)
COLOUR_WORDS = ("red", "green", "yellow", "blue", "magenta", "cyan")
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])")
LESSON_NODES = {"done": "●", "available": "◉", "locked": "○"}
BOSS_NODES = {"done": "◆", "open": "◇"}


# --- ajudas -------------------------------------------------------------------------

def case_classes():
    from cyberjogo.ui.case import CaseScreen, ReferenceScreen

    return CaseScreen, ReferenceScreen


def read_events(path: Path) -> list:
    """Eventos do registo, pela ordem do ficheiro (uma linha JSON por evento, V7.6)."""
    if not path.exists():
        return []
    return read_events_from_text(path.read_text(encoding="utf-8"))


def read_events_from_text(text: str) -> list:
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def project(event: dict) -> tuple:
    """Resumo de um evento com os campos que a tabela de V7.6 define para o seu tipo."""
    kind = event["kind"]
    if kind == "screen":
        return ("screen", event.get("name"), event.get("index"))
    if kind == "decision":
        return ("decision", event.get("index"), event.get("correct"))
    if kind == "level_start":
        return ("level_start", event.get("format"), event.get("resumed"))
    if kind == "level_end":
        return ("level_end", event.get("passed"), event.get("score"), event.get("first_try"), event.get("total"))
    if kind == "survey":
        return ("survey", event.get("question"), event.get("value"))
    return (kind,)


def all_static_text(screen) -> str:
    """Texto de todos os Static do ecrã, mostrados ou não."""
    return "\n".join(ui.static_text(widget) for widget in screen.query(Static))


def flat(text: str) -> str:
    """Texto com os espaços em branco reduzidos a um (o painel pode partir linhas)."""
    return " ".join(text.split())


def lines_with(text: str, fragment: str) -> list:
    return [line for line in text.splitlines() if fragment in line]


def string_constants(source: str) -> list:
    """Todos os textos literais de um ficheiro Python (incluindo partes de f-strings)."""
    tree = ast.parse(source)
    return [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def imported_modules(source: str) -> list:
    """Nomes dos módulos importados (os relativos com os pontos à frente)."""
    names = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            names.append(base)
            if not node.module:
                names.extend("." * node.level + alias.name for alias in node.names)
    return names


class BlockingRunner:
    """Substituto de `runner.run_checks` que fica a correr até o teste o libertar (ou cancelar)."""

    def __init__(self, report):
        self.report = report
        self.release = threading.Event()

    def __call__(self, path, exercise, python=None, cancel=None):
        deadline = time.monotonic() + 10
        while not self.release.is_set() and time.monotonic() < deadline:
            if cancel is not None and cancel.is_set():
                break
            time.sleep(0.01)
        return self.report


class V7Case(UICase):
    """Base dos testes v7: registo de eventos, painéis e abertura do CaseScreen."""

    @property
    def events_path(self) -> Path:
        return self.path.parent / EVENTS_NAME

    def events(self) -> list:
        return read_events(self.events_path)

    def level_events(self, level_id: str) -> list:
        return [event for event in self.events() if event.get("level") == level_id]

    def assert_panel(self, widget, title=None) -> None:
        """V7.8: painel com moldura (borda visível) e `border_title` não vazio."""
        self.assertNotIn(widget.styles.border_top[0], ("", "none", "hidden"), widget.id)
        shown = ui.plain(widget.border_title) if widget.border_title is not None else ""
        self.assertTrue(shown.strip(), f"{widget.id} sem border_title")
        if title is not None:
            self.assertIn(title, shown)

    async def open_case(self, pilot):
        CaseScreen, _ = case_classes()
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, CaseScreen)
        return screen

    async def first_question(self, pilot):
        screen = await self.open_case(pilot)
        await ui.pass_guess(pilot, screen)
        self.assertEqual(screen.phase, "question")
        return screen

    async def next_question(self, pilot, screen) -> None:
        await pilot.press("enter")
        await ui.settle(pilot)

    def text(self, screen, selector: str) -> str:
        return ui.widget_text(screen, selector)


# =============================================================================
# 1. GameApp (V7.8)
# =============================================================================

class TestGameAppV7(V7Case):
    def new_app(self, path=None):
        from cyberjogo.ui.app import GameApp

        return GameApp(ui.synthetic_world(), self.state, path or self.path)

    def test_v78_events_path_is_eventos_jsonl_next_to_the_state_file(self):
        self.assertEqual(self.new_app().events_path, self.path.parent / EVENTS_NAME)

    def test_v78_events_path_is_workspace_events_file(self):
        from cyberjogo import workspace

        self.assertEqual(self.new_app().events_path, workspace.events_file(self.path))

    def test_v78_animations_are_on_by_default(self):
        self.assertIs(self.new_app().animations, True)

    def test_v78_survey_is_on_by_default(self):
        self.assertIs(self.new_app().survey_enabled, True)

    def test_v716_test_helpers_turn_animations_and_survey_off(self):
        app = ui.make_app(ui.synthetic_world(), self.state, self.path)
        self.assertIs(app.animations, False)
        self.assertIs(app.survey_enabled, False)

    def test_v78_record_event_writes_one_json_line_with_the_app_clock(self):
        app = ui.make_app(ui.synthetic_world(), self.state, self.path)
        app.record_event("level_leave", "s01-n001")
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0]), {"ts": FIXED_TS, "kind": "level_leave", "level": "s01-n001"})

    def test_v78_record_event_without_level_writes_a_null_level(self):
        app = ui.make_app(ui.synthetic_world(), self.state, self.path)
        app.record_event("app_start")
        self.assertEqual(self.events(), [{"ts": FIXED_TS, "kind": "app_start", "level": None}])

    def test_v78_record_event_keeps_the_fields_and_the_lines_already_there(self):
        first = json.dumps({"ts": "2026-01-06T09:00:00.000", "kind": "app_start", "level": None})
        self.events_path.write_text(first + "\n", encoding="utf-8")
        app = ui.make_app(ui.synthetic_world(), self.state, self.path, now=datetime(2026, 1, 7, 10, 0, 1, 250000))
        app.record_event("decision", "s01-n001", index=2, type="choice", scored=True, correct=False, skipped=False)
        lines = self.events_path.read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], first)
        self.assertEqual(len(lines), 2)
        self.assertEqual(
            json.loads(lines[1]),
            {"ts": "2026-01-07T10:00:01.250", "kind": "decision", "level": "s01-n001", "index": 2,
             "type": "choice", "scored": True, "correct": False, "skipped": False},
        )

    def test_v78_record_event_goes_through_the_events_module(self):
        app = ui.make_app(ui.synthetic_world(), self.state, self.path)
        with mock.patch("cyberjogo.events.append") as append:
            app.record_event("level_leave", "s01-n003")
        append.assert_called_once()
        path, event = append.call_args.args
        self.assertEqual(Path(path), self.events_path)
        self.assertEqual(event, {"ts": FIXED_TS, "kind": "level_leave", "level": "s01-n003"})

    def test_v78_record_event_swallows_an_oserror_from_a_missing_folder(self):
        missing = Path(self.dir.name) / "nao-existe" / "progresso.json"
        app = ui.make_app(ui.synthetic_world(), self.state, missing)
        self.assertIsNone(app.record_event("app_start"))
        self.assertFalse(missing.parent.exists())

    def test_v78_record_event_swallows_an_oserror_from_append(self):
        app = ui.make_app(ui.synthetic_world(), self.state, self.path)
        with mock.patch("cyberjogo.events.append", side_effect=PermissionError("sem permissão")):
            self.assertIsNone(app.record_event("level_leave", "s01-n001"))

    async def test_v78_app_start_is_recorded_when_the_app_mounts(self):
        async with self.start(ui.synthetic_world()) as pilot:
            await ui.settle(pilot)
            events = self.events()
        self.assertEqual([event["kind"] for event in events].count("app_start"), 1)
        self.assertEqual(events[0], {"ts": FIXED_TS, "kind": "app_start", "level": None})

    async def test_v78_game_still_starts_when_the_events_file_cannot_be_written(self):
        with mock.patch("cyberjogo.events.append", side_effect=OSError("disco cheio")):
            async with self.start(ui.synthetic_world()) as pilot:
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                screen = await self.open_highlighted(pilot)
                self.assertIsInstance(screen, LessonScreen)


class TestScreenForAndOpenNext(V7Case):
    def setUp(self):
        super().setUp()
        self.levels = ui.case_world()

    async def test_v78_screen_for_a_case_lesson_is_a_case_screen(self):
        CaseScreen, _ = case_classes()
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen_for(self.levels[0])
            self.assertIsInstance(screen, CaseScreen)
            self.assertEqual(screen.level, self.levels[0])

    async def test_v78_screen_for_a_case_zone_boss_is_a_case_screen(self):
        CaseScreen, _ = case_classes()
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen_for(self.levels[4]), CaseScreen)

    async def test_v78_screen_for_classic_lessons_and_bosses_is_a_lesson_screen(self):
        CaseScreen, _ = case_classes()
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            for level in (self.levels[1], ui.zone_boss(5)):
                with self.subTest(level=level.id, kind=level.kind):
                    screen = self.app.screen_for(level)
                    self.assertIsInstance(screen, LessonScreen)
                    self.assertNotIsInstance(screen, CaseScreen)

    async def test_v78_screen_for_a_world_boss_is_a_world_boss_screen(self):
        from cyberjogo.ui.app import WorldBossScreen

        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen_for(self.levels[9]), WorldBossScreen)

    async def test_v78_open_next_switches_to_the_unlocked_next_level_and_returns_true(self):
        CaseScreen, _ = case_classes()
        ui.pass_lessons(self.state, self.levels[:1])
        async with self.start(self.levels) as pilot:
            await ui.open_level(pilot, self.app, self.levels[0].id)
            self.assertIsInstance(self.app.screen, CaseScreen)
            self.assertIs(self.app.open_next(self.levels[0]), True)
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertNotIsInstance(self.app.screen, CaseScreen)
            self.assertEqual(self.app.screen.level.id, self.levels[1].id)
            await pilot.press("escape")                  # switch_screen: o mapa continua por baixo
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_v78_open_next_opens_a_case_screen_when_the_next_level_is_case(self):
        CaseScreen, _ = case_classes()
        ui.pass_lessons(self.state, self.levels[:4])
        async with self.start(self.levels) as pilot:
            await ui.open_level(pilot, self.app, self.levels[3].id)
            self.assertIs(self.app.open_next(self.levels[3]), True)
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, CaseScreen)
            self.assertEqual(self.app.screen.level.id, self.levels[4].id)

    async def test_v78_open_next_returns_false_and_does_nothing_when_the_next_level_is_locked(self):
        async with self.start(self.levels) as pilot:
            await ui.open_level(pilot, self.app, self.levels[0].id)
            screen = self.app.screen
            self.assertIs(self.app.open_next(self.levels[0]), False)
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)

    async def test_v78_open_next_returns_false_for_the_last_level(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            map_screen = self.app.screen
            self.assertIs(self.app.open_next(self.levels[-1]), False)
            await ui.settle(pilot)
            self.assertIs(self.app.screen, map_screen)


# =============================================================================
# 2. ui/theme.py (V7.8)
# =============================================================================

class TestTheme(unittest.TestCase):
    def test_v78_palette_has_exactly_the_five_keys(self):
        from cyberjogo.ui import theme

        self.assertEqual(set(theme.PALETTE), {"safe", "current", "threat", "frame", "text"})

    def test_v78_palette_values_are_five_distinct_hex_colours(self):
        from cyberjogo.ui import theme

        for name, value in theme.PALETTE.items():
            with self.subTest(name=name):
                self.assertRegex(value, r"^#[0-9a-fA-F]{6}$")
        self.assertEqual(len({value.lower() for value in theme.PALETTE.values()}), 5)

    def test_v78_labels_are_the_portuguese_names(self):
        from cyberjogo.ui import theme

        self.assertEqual(
            theme.LABELS,
            {"safe": "seguro", "current": "atual", "threat": "ameaça", "frame": "moldura", "text": "texto"},
        )

    def test_v78_style_is_a_rich_style_with_the_palette_colour(self):
        from rich.style import Style

        from cyberjogo.ui import theme

        for name, value in theme.PALETTE.items():
            with self.subTest(name=name):
                style = theme.style(name)
                self.assertIsInstance(style, str)
                parsed = Style.parse(style)
                self.assertEqual(parsed.color.triplet.hex.lower(), value.lower())
                self.assertFalse(parsed.bold)

    def test_v78_style_bold_adds_bold(self):
        from rich.style import Style

        from cyberjogo.ui import theme

        parsed = Style.parse(theme.style("threat", bold=True))
        self.assertTrue(parsed.bold)
        self.assertEqual(parsed.color.triplet.hex.lower(), theme.PALETTE["threat"].lower())

    def test_v78_style_raises_key_error_for_an_unknown_name(self):
        from cyberjogo.ui import theme

        for name in ("danger", "", "red"):
            with self.subTest(name=name):
                with self.assertRaises(KeyError):
                    theme.style(name)

    def test_v78_theme_imports_no_other_ui_module(self):
        source = (UI_FOLDER / "theme.py").read_text(encoding="utf-8")
        for name in imported_modules(source):
            with self.subTest(module=name):
                self.assertFalse(name.startswith("cyberjogo.ui"), name)
                self.assertFalse(name.startswith("."), name)
                self.assertNotIn("textual", name)

    def test_v78_case_and_glyphs_have_no_colour_literals(self):
        words = re.compile(r"(?<![a-z])(" + "|".join(COLOUR_WORDS) + r")(?![a-z])", re.IGNORECASE)
        for name in ("case.py", "glyphs.py"):
            with self.subTest(file=name):
                path = UI_FOLDER / name
                self.assertTrue(path.is_file(), f"falta cyberjogo/ui/{name}")
                for text in string_constants(path.read_text(encoding="utf-8")):
                    self.assertIsNone(HEX_COLOUR.search(text), f"{name}: cor literal em {text!r}")
                    self.assertIsNone(words.search(text), f"{name}: nome de cor em {text!r}")


# =============================================================================
# 3. MapScreen (V7.9)
# =============================================================================

class TestMapV7(V7Case):
    def setUp(self):
        super().setUp()
        self.levels = ui.case_world()

    def line(self, screen, option_id: str) -> str:
        return ui.plain(ui.level_options(screen).get_option(option_id).prompt)

    def ticket_widget(self, screen):
        return screen.query_one("#ticket", Static)

    async def highlight(self, pilot, screen, level) -> None:
        options = ui.level_options(screen)
        options.highlighted = options.get_option_index(level.id)
        await ui.settle(pilot)

    async def test_v79_fresh_state_nodes_start_each_level_line(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            expected = {0: LESSON_NODES["available"], 1: LESSON_NODES["locked"], 2: LESSON_NODES["locked"],
                        4: BOSS_NODES["open"], 5: LESSON_NODES["locked"], 9: BOSS_NODES["open"]}
            for position, node in expected.items():
                with self.subTest(level=self.levels[position].id):
                    self.assertTrue(self.line(screen, self.levels[position].id).startswith(node + " "),
                                    self.line(screen, self.levels[position].id))

    async def test_v79_done_lessons_and_bosses_have_the_filled_nodes(self):
        ui.pass_levels(self.state, self.levels[:5])
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            for position, node in ((0, "●"), (3, "●"), (4, "◆"), (5, "◉"), (6, "○"), (9, "◇")):
                with self.subTest(level=self.levels[position].id):
                    self.assertTrue(self.line(screen, self.levels[position].id).startswith(node + " "),
                                    self.line(screen, self.levels[position].id))

    async def test_v79_done_world_boss_has_the_filled_boss_node(self):
        ui.pass_levels(self.state, self.levels)
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            self.assertTrue(self.line(self.app.screen, self.levels[9].id).startswith("◆ "))

    async def test_v79_old_state_symbols_number_title_and_kind_stay_on_the_line(self):
        ui.pass_levels(self.state, self.levels[:5])
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            lesson, boss = self.line(screen, self.levels[0].id), self.line(screen, self.levels[4].id)
            available, locked = self.line(screen, self.levels[5].id), self.line(screen, self.levels[6].id)
        self.assertIn("★", lesson)
        self.assertIn(self.levels[0].title, lesson)
        self.assertIn("Lição", lesson)
        self.assertIn("1", lesson)
        self.assertIn("✔", boss)
        self.assertIn("Boss", boss)
        self.assertIn(self.levels[4].title, boss)
        self.assertIn("▶", available)
        self.assertIn("–", locked)

    async def test_v79_ticket_is_a_framed_static_with_the_same_text_as_the_attribute(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            widget = self.ticket_widget(screen)
            self.assert_panel(widget)
            self.assertIsInstance(screen.ticket, str)
            self.assertEqual(ui.static_text(widget), screen.ticket)

    async def test_v79_ticket_of_a_case_lesson_has_number_kind_minutes_and_hook(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            ticket = self.app.screen.ticket
        self.assertIn("PEDIDO #001", ticket)
        self.assertIn("Lição", ticket)
        self.assertIn("cerca de 8 min", ticket)
        self.assertIn(ui.CASE_HOOK, flat(ticket))
        self.assertNotIn("Bloqueado", ticket)

    async def test_v79_ticket_of_a_locked_case_boss_says_boss_and_locked(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            await self.highlight(pilot, screen, self.levels[4])
            ticket = screen.ticket
            shown = ui.static_text(self.ticket_widget(screen))
        self.assertEqual(shown, ticket)
        self.assertIn("PEDIDO #005", ticket)
        self.assertIn("Boss", ticket)
        self.assertIn("cerca de 30 min", ticket)
        self.assertIn(ui.CASE_HOOK, flat(ticket))
        self.assertIn("Bloqueado", ticket)

    async def test_v79_ticket_of_a_classic_level_with_minutes(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            await self.highlight(pilot, screen, self.levels[1])
            ticket = screen.ticket
        self.assertIn(self.levels[1].title, ticket)
        self.assertIn("2", ticket)
        self.assertIn("Lição", ticket)
        self.assertIn("cerca de 7 min", ticket)
        self.assertIn("Bloqueado", ticket)
        self.assertNotIn("PEDIDO", ticket)

    async def test_v79_ticket_of_a_classic_level_without_minutes_has_no_duration(self):
        ui.pass_lessons(self.state, self.levels[:2])
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(ui.highlighted_id(screen), self.levels[2].id)
            ticket = screen.ticket
        self.assertIn(self.levels[2].title, ticket)
        self.assertIn("Lição", ticket)
        self.assertNotIn("cerca de", ticket)
        self.assertNotIn("PEDIDO", ticket)
        self.assertNotIn("Bloqueado", ticket)

    async def test_v79_ticket_follows_the_highlight(self):
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertIn("PEDIDO #001", screen.ticket)
            await pilot.press("down")
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.levels[1].id)
            self.assertIn(self.levels[1].title, screen.ticket)
            self.assertNotIn("PEDIDO", screen.ticket)
            self.assertEqual(ui.static_text(self.ticket_widget(screen)), screen.ticket)
            for _ in range(3):
                await pilot.press("down")
                await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.levels[4].id)
            self.assertIn("PEDIDO #005", screen.ticket)
            self.assertEqual(ui.static_text(self.ticket_widget(screen)), screen.ticket)
            await pilot.press("up")
            await ui.settle(pilot)
            self.assertIn(self.levels[3].title, screen.ticket)

    async def test_v79_enter_opens_a_case_screen_for_a_case_level(self):
        CaseScreen, _ = case_classes()
        async with self.start(self.levels) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, CaseScreen)
            self.assertEqual(screen.level.id, self.levels[0].id)

    async def test_v79_enter_opens_a_plain_lesson_screen_for_a_classic_level(self):
        CaseScreen, _ = case_classes()
        ui.pass_lessons(self.state, self.levels[:1])
        async with self.start(self.levels) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.level.id, self.levels[1].id)
            self.assertIsInstance(screen, LessonScreen)
            self.assertNotIsInstance(screen, CaseScreen)


class TestMapV7Fits(V7Case):
    """V7.9: a 80x24, com um estado novo, `#ticket` e `#levels` cabem os dois."""

    async def assert_fits(self, levels) -> None:
        async with self.build(levels).run_test(size=SMALL) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            ticket = screen.query_one("#ticket", Static)
            options = ui.level_options(screen)
            self.assertTrue(ui.is_on_screen(screen, ticket), ticket.region)
            self.assertTrue(ui.is_on_screen(screen, options), options.region)
            self.assertGreaterEqual(options.scrollable_content_region.height, 5)
            self.assertLessEqual(ticket.region.height, 7)

    async def test_v79_ticket_and_levels_fit_at_80x24_in_the_synthetic_world(self):
        await self.assert_fits(ui.case_world())

    async def test_v79_ticket_and_levels_fit_at_80x24_in_the_real_world(self):
        await self.assert_fits(ui.real_world(1))


# =============================================================================
# 4. LessonScreen do formato antigo: registo e perguntas finais (V7.10)
# =============================================================================

class TestClassicLessonEvents(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1)                      # um cartão; truefalse 1 (Verdadeiro) e 2 (Falso)
        self.build([self.level, ui.lesson(2)])

    async def test_v710_classic_lesson_writes_the_events_in_order(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await ui.answer_current(pilot, screen)                    # 0 certo
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen, correctly=False)   # 1 errado
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)                    # 1 certo
            await self.next_question(pilot, screen)
            self.assertEqual(screen.phase, "done")
        events = self.events()
        self.assertEqual(events[0]["kind"], "app_start")
        lesson_events = events[1:]
        self.assertTrue(all(event["level"] == self.level.id for event in lesson_events), lesson_events)
        self.assertEqual(
            [project(event) for event in lesson_events],
            [("level_start", "classic", False),
             ("screen", "card", 0),
             ("screen", "question", 0), ("decision", 0, True), ("screen", "feedback", 0),
             ("screen", "question", 1), ("decision", 1, False), ("screen", "feedback", 1),
             ("screen", "question", 1), ("decision", 1, True), ("screen", "feedback", 1),
             ("level_end", False, 0.5, 1, 2),
             ("screen", "result", None)],
        )
        for event in lesson_events:
            self.assertEqual(event["ts"], FIXED_TS)
            if event["kind"] == "decision":
                self.assertEqual(event["type"], "truefalse")
                self.assertIs(event["scored"], True)
                self.assertIs(event["skipped"], False)

    async def test_v710_escape_in_a_question_writes_level_leave(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await pilot.press("escape")
            await ui.settle(pilot)
        kinds = [event["kind"] for event in self.level_events(self.level.id)]
        self.assertEqual(kinds[-1], "level_leave")
        self.assertNotIn("level_end", kinds)

    async def test_v710_escape_on_a_card_and_on_a_feedback_write_level_leave(self):
        async with self.app.run_test(size=self.size) as pilot:
            await self.open_highlighted(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await ui.answer_current(pilot, screen)
            await pilot.press("escape")
            await ui.settle(pilot)
        kinds = [event["kind"] for event in self.level_events(self.level.id)]
        self.assertEqual(kinds.count("level_leave"), 2)
        self.assertEqual(kinds[-1], "level_leave")

    async def test_v710_escape_on_the_result_writes_no_level_leave(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.play(pilot, screen)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        kinds = [event["kind"] for event in self.level_events(self.level.id)]
        self.assertNotIn("level_leave", kinds)
        self.assertEqual(kinds.count("level_end"), 1)

    async def test_v710_resumed_lesson_starts_with_resumed_true_and_no_card(self):
        progress.save_session(self.state, self.level.id, [1], [0], FIXED_NOW)
        async with self.app.run_test(size=self.size) as pilot:
            await self.open_highlighted(pilot)
        events = self.level_events(self.level.id)
        self.assertEqual(project(events[0]), ("level_start", "classic", True))
        self.assertEqual(project(events[1]), ("screen", "question", 1))

    async def test_v710_failed_mission_check_is_no_decision_and_a_solved_one_is(self):
        level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(2)])
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await ui.paste_text(pilot, screen, ui.WRONG_PASTE)
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual([e for e in self.level_events(level.id) if e["kind"] == "decision"], [])
            await ui.answer_current(pilot, screen)
        decisions = [e for e in self.level_events(level.id) if e["kind"] == "decision"]
        self.assertEqual(len(decisions), 1)
        self.assertEqual((decisions[0]["index"], decisions[0]["type"], decisions[0]["correct"],
                          decisions[0]["skipped"]), (0, "mission", True, False))

    async def test_v710_skipped_practical_exercise_is_a_skipped_decision(self):
        level = ui.lesson(1, [ui.code(), ui.truefalse(2)])
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await pilot.press("f8")
            await ui.wait_until(pilot, lambda: screen.phase == "feedback")
        decisions = [e for e in self.level_events(level.id) if e["kind"] == "decision"]
        self.assertEqual(len(decisions), 1)
        self.assertEqual((decisions[0]["index"], decisions[0]["type"], decisions[0]["skipped"],
                          decisions[0]["correct"], decisions[0]["scored"]), (0, "code", True, False, True))


class TestClassicSurvey(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1)
        self.build([self.level, ui.lesson(2)], survey=True)

    async def play_to_survey(self, pilot):
        screen = await self.open_highlighted(pilot)
        await ui.play(pilot, screen)
        self.assertEqual(screen.phase, "survey")
        return screen

    async def test_v710_survey_comes_after_the_result_is_recorded_and_saved(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_to_survey(pilot)
            self.assertEqual(screen.survey_index, 0)
            self.assertEqual(screen.survey_answers, {})
            self.assertIsNotNone(screen.outcome)
            saved = self.saved()
            self.assertIn(self.level.id, saved["levels"])
            self.assertIsNone(saved["session"])
            self.assertEqual(saved, self.state)

    async def test_v710_survey_shows_the_first_question_and_the_scale(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_to_survey(pilot)
            shown = ui.screen_text(screen)
        self.assertIn("Queria continuar?", shown)
        self.assertIn("nada", shown)
        self.assertIn("muito", shown)

    async def test_v710_keys_one_to_five_answer_and_enter_skips(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_to_survey(pilot)
            file_before = self.path.read_text(encoding="utf-8")
            state_before = json.loads(json.dumps(self.state))
            await pilot.press("4")
            await ui.settle(pilot)
            self.assertEqual(screen.survey_answers, {"continuar": 4})
            self.assertEqual(screen.survey_index, 1)
            self.assertEqual(screen.phase, "survey")
            self.assertIn("Esforço?", ui.screen_text(screen))
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.survey_index, 2)
            self.assertEqual(screen.survey_answers, {"continuar": 4})
            self.assertIn("Aprendi algo?", ui.screen_text(screen))
            await pilot.press("5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.survey_answers, {"continuar": 4, "aprendi": 5})
            self.assertEqual(self.path.read_text(encoding="utf-8"), file_before)
            self.assertEqual(self.state, state_before)
        events = self.level_events(self.level.id)
        self.assertEqual([project(e) for e in events if e["kind"] == "survey"],
                         [("survey", "continuar", 4), ("survey", "aprendi", 5)])
        self.assertEqual([project(e) for e in events if e["kind"] == "screen" and e["name"] == "survey"],
                         [("screen", "survey", 0), ("screen", "survey", 1), ("screen", "survey", 2)])

    async def test_v710_key_one_is_accepted_as_an_answer(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_to_survey(pilot)
            await pilot.press("1")
            await ui.settle(pilot)
            self.assertEqual(screen.survey_answers, {"continuar": 1})

    async def test_v710_escape_in_the_survey_returns_to_the_map_with_the_result_saved(self):
        async with self.app.run_test(size=self.size) as pilot:
            await self.play_to_survey(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertTrue(progress.is_passed(self.saved(), self.level.id))
        kinds = [event["kind"] for event in self.level_events(self.level.id)]
        self.assertNotIn("level_leave", kinds)
        self.assertNotIn("survey", kinds)

    async def test_v710_enter_on_the_classic_result_returns_to_the_map(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_to_survey(pilot)
            for _ in range(3):
                await pilot.press("enter")
                await ui.settle(pilot)
            self.assertEqual(screen.phase, "done")
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)


class TestClassicWithoutSurvey(V7Case):
    async def test_v710_without_survey_the_last_feedback_leads_to_the_result(self):
        level = ui.lesson(1)
        self.build([level, ui.lesson(2)], survey=False)
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        kinds = [event["kind"] for event in self.level_events(level.id)]
        self.assertNotIn("survey", kinds)
        self.assertNotIn(("screen", "survey"), [(e["kind"], e.get("name")) for e in self.level_events(level.id)])


# =============================================================================
# 5. CaseScreen (V7.11)
# =============================================================================

class TestCaseScreenModule(unittest.TestCase):
    def test_v711_case_screen_is_a_lesson_screen(self):
        CaseScreen, _ = case_classes()
        self.assertTrue(issubclass(CaseScreen, LessonScreen))

    def test_v711_case_module_does_not_import_the_app_module(self):
        source = (UI_FOLDER / "case.py").read_text(encoding="utf-8")
        for name in imported_modules(source):
            with self.subTest(module=name):
                self.assertNotIn(name, ("cyberjogo.ui.app", ".app", "..ui.app"))

    def test_v711_flash_seconds_is_at_most_three_tenths(self):
        from cyberjogo.ui.case import FLASH_SECONDS

        self.assertGreater(FLASH_SECONDS, 0)
        self.assertLessEqual(FLASH_SECONDS, 0.3)


class TestCaseOpening(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_choice(1), ui.case_truefalse(2), ui.case_short()))
        self.build([self.level, ui.lesson(2)])

    async def test_v711_fresh_open_is_the_guess_with_hook_and_prompt(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.phase, "guess")
            self.assertIs(screen.guess_done, False)
            self.assertIsNone(screen.guess_choice)
            self.assertIn(ui.CASE_HOOK, flat(self.text(screen, "#body")))
            self.assertIn(ui.GUESS_PROMPT, flat(self.text(screen, "#title")))

    async def test_v711_guess_options_are_numbered_in_file_order(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            choices = self.text(screen, "#choices")
            self.assertTrue(screen.query_one("#choices", Static).display)
        positions = [choices.index(option) for option in ui.GUESS_OPTIONS]
        self.assertEqual(positions, sorted(positions))
        for number, option in enumerate(ui.GUESS_OPTIONS, start=1):
            with self.subTest(option=option):
                line = lines_with(choices, option)
                self.assertEqual(len(line), 1, choices)
                self.assertIn(str(number), line[0])

    async def test_v711_options_widget_is_never_shown(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            for widget in screen.query("#options"):
                self.assertFalse(widget.display)
            await ui.pass_guess(pilot, screen)
            for widget in screen.query("#options"):
                self.assertFalse(widget.display)

    async def test_v711_lesson_has_a_hidden_encounter_and_a_framed_scroll_with_the_title(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertFalse(screen.query_one("#encounter", Static).display)
            self.assert_panel(ui.scroll_area(screen), self.level.title)

    async def test_v711_progress_counts_the_guess_as_one_step(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.progress_total, len(self.level.exercises) + 1)
            self.assertEqual(screen.progress_done, 0)
            await ui.answer_guess(pilot, screen, 1)
            self.assertEqual(screen.progress_done, 1)

    async def test_v711_one_digit_answers_the_guess_with_consequence_teach_and_diagram(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await pilot.press("2")
            await pilot.pause()
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.guess_choice, 1)
            self.assertIs(screen.guess_done, True)
            feedback = flat(ui.feedback_text(screen))
            art_text = self.text(screen, "#art")
            choices = self.text(screen, "#choices")
            self.assertTrue(screen.query_one("#choices", Static).display)
            self.assertEqual(tuple(screen.choice_marks), ("", "chosen", ""))
        self.assertIn(flat(ui.GUESS_CONSEQUENCES[1]), feedback)
        self.assertIn(flat(ui.GUESS_TEACH), feedback)
        self.assertNotIn(flat(ui.GUESS_CONSEQUENCES[0]), feedback)
        for line in art.diagram_lines(ui.boxes_diagram()):
            self.assertIn(line.rstrip(), art_text)
        for option in ui.GUESS_OPTIONS:
            self.assertIn(option, choices)

    async def test_v711_guess_changes_neither_queue_nor_missed_and_saves_nothing(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.answer_guess(pilot, screen, 0)
            self.assertEqual(screen.queue, [0, 1, 2])
            self.assertEqual(screen.missed, set())
            self.assertIsNone(self.state["session"])
            self.assertEqual(self.state["levels"], {})
            self.assertFalse(self.path.exists())

    async def test_v711_guess_writes_one_unscored_decision(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.answer_guess(pilot, screen, 1)
        decisions = [e for e in self.level_events(self.level.id) if e["kind"] == "decision"]
        self.assertEqual(len(decisions), 1)
        decision = decisions[0]
        self.assertEqual((decision["index"], decision["type"], decision["scored"], decision["skipped"]),
                         (-1, "guess", False, False))
        self.assertIsNone(decision["correct"])
        self.assertIn("option", decision)
        self.assertIsInstance(decision["option"], int)
        self.assertNotIsInstance(decision["option"], bool)

    async def test_v711_enter_after_the_guess_shows_the_first_question(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.answer_guess(pilot, screen, 0)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue[0], 0)
            self.assertIn(self.level.exercises[0].prompt, flat(self.text(screen, "#title")))

    async def test_v711_digit_without_a_guess_option_and_enter_do_not_answer_the_guess(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            for key in ("4", "9", "0", "enter", "down"):
                with self.subTest(key=key):
                    await pilot.press(key)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "guess")
                    self.assertIs(screen.guess_done, False)

    async def test_v711_guess_without_diagram_leaves_art_empty(self):
        level = ui.case_lesson(1, guess=ui.case_guess(diagram=False))
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.answer_guess(pilot, screen, 0)
            art = screen.query_one("#art", Static)
            self.assertFalse(art.display and ui.static_text(art).strip())

    async def test_v711_fresh_open_status_does_not_say_resuming(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.pass_guess(pilot, screen)
            self.assertNotIn("A retomar", self.text(screen, "#status"))


class TestCaseResume(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_truefalse(1), ui.case_truefalse(2), ui.case_truefalse(3)))
        progress.save_session(self.state, self.level.id, [1, 2], [0], FIXED_NOW)
        self.build([self.level, ui.lesson(2)])

    async def test_v711_resume_skips_the_guess(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertIs(screen.guess_done, True)
            self.assertEqual(screen.queue, [1, 2])
            self.assertEqual(screen.missed, {0})
            self.assertEqual(screen.progress_done, 1 + 3 - 2)

    async def test_v711_first_question_of_a_resumed_session_says_resuming_only_once(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertIn("A retomar", self.text(screen, "#status"))
            await ui.answer_current(pilot, screen)
            await self.next_question(pilot, screen)
            self.assertEqual(screen.phase, "question")
            self.assertNotIn("A retomar", self.text(screen, "#status"))

    async def test_v711_resume_writes_level_start_with_resumed_true(self):
        async with self.app.run_test(size=self.size) as pilot:
            await self.open_case(pilot)
        events = self.level_events(self.level.id)
        self.assertEqual(project(events[0]), ("level_start", "case", True))
        self.assertNotIn(("screen", "guess", None), [project(e) for e in events])


class TestCaseChoice(V7Case):
    animations = False

    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_choice(1), ui.case_truefalse(2, True),
                                                  ui.case_truefalse(3, False)))
        self.build([self.level, ui.lesson(2)], animations=self.animations)

    async def test_v711_choice_shows_prompt_evidence_and_numbered_options(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            self.assertIn(self.level.exercises[0].prompt, flat(self.text(screen, "#title")))
            evidence = screen.query_one("#evidence", Static)
            self.assertTrue(evidence.display)
            for line in ui.EVIDENCE_TEXT.splitlines():
                self.assertIn(line, ui.static_text(evidence))
            self.assert_panel(evidence)
            self.assertEqual(sorted(screen.shown_options), [0, 1, 2])
            choices = self.text(screen, "#choices")
            texts = ui.shown_option_texts(screen)
        self.assertEqual([choices.index(text) for text in texts], sorted(choices.index(text) for text in texts))
        for number, text in enumerate(texts, start=1):
            self.assertIn(str(number), ui.choice_line_from(choices, text))

    async def test_v711_right_choice_with_one_key(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            position = ui.option_position(screen, correctly=True)
            await ui.press_option(pilot, screen, position)
            # Na mesma tecla, sem esperar por animações:
            self.assertEqual(screen.phase, "feedback")
            feedback = flat(ui.feedback_text(screen))
            marks = tuple(screen.choice_marks)
            self.assertEqual(screen.queue, [1, 2])
            self.assertEqual(screen.missed, set())
            await ui.settle(pilot)
            art_text = self.text(screen, "#art")
            self.assertEqual(self.saved()["session"]["queue"], [1, 2])
        self.assertIn("Certo", feedback)
        self.assertIn("EXPLICACAO-ESCOLHA-1", feedback)
        self.assertIn("ENSINO-ESCOLHA-1", feedback)
        self.assertEqual(marks, tuple("right" if p == position else "" for p in range(3)))
        for line in art.diagram_lines(ui.chain_diagram()):
            self.assertIn(line.rstrip(), art_text)

    async def test_v711_right_choice_marks_the_chosen_line_and_keeps_every_option(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            texts = ui.shown_option_texts(screen)
            position = ui.option_position(screen, correctly=True)
            await ui.press_option(pilot, screen, position)
            await ui.settle(pilot)
            self.assertTrue(screen.query_one("#choices", Static).display)
            choices = self.text(screen, "#choices")
        for p, text in enumerate(texts):
            line = ui.choice_line_from(choices, text)
            if p == position:
                self.assertIn("✔", line)
            else:
                self.assertNotIn("✔", line)
                self.assertNotIn("✘", line)

    async def test_v711_wrong_choice_marks_chosen_wrong_and_the_right_one_correct(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            texts = ui.shown_option_texts(screen)
            right = ui.option_position(screen, correctly=True)
            wrong = ui.option_position(screen, correctly=False)
            await ui.press_option(pilot, screen, wrong)
            self.assertEqual(screen.phase, "feedback")
            marks = tuple(screen.choice_marks)
            feedback = flat(ui.feedback_text(screen))
            self.assertEqual(screen.queue, [1, 2, 0])
            self.assertEqual(screen.missed, {0})
            await ui.settle(pilot)
            choices = self.text(screen, "#choices")
        other = ({0, 1, 2} - {right, wrong}).pop()
        self.assertEqual(marks[wrong], "wrong")
        self.assertEqual(marks[right], "correct")
        self.assertEqual(marks[other], "")
        self.assertIn("Errado", feedback)
        self.assertIn("EXPLICACAO-ESCOLHA-1", feedback)
        self.assertIn("ENSINO-ESCOLHA-1", feedback)
        self.assertIn("✘", ui.choice_line_from(choices, texts[wrong]))
        self.assertIn("✔", ui.choice_line_from(choices, texts[right]))
        self.assertNotIn("✔", ui.choice_line_from(choices, texts[other]))
        self.assertNotIn("✘", ui.choice_line_from(choices, texts[other]))
        for text in texts:
            self.assertIn(text, choices)

    async def test_v711_digits_without_an_option_are_ignored(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            for key in ("4", "9", "0"):
                with self.subTest(key=key):
                    await pilot.press(key)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(screen.queue, [0, 1, 2])
                    self.assertEqual(screen.missed, set())
            self.assertFalse(self.path.exists())

    async def test_v711_arrows_and_enter_do_not_answer(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            for key in ("down", "enter", "down", "down", "enter", "up", "enter"):
                await pilot.press(key)
                await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1, 2])
            self.assertFalse(self.path.exists())

    async def truefalse_screen(self, pilot):
        screen = await self.first_question(pilot)
        await ui.answer_current(pilot, screen)
        await self.next_question(pilot, screen)
        self.assertEqual(ui.current_exercise(screen).type, "truefalse")
        return screen

    async def test_v711_truefalse_lists_verdadeiro_then_falso(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.truefalse_screen(pilot)
            choices = self.text(screen, "#choices")
        self.assertLess(choices.index("Verdadeiro"), choices.index("Falso"))
        self.assertIn("1", ui.choice_line_from(choices, "Verdadeiro"))
        self.assertIn("2", ui.choice_line_from(choices, "Falso"))

    async def test_v711_truefalse_v_and_one_answer_true(self):
        for key in ("v", "1"):
            with self.subTest(key=key):
                self.fresh([self.level, ui.lesson(2)])
                self.app.animations = self.animations
                async with self.app.run_test(size=self.size) as pilot:
                    screen = await self.truefalse_screen(pilot)          # exercício 1: Verdadeiro
                    await pilot.press(key)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(tuple(screen.choice_marks), ("right", ""))
                    self.assertIn("Certo", ui.feedback_text(screen))
                    self.assertIn("ENSINO-VF-2", flat(ui.feedback_text(screen)))

    async def test_v711_truefalse_f_and_two_answer_false(self):
        for key in ("f", "2"):
            with self.subTest(key=key):
                self.fresh([self.level, ui.lesson(2)])
                self.app.animations = self.animations
                async with self.app.run_test(size=self.size) as pilot:
                    screen = await self.truefalse_screen(pilot)          # exercício 1: Verdadeiro
                    await pilot.press(key)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(tuple(screen.choice_marks), ("correct", "wrong"))
                    self.assertIn("Errado", ui.feedback_text(screen))
                    self.assertEqual(screen.missed, {1})
                    await ui.settle(pilot)
                    choices = self.text(screen, "#choices")
                    self.assertIn("✘", ui.choice_line_from(choices, "Falso"))
                    self.assertIn("✔", ui.choice_line_from(choices, "Verdadeiro"))

    async def test_v711_truefalse_three_is_ignored(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.truefalse_screen(pilot)
            await pilot.press("3")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")

    async def test_v711_status_is_right_as_soon_as_the_key_is_handled(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.press_option(pilot, screen, ui.option_position(screen, correctly=True))
            status = self.text(screen, "#status")
            done, total = screen.progress_done, screen.progress_total
            self.assertEqual((done, total), (2, 4))
            self.assertIn(f"{done}/{total}", status)
            self.assertIn(art.progress_bar(done, total, 20), status)
            self.assertIn("Seguidas 1", status)
            await pilot.pause(0.5)                          # depois de qualquer animação, o texto mantém-se
            self.assertEqual(screen.phase, "feedback")
            self.assertIn("Certo", ui.feedback_text(screen))


class TestCaseChoiceAnimated(TestCaseChoice):
    """V7.11: o comportamento testado é igual com as animações ligadas."""

    animations = True


class TestCaseStatus(V7Case):
    def setUp(self):
        super().setUp()
        self.before = ui.lesson(1)
        self.level = ui.case_lesson(2, exercises=tuple(ui.case_truefalse(n, True) for n in range(1, 5)))
        ui.pass_lessons(self.state, [self.before])                     # 20 XP
        self.build([self.before, self.level, ui.lesson(3)])

    def assert_status(self, screen, done: int, streak: int) -> None:
        from cyberjogo import art

        status = self.text(screen, "#status")
        total = len(self.level.exercises) + 1
        self.assertEqual(screen.progress_total, total)
        self.assertEqual(screen.progress_done, done)
        self.assertEqual(screen.streak, streak)
        self.assertIn("PEDIDO #002", status)
        self.assertIn(art.progress_bar(done, total, 20), status)
        self.assertIn(f"{done}/{total}", status)
        self.assertIn(f"XP {self.state['xp']}", status)
        self.assertIn(f"Seguidas {streak}", status)

    async def test_v711_status_on_the_guess_and_after_it(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertIn("XP 20", self.text(screen, "#status"))
            self.assert_status(screen, done=0, streak=0)
            await ui.answer_guess(pilot, screen, 0)
            self.assert_status(screen, done=1, streak=0)

    async def test_v711_streak_counts_first_try_answers_and_ignores_missed_ones(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)                     # 0 certo
            self.assert_status(screen, done=2, streak=1)
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen, correctly=False)    # 1 errado: volta ao fim
            self.assert_status(screen, done=2, streak=0)
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)                     # 2 certo
            self.assert_status(screen, done=3, streak=1)
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)                     # 3 certo
            self.assert_status(screen, done=4, streak=2)
            await self.next_question(pilot, screen)
            self.assertEqual(screen.queue, [1])
            await ui.answer_current(pilot, screen)                     # 1 certo, mas já estava em missed
            self.assert_status(screen, done=5, streak=2)

    async def test_v711_a_skip_resets_the_streak(self):
        level = ui.case_lesson(2, exercises=(ui.case_truefalse(1), ui.case_code()))
        self.build([self.before, level, ui.lesson(3)])
        self.level = level
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.streak, 1)
            await self.next_question(pilot, screen)
            await pilot.press("f8")
            await ui.wait_until(pilot, lambda: screen.phase == "feedback")
            self.assert_status(screen, done=2, streak=0)

    async def test_v711_streak_starts_at_zero_when_resuming(self):
        progress.save_session(self.state, self.level.id, [2, 3], [], FIXED_NOW)
        self.build([self.before, self.level, ui.lesson(3)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assert_status(screen, done=3, streak=0)


class TestCaseShortAndOrder(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_short(), ui.case_order()))
        self.build([self.level, ui.lesson(2)])

    async def order_question(self, pilot):
        screen = await self.first_question(pilot)
        await ui.answer_current(pilot, screen)
        await self.next_question(pilot, screen)
        self.assertEqual(ui.current_exercise(screen).type, "order")
        return screen

    async def test_v711_right_short_answer_shows_explanation_teach_and_diagram(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.type_answer(pilot, screen, ui.CASE_SHORT_ANSWER)
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            feedback = flat(ui.feedback_text(screen))
            art_text = self.text(screen, "#art")
        self.assertIn("EXPLICACAO-CURTA", feedback)
        self.assertIn("ENSINO-CURTA", feedback)
        for line in art.diagram_lines(ui.bars_diagram()):
            self.assertIn(line.rstrip(), art_text)

    async def test_v711_wrong_short_answer_shows_the_given_and_the_right_answer(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.type_answer(pilot, screen, "resposta trocada")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            feedback = flat(ui.feedback_text(screen))
            self.assertEqual(screen.queue, [1, 0])
            self.assertEqual(screen.missed, {0})
        self.assertIn("resposta trocada", feedback)
        self.assertIn(ui.CASE_SHORT_ANSWER, feedback)
        self.assertIn("ENSINO-CURTA", feedback)

    async def test_v711_order_feedback_draws_the_chain(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.order_question(pilot)
            await ui.answer_current(pilot, screen)
            await ui.settle(pilot)
            feedback = flat(ui.feedback_text(screen))
            art_text = self.text(screen, "#art")
        self.assertIn("EXPLICACAO-ORDEM", feedback)
        self.assertIn("ENSINO-ORDEM", feedback)
        for line in art.chain_lines(("PASSO-UM", "PASSO-DOIS", "PASSO-TRES")):
            self.assertIn(line, art_text)

    async def test_v711_wrong_order_shows_the_given_order_and_the_right_one(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.order_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await ui.settle(pilot)
            feedback = flat(ui.feedback_text(screen))
            self.assertEqual(screen.missed, {1})
        self.assertIn("PASSO-TRES", feedback)
        self.assertLess(feedback.index("PASSO-TRES"), feedback.index("PASSO-UM"))   # a ordem dada vem primeiro
        self.assertIn("ENSINO-ORDEM", feedback)


class TestCaseShell(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_shell(), ui.case_truefalse(2)))
        self.build([self.level, ui.lesson(2)])

    def evidence(self, screen):
        return screen.query_one("#evidence", Static)

    async def test_v711_shell_evidence_is_the_simulated_terminal(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            widget = self.evidence(screen)
            self.assertTrue(widget.display)
            self.assert_panel(widget, "simulado")
            text = ui.static_text(widget)
            self.assertIn("ENUNCIADO-SHELL", flat(self.text(screen, "#title")))
        lines = [line.rstrip() for line in text.splitlines() if line.strip()]
        self.assertIn(f"{ui.SHELL_HOST} {ui.SHELL_INPUT}", lines)
        for line in ui.SHELL_OUTPUT.splitlines():
            self.assertIn(line.rstrip(), lines)
        command_at = lines.index(f"{ui.SHELL_HOST} {ui.SHELL_INPUT}")
        self.assertLess(command_at, lines.index(ui.SHELL_OUTPUT.splitlines()[0].rstrip()))
        self.assertTrue(lines[-1].startswith(ui.SHELL_HOST), lines[-1])
        self.assertNotIn(ui.SHELL_INPUT, lines[-1])
        self.assertNotIn(ui.SHELL_RESULT, text)

    async def test_v711_right_shell_answer(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.type_answer(pilot, screen, ui.SHELL_ANSWER)
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            feedback = flat(ui.feedback_text(screen))
            evidence = ui.static_text(self.evidence(screen))
            self.assertEqual(screen.queue, [1])
            self.assertEqual(screen.missed, set())
        self.assertIn("Certo", feedback)
        self.assertIn("EXPLICACAO-SHELL", feedback)
        self.assertIn("ENSINO-SHELL", feedback)
        self.assertIn(ui.SHELL_RESULT, evidence)

    async def test_v711_wrong_shell_answer_goes_back_and_shows_the_right_answer(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.type_answer(pilot, screen, "Escritorio")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            feedback = flat(ui.feedback_text(screen))
            evidence = ui.static_text(self.evidence(screen))
            self.assertEqual(screen.queue, [1, 0])
            self.assertEqual(screen.missed, {0})
            self.assertEqual(self.saved()["session"]["missed"], [0])
        self.assertIn("Errado", feedback)
        self.assertIn(ui.SHELL_ANSWER, feedback)
        self.assertIn("EXPLICACAO-SHELL", feedback)
        self.assertNotIn(ui.SHELL_RESULT, evidence)

    async def test_v711_empty_shell_answer_does_nothing(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            for text in ("", "   "):
                with self.subTest(text=repr(text)):
                    await ui.type_answer(pilot, screen, text)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(screen.queue, [0, 1])
                    self.assertEqual(screen.missed, set())
            self.assertFalse(self.path.exists())

    async def test_v711_shell_answer_by_pattern(self):
        exercise = ui.case_shell(expect="command", answers=("ip link",), patterns=(r"\bip\s+link\b",))
        level = ui.case_lesson(1, exercises=(exercise, ui.case_truefalse(2)))
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.type_answer(pilot, screen, "ip   link show")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())

    async def test_v711_f2_f5_and_f8_do_nothing_in_a_shell(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            before = (screen.phase, list(screen.queue), set(screen.missed), ui.feedback_text(screen))
            for key in ("f2", "f5", "f8"):
                with self.subTest(key=key):
                    await pilot.press(key)
                    await ui.settle(pilot)
                    self.assertEqual(
                        (screen.phase, list(screen.queue), set(screen.missed), ui.feedback_text(screen)), before)
            self.assertFalse(self.path.exists())

    async def test_v711_command_shell_is_answered_with_the_command_and_the_level_is_passed(self):
        # Um `shell` com expect = "command" responde-se com o comando (answers[0]); as ajudas
        # (ui.play) têm de o saber jogar, porque o nível 2 real passa a ter um.
        level = ui.case_lesson(1, exercises=(ui.case_shell(), ui.case_shell("command", answers=(ui.SHELL_INPUT,)),
                                             ui.case_truefalse(3)))
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.missed, set())


class TestCaseCodeChecks(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_code(), ui.case_truefalse(2)))
        self.build([self.level, ui.lesson(2)])

    def check_line(self, screen, name: str) -> str:
        lines = lines_with(self.text(screen, "#checks"), name)
        self.assertEqual(len(lines), 1, self.text(screen, "#checks"))
        return lines[0]

    async def test_v711_checks_are_listed_with_a_dot_before_any_run(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            self.assertTrue(screen.query_one("#checks", Static).display)
            for name in ("Número par", "Número ímpar"):
                line = self.check_line(screen, name)
                self.assertIn("·", line)
                self.assertNotIn("✔", line)
                self.assertNotIn("✘", line)

    async def test_v711_checks_show_passed_and_failed_after_a_run(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text(ui.ALWAYS_TRUE, encoding="utf-8")
            self.assertTrue(await ui.run_code(pilot, screen))
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertIn("✔", self.check_line(screen, "Número par"))
            self.assertIn("✘", self.check_line(screen, "Número ímpar"))
            self.assertIn("Número ímpar", ui.feedback_text(screen))

    async def test_v711_checks_show_an_ellipsis_while_running_and_a_dot_after_a_timeout(self):
        from cyberjogo import runner

        fake = BlockingRunner(runner.RunReport("timeout", (), "Tempo esgotado."))
        with mock.patch("cyberjogo.runner.run_checks", fake):
            async with self.app.run_test(size=self.size) as pilot:
                screen = await self.first_question(pilot)
                await pilot.press("f5")
                self.assertTrue(await ui.wait_until(pilot, lambda: screen.checks_running, seconds=5.0))
                await ui.settle(pilot)
                for name in ("Número par", "Número ímpar"):
                    self.assertIn("…", self.check_line(screen, name))
                fake.release.set()
                await self.app.workers.wait_for_complete()
                self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
                await ui.settle(pilot)
                for name in ("Número par", "Número ímpar"):
                    line = self.check_line(screen, name)
                    self.assertIn("·", line)
                    self.assertNotIn("…", line)
                    self.assertNotIn("✔", line)
                    self.assertNotIn("✘", line)

    async def test_v711_checks_go_back_to_a_dot_after_an_error(self):
        from cyberjogo import runner

        report = runner.RunReport("error", (), "SyntaxError na linha 1")
        with mock.patch("cyberjogo.runner.run_checks", lambda *args, **kwargs: report):
            async with self.app.run_test(size=self.size) as pilot:
                screen = await self.first_question(pilot)
                self.assertTrue(await ui.run_code(pilot, screen))
                await ui.settle(pilot)
                for name in ("Número par", "Número ímpar"):
                    self.assertIn("·", self.check_line(screen, name))


class TestCaseInheritedPractical(V7Case):
    """Spot-check do que o CaseScreen herda nos exercícios `code` e `mission` (V7.11)."""

    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_code(), ui.case_mission(), ui.case_truefalse(3)))
        self.build([self.level, ui.lesson(2)])

    async def test_v711_f5_with_a_right_solution_passes_the_code_exercise(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text(ui.CODE_SOLUTIONS["is_even"], encoding="utf-8")
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback"))
            self.assertIn(ui.CODE_EXPLANATION, ui.feedback_text(screen))
            self.assertEqual(screen.missed, set())

    async def test_v711_f8_twice_takes_the_code_exercise_out_of_the_queue(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f8")
            await ui.wait_until(pilot, lambda: screen.phase == "feedback")
            self.assertIn("volta", ui.feedback_text(screen))
            self.assertEqual(screen.queue, [1, 2, 0])
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)          # missão
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)          # verdadeiro/falso
            await self.next_question(pilot, screen)
            self.assertEqual(screen.queue, [0])
            await pilot.press("f8")
            await ui.wait_until(pilot, lambda: screen.phase == "feedback")
            self.assertIn("não volta", ui.feedback_text(screen))
            self.assertEqual(screen.queue, [])
            self.assertEqual(screen.missed, {0})

    async def test_v711_mission_paste_is_validated_as_before(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await self.next_question(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "mission")
            await ui.paste_text(pilot, screen, ui.WRONG_PASTE)
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertTrue(ui.feedback_text(screen).startswith("Ainda não é isto"))
            await ui.paste_text(pilot, screen, ui.MISSION_PASTE)
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback"))
            self.assertEqual(screen.missed, set())


class TestReference(V7Case):
    def setUp(self):
        super().setUp()
        self.level = ui.case_lesson(1, exercises=(ui.case_short(), ui.case_mission(), ui.case_truefalse(3)))
        self.build([self.level, ui.lesson(2)])

    def reference_class(self):
        return case_classes()[1]

    async def open_and_close(self, pilot, screen, open_key: str, close_key: str):
        """Abre a referência, verifica-a e fecha-a; devolve o texto que mostrava."""
        ReferenceScreen = self.reference_class()
        await pilot.press(open_key)
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, ReferenceScreen)
        text = self.app.screen.text
        await pilot.press(close_key)
        await ui.settle(pilot)
        self.assertIs(self.app.screen, screen)
        return text

    async def test_v711_reference_text_has_cards_reference_and_links(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            text = await self.open_and_close(pilot, screen, "f1", "escape")
        for fragment in (ui.CARD_TITLE, ui.CARD_TEXT, "CONSULTA-1", ui.LINK_LABEL, ui.LINK_URL):
            self.assertIn(fragment, text)

    async def test_v711_reference_opens_in_guess_question_and_feedback(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await self.open_and_close(pilot, screen, "f1", "escape")
            self.assertEqual(screen.phase, "guess")
            await ui.answer_guess(pilot, screen, 0)
            await self.open_and_close(pilot, screen, "ctrl+r", "escape")
            self.assertEqual(screen.phase, "feedback")
            await pilot.press("enter")
            await ui.settle(pilot)
            await self.open_and_close(pilot, screen, "f1", "f1")
            self.assertEqual(screen.phase, "question")

    async def test_v711_reference_closes_with_escape_f1_and_ctrl_r(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            for close_key in ("escape", "f1", "ctrl+r"):
                with self.subTest(close=close_key):
                    await self.open_and_close(pilot, screen, "f1", close_key)
                    self.assertEqual(screen.phase, "guess")

    async def test_v711_reference_opens_from_the_answer_box_and_keeps_the_typed_text(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            answer = screen.query_one("#answer", Input)
            for open_key, close_key in (("f1", "ctrl+r"), ("ctrl+r", "f1")):
                with self.subTest(open=open_key):
                    answer.value = "PARCIAL"
                    answer.focus()
                    await ui.settle(pilot)
                    await self.open_and_close(pilot, screen, open_key, close_key)
                    self.assertEqual(screen.query_one("#answer", Input).value, "PARCIAL")
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(screen.queue, [0, 1, 2])
                    self.assertEqual(screen.missed, set())
            self.assertFalse(self.path.exists())

    async def test_v711_reference_opens_from_the_paste_box_and_keeps_the_pasted_text(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await self.next_question(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "mission")
            paste = screen.query_one("#paste", TextArea)
            for open_key, close_key in (("f1", "escape"), ("ctrl+r", "ctrl+r")):
                with self.subTest(open=open_key):
                    paste.load_text("TEXTO-COLADO")
                    paste.focus()
                    await ui.settle(pilot)
                    await self.open_and_close(pilot, screen, open_key, close_key)
                    self.assertEqual(screen.query_one("#paste", TextArea).text, "TEXTO-COLADO")
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(screen.queue, [1, 2])
                    self.assertEqual(screen.missed, set())

    async def test_v711_opening_the_reference_writes_a_screen_event_and_is_no_miss(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await self.open_and_close(pilot, screen, "f1", "escape")
            self.assertEqual(screen.missed, set())
        references = [e for e in self.level_events(self.level.id)
                      if e["kind"] == "screen" and e.get("name") == "reference"]
        self.assertEqual(len(references), 1)
        self.assertNotIn("index", references[0])
        decisions = [e for e in self.level_events(self.level.id) if e["kind"] == "decision"]
        self.assertEqual([d["type"] for d in decisions], ["guess"])

    async def test_v711_no_reference_on_the_result(self):
        level = ui.case_lesson(1)
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            await pilot.press("f1")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)

    async def test_v711_no_reference_when_the_level_has_no_cards_and_no_reference(self):
        boss = ui.case_zone_boss(5, exercises=ui.case_boss_exercises(3))
        ui.pass_lessons(self.state, [ui.lesson(4)])
        self.build([ui.lesson(4), boss])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            for key in ("f1", "ctrl+r"):
                await pilot.press(key)
                await ui.settle(pilot)
                self.assertIs(self.app.screen, screen)


class TestCaseResult(V7Case):
    def setUp(self):
        super().setUp()
        self.first = ui.case_lesson(1, exercises=(ui.case_truefalse(1), ui.case_truefalse(2, False)))
        self.second = ui.case_lesson(2, exercises=(ui.case_truefalse(1), ui.case_truefalse(2, False)),
                                     teaser=ui.CASE_TEASER)
        self.third = ui.lesson(3)
        self.build([self.first, self.second, self.third])

    def body(self, screen) -> str:
        return self.text(screen, "#body")

    async def play_first(self, pilot, wrong_first: int = 0):
        screen = await self.open_case(pilot)
        await ui.play(pilot, screen, wrong_first=wrong_first)
        self.assertEqual(screen.phase, "done")
        await ui.settle(pilot)
        return screen

    async def test_v711_passed_lesson_result_is_short_and_has_score_stars_xp_week_and_loot(self):
        from cyberjogo.ui.lesson import stars_text

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            body = self.body(screen)
            shown = all_static_text(screen)
        self.assertLessEqual(len(body.splitlines()), 10, body)
        self.assertIn("2 de 2", body)
        self.assertIn("100%", body)
        self.assertIn(stars_text(2), body)
        self.assertIn("+20 XP", body)
        self.assertIn("Semana: 1/6", body)
        self.assertIn("cartão de consulta", body)
        self.assertNotIn("CONSULTA-1", shown)           # sem o texto do cartão
        self.assertNotIn(ui.LINK_LABEL, shown)          # sem as ligações
        self.assertNotIn(ui.LINK_URL, shown)

    async def test_v711_passed_result_announces_the_next_teaser(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            lines = ui.lines_starting_with(self.body(screen), "A seguir:")
        self.assertEqual(len(lines), 1, lines)
        self.assertIn(flat(ui.CASE_TEASER), flat(lines[0]))

    async def test_v711_passed_result_announces_the_next_title_without_teaser(self):
        ui.pass_lessons(self.state, [self.first])
        self.build([self.first, self.second, self.third])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.level.id, self.second.id)
            await ui.play(pilot, screen)
            lines = ui.lines_starting_with(self.body(screen), "A seguir:")
        self.assertEqual(len(lines), 1, lines)
        self.assertIn(self.third.title, lines[0])

    async def test_v711_last_level_has_no_next_line_and_enter_returns_to_the_map(self):
        self.build([self.first])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            self.assertEqual(ui.lines_starting_with(self.body(screen), "A seguir:"), [])
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_v711_failed_result_has_the_threshold_and_at_most_three_prompts(self):
        level = ui.case_lesson(1, exercises=tuple(ui.case_truefalse(n) for n in range(1, 5)))
        self.build([level, self.second])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen, wrong_first=4)
            self.assertFalse(screen.outcome["passed"])
            body = self.body(screen)
        self.assertIn("70%", body)
        self.assertIn("0 de 4", body)
        self.assertEqual(ui.lines_starting_with(body, "A seguir:"), [])
        shown = [exercise.prompt for exercise in level.exercises if exercise.prompt in body]
        self.assertGreaterEqual(len(shown), 1)
        self.assertLessEqual(len(shown), 3)

    async def test_v711_rank_after_appears_when_the_rank_goes_up(self):
        self.state["xp"] = 1490
        self.state["ledger"].append({"ts": FIXED_STAMP, "event": "level", "ref": "x", "xp_delta": 1490})
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            self.assertNotEqual(screen.outcome["rank_after"], screen.outcome["rank_before"])
            self.assertIn(screen.outcome["rank_after"], self.body(screen))

    async def test_v711_enter_on_a_passed_result_opens_the_next_case_level(self):
        CaseScreen, _ = case_classes()
        async with self.app.run_test(size=self.size) as pilot:
            await self.play_first(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, CaseScreen)
            self.assertEqual(self.app.screen.level.id, self.second.id)
            self.assertEqual(self.app.screen.phase, "guess")

    async def test_v711_enter_on_a_passed_result_opens_the_next_classic_level(self):
        CaseScreen, _ = case_classes()
        ui.pass_lessons(self.state, [self.first])
        self.build([self.first, self.second, self.third])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertNotIsInstance(self.app.screen, CaseScreen)
            self.assertEqual(self.app.screen.level.id, self.third.id)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_v711_enter_on_a_failed_result_returns_to_the_map(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot, wrong_first=2)
            self.assertFalse(screen.outcome["passed"])
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_v717_enter_on_a_failed_replay_returns_to_the_map_even_with_the_next_level_unlocked(self):
        # V7.17: uma repetição falhada de um nível já concluído não abre o seguinte.
        ui.pass_lessons(self.state, [self.first])
        self.build([self.first, self.second, self.third])
        self.assertTrue(progress.is_unlocked(self.levels, self.state, self.second.id))
        calls = []
        real_open_next = self.app.open_next

        def recording_open_next(level):
            calls.append(level.id)
            return real_open_next(level)

        self.app.open_next = recording_open_next
        async with self.app.run_test(size=self.size) as pilot:
            await ui.settle(pilot)
            await ui.open_level(pilot, self.app, self.first.id)
            screen = self.app.screen
            self.assertTrue(ui.is_case_screen(screen))
            self.assertEqual(screen.level.id, self.first.id)
            await ui.play(pilot, screen, wrong_first=2)
            self.assertEqual(screen.phase, "done")
            self.assertFalse(screen.outcome["passed"])
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(calls, [])

    def assert_no_reference_keys(self, text: str) -> None:
        """V7.17: o resultado não menciona F1 nem Ctrl+R (a referência não abre nessa fase)."""
        self.assertNotIn("F1", text)
        self.assertNotIn("ctrl+r", text.lower())

    async def test_v717_failed_result_with_more_than_three_misses_does_not_mention_f1_or_ctrl_r(self):
        level = ui.case_lesson(1, exercises=tuple(ui.case_truefalse(n) for n in range(1, 6)))
        self.build([level, self.second])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen, wrong_first=5)
            self.assertEqual(screen.phase, "done")
            self.assertFalse(screen.outcome["passed"])
            self.assertEqual(len(screen.missed), 5)
            await ui.settle(pilot)
            shown = ui.screen_text(screen)
        self.assertIn("70%", shown)
        self.assert_no_reference_keys(shown)

    async def test_v717_passed_result_does_not_mention_f1_or_ctrl_r(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            self.assertTrue(screen.outcome["passed"])
            shown = ui.screen_text(screen)
        self.assertIn("2 de 2", shown)
        self.assert_no_reference_keys(shown)

    async def test_v711_escape_on_a_passed_result_returns_to_the_map(self):
        async with self.app.run_test(size=self.size) as pilot:
            await self.play_first(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.second.id)

    async def test_v711_session_is_saved_at_each_feedback_as_in_the_classic_format(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.pass_guess(pilot, screen)
            self.assertFalse(self.path.exists())
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertEqual(
                self.saved()["session"],
                {"level_id": self.first.id, "queue": [1, 0], "missed": [0], "saved_at": FIXED_STAMP},
            )
            self.assertEqual(self.saved()["levels"], {})

    async def test_v711_scoring_and_recording_follow_the_classic_rules(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.play_first(pilot)
            self.assertEqual(
                screen.outcome,
                {"xp": 20, "passed": True, "stars": 2, "first_time": True,
                 "loot": [{"kind": "card", "ref": self.first.id}],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": True},
            )
            self.assertEqual(self.saved(), self.state)
        self.assertEqual(self.state["xp"], 20)
        self.assertIsNone(self.state["session"])
        self.assertEqual(
            self.state["levels"][self.first.id],
            {"best_stars": 2, "best_score": 1.0, "attempts": 1,
             "first_passed_at": FIXED_STAMP, "last_played_at": FIXED_STAMP},
        )

    async def test_v711_one_miss_in_four_gives_one_star(self):
        level = ui.case_lesson(1, exercises=tuple(ui.case_truefalse(n) for n in range(1, 5)))
        self.build([level, self.second])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen, wrong_first=1)
            self.assertEqual(screen.outcome["stars"], grading.stars(0.75))
            self.assertEqual(screen.outcome["stars"], 1)
            self.assertTrue(screen.outcome["passed"])
            self.assertIn("3 de 4", self.body(screen))
            self.assertIn("75%", self.body(screen))

    async def test_v711_case_lesson_writes_the_events_in_order(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.answer_guess(pilot, screen, 0)
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)                    # 0 certo
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen, correctly=False)   # 1 errado
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen)                    # 1 certo
            await self.next_question(pilot, screen)
            self.assertEqual(screen.phase, "done")
        events = self.level_events(self.first.id)
        projected = [project(event) for event in events]
        # O índice do feedback do palpite não está definido em V7.6: compara-se só o nome.
        self.assertEqual(projected[3][:2], ("screen", "feedback"))
        projected[3] = ("screen", "feedback", "?")
        self.assertEqual(
            projected,
            [("level_start", "case", False),
             ("screen", "guess", None), ("decision", -1, None), ("screen", "feedback", "?"),
             ("screen", "question", 0), ("decision", 0, True), ("screen", "feedback", 0),
             ("screen", "question", 1), ("decision", 1, False), ("screen", "feedback", 1),
             ("screen", "question", 1), ("decision", 1, True), ("screen", "feedback", 1),
             ("level_end", False, 0.5, 1, 2),
             ("screen", "result", None)],
        )

    async def test_v711_escape_on_the_guess_writes_level_leave(self):
        async with self.app.run_test(size=self.size) as pilot:
            await self.open_case(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        kinds = [event["kind"] for event in self.level_events(self.first.id)]
        self.assertEqual(kinds[-1], "level_leave")
        self.assertFalse(self.path.exists())


class TestCaseSurvey(V7Case):
    """V7.11: as perguntas finais de V7.10 valem também no CaseScreen."""

    async def test_v711_case_lesson_asks_the_survey_before_the_result(self):
        level = ui.case_lesson(1)
        self.build([level, ui.lesson(2)], survey=True)
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "survey")
            self.assertTrue(progress.is_passed(self.saved(), level.id))
            for key in ("3", "3", "3"):
                await pilot.press(key)
                await ui.settle(pilot)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.survey_answers, {"continuar": 3, "esforco": 3, "aprendi": 3})


class TestNonDecisionsWriteNoEvents(V7Case):
    """V7.6 e V7.17: f2, f4 (sem editor) e um f5 que não passa não escrevem nenhum evento.

    Compara-se o ficheiro de registo inteiro antes e depois das teclas. Para o teste não
    passar só porque nada é registado, verifica-se também que o `level_start` já lá está e
    que resolver o exercício a seguir escreve a sua decisão.
    """

    def events_text(self) -> str:
        return self.events_path.read_text(encoding="utf-8") if self.events_path.exists() else ""

    async def press_non_decisions(self, pilot, screen) -> None:
        """No exercício `code` ou `mission` em curso: f2, f4 e um f5 que não passa."""
        exercise = ui.current_exercise(screen)
        self.assertIn(exercise.type, ("code", "mission"))
        await pilot.press("f2")
        await ui.settle(pilot)
        await pilot.press("f4")
        await ui.settle(pilot)
        if exercise.type == "code":
            # O ficheiro tem o esqueleto (`pass`): os checks falham.
            self.assertTrue(await ui.run_code(pilot, screen))
        else:
            await ui.paste_text(pilot, screen, ui.WRONG_PASTE)
            await pilot.press("f5")
            await ui.settle(pilot)
        self.assertEqual(screen.phase, "question")

    async def assert_keys_write_nothing_then_solve(self, pilot, screen, level) -> None:
        index = screen.queue[0]
        self.assertIn(("level_start",), [project(e)[:1] for e in self.level_events(level.id)])
        before = self.events_text()
        await self.press_non_decisions(pilot, screen)
        self.assertEqual(self.events_text(), before)
        await ui.answer_current(pilot, screen)
        new = read_events_from_text(self.events_text()[len(before):])
        decisions = [e for e in new if e["kind"] == "decision"]
        self.assertEqual([(d["index"], d["correct"], d["skipped"]) for d in decisions], [(index, True, False)])

    async def test_v717_classic_lesson_code_and_mission_keys_write_no_event(self):
        level = ui.lesson(1, [ui.code(), ui.mission_patterns(), ui.truefalse(3)])
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertFalse(ui.is_case_screen(screen))
            await ui.skip_cards(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "code")
            await self.assert_keys_write_nothing_then_solve(pilot, screen, level)
            await self.next_question(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "mission")
            await self.assert_keys_write_nothing_then_solve(pilot, screen, level)

    async def test_v717_case_lesson_code_and_mission_keys_write_no_event(self):
        level = ui.case_lesson(1, exercises=(ui.case_code(), ui.case_mission(), ui.case_truefalse(3)))
        self.build([level, ui.lesson(2)])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(ui.current_exercise(screen).type, "code")
            await self.assert_keys_write_nothing_then_solve(pilot, screen, level)
            await self.next_question(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "mission")
            await self.assert_keys_write_nothing_then_solve(pilot, screen, level)

    async def test_v717_world_boss_writes_no_event(self):
        from cyberjogo.ui.app import WorldBossScreen

        boss = ui.world_boss(10)
        self.build([boss])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, WorldBossScreen)
            await pilot.press("f4")                        # sem editor configurado
            await ui.settle(pilot)
            await ui.deliver_world_boss(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            again = await self.open_highlighted(pilot)
            self.assertIsInstance(again, WorldBossScreen)
            await ui.save_grade(pilot, again, grade="15", note="Nota.")
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertIn(boss.id, self.state["world_bosses"])
        self.assertEqual([project(event) for event in self.events()], [("app_start",)])
        self.assertIsNone(self.events()[0]["level"])


# =============================================================================
# 6. Boss de zona como confronto (V7.12)
# =============================================================================

class TestBossEncounter(V7Case):
    def setUp(self):
        super().setUp()
        self.before, self.after = ui.lesson(4), ui.lesson(6)
        self.boss = ui.case_zone_boss(5)                    # 10 verdadeiro/falso e o code no fim: 11
        ui.pass_lessons(self.state, [self.before])          # 20 XP
        self.build([self.before, self.boss, self.after])

    def encounter(self, screen) -> str:
        return self.text(screen, "#encounter")

    def masked_flag(self) -> str:
        inner = ui.CASE_FLAG[len("FLAG{"):-1]
        return "FLAG{" + "▒" * len(inner) + "}"

    async def test_v712_misses_allowed_and_findings_at_the_start(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.misses_allowed, 3)
            self.assertEqual(screen.findings, 0)

    async def test_v712_misses_allowed_with_four_exercises_is_one(self):
        self.boss = ui.case_zone_boss(5, exercises=ui.case_boss_exercises(3))
        self.build([self.before, self.boss, self.after])
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertEqual(screen.misses_allowed, 1)

    async def test_v712_encounter_panel_at_the_start(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            widget = screen.query_one("#encounter", Static)
            self.assertTrue(widget.display)
            self.assert_panel(widget)
            self.assertEqual(ui.plain(widget.border_title), self.boss.title)
            await ui.pass_guess(pilot, screen)
            text = self.encounter(screen)
        for line in art.emblem_lines(ui.EMBLEM):
            self.assertIn(line.rstrip(), text)
        self.assertIn("Achados 0/11", text)
        self.assertIn(art.progress_bar(0, 11, 16), text)
        self.assertIn(art.track_line(0, 3), text)
        self.assertIn("Erros 0/3", text)
        self.assertIn(self.masked_flag(), text)
        self.assertNotIn(ui.CASE_FLAG, text)
        self.assertNotIn("já não passa", text)
        self.assertNotIn("Golpe final", text)

    async def test_v712_right_answer_adds_a_finding(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.findings, 1)
            text = self.encounter(screen)
        self.assertIn("Achados 1/11", text)
        self.assertIn(art.progress_bar(1, 11, 16), text)
        self.assertIn("Erros 0/3", text)

    async def test_v712_wrong_answer_moves_the_intruder(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertEqual(screen.findings, 0)
            text = self.encounter(screen)
        self.assertIn("Erros 1/3", text)
        self.assertIn(art.track_line(1, 3), text)
        self.assertIn("Achados 0/11", text)

    async def test_v712_cannot_pass_appears_only_past_the_limit(self):
        from cyberjogo import art

        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            for miss in range(1, 5):
                await ui.answer_current(pilot, screen, correctly=False)
                text = self.encounter(screen)
                with self.subTest(misses=miss):
                    self.assertIn(art.track_line(miss, 3), text)
                    if miss <= 3:
                        self.assertNotIn("já não passa", text)
                    else:
                        self.assertIn("já não passa", text)
                await self.next_question(pilot, screen)
            self.assertEqual(screen.phase, "question")            # um erro nunca termina a tentativa

    async def test_v712_final_blow_while_the_code_exercise_is_current(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            for _ in range(10):
                self.assertNotIn("Golpe final", self.encounter(screen))
                await ui.answer_current(pilot, screen)
                await self.next_question(pilot, screen)
            self.assertEqual(ui.current_exercise(screen).type, "code")
            self.assertIn("Golpe final", self.encounter(screen))
            self.assertTrue(screen.query_one("#checks", Static).display)

    async def test_v712_wrong_answer_goes_back_just_before_the_code_exercise(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertEqual(screen.queue, [1, 2, 3, 4, 5, 6, 7, 8, 9, 0, 10])
            await self.next_question(pilot, screen)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertEqual(screen.queue, [2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 10])
            self.assertEqual(self.saved()["session"]["queue"], [2, 3, 4, 5, 6, 7, 8, 9, 0, 1, 10])

    async def test_v712_flag_is_hidden_until_the_end_and_shown_in_a_passed_result(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            self.assertNotIn(ui.CASE_FLAG, all_static_text(screen))
            await ui.pass_guess(pilot, screen)
            while screen.phase != "done":
                self.assertNotIn(ui.CASE_FLAG, all_static_text(screen))
                await ui.answer_current(pilot, screen)
                self.assertNotIn(ui.CASE_FLAG, all_static_text(screen))
                await self.next_question(pilot, screen)
            await ui.settle(pilot)
            body = self.text(screen, "#body")
        self.assertIn(ui.CASE_FLAG, body)
        self.assertIn(ui.CASE_TOOL, body)
        self.assertIn("60 + 20", body)

    async def test_v712_failed_boss_result_has_no_flag(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen, wrong_first=4)
            self.assertFalse(screen.outcome["passed"])
            await ui.settle(pilot)
            self.assertNotIn(ui.CASE_FLAG, all_static_text(screen))
            self.assertIn("70%", self.text(screen, "#body"))

    async def test_v712_repeat_of_a_passed_boss_shows_the_flag_again(self):
        from cyberjogo import rewards

        rewards.record_zone_boss(self.state, self.boss.id, 1.0, True, FIXED_NOW)
        self.build([self.before, self.boss, self.after])
        async with self.app.run_test(size=self.size) as pilot:
            await ui.open_level(pilot, self.app, self.boss.id)
            screen = self.app.screen
            await ui.play(pilot, screen)
            self.assertTrue(screen.outcome["passed"])
            await ui.settle(pilot)
            self.assertIn(ui.CASE_FLAG, self.text(screen, "#body"))

    async def test_v712_passing_at_the_first_attempt_records_the_zone_boss_as_before(self):
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(
                screen.outcome,
                {"xp": 80, "passed": True, "stars": 0, "first_time": True,
                 "loot": [{"kind": "tool", "ref": self.boss.id}, {"kind": "flag", "ref": self.boss.id}],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": True},
            )
            self.assertEqual(self.saved(), self.state)
        self.assertEqual(self.state["xp"], 100)
        self.assertEqual(self.state["inventory"]["flags"], [self.boss.id])
        self.assertIsNone(self.state["session"])

    async def test_v712_seven_of_ten_at_first_try_still_passes_with_the_code_last(self):
        # 3 erros com 11 exercícios: 8/11 à primeira, acima dos 70%.
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_case(pilot)
            await ui.play(pilot, screen, wrong_first=3)
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(len(screen.missed), 3)


class TestBossEncounterHeight(V7Case):
    """V7.12: a 80x24, `#encounter` ocupa no máximo 7 linhas."""

    size = SMALL

    def setUp(self):
        super().setUp()
        ui.pass_lessons(self.state, [ui.lesson(4)])
        self.build([ui.lesson(4), ui.case_zone_boss(5), ui.lesson(6)])

    async def test_v712_encounter_takes_at_most_seven_lines_at_80x24(self):
        async with self.app.run_test(size=SMALL) as pilot:
            screen = await self.first_question(pilot)
            widget = screen.query_one("#encounter", Static)
            self.assertTrue(widget.display)
            self.assertLessEqual(widget.region.height, 7)
            await ui.answer_current(pilot, screen, correctly=False)
            await ui.settle(pilot)
            self.assertLessEqual(widget.region.height, 7)


# =============================================================================
# 7. Ecrã de teste de caracteres (V7.13)
# =============================================================================

class TestGlyphApp(unittest.IsolatedAsyncioTestCase):
    def new_app(self):
        from cyberjogo.ui.glyphs import GlyphApp

        return GlyphApp()

    async def test_v713_glyphs_shows_every_line_of_the_sample(self):
        from cyberjogo import art

        app = self.new_app()
        async with app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            text = ui.static_text(app.screen.query_one("#glyphs", Static))
        for line in art.glyph_sample():
            self.assertIn(line.rstrip(), text)

    async def test_v713_palette_has_the_five_labels(self):
        from cyberjogo.ui import theme

        app = self.new_app()
        async with app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            text = ui.static_text(app.screen.query_one("#palette", Static))
        for label in theme.LABELS.values():
            self.assertIn(label, text)
        self.assertGreaterEqual(text.count("████"), 5)

    async def test_v713_q_and_escape_exit(self):
        for key in ("q", "escape"):
            with self.subTest(key=key):
                app = self.new_app()
                async with app.run_test(size=SIZE) as pilot:
                    await ui.settle(pilot)
                    self.assertTrue(app.is_running)
                    await pilot.press(key)
                    await pilot.pause()
                    self.assertFalse(app.is_running)

    async def test_v713_other_keys_do_not_exit(self):
        app = self.new_app()
        async with app.run_test(size=SMALL) as pilot:
            await ui.settle(pilot)
            await pilot.press("x")
            await pilot.pause()
            self.assertTrue(app.is_running)


# =============================================================================
# 8. Níveis 1, 2 e 5 reais (V7.14, V7.11)
# =============================================================================

class TestRealCaseLevels(V7Case):
    def open_real_level(self, number: int):
        levels = ui.real_world(1)
        position = [level.number for level in levels].index(number)
        ui.pass_levels(self.state, levels[:position])
        self.build(levels)
        return levels[position]

    async def play_real(self, number: int):
        CaseScreen, _ = case_classes()
        level = self.open_real_level(number)
        self.assertEqual(level.format, "case")
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, CaseScreen)
            self.assertEqual(screen.level.id, level.id)
            await ui.play(pilot, screen, solution=ui.real_solution)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.missed, set())
            outcome = screen.outcome
        self.assertTrue(progress.is_passed(self.state, level.id))
        return level, outcome

    async def test_v714_real_level_1_is_played_to_the_end_with_two_stars(self):
        _, outcome = await self.play_real(1)
        self.assertEqual((outcome["stars"], outcome["xp"]), (2, 20))

    async def test_v714_real_level_2_is_played_to_the_end_with_two_stars(self):
        _, outcome = await self.play_real(2)
        self.assertEqual((outcome["stars"], outcome["xp"]), (2, 20))

    async def test_v714_real_boss_5_is_passed_at_the_first_attempt(self):
        _, outcome = await self.play_real(5)
        self.assertTrue(outcome["passed"])
        self.assertEqual(outcome["xp"], 80)

    async def test_v711_real_levels_1_and_2_in_a_row_with_enter_opening_the_next(self):
        # Joga do mapa: o enter no resultado do nível 1 abre o 2 (V7.11); depois do 2, escape.
        levels = ui.real_world(1)
        self.build(levels)
        async with self.app.run_test(size=self.size) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.play(pilot, screen, solution=ui.real_solution)
            await pilot.press("enter")
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(screen.level.id, levels[1].id)
            await ui.play(pilot, screen, solution=ui.real_solution)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["xp"], 40)


class TestRealCaseLevelsVisibleAt80x24(V7Case):
    """V7.11, tamanho: a 80x24, em cada pergunta dos níveis 1, 2 e 5 reais."""

    size = SMALL

    async def walk(self, number: int) -> None:
        levels = ui.real_world(1)
        position = [level.number for level in levels].index(number)
        ui.pass_levels(self.state, levels[:position])
        self.build(levels)
        async with self.app.run_test(size=SMALL) as pilot:
            screen = await self.open_case(pilot)
            await ui.skip_cards(pilot, screen)
            while screen.phase == "question":
                await ui.settle(pilot)
                index = screen.queue[0]
                exercise = screen.level.exercises[index]
                with self.subTest(level=number, exercise=index, type=exercise.type):
                    title = screen.query_one("#title", Static)
                    self.assertTrue(ui.first_line_is_visible(screen, title), f"#title de {index}")
                await ui.answer_current(pilot, screen, solution=ui.real_solution)
                if exercise.type in ("choice", "truefalse"):
                    await ui.settle(pilot)
                    with self.subTest(level=number, exercise=index, feedback=True):
                        feedback = screen.query_one("#feedback", Static)
                        self.assertTrue(ui.first_line_is_visible(screen, feedback), f"#feedback de {index}")
                await pilot.press("enter")
                await ui.settle(pilot)
            self.assertEqual(screen.phase, "done")

    async def test_v711_level_1_questions_and_feedback_are_visible_at_80x24(self):
        await self.walk(1)

    async def test_v711_level_2_questions_and_feedback_are_visible_at_80x24(self):
        await self.walk(2)

    async def test_v711_boss_5_questions_and_feedback_are_visible_at_80x24(self):
        await self.walk(5)


if __name__ == "__main__":
    unittest.main()
