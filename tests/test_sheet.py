"""Ficha do personagem: etiquetas, resultados por exercício e o que `--ficha` escreve (docs/ficha.md)."""

import contextlib
import io
import json
import random
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from cyberjogo import cli, content, intro_content, progress, results, sheet, tag_content
from cyberjogo.ui.app import GameApp
from cyberjogo.web import game as web_game
from tests import ui_helpers as ui

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
LEVELS = content.load_levels(CONTENT)
TAGS = tag_content.load_tags(CONTENT, LEVELS)
INTROS = intro_content.load_intros(CONTENT, LEVELS)
NOW = datetime(2026, 3, 4, 10, 0)
FIRST = LEVELS[0]


def tag(tag_id, kind="choice", skill="aplicar", topics=("a",), tools=()):
    return tag_content.Tag(tag_id, kind, skill, tuple(topics), tuple(tools))


def answers(*rows):
    """(id, certo, dias depois de NOW)"""
    entries = {}
    for tag_id, correct, days in rows:
        results.record(entries, tag_id, correct, NOW + timedelta(days=days))
    return entries


def built(tags, entries, state=None):
    return sheet.build(LEVELS, state or progress.new_state(NOW), entries, {"x": tuple(tags)}, INTROS)


class TestTags(unittest.TestCase):
    def test_every_exercise_has_a_tag(self):
        self.assertEqual({level.id for level in LEVELS if level.exercises}, set(TAGS))

    def test_mistakes_are_refused(self):
        good = "[[levels]]\nid = \"%s\"\nexercises = [\n%s]\n" % (FIRST.id, "".join(
            f'{{ id = "e{n}", type = "{exercise.type}", skill = "aplicar", topics = ["a"], tools = ["git:ler"] }},\n'
            for n, exercise in enumerate(FIRST.exercises)))
        swaps = {
            "certo": ("", ""),
            "nível desconhecido": (FIRST.id, "m09-n999"),
            "id repetido": ('"e1"', '"e0"'),
            "tipo trocado": (f'type = "{FIRST.exercises[0].type}"', 'type = "outro"'),
            "competência desconhecida": ('"aplicar"', '"adivinhar"'),
            "modo desconhecido": ("git:ler", "git:olhar"),
            "campo desconhecido": ('topics = ["a"]', 'topics = ["a"], cor = "azul"'),
            "etiqueta a menos": ("exercises = [\n", "exercises = [\n#"),
        }
        for name, (old, new) in swaps.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                target = Path(folder) / tag_content.TAGS_DIR
                target.mkdir()
                (target / "x.toml").write_text(good.replace(old, new, 1) if old else good, encoding="utf-8")
                if name == "certo":
                    self.assertEqual(len(tag_content.load_tags(Path(folder), LEVELS)[FIRST.id]), len(FIRST.exercises))
                else:
                    with self.assertRaises(content.ContentError):
                        tag_content.load_tags(Path(folder), LEVELS)


class TestResults(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "exercicios.json"

    def test_the_first_answer_never_changes(self):
        entries = answers(("e", False, 0), ("e", True, 1), ("e", True, 9))
        self.assertFalse(entries["e"]["first"])
        self.assertEqual(entries["e"]["first_ok"], (NOW + timedelta(days=1)).isoformat())
        self.assertEqual(entries["e"]["last_ok"], (NOW + timedelta(days=9)).isoformat())

    def test_what_is_saved_is_read_back(self):
        entries = answers(("e", True, 0), ("f", False, 0))
        results.save(self.path, entries)
        self.assertEqual(results.read(self.path), entries)

    def test_reading_a_broken_file_does_not_touch_it(self):
        bad = {"version": 1, "exercises": {"e": {"first": "sim"}}}
        for text in ("{", "[]", '{"version": 99, "exercises": {}}', json.dumps(bad)):
            with self.subTest(text):
                self.path.write_text(text, encoding="utf-8")
                self.assertIsNone(results.read(self.path))
                self.assertEqual(self.path.read_text(encoding="utf-8"), text)

    def test_opening_a_broken_file_keeps_a_copy(self):
        self.path.write_text("{", encoding="utf-8")
        self.assertEqual(results.open_results(self.path, NOW), {})
        aside = [path for path in self.path.parent.iterdir() if "corrompido" in path.name]
        self.assertEqual([path.read_text(encoding="utf-8") for path in aside], ["{"])


class TestAttributes(unittest.TestCase):
    def test_nothing_played_shows_no_bars(self):
        view = sheet.build(LEVELS, progress.new_state(NOW), {}, TAGS, INTROS)
        self.assertFalse(view["enough"])
        self.assertEqual(view["path"], {"done": 0, "total": len(LEVELS)})
        self.assertEqual((view["knowledge"]["right"], view["tools"]["list"], view["reasoning"]), (0, [], []))

    def test_five_answers_are_enough(self):
        tags = [tag(f"e{n}") for n in range(6)]
        self.assertFalse(built(tags, answers(*((f"e{n}", True, 0) for n in range(4))))["enough"])
        self.assertTrue(built(tags, answers(*((f"e{n}", False, 0) for n in range(5))))["enough"])

    def test_a_topic_counts_only_when_right_at_first(self):
        tags = [tag("e", topics=("a",)), tag("f", topics=("b",)), tag("g", topics=("c",))]
        view = built(tags, answers(("e", True, 0), ("f", False, 0), ("f", True, 1)))
        self.assertEqual(view["knowledge"], {"right": 1, "solid": 0, "total": 3})

    def test_a_topic_is_solid_after_seven_days(self):
        for days, solid in ((6, 0), (7, 1)):
            with self.subTest(days):
                self.assertEqual(built([tag("e")], answers(("e", True, 0), ("e", True, days)))["knowledge"]["solid"], solid)

    def test_another_exercise_of_the_topic_makes_it_solid(self):
        view = built([tag("e"), tag("f")], answers(("e", True, 0), ("f", True, 8)))
        self.assertEqual(view["knowledge"], {"right": 1, "solid": 1, "total": 1})

    def test_a_later_mistake_takes_nothing_away(self):
        before = answers(("e", True, 0), ("e", True, 8))
        after = answers(("e", True, 0), ("e", True, 8), ("e", False, 30))
        self.assertEqual(built([tag("e")], before), built([tag("e")], after))

    def test_a_mission_proves_neither_knowledge_nor_reasoning(self):
        view = built([tag("m", "mission", tools=(("git", "usar"),))], answers(("m", True, 0)))
        self.assertEqual(view["knowledge"]["total"], 0)
        self.assertEqual(view["reasoning"], [])
        self.assertEqual(view["tools"]["list"], [{"name": "git", "mode": "usar", "declared": True}])

    def test_a_tool_shows_the_strongest_mode(self):
        tags = [tag("e", tools=(("git", "escrever"),)), tag("f", tools=(("git", "ler"), ("df", "ler"))),
                tag("g", tools=(("ps", "ler"),))]
        view = built(tags, answers(("e", True, 0), ("f", True, 0), ("g", False, 0)))
        self.assertEqual(view["tools"], {"total": 3, "list": [
            {"name": "git", "mode": "escrever", "declared": False}, {"name": "df", "mode": "ler", "declared": False}]})

    def test_reasoning_always_brings_the_total(self):
        tags = [tag("e", skill="analisar"), tag("f", skill="analisar"), tag("g", skill="recordar")]
        view = built(tags, answers(("e", True, 0), ("f", False, 0)))
        self.assertEqual(view["reasoning"], [{"skill": "analisar", "right": 1, "answered": 2}])


class TestBook(unittest.TestCase):
    def pages(self, state):
        return sheet.build(LEVELS, state, {}, TAGS, INTROS)["book"]

    def test_unopened_levels_give_nothing_away(self):
        for page in self.pages(progress.new_state(NOW)):
            self.assertEqual(set(page), {"number", "world", "zone", "open"})
            self.assertFalse(page["open"])

    def test_a_level_in_progress_is_already_in_the_book(self):
        state = progress.new_state(NOW)
        progress.save_session(state, FIRST.id, [1], [], NOW)
        self.assertEqual([page["number"] for page in self.pages(state) if page["open"]], [FIRST.number])

    def test_a_finished_level_brings_theory_and_images(self):
        state = progress.new_state(NOW)
        progress.record_result(state, FIRST.id, 1.0, 2, NOW)
        page = self.pages(state)[0]
        self.assertEqual([entry["title"] for entry in page["entries"]][:len(FIRST.cards)], [c.title for c in FIRST.cards])
        self.assertEqual(len(page["scenes"]), len(INTROS[FIRST.id]))


class TestGame(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "progresso.json"
        self.state = progress.new_state(NOW)
        self.game = self.open()

    def open(self, **extra):
        return web_game.WebGame(LEVELS, [], self.state, self.path, clock=lambda: NOW, rng=random.Random(1),
                                tags=TAGS, **extra)

    def play(self, right):
        """Responde ao ticket atual, bem ou mal, e devolve o índice do exercício."""
        attempt = self.game.attempt
        index = attempt.queue[0]
        exercise = attempt.level.exercises[index]
        if exercise.type == "choice":
            good = attempt.options.index(exercise.answer)
            self.game.answer(attempt.id, choice=good if right else (good + 1) % len(attempt.options))
        elif exercise.type == "truefalse":
            self.game.answer(attempt.id, value=exercise.answer if right else not exercise.answer)
        elif exercise.type == "order":
            order = [attempt.items.index(item) for item in exercise.items]
            self.game.answer(attempt.id, order=order if right else order[::-1])
        elif exercise.type in ("short", "shell"):
            self.game.answer(attempt.id, text=exercise.answers[0] if right else "xyzzy")
        else:
            self.game.skip(attempt.id)
        if self.game.attempt.phase == "feedback":
            self.game.advance(attempt.id)
        return index

    def start(self):
        view = self.game.open_level(FIRST.id)
        while self.game.attempt.phase != "ticket":
            if self.game.attempt.phase == "guess" and self.game.attempt.feedback is None:
                self.game.guess(view["attempt"], 0)
            else:
                self.game.advance(view["attempt"])

    def saved(self):
        return results.read(results.results_file(self.path))

    def test_a_repeat_in_the_same_attempt_does_not_count(self):
        self.start()
        missed = self.play(right=False)
        while self.game.attempt.queue[0] != missed:
            self.play(right=True)
        self.play(right=True)               # a solução já foi mostrada
        entry = self.saved()[TAGS[FIRST.id][missed].id]
        self.assertEqual((entry["first"], entry["first_ok"]), (False, None))

    def test_each_answer_is_saved_at_once_and_survives_a_restart(self):
        self.start()
        index = self.play(right=True)
        self.assertTrue(self.saved()[TAGS[FIRST.id][index].id]["first"])
        self.assertEqual(self.open().results.entries, self.saved())

    def test_no_answer_text_is_saved(self):
        self.start()
        self.play(right=False)
        self.assertNotIn("xyzzy", results.results_file(self.path).read_text(encoding="utf-8"))
        for entry in self.saved().values():
            self.assertEqual(set(entry), {"first", "hints", "first_at", "first_ok", "last_ok"})

    def test_the_way_back_only_exists_when_the_menu_opened_the_game(self):
        self.assertIsNone(self.game.hub()["central"])
        self.assertEqual(self.open(central="http://localhost:8764/#personagem").hub()["central"],
                         "http://localhost:8764/#personagem")


class TestTerminal(unittest.IsolatedAsyncioTestCase):
    async def test_the_terminal_version_saves_the_same_results(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "progresso.json"
            app = GameApp(LEVELS, progress.new_state(NOW), path, None, TAGS)
            app.clock, app.animations = (lambda: NOW), False
            async with app.run_test(size=ui.SIZE) as pilot:
                await ui.open_level(pilot, app, FIRST.id)
                screen = app.screen
                screen.start(None)
                screen.resolve(False)
                while screen.queue[0] != 0:
                    screen.resolve(True)
                screen.resolve(True)             # repetição: não conta
            saved = results.read(results.results_file(path))
        self.assertEqual([saved[tag.id]["first"] for tag in TAGS[FIRST.id]], [False] + [True] * (len(TAGS[FIRST.id]) - 1))
        self.assertIsNone(saved[TAGS[FIRST.id][0].id]["last_ok"])


class TestCommand(unittest.TestCase):
    def run_cli(self, path):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli.run(["--ficha", "--estado", str(path)])
        return code, out.getvalue(), err.getvalue()

    def test_a_new_player_gets_a_sheet_and_no_files(self):
        with tempfile.TemporaryDirectory() as folder:
            code, out, _err = self.run_cli(Path(folder) / "novo" / "progresso.json")
            self.assertEqual((code, list(Path(folder).iterdir())), (0, []))
            self.assertTrue(out.isascii())
            self.assertEqual(json.loads(out)["path"]["done"], 0)

    def test_a_broken_progress_file_is_reported_and_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "progresso.json"
            path.write_text("{", encoding="utf-8")
            code, out, err = self.run_cli(path)
            self.assertEqual((code, out), (2, ""))
            self.assertIn("progresso.json", err)
            self.assertEqual([p.name for p in Path(folder).iterdir()], ["progresso.json"])


if __name__ == "__main__":
    unittest.main()
