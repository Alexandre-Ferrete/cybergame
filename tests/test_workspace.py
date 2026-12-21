"""Testes de cyberjogo.workspace (especificação da fase 2, secção 5, e V7.6)."""

import importlib
import tempfile
import unittest
from pathlib import Path

from cyberjogo.model import Exercise, Level


def code(function: str) -> Exercise:
    return Exercise("code", "?", function=function, starter=f"def {function}():\n    pass\n")


CHOICE = Exercise("choice", "?", options=("a", "b"), answer=0)


def mission() -> Exercise:
    return Exercise("mission", "?", target="O teu computador", patterns=(r"\S+",))


def confirm_mission() -> Exercise:
    return Exercise("mission", "?", target="O teu computador", confirm=True)


def level_with(exercises, level_id: str = "m01-n003", kind: str = "lesson", number: int = 3) -> Level:
    return Level(level_id, 1, number, "Título", kind, "Tópico", exercises=tuple(exercises))


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        self.workspace = importlib.import_module("cyberjogo.workspace")
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.base = Path(self.dir.name) / "dados"
        self.state_path = self.base / "estado.json"


class TestCodeFile(WorkspaceCase):
    def test_exact_path(self):
        level = level_with([CHOICE, code("to_hex"), mission(), code("to_bits")])
        self.assertEqual(
            self.workspace.code_file(self.state_path, level, 1),
            self.base / "trabalho" / "m01-n003" / "ex02_to_hex.py",
        )

    def test_last_exercise(self):
        level = level_with([CHOICE, code("to_hex"), mission(), code("to_bits")])
        self.assertEqual(
            self.workspace.code_file(self.state_path, level, 3),
            self.base / "trabalho" / "m01-n003" / "ex04_to_bits.py",
        )

    def test_first_exercise_is_number_one(self):
        level = level_with([code("is_even"), CHOICE])
        self.assertEqual(
            self.workspace.code_file(self.state_path, level, 0),
            self.base / "trabalho" / "m01-n003" / "ex01_is_even.py",
        )

    def test_number_has_two_digits(self):
        level = level_with([CHOICE] * 9 + [code("checksum")] + [CHOICE] * 2 + [code("parity")])
        self.assertEqual(self.workspace.code_file(self.state_path, level, 9).name, "ex10_checksum.py")
        self.assertEqual(self.workspace.code_file(self.state_path, level, 12).name, "ex13_parity.py")

    def test_folder_is_named_after_the_level_id(self):
        level = level_with([code("to_hex")], level_id="m02-n015", kind="zone_boss", number=15)
        self.assertEqual(
            self.workspace.code_file(self.state_path, level, 0),
            self.base / "trabalho" / "m02-n015" / "ex01_to_hex.py",
        )

    def test_path_is_next_to_the_state_file(self):
        level = level_with([code("to_hex")])
        other_state = Path(self.dir.name) / "outro sítio" / "progresso.json"
        self.assertEqual(
            self.workspace.code_file(other_state, level, 0),
            Path(self.dir.name) / "outro sítio" / "trabalho" / "m01-n003" / "ex01_to_hex.py",
        )

    def test_value_error_for_exercises_that_are_not_code(self):
        level = level_with([CHOICE, code("to_hex"), mission(), confirm_mission()])
        for index in (0, 2, 3):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    self.workspace.code_file(self.state_path, level, index)

    def test_value_error_for_every_phase1_type(self):
        others = [
            CHOICE,
            Exercise("truefalse", "?", answer=True),
            Exercise("short", "?", answers=("a",)),
            Exercise("order", "?", items=("a", "b")),
        ]
        level = level_with(others)
        for index in range(len(others)):
            with self.subTest(type=others[index].type):
                with self.assertRaises(ValueError):
                    self.workspace.code_file(self.state_path, level, index)

    def test_returns_a_path_and_creates_nothing(self):
        level = level_with([code("to_hex")])
        path = self.workspace.code_file(self.state_path, level, 0)
        self.assertIsInstance(path, Path)
        self.assertFalse(path.exists())
        self.assertFalse(self.base.exists())


class TestToolDir(WorkspaceCase):
    def test_exact_path(self):
        level = level_with([code("to_hex")], level_id="m01-n005", kind="zone_boss", number=5)
        self.assertEqual(
            self.workspace.tool_dir(self.state_path, level),
            self.base / "trabalho" / "m01-n005",
        )

    def test_depends_on_the_level_id(self):
        level = level_with([CHOICE], level_id="m03-n020", kind="zone_boss", number=20)
        self.assertEqual(
            self.workspace.tool_dir(self.state_path, level),
            self.base / "trabalho" / "m03-n020",
        )

    def test_is_the_folder_of_the_code_files_of_that_level(self):
        level = level_with([CHOICE, code("to_hex")], level_id="m01-n005", kind="zone_boss", number=5)
        self.assertEqual(
            self.workspace.code_file(self.state_path, level, 1).parent,
            self.workspace.tool_dir(self.state_path, level),
        )

    def test_returns_a_path_and_creates_nothing(self):
        level = level_with([CHOICE], level_id="m01-n005", kind="zone_boss", number=5)
        path = self.workspace.tool_dir(self.state_path, level)
        self.assertIsInstance(path, Path)
        self.assertFalse(self.base.exists())


class TestDeliveryFile(WorkspaceCase):
    def test_bos02_exact_path(self):
        level = level_with([], level_id="m01-n010", kind="world_boss", number=10)
        self.assertEqual(
            self.workspace.delivery_file(self.state_path, level),
            self.base / "entregas" / "m01-n010.md",
        )

    def test_bos02_depends_on_the_level_id(self):
        level = level_with([], level_id="m02-n040", kind="world_boss", number=40)
        self.assertEqual(
            self.workspace.delivery_file(self.state_path, level),
            self.base / "entregas" / "m02-n040.md",
        )

    def test_returns_a_path_and_creates_nothing(self):
        level = level_with([], level_id="m01-n010", kind="world_boss", number=10)
        path = self.workspace.delivery_file(self.state_path, level)
        self.assertIsInstance(path, Path)
        self.assertFalse(self.base.exists())


class TestEventsFileV7(WorkspaceCase):
    def test_v7_exact_path(self):
        self.assertEqual(
            self.workspace.events_file(self.state_path), self.base / "eventos.jsonl"
        )

    def test_v7_is_next_to_any_state_file(self):
        other = Path(self.dir.name) / "outra" / "pasta" / "meu-estado.json"
        self.assertEqual(self.workspace.events_file(other), other.parent / "eventos.jsonl")

    def test_v7_returns_a_path_and_creates_nothing(self):
        path = self.workspace.events_file(self.state_path)
        self.assertIsInstance(path, Path)
        self.assertFalse(self.base.exists())


if __name__ == "__main__":
    unittest.main()
