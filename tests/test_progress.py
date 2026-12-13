import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import progress
from cyberjogo.model import Exercise, Level

NOW = datetime(2026, 1, 5, 10, 0, 0)


def level(number: int) -> Level:
    ex = Exercise("truefalse", "?", answer=True)
    return Level(f"n{number}", 1, number, f"Nível {number}", "lesson", "tópico", exercises=(ex,))


LEVELS = [level(1), level(2), level(3)]


class TestUnlock(unittest.TestCase):
    def test_only_first_level_open_at_start(self):
        state = progress.new_state(NOW)
        self.assertTrue(progress.is_unlocked(LEVELS, state, "n1"))
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n2"))

    def test_passing_opens_next(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        self.assertTrue(progress.is_unlocked(LEVELS, state, "n2"))
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n3"))

    def test_failing_keeps_next_locked(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.5, 0, NOW)
        self.assertFalse(progress.is_unlocked(LEVELS, state, "n2"))


class TestRecordResult(unittest.TestCase):
    def test_pays_only_the_improvement(self):
        state = progress.new_state(NOW)
        self.assertEqual(progress.record_result(state, "n1", 0.8, 1, NOW), 10)
        self.assertEqual(progress.record_result(state, "n1", 0.8, 1, NOW), 0)
        self.assertEqual(progress.record_result(state, "n1", 1.0, 2, NOW), 10)
        self.assertEqual(state["xp"], 20)
        self.assertEqual(state["levels"]["n1"]["attempts"], 3)

    def test_worse_attempt_keeps_best(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 1.0, 2, NOW)
        progress.record_result(state, "n1", 0.5, 0, NOW)
        self.assertEqual(progress.best_stars(state, "n1"), 2)
        self.assertEqual(state["levels"]["n1"]["best_score"], 1.0)

    def test_ledger_matches_xp(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        progress.record_result(state, "n2", 1.0, 2, NOW)
        self.assertEqual(sum(e["xp_delta"] for e in state["ledger"]), state["xp"])


class TestSaveLoad(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "sub" / "progresso.json"

    def test_missing_file_gives_new_state(self):
        state, warning = progress.load(self.path, NOW)
        self.assertEqual(state["xp"], 0)
        self.assertIsNone(warning)

    def test_round_trip(self):
        state = progress.new_state(NOW)
        progress.record_result(state, "n1", 0.8, 1, NOW)
        progress.save(self.path, state)
        loaded, warning = progress.load(self.path, NOW)
        self.assertEqual(loaded, state)
        self.assertIsNone(warning)

    def test_corrupt_file_is_set_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("{isto não é json", encoding="utf-8")
        state, warning = progress.load(self.path, NOW)
        self.assertEqual(state["xp"], 0)
        self.assertIn("corrompido", warning)
        self.assertFalse(self.path.exists())
        self.assertEqual(len(list(self.path.parent.glob("*.corrompido-*"))), 1)

    def test_wrong_shape_is_set_aside(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text(json.dumps({"schema_version": 99}), encoding="utf-8")
        _, warning = progress.load(self.path, NOW)
        self.assertIsNotNone(warning)
