"""Testes de cyberjogo.content (especificação da fase 2, secção 2).

Cada regra das tabelas 2.1, 2.2 e 2.3 tem um caso válido e os casos inválidos.
Os casos inválidos violam uma só regra de cada vez, para o erro esperado ser
inequívoco. Das mensagens só se verifica o que a especificação fixa: contêm o
`where` recebido e, quando o erro é de um campo, o nome do campo entre plicas.
"""

import builtins
import copy
import errno
import io
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cyberjogo import content

WHERE = "pasta-de-teste/nivel-xyz.toml"
REMOVE = object()  # marca um campo a retirar dos dados base

STARTER = "def is_even(n):\n    # escreve aqui o teu código\n    pass\n"


def changed(base: dict, changes: dict) -> dict:
    data = copy.deepcopy(base)
    for key, value in changes.items():
        if value is REMOVE:
            data.pop(key, None)
        else:
            data[key] = value
    return data


def choice_data(**changes) -> dict:
    base = {"type": "choice", "prompt": "?", "options": ["a", "b"], "answer": 0}
    return changed(base, changes)


def code_data(**changes) -> dict:
    base = {
        "type": "code",
        "prompt": "Implementa is_even(n).",
        "function": "is_even",
        "starter": STARTER,
        "checks": [{"name": "Número par", "args": [4], "expected": True}],
    }
    return changed(base, changes)


def mission_data(**changes) -> dict:
    base = {
        "type": "mission",
        "prompt": "Corre o comando hostname e cola aqui o resultado.",
        "target": "O teu próprio computador",
        "patterns": [r"\S+"],
    }
    return changed(base, changes)


def lesson_data(**changes) -> dict:
    base = {
        "id": "m01-n001",
        "world": 1,
        "number": 1,
        "title": "Teste",
        "kind": "lesson",
        "roadmap": "Tópico",
        "reference": "Cartão de consulta.",
        "cards": [{"title": "Cartão", "text": "Texto"}],
        "exercises": [choice_data()],
    }
    return changed(base, changes)


def zone_boss_data(**changes) -> dict:
    base = {
        "id": "m01-n005",
        "world": 1,
        "number": 5,
        "title": "Boss de zona",
        "kind": "zone_boss",
        "roadmap": "Tópico",
        "exercises": [choice_data()],
        "boss": {"tool": "Conversor de bases", "flag": "FLAG{zona_1}"},
    }
    return changed(base, changes)


def world_boss_data(**changes) -> dict:
    base = {
        "id": "m01-n010",
        "world": 1,
        "number": 10,
        "title": "Boss de mundo",
        "kind": "world_boss",
        "roadmap": "Tópico",
        "boss": {
            "statement": "Faz o inventário do teu computador.",
            "criteria": ["Lista o hardware", "Explica o plano"],
            "lab_node": "Posto de trabalho",
            "title": "Técnico de bancada",
        },
    }
    return changed(base, changes)


class ContentCase(unittest.TestCase):
    def assert_message(self, message: str, field) -> None:
        self.assertIn(WHERE, message)
        if field is None:
            return
        fields = (field,) if isinstance(field, str) else field
        self.assertTrue(
            any(f"'{name}'" in message for name in fields),
            f"a mensagem devia nomear {' ou '.join(fields)} entre plicas: {message}",
        )

    def assert_level_error(self, data: dict, field=None) -> None:
        with self.assertRaises(content.ContentError) as caught:
            content.parse_level(data, WHERE)
        self.assert_message(str(caught.exception), field)

    def assert_exercise_error(self, data: dict, field=None) -> None:
        with self.assertRaises(content.ContentError) as caught:
            content.parse_exercise(data, WHERE)
        self.assert_message(str(caught.exception), field)


# --------------------------------------------------------------------------
# 2.1 Nível
# --------------------------------------------------------------------------


class TestLevelBasics(ContentCase):
    def test_valid_lesson_is_parsed(self):
        level = content.parse_level(lesson_data(), WHERE)
        self.assertEqual(level.id, "m01-n001")
        self.assertEqual(level.world, 1)
        self.assertEqual(level.number, 1)
        self.assertEqual(level.title, "Teste")
        self.assertEqual(level.kind, "lesson")
        self.assertEqual(level.roadmap, "Tópico")
        self.assertEqual(len(level.cards), 1)
        self.assertEqual(level.cards[0].title, "Cartão")
        self.assertEqual(level.cards[0].text, "Texto")
        self.assertEqual(len(level.exercises), 1)
        self.assertIsNone(level.boss)

    def test_links_are_parsed(self):
        data = lesson_data(links=[{"label": "Doc", "url": "https://example.org/doc"}])
        level = content.parse_level(data, WHERE)
        self.assertEqual(len(level.links), 1)
        self.assertEqual(level.links[0].label, "Doc")
        self.assertEqual(level.links[0].url, "https://example.org/doc")

    def test_missing_required_fields_are_named(self):
        for name in ("id", "world", "number", "title", "kind", "roadmap"):
            with self.subTest(field=name):
                self.assert_level_error(lesson_data(**{name: REMOVE}), name)

    def test_unknown_kind_is_rejected(self):
        self.assert_level_error(lesson_data(kind="quiz"), "kind")


class TestLevelId(ContentCase):
    def test_valid_ids(self):
        for level_id in ("m01-n001", "a", "0", "9a", "a-b-9", "a--b", "a-"):
            with self.subTest(id=level_id):
                level = content.parse_level(lesson_data(id=level_id), WHERE)
                self.assertEqual(level.id, level_id)

    def test_invalid_ids(self):
        for level_id in ("", "M01-n001", "m01-N001", "-a", "a_b", "a b", "a/b", "a.b", "ação", " a"):
            with self.subTest(id=level_id):
                self.assert_level_error(lesson_data(id=level_id), "id")

    def test_id_must_be_text(self):
        self.assert_level_error(lesson_data(id=7), "id")


class TestWorldAndNumber(ContentCase):
    def test_world_one_is_the_minimum(self):
        self.assertEqual(content.parse_level(lesson_data(world=1), WHERE).world, 1)
        self.assertEqual(content.parse_level(lesson_data(world=10), WHERE).world, 10)

    def test_invalid_world(self):
        for world in (0, -1, True, "1", 1.0):
            with self.subTest(world=world):
                self.assert_level_error(lesson_data(world=world), "world")

    def test_number_one_is_the_minimum(self):
        self.assertEqual(content.parse_level(lesson_data(number=1), WHERE).number, 1)
        self.assertEqual(content.parse_level(lesson_data(number=249), WHERE).number, 249)

    def test_negative_number(self):
        # -1 % 5 == 4: a regra do tipo de nível não é violada, só a do mínimo.
        self.assert_level_error(lesson_data(number=-1), "number")

    def test_number_zero(self):
        # 0 % 5 == 0: usa-se um boss para só a regra do mínimo ser violada.
        self.assert_level_error(zone_boss_data(number=0), "number")

    def test_number_must_be_an_integer(self):
        for number in (True, "1", 1.5):
            with self.subTest(number=number):
                self.assert_level_error(lesson_data(number=number), "number")


class TestKindVersusNumber(ContentCase):
    def test_prg03_lesson_on_a_boss_number_is_an_error(self):
        for number in (5, 10, 15):
            with self.subTest(number=number):
                self.assert_level_error(lesson_data(number=number), "kind")

    def test_prg03_zone_boss_off_a_boss_number_is_an_error(self):
        for number in (1, 4, 6, 9):
            with self.subTest(number=number):
                self.assert_level_error(zone_boss_data(number=number), "kind")

    def test_prg03_world_boss_off_a_boss_number_is_an_error(self):
        for number in (1, 4, 6, 9):
            with self.subTest(number=number):
                self.assert_level_error(world_boss_data(number=number), "kind")

    def test_lesson_on_other_numbers_is_valid(self):
        for number in (1, 4, 6, 9, 11):
            with self.subTest(number=number):
                level = content.parse_level(lesson_data(number=number), WHERE)
                self.assertEqual((level.kind, level.number), ("lesson", number))

    def test_zone_boss_on_multiples_of_five_is_valid(self):
        for number in (5, 10, 15):
            with self.subTest(number=number):
                level = content.parse_level(zone_boss_data(number=number), WHERE)
                self.assertEqual((level.kind, level.number), ("zone_boss", number))

    def test_world_boss_on_multiples_of_five_is_valid(self):
        for number in (5, 10, 30):
            with self.subTest(number=number):
                level = content.parse_level(world_boss_data(number=number), WHERE)
                self.assertEqual((level.kind, level.number), ("world_boss", number))


class TestReference(ContentCase):
    def test_reference_is_stored(self):
        level = content.parse_level(lesson_data(reference="RAM é volátil."), WHERE)
        self.assertIn("RAM é volátil.", level.reference)

    def test_lesson_without_reference_is_an_error(self):
        self.assert_level_error(lesson_data(reference=REMOVE), "reference")

    def test_empty_or_blank_reference_is_an_error(self):
        for text in ("", "   ", "\n\t \n"):
            with self.subTest(text=text):
                self.assert_level_error(lesson_data(reference=text), "reference")

    def test_reference_must_be_text(self):
        self.assert_level_error(lesson_data(reference=3), "reference")

    def test_bosses_do_not_need_reference(self):
        self.assertEqual(content.parse_level(zone_boss_data(), WHERE).kind, "zone_boss")
        self.assertEqual(content.parse_level(world_boss_data(), WHERE).kind, "world_boss")


class TestLevelExercises(ContentCase):
    def test_lesson_needs_at_least_one_exercise(self):
        self.assert_level_error(lesson_data(exercises=REMOVE), "exercises")
        self.assert_level_error(lesson_data(exercises=[]), "exercises")

    def test_zone_boss_needs_at_least_one_exercise(self):
        self.assert_level_error(zone_boss_data(exercises=REMOVE), "exercises")
        self.assert_level_error(zone_boss_data(exercises=[]), "exercises")

    def test_world_boss_with_exercises_is_an_error(self):
        self.assert_level_error(world_boss_data(exercises=[choice_data()]), "exercises")

    def test_world_boss_has_no_exercises(self):
        level = content.parse_level(world_boss_data(), WHERE)
        self.assertEqual(level.exercises, ())

    def test_exercises_keep_content_order(self):
        data = lesson_data(exercises=[choice_data(prompt="um"), mission_data(prompt="dois"),
                                      code_data(prompt="três")])
        level = content.parse_level(data, WHERE)
        self.assertEqual([ex.prompt for ex in level.exercises], ["um", "dois", "três"])
        self.assertEqual([ex.type for ex in level.exercises], ["choice", "mission", "code"])

    def test_error_in_an_exercise_names_where_and_field(self):
        data = lesson_data(exercises=[choice_data(), choice_data(prompt=REMOVE)])
        self.assert_level_error(data, "prompt")


class TestBossTable(ContentCase):
    def test_boss_table_is_forbidden_in_lessons(self):
        data = lesson_data(boss={"tool": "x", "flag": "FLAG{x}"})
        self.assert_level_error(data, "boss")

    def test_zone_boss_requires_boss_table(self):
        self.assert_level_error(zone_boss_data(boss=REMOVE), "boss")

    def test_world_boss_requires_boss_table(self):
        self.assert_level_error(world_boss_data(boss=REMOVE), "boss")

    def test_boss_must_be_a_table(self):
        self.assert_level_error(zone_boss_data(boss="FLAG{x}"), "boss")


class TestZoneBoss(ContentCase):
    def boss(self, **changes) -> dict:
        return zone_boss_data(boss=changed({"tool": "Conversor", "flag": "FLAG{abc}"}, changes))

    def test_valid_zone_boss_is_parsed(self):
        level = content.parse_level(self.boss(tool="Conversor de bases", flag="FLAG{zona_1}"), WHERE)
        self.assertEqual(level.boss.tool, "Conversor de bases")
        self.assertEqual(level.boss.flag, "FLAG{zona_1}")
        self.assertEqual(len(level.exercises), 1)

    def test_tool_is_required_and_not_blank(self):
        for tool in (REMOVE, "", "   ", 5):
            with self.subTest(tool=tool):
                self.assert_level_error(self.boss(tool=tool), "tool")

    def test_valid_flags(self):
        for flag in ("FLAG{a}", "FLAG{Az09_-}", "FLAG{0}", "FLAG{bits-e-bytes_2}"):
            with self.subTest(flag=flag):
                level = content.parse_level(self.boss(flag=flag), WHERE)
                self.assertEqual(level.boss.flag, flag)

    def test_invalid_flags(self):
        flags = (
            "", "FLAG{}", "flag{abc}", "Flag{abc}", "FLAG{a b}", "FLAG{a.b}", "FLAG{ação}",
            "xFLAG{abc}", "FLAG{abc}x", " FLAG{abc}", "FLAG{abc", "FLAGabc}", "FLAG{a}{b}", "abc",
        )
        for flag in flags:
            with self.subTest(flag=flag):
                self.assert_level_error(self.boss(flag=flag), "flag")

    def test_flag_is_required_and_text(self):
        self.assert_level_error(self.boss(flag=REMOVE), "flag")
        self.assert_level_error(self.boss(flag=5), "flag")


class TestWorldBoss(ContentCase):
    BOSS = {
        "statement": "Faz o inventário do teu computador.",
        "criteria": ["Lista o hardware", "Explica o plano"],
        "lab_node": "Posto de trabalho",
        "title": "Técnico de bancada",
    }

    def boss(self, **changes) -> dict:
        return world_boss_data(boss=changed(self.BOSS, changes))

    def test_bos02_valid_world_boss_is_parsed(self):
        level = content.parse_level(self.boss(), WHERE)
        self.assertIn("Faz o inventário do teu computador.", level.boss.statement)
        self.assertEqual(level.boss.criteria, ("Lista o hardware", "Explica o plano"))
        self.assertIsInstance(level.boss.criteria, tuple)
        self.assertEqual(level.boss.lab_node, "Posto de trabalho")
        self.assertEqual(level.boss.title, "Técnico de bancada")
        self.assertEqual(level.title, "Boss de mundo")

    def test_single_criterion_is_enough(self):
        level = content.parse_level(self.boss(criteria=["Só um"]), WHERE)
        self.assertEqual(level.boss.criteria, ("Só um",))

    def test_statement_is_required_and_not_blank(self):
        for statement in (REMOVE, "", "  \n ", 5):
            with self.subTest(statement=statement):
                self.assert_level_error(self.boss(statement=statement), "statement")

    def test_criteria_must_not_be_empty(self):
        for criteria in (REMOVE, [], [""], ["   "]):
            with self.subTest(criteria=criteria):
                self.assert_level_error(self.boss(criteria=criteria), "criteria")

    def test_criteria_must_be_a_list_of_texts(self):
        for criteria in ("Lista o hardware", [1, 2], 5):
            with self.subTest(criteria=criteria):
                self.assert_level_error(self.boss(criteria=criteria), "criteria")

    def test_lab_node_is_required_and_not_blank(self):
        for lab_node in (REMOVE, "", "   ", 5):
            with self.subTest(lab_node=lab_node):
                self.assert_level_error(self.boss(lab_node=lab_node), "lab_node")

    def test_boss_title_is_required_and_not_blank(self):
        for title in (REMOVE, "", "   ", 5):
            with self.subTest(title=title):
                self.assert_level_error(self.boss(title=title), "title")


# --------------------------------------------------------------------------
# Exercícios da fase 1 (as regras mantêm-se)
# --------------------------------------------------------------------------


class TestPhase1Exercises(ContentCase):
    def test_choice_is_parsed(self):
        ex = content.parse_exercise(
            choice_data(options=["a", "b", "c"], answer=2, explanation="porque sim"), WHERE
        )
        self.assertEqual(ex.type, "choice")
        self.assertEqual(ex.prompt, "?")
        self.assertEqual(ex.options, ("a", "b", "c"))
        self.assertEqual(ex.answer, 2)
        self.assertEqual(ex.explanation, "porque sim")

    def test_choice_needs_two_options(self):
        self.assert_exercise_error(choice_data(options=["a"]), "options")

    def test_choice_answer_out_of_range(self):
        self.assert_exercise_error(choice_data(answer=2), "answer")
        self.assert_exercise_error(choice_data(answer=-1), "answer")

    def test_choice_boolean_is_not_an_index(self):
        self.assert_exercise_error(choice_data(answer=True), "answer")

    def test_truefalse_is_parsed(self):
        ex = content.parse_exercise({"type": "truefalse", "prompt": "?", "answer": False}, WHERE)
        self.assertIs(ex.answer, False)

    def test_truefalse_answer_must_be_bool(self):
        self.assert_exercise_error({"type": "truefalse", "prompt": "?", "answer": 1}, "answer")

    def test_short_is_parsed(self):
        data = {"type": "short", "prompt": "?", "answers": ["MAC", "mac address"]}
        self.assertEqual(content.parse_exercise(data, WHERE).answers, ("MAC", "mac address"))

    def test_short_needs_an_answer(self):
        self.assert_exercise_error({"type": "short", "prompt": "?", "answers": []}, "answers")
        self.assert_exercise_error({"type": "short", "prompt": "?"}, "answers")

    def test_order_is_parsed(self):
        data = {"type": "order", "prompt": "?", "items": ["a", "b", "c"]}
        self.assertEqual(content.parse_exercise(data, WHERE).items, ("a", "b", "c"))

    def test_order_items_must_not_repeat(self):
        self.assert_exercise_error({"type": "order", "prompt": "?", "items": ["a", "a"]}, "items")

    def test_order_needs_two_items(self):
        self.assert_exercise_error({"type": "order", "prompt": "?", "items": ["a"]}, "items")

    def test_unknown_exercise_type(self):
        self.assert_exercise_error(choice_data(type="essay"))

    def test_cnt03_unknown_exercise_type_names_the_field(self):
        # [v2] a regra das mensagens vale também para os erros herdados da fase 1.
        for value in ("essay", "", "Choice"):
            with self.subTest(type=value):
                self.assert_exercise_error(choice_data(type=value), "type")

    def test_cnt03_unknown_exercise_type_inside_a_level_names_the_field(self):
        data = lesson_data(exercises=[choice_data(), choice_data(type="essay")])
        self.assert_level_error(data, "type")

    def test_missing_type_and_prompt_are_named(self):
        self.assert_exercise_error(choice_data(type=REMOVE), "type")
        self.assert_exercise_error(choice_data(prompt=REMOVE), "prompt")

    def test_explanation_must_be_text(self):
        self.assert_exercise_error(choice_data(explanation=5), "explanation")


# --------------------------------------------------------------------------
# 2.2 Exercício code
# --------------------------------------------------------------------------


def neutral_starter(name: str) -> str:
    """Starter que compila e contém o texto "def <name>(" para qualquer nome.

    Serve para os testes do campo `function`: a única regra violada é a do nome.
    """
    return f"# def {name}(\nx = 1\n"


class TestCodeExercise(ContentCase):
    def test_cod01_valid_code_exercise_is_parsed(self):
        data = code_data(
            hints=["O operador % dá o resto da divisão."],
            timeout=5,
            explanation="n % 2 == 0 é a forma habitual.",
        )
        ex = content.parse_exercise(data, WHERE)
        self.assertEqual(ex.type, "code")
        self.assertEqual(ex.prompt, "Implementa is_even(n).")
        self.assertEqual(ex.function, "is_even")
        self.assertIn("def is_even(", ex.starter)
        self.assertIn("# escreve aqui o teu código", ex.starter)
        self.assertEqual(ex.explanation, "n % 2 == 0 é a forma habitual.")
        self.assertEqual(ex.hints, ("O operador % dá o resto da divisão.",))
        self.assertEqual(len(ex.checks), 1)
        self.assertEqual(ex.checks[0].name, "Número par")
        self.assertEqual(ex.checks[0].args, (4,))
        self.assertIs(ex.checks[0].expected, True)

    # function

    def test_function_is_required(self):
        self.assert_exercise_error(code_data(function=REMOVE), "function")

    def test_function_must_be_an_identifier(self):
        for name in ("", "2fast", "is-even", "is even", "a.b", "f()"):
            with self.subTest(function=name):
                data = code_data(function=name, starter=neutral_starter(name))
                self.assert_exercise_error(data, "function")

    def test_function_must_not_be_a_keyword(self):
        for name in ("def", "return", "class", "None", "import"):
            with self.subTest(function=name):
                data = code_data(function=name, starter=neutral_starter(name))
                self.assert_exercise_error(data, "function")

    def test_function_must_be_text(self):
        self.assert_exercise_error(code_data(function=5), "function")

    def test_function_with_underscores_and_digits_is_valid(self):
        data = code_data(function="_to_hex2", starter="def _to_hex2(n):\n    pass\n")
        self.assertEqual(content.parse_exercise(data, WHERE).function, "_to_hex2")

    # starter

    def test_starter_is_required(self):
        self.assert_exercise_error(code_data(starter=REMOVE), "starter")

    def test_starter_must_be_text(self):
        self.assert_exercise_error(code_data(starter=5), "starter")

    def test_starter_must_compile(self):
        for starter in (
            "def is_even(n:\n    pass\n",
            "def is_even(n):\npass\n",
            "def is_even(n):\n    return n % 2 ==\n",
        ):
            with self.subTest(starter=starter):
                self.assertRaises(SyntaxError, compile, starter, "<starter>", "exec")
                self.assert_exercise_error(code_data(starter=starter), "starter")

    def test_starter_must_contain_the_function_definition(self):
        for starter in (
            "def other(n):\n    pass\n",
            "def is_even_number(n):\n    pass\n",
            "def is_even (n):\n    pass\n",
            "is_even = lambda n: None\n",
            "",
        ):
            with self.subTest(starter=starter):
                self.assert_exercise_error(code_data(starter=starter), "starter")

    def test_starter_may_have_more_than_the_function(self):
        starter = "import math\n\nLIMIT = 3\n\n\ndef is_even(n):\n    pass\n"
        ex = content.parse_exercise(code_data(starter=starter), WHERE)
        self.assertIn("def is_even(", ex.starter)
        self.assertIn("import math", ex.starter)

    # checks

    def test_checks_are_required(self):
        self.assert_exercise_error(code_data(checks=REMOVE), "checks")

    def test_checks_must_have_at_least_one(self):
        self.assert_exercise_error(code_data(checks=[]), "checks")

    def test_checks_must_be_a_list_of_tables(self):
        for checks in ("x", {"args": [1], "expected": 1}, [1], ["x"]):
            with self.subTest(checks=checks):
                self.assert_exercise_error(code_data(checks=checks), "checks")

    def test_check_needs_args(self):
        self.assert_exercise_error(code_data(checks=[{"expected": True}]), ("args", "checks"))

    def test_check_args_must_be_a_list(self):
        for args in (4, "4", {"n": 4}):
            with self.subTest(args=args):
                data = code_data(checks=[{"args": args, "expected": True}])
                self.assert_exercise_error(data, ("args", "checks"))

    def test_check_needs_expected(self):
        self.assert_exercise_error(code_data(checks=[{"args": [4]}]), ("expected", "checks"))

    def test_error_in_a_later_check_is_detected(self):
        checks = [{"args": [4], "expected": True}, {"args": [3]}]
        self.assert_exercise_error(code_data(checks=checks), ("expected", "checks"))

    def test_check_args_are_stored_as_a_tuple(self):
        checks = [{"args": [4, "x", 2.5, True], "expected": 1}]
        ex = content.parse_exercise(code_data(checks=checks), WHERE)
        self.assertIsInstance(ex.checks[0].args, tuple)
        self.assertEqual(ex.checks[0].args, (4, "x", 2.5, True))

    def test_check_args_may_be_empty(self):
        ex = content.parse_exercise(code_data(checks=[{"args": [], "expected": 1}]), WHERE)
        self.assertEqual(ex.checks[0].args, ())
        self.assertIsInstance(ex.checks[0].args, tuple)

    def test_checks_are_a_tuple_in_content_order(self):
        checks = [
            {"name": "b", "args": [1], "expected": False},
            {"name": "a", "args": [2], "expected": True},
            {"name": "c", "args": [3], "expected": False},
        ]
        ex = content.parse_exercise(code_data(checks=checks), WHERE)
        self.assertIsInstance(ex.checks, tuple)
        self.assertEqual([c.name for c in ex.checks], ["b", "a", "c"])
        self.assertEqual([c.args for c in ex.checks], [(1,), (2,), (3,)])
        self.assertEqual([c.expected for c in ex.checks], [False, True, False])

    def test_expected_is_kept_as_it_came(self):
        values = ("texto", 7, 2.5, True, [1, [2, 3]], {"a": 1, "b": [1, 2]})
        for value in values:
            with self.subTest(expected=value):
                checks = [{"args": [1], "expected": copy.deepcopy(value)}]
                ex = content.parse_exercise(code_data(checks=checks), WHERE)
                self.assertEqual(ex.checks[0].expected, value)
                self.assertIs(type(ex.checks[0].expected), type(value))

    def test_falsy_expected_values_are_not_missing(self):
        for value in (False, 0, "", [], {}, 0.0):
            with self.subTest(expected=value):
                checks = [{"args": [1], "expected": copy.deepcopy(value)}]
                ex = content.parse_exercise(code_data(checks=checks), WHERE)
                self.assertEqual(ex.checks[0].expected, value)
                self.assertIs(type(ex.checks[0].expected), type(value))

    def test_default_check_names_count_from_one(self):
        checks = [
            {"args": [1], "expected": False},
            {"name": "Com nome", "args": [2], "expected": True},
            {"args": [3], "expected": False},
        ]
        ex = content.parse_exercise(code_data(checks=checks), WHERE)
        self.assertEqual([c.name for c in ex.checks], ["Teste 1", "Com nome", "Teste 3"])

    def test_check_name_must_be_text(self):
        checks = [{"name": 5, "args": [1], "expected": False}]
        self.assert_exercise_error(code_data(checks=checks), ("name", "checks"))

    # hints

    def test_hints_default_to_empty(self):
        self.assertEqual(content.parse_exercise(code_data(), WHERE).hints, ())

    def test_cod05_hints_keep_their_order(self):
        ex = content.parse_exercise(code_data(hints=["primeira", "segunda", "terceira"]), WHERE)
        self.assertIsInstance(ex.hints, tuple)
        self.assertEqual(ex.hints, ("primeira", "segunda", "terceira"))

    def test_invalid_hints(self):
        for hints in ([""], ["ok", "   "], "uma pista", [1], ["ok", 2], 5):
            with self.subTest(hints=hints):
                self.assert_exercise_error(code_data(hints=hints), "hints")

    # timeout

    def test_cod03_timeout_defaults_to_five_seconds(self):
        ex = content.parse_exercise(code_data(), WHERE)
        self.assertEqual(ex.timeout, 5.0)
        self.assertIsInstance(ex.timeout, float)

    def test_cod03_timeout_is_stored_as_float(self):
        for value in (5, 1, 60, 2.5, 0.25, 60.0):
            with self.subTest(timeout=value):
                ex = content.parse_exercise(code_data(timeout=value), WHERE)
                self.assertIsInstance(ex.timeout, float)
                self.assertEqual(ex.timeout, float(value))

    def test_cod03_timeout_out_of_bounds(self):
        for value in (0, 0.0, -1, -0.5, 61, 60.001, 3600):
            with self.subTest(timeout=value):
                self.assert_exercise_error(code_data(timeout=value), "timeout")

    def test_cod03_timeout_must_be_a_number(self):
        for value in (True, False, "5", [5]):
            with self.subTest(timeout=value):
                self.assert_exercise_error(code_data(timeout=value), "timeout")

    # função repetida no nível

    def test_duplicate_function_in_a_lesson_is_an_error(self):
        data = lesson_data(exercises=[code_data(), choice_data(), code_data(prompt="Outra vez.")])
        self.assert_level_error(data)

    def test_duplicate_function_in_a_zone_boss_is_an_error(self):
        self.assert_level_error(zone_boss_data(exercises=[code_data(), code_data()]))

    def test_different_functions_in_a_level_are_valid(self):
        other = code_data(function="is_odd", starter="def is_odd(n):\n    pass\n")
        level = content.parse_level(lesson_data(exercises=[code_data(), other]), WHERE)
        self.assertEqual([ex.function for ex in level.exercises], ["is_even", "is_odd"])


# --------------------------------------------------------------------------
# 2.3 Exercício mission
# --------------------------------------------------------------------------


class TestMissionExercise(ContentCase):
    def test_mis02_valid_mission_with_patterns_is_parsed(self):
        data = mission_data(
            patterns=[r"^inet\s", r"\d+\.\d+"],
            hints=["No Windows e no Linux o comando é o mesmo."],
            explanation="O hostname é o nome da máquina na rede.",
        )
        ex = content.parse_exercise(data, WHERE)
        self.assertEqual(ex.type, "mission")
        self.assertEqual(ex.prompt, "Corre o comando hostname e cola aqui o resultado.")
        self.assertEqual(ex.target, "O teu próprio computador")
        self.assertIsInstance(ex.patterns, tuple)
        self.assertEqual(ex.patterns, (r"^inet\s", r"\d+\.\d+"))
        self.assertIs(ex.confirm, False)
        self.assertEqual(ex.hints, ("No Windows e no Linux o comando é o mesmo.",))
        self.assertEqual(ex.explanation, "O hostname é o nome da máquina na rede.")

    def test_mis02_valid_mission_with_confirm_is_parsed(self):
        ex = content.parse_exercise(mission_data(patterns=REMOVE, confirm=True), WHERE)
        self.assertEqual(ex.patterns, ())
        self.assertIs(ex.confirm, True)
        self.assertEqual(ex.target, "O teu próprio computador")

    # target

    def test_mis03_target_is_required_with_patterns(self):
        self.assert_exercise_error(mission_data(target=REMOVE), "target")

    def test_mis03_target_is_required_with_confirm(self):
        data = mission_data(patterns=REMOVE, confirm=True, target=REMOVE)
        self.assert_exercise_error(data, "target")

    def test_mis03_target_must_not_be_blank(self):
        for target in ("", "   ", "\n"):
            with self.subTest(target=target):
                self.assert_exercise_error(mission_data(target=target), "target")

    def test_mis03_target_must_be_text(self):
        self.assert_exercise_error(mission_data(target=5), "target")

    # patterns

    def test_pattern_must_compile(self):
        for pattern in ("(", "[a-", "*abc", r"(?P<x>a)(?P<x>b)"):
            with self.subTest(pattern=pattern):
                self.assertRaises(re.error, re.compile, pattern)
                self.assert_exercise_error(mission_data(patterns=[pattern]), "patterns")

    def test_invalid_pattern_after_a_valid_one(self):
        self.assert_exercise_error(mission_data(patterns=[r"\S+", "("]), "patterns")

    def test_patterns_must_be_non_empty_texts(self):
        for patterns in ([""], [r"\S+", "  "], [1], r"\S+", 5):
            with self.subTest(patterns=patterns):
                self.assert_exercise_error(mission_data(patterns=patterns), "patterns")

    # confirm

    def test_confirm_must_be_bool(self):
        for confirm in ("true", 1, 0, "sim"):
            with self.subTest(confirm=confirm):
                data = mission_data(patterns=REMOVE, confirm=confirm)
                self.assert_exercise_error(data, "confirm")

    # coerência (as quatro combinações)

    def test_coherence_patterns_without_confirm_is_valid(self):
        ex = content.parse_exercise(mission_data(patterns=[r"\d+"]), WHERE)
        self.assertEqual((ex.patterns, ex.confirm), ((r"\d+",), False))

    def test_coherence_patterns_with_confirm_false_is_valid(self):
        ex = content.parse_exercise(mission_data(patterns=[r"\d+"], confirm=False), WHERE)
        self.assertEqual((ex.patterns, ex.confirm), ((r"\d+",), False))

    def test_coherence_confirm_without_patterns_is_valid(self):
        ex = content.parse_exercise(mission_data(patterns=REMOVE, confirm=True), WHERE)
        self.assertEqual((ex.patterns, ex.confirm), ((), True))

    def test_coherence_patterns_and_confirm_is_an_error(self):
        self.assert_exercise_error(mission_data(patterns=[r"\d+"], confirm=True))

    def test_coherence_neither_patterns_nor_confirm_is_an_error(self):
        self.assert_exercise_error(mission_data(patterns=REMOVE))
        self.assert_exercise_error(mission_data(patterns=REMOVE, confirm=False))

    def test_coherence_empty_patterns_without_confirm_is_an_error(self):
        self.assert_exercise_error(mission_data(patterns=[]))
        self.assert_exercise_error(mission_data(patterns=[], confirm=False))

    # hints

    def test_mission_hints_default_to_empty(self):
        self.assertEqual(content.parse_exercise(mission_data(), WHERE).hints, ())

    def test_mission_hints_keep_their_order(self):
        ex = content.parse_exercise(mission_data(hints=["um", "dois"]), WHERE)
        self.assertEqual(ex.hints, ("um", "dois"))

    def test_mission_invalid_hints(self):
        for hints in ([""], ["ok", " "], "uma pista", [1]):
            with self.subTest(hints=hints):
                self.assert_exercise_error(mission_data(hints=hints), "hints")


# --------------------------------------------------------------------------
# load_levels
# --------------------------------------------------------------------------

LESSON_TOML = """
id = "{id}"
world = {world}
number = {number}
title = "Teste"
kind = "lesson"
roadmap = "Tópico"
reference = "Cartão de consulta."

[[cards]]
title = "Cartão"
text = "Texto"

[[exercises]]
type = "choice"
prompt = "?"
options = ["a", "b"]
answer = 0
"""

WORLD_BOSS_TOML = """
id = "{id}"
world = {world}
number = {number}
title = "Boss de mundo"
kind = "world_boss"
roadmap = "Tópico"

[boss]
statement = "Faz o inventário do teu computador."
criteria = ["Lista o hardware", "Explica o plano"]
lab_node = "Posto de trabalho"
title = "Técnico de bancada"
"""

ZONE_BOSS_TOML = """
id = "{id}"
world = {world}
number = {number}
title = "Boss de zona"
kind = "zone_boss"
roadmap = "Tópico"

[boss]
tool = "Conversor de bases"
flag = "FLAG{{zona_{number}}}"

[[exercises]]
type = "truefalse"
prompt = "?"
answer = true
"""

# O exemplo de `code` e o de `mission` são os da especificação (2.2 e 2.3).
CODE_AND_MISSION_TOML = LESSON_TOML + '''
[[exercises]]
type = "code"
prompt = "Implementa is_even(n), que devolve True se n for par."
function = "is_even"
starter = """
def is_even(n):
    # escreve aqui o teu código
    pass
"""
hints = ["O operador % dá o resto da divisão."]
timeout = 5
explanation = "n % 2 == 0 é a forma habitual."

[[exercises.checks]]
name = "Número par"
args = [4]
expected = true

[[exercises.checks]]
args = [7]
expected = false

[[exercises]]
type = "mission"
prompt = "Corre o comando hostname no teu terminal e cola aqui o resultado."
target = "O teu próprio computador"
patterns = ['\\S+']
hints = ["No Windows e no Linux o comando é o mesmo."]
explanation = "O hostname é o nome da máquina na rede."
'''


def lesson_toml(level_id: str, number: int, world: int = 1) -> str:
    return LESSON_TOML.format(id=level_id, number=number, world=world)


def world_boss_toml(level_id: str, number: int, world: int = 1) -> str:
    return WORLD_BOSS_TOML.format(id=level_id, number=number, world=world)


def zone_boss_toml(level_id: str, number: int, world: int = 1) -> str:
    return ZONE_BOSS_TOML.format(id=level_id, number=number, world=world)


def code_and_mission_toml() -> str:
    return CODE_AND_MISSION_TOML.format(id="t1", number=1, world=1)


class TestLoadLevels(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def load_error(self) -> str:
        with self.assertRaises(content.ContentError) as caught:
            content.load_levels(self.root)
        return str(caught.exception)

    def assert_error(self, *fragments: str) -> None:
        message = self.load_error()
        for fragment in fragments:
            self.assertIn(fragment, message)

    def assert_error_names_one_of(self, *names: str, field: str | None = None) -> None:
        message = self.load_error()
        self.assertTrue(
            any(name in message for name in names),
            f"a mensagem devia indicar um destes ficheiros {names}: {message}",
        )
        if field is not None:
            self.assertIn(f"'{field}'", message)

    # fase 1

    def test_valid_level(self):
        self.write("a.toml", lesson_toml("t1", 1))
        (level,) = content.load_levels(self.root)
        self.assertEqual(level.id, "t1")
        self.assertEqual(level.number, 1)
        self.assertEqual(level.exercises[0].options, ("a", "b"))
        self.assertIn("Cartão de consulta.", level.reference)

    def test_empty_folder_is_an_error(self):
        self.load_error()

    def test_cnt03_invalid_toml_names_the_file(self):
        self.write("a.toml", "id = ")
        self.assert_error("a.toml")

    def test_cnt03_missing_field_names_file_and_field(self):
        self.write("a.toml", lesson_toml("t1", 1).replace('title = "Teste"\n', ""))
        self.assert_error("a.toml", "'title'")

    def test_cnt03_error_in_second_file_names_that_file(self):
        self.write("bom.toml", lesson_toml("t1", 1))
        self.write("mau.toml", lesson_toml("t2", 2).replace('roadmap = "Tópico"\n', ""))
        self.assert_error("mau.toml", "'roadmap'")

    def test_cnt03_boolean_answer_names_file_and_field(self):
        self.write("a.toml", lesson_toml("t1", 1).replace("answer = 0", "answer = true"))
        self.assert_error("a.toml", "'answer'")

    def test_cnt03_answer_out_of_range_names_file_and_field(self):
        self.write("a.toml", lesson_toml("t1", 1).replace("answer = 0", "answer = 2"))
        self.assert_error("a.toml", "'answer'")

    def test_unknown_exercise_type_is_an_error(self):
        self.write("a.toml", lesson_toml("t1", 1).replace('type = "choice"', 'type = "essay"'))
        self.assert_error("a.toml")

    def test_cnt03_unknown_exercise_type_names_file_and_field(self):
        self.write("a.toml", lesson_toml("t1", 1).replace('type = "choice"', 'type = "essay"'))
        self.assert_error("a.toml", "'type'")

    def test_cnt03_duplicate_id_names_a_file_and_the_field(self):
        self.write("a.toml", lesson_toml("t1", 1))
        self.write("b.toml", lesson_toml("t1", 2))
        self.assert_error_names_one_of("a.toml", "b.toml", field="id")

    def test_cnt03_duplicate_id_in_different_worlds_names_a_file_and_the_field(self):
        self.write("mundo-01/a.toml", lesson_toml("t1", 1))
        self.write("mundo-02/b.toml", lesson_toml("t1", 6, world=2))
        self.assert_error_names_one_of("a.toml", "b.toml", field="id")

    def test_cnt03_duplicate_number_names_a_file_and_the_field(self):
        self.write("a.toml", lesson_toml("t1", 1))
        self.write("b.toml", lesson_toml("t2", 1))
        self.assert_error_names_one_of("a.toml", "b.toml", field="number")

    def test_cnt03_duplicate_number_across_worlds_names_a_file_and_the_field(self):
        # O número é único em todo o jogo: não recomeça em cada mundo.
        self.write("mundo-01/a.toml", lesson_toml("t1", 1))
        self.write("mundo-02/b.toml", lesson_toml("t2", 1, world=2))
        self.assert_error_names_one_of("a.toml", "b.toml", field="number")

    def test_same_number_is_not_reported_when_numbers_differ(self):
        # Controlo: dois níveis diferentes em mundos diferentes carregam sem erro.
        self.write("mundo-01/a.toml", lesson_toml("t1", 1))
        self.write("mundo-02/b.toml", lesson_toml("t2", 6, world=2))
        self.assertEqual([lv.number for lv in content.load_levels(self.root)], [1, 6])

    def test_cnt03_level_without_exercises_names_file_and_field(self):
        self.write("a.toml", lesson_toml("t1", 1).split("[[exercises]]")[0])
        self.assert_error("a.toml", "'exercises'")

    def test_duplicate_id_is_an_error(self):
        self.write("a.toml", lesson_toml("t1", 1))
        self.write("b.toml", lesson_toml("t1", 2))
        self.assert_error_names_one_of("a.toml", "b.toml")

    def test_duplicate_number_is_an_error(self):
        self.write("a.toml", lesson_toml("t1", 1))
        self.write("b.toml", lesson_toml("t2", 1))
        self.assert_error_names_one_of("a.toml", "b.toml")

    def test_levels_sorted_by_number(self):
        self.write("a.toml", lesson_toml("t3", 3))
        self.write("b.toml", lesson_toml("t1", 1))
        self.write("c.toml", lesson_toml("t2", 2))
        self.assertEqual([lv.id for lv in content.load_levels(self.root)], ["t1", "t2", "t3"])

    def test_levels_in_world_subfolders_are_loaded(self):
        self.write("mundo-01/nivel-001.toml", lesson_toml("m01-n001", 1))
        self.write("mundo-01/nivel-002.toml", lesson_toml("m01-n002", 2))
        self.write("mundo-02/nivel-011.toml", lesson_toml("m02-n011", 11, world=2))
        levels = content.load_levels(self.root)
        self.assertEqual([lv.id for lv in levels], ["m01-n001", "m01-n002", "m02-n011"])
        self.assertEqual([lv.world for lv in levels], [1, 1, 2])

    # regras novas

    def test_cnt03_lesson_without_reference_names_file_and_field(self):
        text = lesson_toml("t1", 1).replace('reference = "Cartão de consulta."\n', "")
        self.write("sem-consulta.toml", text)
        self.assert_error("sem-consulta.toml", "'reference'")

    def test_cnt03_kind_versus_number_names_file_and_field(self):
        self.write("cinco.toml", lesson_toml("t5", 5))
        self.assert_error("cinco.toml", "'kind'")

    def test_cnt03_invalid_id_names_file_and_field(self):
        self.write("a.toml", lesson_toml("Nivel_1", 1))
        self.assert_error("a.toml", "'id'")

    def test_code_and_mission_from_toml(self):
        self.write("a.toml", code_and_mission_toml())
        (level,) = content.load_levels(self.root)
        self.assertEqual([ex.type for ex in level.exercises], ["choice", "code", "mission"])
        code, mission = level.exercises[1], level.exercises[2]
        self.assertEqual(code.function, "is_even")
        self.assertIn("def is_even(n):", code.starter)
        self.assertEqual(code.timeout, 5.0)
        self.assertIsInstance(code.timeout, float)
        self.assertEqual(code.hints, ("O operador % dá o resto da divisão.",))
        self.assertEqual([c.name for c in code.checks], ["Número par", "Teste 2"])
        self.assertEqual([c.args for c in code.checks], [(4,), (7,)])
        self.assertEqual([c.expected for c in code.checks], [True, False])
        self.assertEqual(mission.target, "O teu próprio computador")
        self.assertEqual(mission.patterns, (r"\S+",))
        self.assertIs(mission.confirm, False)

    def test_cnt03_code_error_from_toml_names_file_and_field(self):
        self.write("codigo.toml", code_and_mission_toml().replace("timeout = 5", "timeout = 61"))
        self.assert_error("codigo.toml", "'timeout'")

    def test_cnt03_mission_error_from_toml_names_file_and_field(self):
        text = code_and_mission_toml().replace('target = "O teu próprio computador"\n', "")
        self.write("missao.toml", text)
        self.assert_error("missao.toml", "'target'")

    def test_zone_and_world_boss_from_toml(self):
        self.write("n004.toml", lesson_toml("t4", 4))
        self.write("n005.toml", zone_boss_toml("t5", 5))
        self.write("n010.toml", world_boss_toml("t10", 10))
        levels = content.load_levels(self.root)
        self.assertEqual([lv.kind for lv in levels], ["lesson", "zone_boss", "world_boss"])
        self.assertEqual(levels[1].boss.tool, "Conversor de bases")
        self.assertEqual(levels[1].boss.flag, "FLAG{zona_5}")
        self.assertEqual(levels[2].boss.criteria, ("Lista o hardware", "Explica o plano"))
        self.assertEqual(levels[2].boss.lab_node, "Posto de trabalho")
        self.assertEqual(levels[2].boss.title, "Técnico de bancada")
        self.assertEqual(levels[2].exercises, ())

    def test_non_toml_files_are_ignored(self):
        self.write("mundo-01/nivel-001.toml", lesson_toml("m01-n001", 1))
        self.write("mundo-01/notas.txt", "isto não é um nível")
        self.write("mundo-01/solucoes/m01-n001-ex02.py", "def is_even(n):\n    return n % 2 == 0\n")
        self.write("mundo-01/solucoes/m01-n001-ex03.txt", "id = ")
        self.write("mundo-01/nivel-002.toml.bak", "id = ")
        self.write("LEIAME.md", "# Conteúdo")
        levels = content.load_levels(self.root)
        self.assertEqual([lv.id for lv in levels], ["m01-n001"])

    def test_folder_with_only_non_toml_files_is_an_error(self):
        self.write("notas.txt", lesson_toml("t1", 1))
        self.load_error()

    # boss de mundo: no máximo um por mundo, com o maior número do mundo

    def test_prg03_world_boss_with_highest_number_is_valid(self):
        self.write("a.toml", lesson_toml("t4", 4))
        self.write("b.toml", zone_boss_toml("t5", 5))
        self.write("c.toml", lesson_toml("t9", 9))
        self.write("d.toml", world_boss_toml("t10", 10))
        levels = content.load_levels(self.root)
        self.assertEqual([lv.kind for lv in levels], ["lesson", "zone_boss", "lesson", "world_boss"])

    def test_prg03_world_without_world_boss_is_valid(self):
        self.write("a.toml", lesson_toml("t4", 4))
        self.write("b.toml", zone_boss_toml("t5", 5))
        self.write("c.toml", lesson_toml("t6", 6))
        levels = content.load_levels(self.root)
        self.assertEqual([lv.number for lv in levels], [4, 5, 6])

    def test_prg03_two_world_bosses_in_a_world_is_an_error(self):
        self.write("cinco.toml", world_boss_toml("t5", 5))
        self.write("dez.toml", world_boss_toml("t10", 10))
        self.assert_error_names_one_of("cinco.toml", "dez.toml")

    def test_prg03_world_boss_followed_by_a_lesson_is_an_error(self):
        self.write("boss.toml", world_boss_toml("t5", 5))
        self.write("depois.toml", lesson_toml("t6", 6))
        self.assert_error_names_one_of("boss.toml", "depois.toml")

    def test_prg03_world_boss_followed_by_a_zone_boss_is_an_error(self):
        self.write("boss.toml", world_boss_toml("t5", 5))
        self.write("depois.toml", zone_boss_toml("t10", 10))
        self.assert_error_names_one_of("boss.toml", "depois.toml")

    def test_prg03_world_boss_rule_is_per_world(self):
        # O boss do mundo 1 tem o maior número do mundo 1, não de todo o conteúdo.
        self.write("mundo-01/a.toml", lesson_toml("m01-n004", 4))
        self.write("mundo-01/b.toml", world_boss_toml("m01-n005", 5))
        self.write("mundo-02/a.toml", lesson_toml("m02-n006", 6, world=2))
        self.write("mundo-02/b.toml", world_boss_toml("m02-n010", 10, world=2))
        levels = content.load_levels(self.root)
        self.assertEqual(
            [(lv.world, lv.kind) for lv in levels],
            [(1, "lesson"), (1, "world_boss"), (2, "lesson"), (2, "world_boss")],
        )

    def test_prg03_world_boss_not_last_in_second_world_is_an_error(self):
        self.write("mundo-01/b.toml", world_boss_toml("m01-n005", 5))
        self.write("mundo-02/boss.toml", world_boss_toml("m02-n010", 10, world=2))
        self.write("mundo-02/depois.toml", lesson_toml("m02-n011", 11, world=2))
        self.assert_error_names_one_of("boss.toml", "depois.toml")


class failing_open:
    """Faz a abertura de um ficheiro falhar com um `OSError`, sem mexer em permissões
    (que não travam o utilizador root).

    A especificação não diz como o ficheiro é aberto, por isso são substituídas as três
    portas de entrada da biblioteca padrão: `open`, `io.open` e `Path.open`. Os outros
    ficheiros abrem-se normalmente.
    """

    def __init__(self, target: Path, error: OSError):
        self.target = os.path.realpath(target)
        self.error = error
        self.attempts = 0
        self.real_open = builtins.open
        self.real_path_open = Path.open

    def is_target(self, file) -> bool:
        try:
            return os.path.realpath(os.fspath(file)) == self.target
        except TypeError:   # descritor de ficheiro, por exemplo
            return False

    def fake_open(self, file, *args, **kwargs):
        if self.is_target(file):
            self.attempts += 1
            raise self.error
        return self.real_open(file, *args, **kwargs)

    def fake_path_open(self, path, *args, **kwargs):
        if self.is_target(path):
            self.attempts += 1
            raise self.error
        return self.real_path_open(path, *args, **kwargs)

    def __enter__(self):
        fake_path_open = self.fake_path_open
        self.patches = [
            mock.patch.object(builtins, "open", self.fake_open),
            mock.patch.object(io, "open", self.fake_open),
            mock.patch.object(Path, "open", lambda path, *a, **k: fake_path_open(path, *a, **k)),
        ]
        for patch in self.patches:
            patch.start()
        return self

    def __exit__(self, *exc_info):
        for patch in reversed(self.patches):
            patch.stop()
        return False


class TestLoadLevelsUnreadableEntriesV5(unittest.TestCase):
    """[v5] Secção 2: uma entrada `.toml` que não pode ser lida dá `ContentError` com o
    caminho na mensagem. Nunca sai um `OSError` de `load_levels`."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def load_error(self) -> str:
        """Mensagem do `ContentError`; um `OSError` que escape falha o teste pelo nome."""
        try:
            content.load_levels(self.root)
        except content.ContentError as error:
            self.assertNotIsInstance(error, OSError)
            return str(error)
        except OSError as error:
            self.fail(f"saiu um OSError de load_levels: {error!r}")
        self.fail("load_levels devia levantar ContentError")

    # uma pasta cujo nome acaba em .toml

    def test_cnt03_folder_named_like_a_level_file_is_a_content_error(self):
        self.write("a.toml", lesson_toml("t1", 1))
        (self.root / "x.toml").mkdir()
        self.assertIn("x.toml", self.load_error())

    def test_cnt03_folder_named_like_a_level_file_alone_is_a_content_error(self):
        (self.root / "pasta.toml").mkdir()
        self.assertIn("pasta.toml", self.load_error())

    def test_cnt03_folder_named_like_a_level_file_inside_a_world_folder(self):
        self.write("mundo-01/nivel-001.toml", lesson_toml("m01-n001", 1))
        (self.root / "mundo-01" / "nivel-002.toml").mkdir()
        message = self.load_error()
        self.assertIn("nivel-002.toml", message)
        self.assertIn("mundo-01", message)

    def test_cnt03_folder_named_like_a_level_file_with_files_inside(self):
        self.write("a.toml", lesson_toml("t1", 1))
        self.write("x.toml/notas.txt", "isto não é um nível")
        self.assertIn("x.toml", self.load_error())

    def test_cnt03_error_names_the_unreadable_entry_and_not_only_a_good_file(self):
        self.write("bom.toml", lesson_toml("t1", 1))
        (self.root / "avariado.toml").mkdir()
        self.assertIn("avariado.toml", self.load_error())

    def test_folder_whose_name_does_not_end_in_toml_is_still_ignored(self):
        # Controlo: só as entradas acabadas em .toml contam.
        self.write("a.toml", lesson_toml("t1", 1))
        (self.root / "x.toml.d").mkdir()
        (self.root / "solucoes").mkdir()
        self.assertEqual([lv.id for lv in content.load_levels(self.root)], ["t1"])

    # um ficheiro .toml que não pode ser aberto

    def test_cnt03_file_without_read_permission_is_a_content_error(self):
        self.write("bom.toml", lesson_toml("t1", 1))
        secret = self.write("fechado.toml", lesson_toml("t2", 2))
        error = PermissionError(errno.EACCES, "Permission denied", str(secret))
        with failing_open(secret, error) as opened:
            message = self.load_error()
        self.assertGreaterEqual(opened.attempts, 1, "o teste não chegou a simular a falha de leitura")
        self.assertIn("fechado.toml", message)

    def test_cnt03_only_file_without_read_permission_is_a_content_error(self):
        secret = self.write("fechado.toml", lesson_toml("t1", 1))
        error = PermissionError(errno.EACCES, "Permission denied", str(secret))
        with failing_open(secret, error) as opened:
            message = self.load_error()
        self.assertGreaterEqual(opened.attempts, 1, "o teste não chegou a simular a falha de leitura")
        self.assertIn("fechado.toml", message)

    def test_cnt03_any_other_os_error_while_opening_is_a_content_error(self):
        self.write("bom.toml", lesson_toml("t1", 1))
        broken = self.write("mundo-01/disco.toml", lesson_toml("t2", 2))
        for label, error in (
            ("EIO", OSError(errno.EIO, "Input/output error")),
            ("sem errno", OSError("falha de leitura")),
            ("FileNotFoundError", FileNotFoundError(errno.ENOENT, "No such file or directory")),
            ("TimeoutError", TimeoutError("tempo esgotado")),
        ):
            with self.subTest(error=label):
                with failing_open(broken, error) as opened:
                    message = self.load_error()
                self.assertGreaterEqual(opened.attempts, 1, "o teste não chegou a simular a falha de leitura")
                self.assertIn("disco.toml", message)

    def test_file_is_loaded_again_once_it_can_be_read(self):
        # Controlo: sem a falha simulada, o mesmo ficheiro carrega.
        self.write("bom.toml", lesson_toml("t1", 1))
        secret = self.write("fechado.toml", lesson_toml("t2", 2))
        with failing_open(secret, PermissionError(errno.EACCES, "Permission denied")):
            self.load_error()
        self.assertEqual([lv.id for lv in content.load_levels(self.root)], ["t1", "t2"])

    @unittest.skipUnless(
        os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() != 0,
        "as permissões não travam o utilizador root; o caso é coberto pela falha simulada",
    )
    def test_cnt03_file_with_read_permission_removed_is_a_content_error(self):
        self.write("bom.toml", lesson_toml("t1", 1))
        secret = self.write("fechado.toml", lesson_toml("t2", 2))
        secret.chmod(0)
        self.addCleanup(secret.chmod, 0o644)
        self.assertIn("fechado.toml", self.load_error())

    def test_cnt03_dangling_link_named_like_a_level_file_is_a_content_error(self):
        # Outro OSError verdadeiro, que também acontece ao utilizador root.
        self.write("bom.toml", lesson_toml("t1", 1))
        link = self.root / "atalho.toml"
        try:
            link.symlink_to(self.root / "nao-existe.toml")
        except (OSError, NotImplementedError):
            self.skipTest("este sistema não deixa criar ligações simbólicas")
        self.assertIn("atalho.toml", self.load_error())


if __name__ == "__main__":
    unittest.main()
