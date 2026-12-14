"""Testes de cyberjogo.model (especificação da fase 2, secção 1)."""

import dataclasses
import unittest

from cyberjogo import model
from cyberjogo.model import Card, Exercise, Level, Link


def field_names(cls) -> list[str]:
    return [f.name for f in dataclasses.fields(cls)]


class TestConstants(unittest.TestCase):
    def test_exercise_types_include_code_and_mission(self):
        self.assertEqual(
            model.EXERCISE_TYPES,
            ("choice", "truefalse", "short", "order", "code", "mission"),
        )

    def test_level_kinds_are_kept(self):
        self.assertEqual(model.LEVEL_KINDS, ("lesson", "zone_boss", "world_boss"))

    def test_zone_size_is_five(self):
        self.assertEqual(model.ZONE_SIZE, 5)

    def test_world_names_has_the_ten_worlds(self):
        self.assertEqual(
            model.WORLD_NAMES,
            {
                1: "Fundamentos de TI",
                2: "Sistemas operativos e linha de comandos",
                3: "Redes",
                4: "Ferramentas de rede e diagnóstico",
                5: "Conceitos de segurança e criptografia",
                6: "Ataques",
                7: "Defesa, deteção e resposta",
                8: "Cloud",
                9: "Normas, equipas e rumo",
                10: "Final",
            },
        )


class TestBossNumber(unittest.TestCase):
    def test_prg03_multiples_of_five_are_bosses(self):
        for number in (5, 10, 15, 250):
            with self.subTest(number=number):
                self.assertIs(model.is_boss_number(number), True)

    def test_prg03_other_numbers_are_not_bosses(self):
        for number in (1, 2, 3, 4, 6, 9, 11, 249):
            with self.subTest(number=number):
                self.assertIs(model.is_boss_number(number), False)


class TestZoneNumber(unittest.TestCase):
    def test_boundaries(self):
        expected = {1: 1, 5: 1, 6: 2, 10: 2, 11: 3}
        for number, zone in expected.items():
            with self.subTest(number=number):
                self.assertEqual(model.zone_number(number), zone)

    def test_middle_of_zone_and_far_levels(self):
        self.assertEqual(model.zone_number(3), 1)
        self.assertEqual(model.zone_number(8), 2)
        self.assertEqual(model.zone_number(250), 50)


class TestCheck(unittest.TestCase):
    def test_field_order(self):
        self.assertEqual(field_names(model.Check), ["name", "args", "expected"])

    def test_positional_construction(self):
        check = model.Check("Número par", (4,), True)
        self.assertEqual(check.name, "Número par")
        self.assertEqual(check.args, (4,))
        self.assertIs(check.expected, True)

    def test_all_fields_are_required(self):
        with self.assertRaises(TypeError):
            model.Check("só o nome")

    def test_is_frozen(self):
        check = model.Check("a", (), 1)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            check.name = "b"


class TestBoss(unittest.TestCase):
    def test_field_order(self):
        self.assertEqual(
            field_names(model.Boss),
            ["statement", "criteria", "lab_node", "title", "tool", "flag"],
        )

    def test_defaults(self):
        boss = model.Boss()
        self.assertEqual(boss.statement, "")
        self.assertEqual(boss.criteria, ())
        self.assertEqual(boss.lab_node, "")
        self.assertEqual(boss.title, "")
        self.assertEqual(boss.tool, "")
        self.assertEqual(boss.flag, "")

    def test_positional_construction(self):
        boss = model.Boss("enunciado", ("c1", "c2"), "nó", "título", "ferramenta", "FLAG{x}")
        self.assertEqual(boss.statement, "enunciado")
        self.assertEqual(boss.criteria, ("c1", "c2"))
        self.assertEqual(boss.lab_node, "nó")
        self.assertEqual(boss.title, "título")
        self.assertEqual(boss.tool, "ferramenta")
        self.assertEqual(boss.flag, "FLAG{x}")

    def test_is_frozen(self):
        boss = model.Boss(tool="x")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            boss.tool = "y"


class TestExercise(unittest.TestCase):
    def test_field_order(self):
        self.assertEqual(
            field_names(Exercise),
            [
                "type", "prompt", "explanation", "options", "answer", "answers", "items",
                "function", "starter", "checks", "hints", "timeout", "target", "patterns",
                "confirm",
            ],
        )

    def test_phase1_positional_construction_still_works(self):
        ex = Exercise("choice", "?", "porque sim", ("a", "b"), 1, ("x",), ("i", "j"))
        self.assertEqual(ex.type, "choice")
        self.assertEqual(ex.prompt, "?")
        self.assertEqual(ex.explanation, "porque sim")
        self.assertEqual(ex.options, ("a", "b"))
        self.assertEqual(ex.answer, 1)
        self.assertEqual(ex.answers, ("x",))
        self.assertEqual(ex.items, ("i", "j"))

    def test_phase1_keyword_construction_still_works(self):
        ex = Exercise("short", "?", answers=("MAC",))
        self.assertEqual(ex.answers, ("MAC",))
        self.assertEqual(ex.explanation, "")
        self.assertEqual(ex.options, ())
        self.assertIsNone(ex.answer)
        self.assertEqual(ex.items, ())

    def test_new_fields_defaults(self):
        ex = Exercise("choice", "?")
        self.assertEqual(ex.function, "")
        self.assertEqual(ex.starter, "")
        self.assertEqual(ex.checks, ())
        self.assertEqual(ex.hints, ())
        self.assertEqual(ex.timeout, 5.0)
        self.assertIsInstance(ex.timeout, float)
        self.assertEqual(ex.target, "")
        self.assertEqual(ex.patterns, ())
        self.assertIs(ex.confirm, False)

    def test_new_fields_positional_order(self):
        check = model.Check("c", (1,), 2)
        ex = Exercise(
            "code", "?", "", (), None, (), (),
            "is_even", "def is_even(n):\n    pass\n", (check,), ("pista",), 2.5,
            "O teu computador", (r"\d+",), True,
        )
        self.assertEqual(ex.function, "is_even")
        self.assertEqual(ex.starter, "def is_even(n):\n    pass\n")
        self.assertEqual(ex.checks, (check,))
        self.assertEqual(ex.hints, ("pista",))
        self.assertEqual(ex.timeout, 2.5)
        self.assertEqual(ex.target, "O teu computador")
        self.assertEqual(ex.patterns, (r"\d+",))
        self.assertIs(ex.confirm, True)

    def test_new_fields_by_keyword(self):
        ex = Exercise("mission", "?", target="A tua máquina", confirm=True, hints=("a", "b"))
        self.assertEqual(ex.target, "A tua máquina")
        self.assertIs(ex.confirm, True)
        self.assertEqual(ex.hints, ("a", "b"))

    def test_is_frozen(self):
        ex = Exercise("choice", "?")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            ex.timeout = 1.0


class TestLevel(unittest.TestCase):
    def test_field_order(self):
        self.assertEqual(
            field_names(Level),
            [
                "id", "world", "number", "title", "kind", "roadmap", "cards", "exercises",
                "links", "reference", "boss",
            ],
        )

    def test_phase1_positional_construction_still_works(self):
        card = Card("t", "x")
        ex = Exercise("truefalse", "?", answer=True)
        link = Link("l", "https://example.org")
        level = Level("m01-n001", 1, 1, "Título", "lesson", "Tópico", (card,), (ex,), (link,))
        self.assertEqual(level.id, "m01-n001")
        self.assertEqual(level.world, 1)
        self.assertEqual(level.number, 1)
        self.assertEqual(level.title, "Título")
        self.assertEqual(level.kind, "lesson")
        self.assertEqual(level.roadmap, "Tópico")
        self.assertEqual(level.cards, (card,))
        self.assertEqual(level.exercises, (ex,))
        self.assertEqual(level.links, (link,))

    def test_phase1_keyword_construction_still_works(self):
        level = Level(id="a", world=1, number=1, title="T", kind="lesson", roadmap="R")
        self.assertEqual(level.cards, ())
        self.assertEqual(level.exercises, ())
        self.assertEqual(level.links, ())

    def test_new_fields_defaults(self):
        level = Level("a", 1, 1, "T", "lesson", "R")
        self.assertEqual(level.reference, "")
        self.assertIsNone(level.boss)

    def test_new_fields_positional_order(self):
        boss = model.Boss(tool="scanner", flag="FLAG{a}")
        level = Level("a", 1, 5, "T", "zone_boss", "R", (), (), (), "consulta", boss)
        self.assertEqual(level.reference, "consulta")
        self.assertEqual(level.boss, boss)

    def test_is_frozen(self):
        level = Level("a", 1, 1, "T", "lesson", "R")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            level.reference = "x"


if __name__ == "__main__":
    unittest.main()
