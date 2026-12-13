"""Joga os níveis de ponta a ponta, sem terminal, com o piloto do Textual."""

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import content, grading, progress
from cyberjogo.ui.app import GameApp, LessonScreen, MapScreen

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"


async def answer_current(pilot, screen: LessonScreen, correctly: bool) -> None:
    exercise = screen.level.exercises[screen.queue[0]]
    if exercise.type == "choice":
        target = exercise.answer if correctly else (exercise.answer + 1) % len(exercise.options)
        await pilot.press(*["down"] * target, "enter")
    elif exercise.type == "truefalse":
        wanted_true = exercise.answer if correctly else not exercise.answer
        await pilot.press(*([] if wanted_true else ["down"]), "enter")
    elif exercise.type == "short":
        text = exercise.answers[0] if correctly else "resposta errada"
        await pilot.press(*text, "enter")
    else:
        items = exercise.items if correctly else tuple(reversed(exercise.items))
        positions = [str(screen.shown_items.index(item) + 1) for item in items]
        await pilot.press(*" ".join(positions), "enter")
    await pilot.pause()


async def play(pilot, screen: LessonScreen, wrong_first: int = 0) -> None:
    for _ in screen.level.cards:
        await pilot.press("enter")
    await pilot.pause()
    mistakes_left = wrong_first
    while screen.phase != "done":
        assert screen.phase == "question", screen.phase
        await answer_current(pilot, screen, correctly=mistakes_left == 0)
        mistakes_left = max(0, mistakes_left - 1)
        assert screen.phase == "feedback", screen.phase
        await pilot.press("enter")
        await pilot.pause()


class TestGame(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "progresso.json"
        self.levels = content.load_levels(REAL_CONTENT)
        self.state = progress.new_state(datetime(2026, 1, 5))
        self.app = GameApp(self.levels, self.state, self.path)

    async def test_two_levels_from_start_to_finish(self):
        async with self.app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            self.assertIsInstance(self.app.screen, MapScreen)
            for level in self.levels[:2]:
                await pilot.press("enter")
                await pilot.pause()
                self.assertIsInstance(self.app.screen, LessonScreen)
                self.assertEqual(self.app.screen.level.id, level.id)
                await play(pilot, self.app.screen)
                await pilot.press("enter")
                await pilot.pause()
                self.assertIsInstance(self.app.screen, MapScreen)
                self.assertEqual(progress.best_stars(self.state, level.id), 2)
        self.assertEqual(self.state["xp"], 40)
        saved, warning = progress.load(self.path, datetime(2026, 1, 5))
        self.assertIsNone(warning)
        self.assertEqual(saved, self.state)

    async def test_locked_level_cannot_be_opened(self):
        async with self.app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            await pilot.press("down", "enter")
            await pilot.pause()
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.levels[0].id)

    async def test_failed_lesson_repeats_misses_and_stays_locked(self):
        level = self.levels[0]
        total = len(level.exercises)
        async with self.app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            screen = self.app.screen
            await play(pilot, screen, wrong_first=total)
            self.assertEqual(len(screen.missed), total)
        self.assertEqual(grading.stars(0.0), 0)
        self.assertEqual(progress.best_stars(self.state, level.id), 0)
        self.assertEqual(self.state["levels"][level.id]["attempts"], 1)
        self.assertFalse(progress.is_unlocked(self.levels, self.state, self.levels[1].id))

    async def test_escape_leaves_without_recording(self):
        async with self.app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            await pilot.press("enter", "escape")
            await pilot.pause()
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())
