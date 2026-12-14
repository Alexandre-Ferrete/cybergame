"""Testes de cyberjogo.runner (especificação da fase 2, secção 4 com [v2] e [v3]; COD-01..03).

Usam processos reais e pastas temporárias. O módulo é importado em cada teste,
para a sua falta fazer falhar só estes testes e não a recolha dos restantes.
"""

import importlib
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from cyberjogo.model import Exercise


def load_runner():
    return importlib.import_module("cyberjogo.runner")


def make_check(name: str, args: tuple, expected):
    from cyberjogo.model import Check

    return Check(name, args, expected)


def code_exercise(function: str, checks, timeout: float = 10.0, starter: str = "") -> Exercise:
    """Exercício `code` com checks dados como (nome, args, esperado)."""
    return Exercise(
        "code",
        "?",
        function=function,
        starter=starter or f"def {function}(*args):\n    pass\n",
        checks=tuple(make_check(*c) for c in checks),
        timeout=timeout,
    )


class RunnerCase(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def player_file(self, source: str, name: str = "ex01_f.py") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(source.encode("utf-8"))
        return path

    def run_source(self, source: str, exercise: Exercise):
        return self.runner.run_checks(self.player_file(source), exercise)

    def assert_error_report(self, report) -> None:
        self.assertEqual(report.status, "error")
        self.assertEqual(report.results, ())
        self.assertIs(report.passed, False)


DOUBLE = "def double(n):\n    return n * 2\n"
DOUBLE_CHECKS = [("dois", (2,), 4), ("zero", (0,), 0), ("negativo", (-3,), -6)]


class TestDataTypes(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()

    def test_statuses(self):
        self.assertEqual(self.runner.STATUSES, ("passed", "failed", "timeout", "error"))

    def test_check_result_fields(self):
        result = self.runner.CheckResult("Teste 1", False, "esperado 4, obtido 3")
        self.assertEqual(result.name, "Teste 1")
        self.assertIs(result.passed, False)
        self.assertEqual(result.detail, "esperado 4, obtido 3")

    def test_run_report_fields(self):
        result = self.runner.CheckResult("Teste 1", True, "")
        report = self.runner.RunReport("passed", (result,), "")
        self.assertEqual(report.status, "passed")
        self.assertEqual(report.results, (result,))
        self.assertEqual(report.message, "")

    def test_run_report_passed_only_for_status_passed(self):
        self.assertIs(self.runner.RunReport("passed", (), "").passed, True)
        for status in ("failed", "timeout", "error"):
            with self.subTest(status=status):
                self.assertIs(self.runner.RunReport(status, (), "mensagem").passed, False)

    def test_dataclasses_are_frozen(self):
        result = self.runner.CheckResult("a", True, "")
        report = self.runner.RunReport("passed", (result,), "")
        with self.assertRaises(AttributeError):
            result.passed = False
        with self.assertRaises(AttributeError):
            report.status = "failed"


class TestEnsureFile(RunnerCase):
    STARTER = "def to_hex(n):\n    # escreve aqui o teu código (ação)\n    pass\n"

    def exercise(self) -> Exercise:
        return code_exercise("to_hex", [("a", (255,), "ff")], starter=self.STARTER)

    def test_cod01_creates_the_file_with_the_starter(self):
        path = self.root / "ex01_to_hex.py"
        self.assertIs(self.runner.ensure_file(path, self.exercise()), True)
        self.assertEqual(path.read_text(encoding="utf-8"), self.STARTER)

    def test_cod01_creates_missing_folders(self):
        path = self.root / "trabalho" / "m01-n003" / "ex01_to_hex.py"
        self.assertIs(self.runner.ensure_file(path, self.exercise()), True)
        self.assertTrue(path.is_file())
        self.assertEqual(path.read_text(encoding="utf-8"), self.STARTER)

    def test_cod01_second_call_returns_false(self):
        path = self.root / "ex01_to_hex.py"
        self.runner.ensure_file(path, self.exercise())
        self.assertIs(self.runner.ensure_file(path, self.exercise()), False)
        self.assertEqual(path.read_text(encoding="utf-8"), self.STARTER)

    def test_cod01_never_overwrites_the_player_work(self):
        path = self.root / "ex01_to_hex.py"
        self.runner.ensure_file(path, self.exercise())
        work = "def to_hex(n):\n    return format(n, 'x')\n"
        path.write_text(work, encoding="utf-8")
        self.assertIs(self.runner.ensure_file(path, self.exercise()), False)
        self.assertEqual(path.read_text(encoding="utf-8"), work)

    def test_cod01_existing_empty_file_is_left_alone(self):
        path = self.root / "ex01_to_hex.py"
        path.write_bytes(b"")
        self.assertIs(self.runner.ensure_file(path, self.exercise()), False)
        self.assertEqual(path.read_bytes(), b"")


class TestRunChecksPassed(RunnerCase):
    def test_cod02_all_checks_pass(self):
        report = self.run_source(DOUBLE, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "passed")
        self.assertIs(report.passed, True)
        self.assertEqual(report.message, "")
        self.assertEqual(len(report.results), 3)
        self.assertIsInstance(report.results, tuple)
        for result in report.results:
            self.assertIs(result.passed, True)
            self.assertEqual(result.detail, "")

    def test_cod02_results_keep_content_order_and_names(self):
        checks = [("c", (1,), 2), ("a", (2,), 4), ("b", (3,), 6)]
        report = self.run_source(DOUBLE, code_exercise("double", checks))
        self.assertEqual([r.name for r in report.results], ["c", "a", "b"])

    def test_cod02_results_keep_order_when_some_fail(self):
        checks = [("c", (1,), 2), ("a", (2,), 5), ("b", (3,), 6), ("d", (4,), 0)]
        report = self.run_source(DOUBLE, code_exercise("double", checks))
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.name for r in report.results], ["c", "a", "b", "d"])
        self.assertEqual([r.passed for r in report.results], [True, False, True, False])

    def test_explicit_python_interpreter(self):
        path = self.player_file(DOUBLE)
        report = self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS), python=sys.executable)
        self.assertEqual(report.status, "passed")
        self.assertEqual(len(report.results), 3)

    def test_several_positional_arguments(self):
        source = "def join(a, b, sep):\n    return sep.join([a, b])\n"
        checks = [("um", ("a", "b", "-"), "a-b"), ("dois", ("x", "y", ""), "xy")]
        report = self.run_source(source, code_exercise("join", checks))
        self.assertEqual(report.status, "passed")

    def test_no_arguments(self):
        report = self.run_source("def answer():\n    return 42\n", code_exercise("answer", [("a", (), 42)]))
        self.assertEqual(report.status, "passed")
        self.assertEqual(len(report.results), 1)

    def test_list_and_dict_arguments(self):
        source = "def total(values, extra):\n    return sum(values) + extra['bonus']\n"
        checks = [("a", ([1, 2, 3], {"bonus": 10}), 16)]
        self.assertEqual(self.run_source(source, code_exercise("total", checks)).status, "passed")

    def test_expected_values_of_each_toml_type(self):
        source = (
            "def echo(kind):\n"
            "    return {'str': 'olá', 'int': 7, 'float': 2.5, 'bool': False,\n"
            "            'list': [1, [2, 3]], 'dict': {'a': 1, 'b': [1, 2]}}[kind]\n"
        )
        checks = [
            ("str", ("str",), "olá"), ("int", ("int",), 7), ("float", ("float",), 2.5),
            ("bool", ("bool",), False), ("list", ("list",), [1, [2, 3]]),
            ("dict", ("dict",), {"a": 1, "b": [1, 2]}),
        ]
        report = self.run_source(source, code_exercise("echo", checks))
        self.assertEqual(report.status, "passed")
        self.assertEqual(len(report.results), 6)

    def test_non_ascii_text_goes_and_comes_back_intact(self):
        source = "def shout(text):\n    return text.upper() + ' ✔'\n"
        checks = [("a", ("ação é útil",), "AÇÃO É ÚTIL ✔")]
        self.assertEqual(self.run_source(source, code_exercise("shout", checks)).status, "passed")

    def test_path_with_spaces_and_accents(self):
        path = self.player_file(DOUBLE, name="pasta com espaços/nível/ex01_double.py")
        report = self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "passed")

    def test_tuple_result_equals_expected_list(self):
        source = "def pair(a, b):\n    return (a, b)\n"
        report = self.run_source(source, code_exercise("pair", [("a", (1, 2), [1, 2])]))
        self.assertEqual(report.status, "passed")

    def test_nested_tuples_equal_nested_lists(self):
        source = "def nested():\n    return [(1, 2), (3, (4, (5,))), ()]\n"
        checks = [("a", (), [[1, 2], [3, [4, [5]]], []])]
        self.assertEqual(self.run_source(source, code_exercise("nested", checks)).status, "passed")

    def test_tuple_with_wrong_values_still_fails(self):
        source = "def pair(a, b):\n    return (a, b)\n"
        report = self.run_source(source, code_exercise("pair", [("a", (1, 2), [1, 3])]))
        self.assertEqual(report.status, "failed")
        self.assertIs(report.results[0].passed, False)


class TestRunChecksFailed(RunnerCase):
    def test_cod02_wrong_value_shows_expected_and_obtained(self):
        source = "def name(n):\n    return 'obtido-xyz'\n"
        report = self.run_source(source, code_exercise("name", [("a", (1,), "esperado-abc")]))
        self.assertEqual(report.status, "failed")
        self.assertIs(report.passed, False)
        self.assertEqual(report.message, "")
        (result,) = report.results
        self.assertIs(result.passed, False)
        self.assertIn(repr("esperado-abc"), result.detail)
        self.assertIn(repr("obtido-xyz"), result.detail)

    def test_cod02_wrong_number_shows_expected_and_obtained(self):
        source = "def value(n):\n    return 1234\n"
        report = self.run_source(source, code_exercise("value", [("a", (1,), 9876)]))
        (result,) = report.results
        self.assertIn("9876", result.detail)
        self.assertIn("1234", result.detail)

    def test_cod02_wrong_list_shows_expected_and_obtained(self):
        source = "def values():\n    return [7, 'sete']\n"
        report = self.run_source(source, code_exercise("values", [("a", (), [8, "oito"])]))
        (result,) = report.results
        self.assertIn(repr([8, "oito"]), result.detail)
        self.assertIn(repr([7, "sete"]), result.detail)

    def test_cod02_function_returning_none_fails(self):
        source = "def is_even(n):\n    pass\n"
        report = self.run_source(source, code_exercise("is_even", [("a", (4,), True)]))
        self.assertEqual(report.status, "failed")
        (result,) = report.results
        self.assertIn("True", result.detail)
        self.assertIn("None", result.detail)

    def test_cod02_only_the_wrong_checks_fail(self):
        source = "def is_even(n):\n    return True\n"
        checks = [("par", (4,), True), ("ímpar", (3,), False), ("zero", (0,), True)]
        report = self.run_source(source, code_exercise("is_even", checks))
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.passed for r in report.results], [True, False, True])
        self.assertEqual(report.results[0].detail, "")
        self.assertNotEqual(report.results[1].detail, "")
        self.assertEqual(report.results[2].detail, "")

    def test_cod02_exception_in_one_check_does_not_stop_the_others(self):
        source = (
            "def root(n):\n"
            "    if n < 0:\n"
            "        raise ValueError('negativo')\n"
            "    return n\n"
        )
        checks = [("antes", (1,), 1), ("rebenta", (-1,), 0), ("depois", (2,), 2)]
        report = self.run_source(source, code_exercise("root", checks))
        self.assertEqual(report.status, "failed")
        self.assertEqual(report.message, "")
        self.assertEqual([r.name for r in report.results], ["antes", "rebenta", "depois"])
        self.assertEqual([r.passed for r in report.results], [True, False, True])
        self.assertIn("ValueError", report.results[1].detail)

    def test_cod02_exception_class_name_is_the_one_raised(self):
        source = "def div(a, b):\n    return a // b\n"
        checks = [("zero", (1, 0), 0), ("tipo", ("a", 1), 0)]
        report = self.run_source(source, code_exercise("div", checks))
        self.assertEqual(report.status, "failed")
        self.assertIn("ZeroDivisionError", report.results[0].detail)
        self.assertIn("TypeError", report.results[1].detail)

    def test_cod02_player_defined_exception(self):
        source = (
            "class FalhaDoJogador(Exception):\n    pass\n\n"
            "def f(n):\n    raise FalhaDoJogador('x')\n"
        )
        report = self.run_source(source, code_exercise("f", [("a", (1,), 1)]))
        self.assertEqual(report.status, "failed")
        self.assertIn("FalhaDoJogador", report.results[0].detail)

    def test_cod02_wrong_number_of_parameters_fails_the_check(self):
        source = "def add(a):\n    return a\n"
        report = self.run_source(source, code_exercise("add", [("a", (1, 2), 3)]))
        self.assertEqual(report.status, "failed")
        self.assertIn("TypeError", report.results[0].detail)

    def test_cod02_system_exit_inside_the_function(self):
        source = (
            "import sys\n\n"
            "def f(n):\n"
            "    if n == 0:\n"
            "        sys.exit(3)\n"
            "    return n\n"
        )
        checks = [("antes", (1,), 1), ("sai", (0,), 0), ("depois", (2,), 2)]
        report = self.run_source(source, code_exercise("f", checks))
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.passed for r in report.results], [True, False, True])
        self.assertIn("SystemExit", report.results[1].detail)

    def test_cod02_system_exit_zero_inside_the_function_is_not_a_pass(self):
        source = "def f(n):\n    raise SystemExit(0)\n"
        report = self.run_source(source, code_exercise("f", [("a", (1,), 1), ("b", (2,), 2)]))
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.passed for r in report.results], [False, False])
        self.assertIn("SystemExit", report.results[0].detail)

    def test_result_that_is_not_plain_data_fails_without_raising(self):
        source = "def unique(values):\n    return set(values)\n"
        report = self.run_source(source, code_exercise("unique", [("a", ([5, 5],), [5])]))
        self.assertEqual(report.status, "failed")
        (result,) = report.results
        self.assertIs(result.passed, False)
        self.assertIn(repr([5]), result.detail)
        self.assertIn(repr({5}), result.detail)

    def test_function_reading_stdin_does_not_block_the_game(self):
        source = "def ask(n):\n    return input()\n"
        exercise = code_exercise("ask", [("a", (1,), "x")], timeout=5.0)
        report = self.run_source(source, exercise)
        self.assertEqual(report.status, "failed")
        self.assertIn("EOFError", report.results[0].detail)


class TestRunChecksTimeout(RunnerCase):
    TIMEOUT = 1.0

    def timed(self, source: str, exercise: Exercise):
        path = self.player_file(source)
        start = time.monotonic()
        report = self.runner.run_checks(path, exercise)
        return report, time.monotonic() - start

    def assert_timeout(self, report, elapsed: float) -> None:
        self.assertEqual(report.status, "timeout")
        self.assertEqual(report.results, ())
        self.assertTrue(report.message.strip())
        self.assertIs(report.passed, False)
        self.assertLess(elapsed, self.TIMEOUT + 3)

    def test_cod03_infinite_loop_in_the_function(self):
        source = "def spin(n):\n    while True:\n        pass\n"
        exercise = code_exercise("spin", [("a", (1,), 1)], timeout=self.TIMEOUT)
        self.assert_timeout(*self.timed(source, exercise))

    def test_cod03_infinite_loop_at_import(self):
        source = "while True:\n    pass\n\ndef spin(n):\n    return n\n"
        exercise = code_exercise("spin", [("a", (1,), 1)], timeout=self.TIMEOUT)
        self.assert_timeout(*self.timed(source, exercise))

    def test_cod03_timeout_in_a_later_check_gives_no_results(self):
        source = "def spin(n):\n    while n == 0:\n        pass\n    return n\n"
        checks = [("passa", (1,), 1), ("bloqueia", (0,), 0), ("nunca corre", (2,), 2)]
        exercise = code_exercise("spin", checks, timeout=self.TIMEOUT)
        self.assert_timeout(*self.timed(source, exercise))

    def test_cod03_sleeping_function(self):
        source = "import time\n\ndef nap(n):\n    time.sleep(30)\n    return n\n"
        exercise = code_exercise("nap", [("a", (1,), 1)], timeout=self.TIMEOUT)
        self.assert_timeout(*self.timed(source, exercise))

    def test_cod03_timeout_covers_the_whole_run_not_each_check(self):
        # Cada check demora 0,4 s; os cinco juntos passam do limite de 1 s.
        source = "import time\n\ndef slow(n):\n    time.sleep(0.4)\n    return n\n"
        checks = [(f"c{i}", (i,), i) for i in range(5)]
        exercise = code_exercise("slow", checks, timeout=self.TIMEOUT)
        self.assert_timeout(*self.timed(source, exercise))

    def test_cod03_fast_code_is_not_a_timeout(self):
        exercise = code_exercise("double", DOUBLE_CHECKS, timeout=10.0)
        report, _elapsed = self.timed(DOUBLE, exercise)
        self.assertEqual(report.status, "passed")

    @unittest.skipUnless(os.name == "posix", "verificação do processo por PID só em POSIX")
    def test_cod03_child_process_is_terminated(self):
        pid_file = self.root / "pid.txt"
        source = (
            "import os\n"
            f"with open({str(pid_file)!r}, 'w') as handle:\n"
            "    handle.write(str(os.getpid()))\n\n"
            "def spin(n):\n    while True:\n        pass\n"
        )
        exercise = code_exercise("spin", [("a", (1,), 1)], timeout=self.TIMEOUT)
        report, _elapsed = self.timed(source, exercise)
        self.assertEqual(report.status, "timeout")
        pid = int(pid_file.read_text())
        deadline = time.monotonic() + 3
        alive = True
        while alive and time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                alive = False
            else:
                time.sleep(0.05)
        self.assertFalse(alive, "o processo do jogador continua vivo depois do timeout")


class TestRunChecksError(RunnerCase):
    def test_missing_file(self):
        path = self.root / "nao-existe" / "ex01_double.py"
        report = self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)

    def test_syntax_error(self):
        report = self.run_source("def double(n:\n    return n * 2\n", code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("SyntaxError", report.message)

    def test_indentation_error_is_an_import_error(self):
        report = self.run_source("def double(n):\nreturn n * 2\n", code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("IndentationError", report.message)

    def test_exception_at_import(self):
        source = "raise RuntimeError('rebentou ao importar')\n\n" + DOUBLE
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("RuntimeError", report.message)

    def test_other_exception_at_import(self):
        source = DOUBLE + "\nLIMIT = 1 / 0\n"
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("ZeroDivisionError", report.message)

    def test_import_of_missing_module(self):
        source = "import modulo_que_nao_existe_xyz\n\n" + DOUBLE
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("ModuleNotFoundError", report.message)

    def test_sys_exit_at_top_level(self):
        source = "import sys\n\n" + DOUBLE + "\nsys.exit(1)\n"
        self.assert_error_report(self.run_source(source, code_exercise("double", DOUBLE_CHECKS)))

    def test_sys_exit_zero_at_top_level_is_still_an_error(self):
        source = "import sys\n\n" + DOUBLE + "\nsys.exit(0)\n"
        self.assert_error_report(self.run_source(source, code_exercise("double", DOUBLE_CHECKS)))

    def test_sys_exit_before_the_function_is_defined(self):
        source = "import sys\nsys.exit()\n\n" + DOUBLE
        self.assert_error_report(self.run_source(source, code_exercise("double", DOUBLE_CHECKS)))

    def test_missing_function_is_named(self):
        source = "def another_thing(n):\n    return n\n"
        exercise = code_exercise("compute_checksum", [("a", (1,), 1)])
        report = self.run_source(source, exercise)
        self.assert_error_report(report)
        self.assertIn("compute_checksum", report.message)

    def test_empty_file_has_no_function(self):
        exercise = code_exercise("compute_checksum", [("a", (1,), 1)])
        report = self.run_source("", exercise)
        self.assert_error_report(report)
        self.assertIn("compute_checksum", report.message)

    def test_name_bound_to_a_non_callable(self):
        report = self.run_source("double = 5\n", code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)

    def test_file_that_is_not_utf8_does_not_raise(self):
        path = self.root / "ex01_double.py"
        path.write_bytes(b"def double(n):\n    return '\xe9\xe7' * n\n")
        report = self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)

    def test_hard_exit_inside_the_function_does_not_raise_nor_pass(self):
        source = "import os\n\ndef double(n):\n    os._exit(0)\n"
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS))
        self.assertIn(report.status, self.runner.STATUSES)
        self.assertIs(report.passed, False)
        self.assertNotEqual(report.status, "passed")


class TestRunChecksGuarantees(RunnerCase):
    NOISY = (
        "import sys\n"
        "print('a carregar o ficheiro')\n"
        "print('aviso no arranque', file=sys.stderr)\n\n"
        "def double(n):\n"
        "    print('a calcular', n)\n"
        "    print('{\"status\": \"failed\"}')\n"
        "    sys.stderr.write('ruído\\n')\n"
        "    return n * 2\n"
    )

    def test_prints_do_not_change_a_passing_result(self):
        exercise = code_exercise("double", DOUBLE_CHECKS)
        quiet = self.runner.run_checks(self.player_file(DOUBLE, "quiet.py"), exercise)
        noisy = self.runner.run_checks(self.player_file(self.NOISY, "noisy.py"), exercise)
        self.assertEqual(noisy.status, "passed")
        self.assertEqual(noisy, quiet)

    def test_prints_do_not_change_a_failing_result(self):
        checks = [("certo", (2,), 4), ("errado", (2,), 5)]
        exercise = code_exercise("double", checks)
        quiet = self.runner.run_checks(self.player_file(DOUBLE, "quiet.py"), exercise)
        noisy = self.runner.run_checks(self.player_file(self.NOISY, "noisy.py"), exercise)
        self.assertEqual(noisy.status, "failed")
        self.assertEqual([r.passed for r in noisy.results], [True, False])
        self.assertEqual(noisy, quiet)

    def test_large_output_does_not_block_or_change_the_result(self):
        source = (
            "import sys\n\n"
            "def double(n):\n"
            "    print('x' * 300000)\n"
            "    print('y' * 300000, file=sys.stderr)\n"
            "    return n * 2\n"
        )
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS, timeout=20.0))
        self.assertEqual(report.status, "passed")
        self.assertEqual(len(report.results), 3)

    def test_player_file_is_not_modified(self):
        path = self.player_file(self.NOISY)
        before = path.read_bytes()
        self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.runner.run_checks(path, code_exercise("double", [("errado", (2,), 5)]))
        self.assertEqual(path.read_bytes(), before)

    def test_player_file_with_syntax_error_is_not_modified(self):
        path = self.player_file("def double(n:\n")
        before = path.read_bytes()
        self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(path.read_bytes(), before)

    def test_running_twice_gives_the_same_report(self):
        path = self.player_file(DOUBLE)
        exercise = code_exercise("double", [("certo", (2,), 4), ("errado", (2,), 5)])
        self.assertEqual(self.runner.run_checks(path, exercise), self.runner.run_checks(path, exercise))

    def test_edited_file_is_run_again_from_disk(self):
        exercise = code_exercise("double", DOUBLE_CHECKS)
        path = self.player_file("def double(n):\n    return n\n")
        self.assertEqual(self.runner.run_checks(path, exercise).status, "failed")
        path.write_text(DOUBLE, encoding="utf-8")
        self.assertEqual(self.runner.run_checks(path, exercise).status, "passed")

    def test_value_error_for_non_code_exercises(self):
        path = self.player_file(DOUBLE)
        others = (
            Exercise("choice", "?", options=("a", "b"), answer=0),
            Exercise("truefalse", "?", answer=True),
            Exercise("short", "?", answers=("a",)),
            Exercise("order", "?", items=("a", "b")),
            Exercise("mission", "?", target="O teu computador", patterns=(r"\S+",)),
            Exercise("mission", "?", target="O teu computador", confirm=True),
        )
        for exercise in others:
            with self.subTest(type=exercise.type):
                with self.assertRaises(ValueError):
                    self.runner.run_checks(path, exercise)


# --------------------------------------------------------------------------
# [v2] Precisões da secção 4
# --------------------------------------------------------------------------

REPO_ROOT = Path(__file__).resolve().parent.parent

# Programa que faz de "jogo": chama run_checks e escreve o relatório num
# ficheiro, sem imprimir nada. Assim os testes controlam o stdin, o stdout e o
# stderr do processo do jogo, qualquer que seja o ambiente em que a suite corre.
DRIVER = r"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, sys.argv[1])
from cyberjogo import runner
from cyberjogo.model import Check, Exercise

spec = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
exercise = Exercise(
    "code", "?", function=spec["function"],
    starter="def " + spec["function"] + "(*args):\n    pass\n",
    checks=tuple(Check(name, tuple(args), expected) for name, args, expected in spec["checks"]),
    timeout=spec["timeout"],
)
start = time.monotonic()
report = runner.run_checks(Path(spec["player"]), exercise)
elapsed = time.monotonic() - start
Path(sys.argv[3]).write_text(json.dumps({
    "status": report.status,
    "message": report.message,
    "passed": [result.passed for result in report.results],
    "details": [result.detail for result in report.results],
    "elapsed": elapsed,
}), encoding="utf-8")
"""


class DriverCase(RunnerCase):
    """Corre run_checks dentro de um processo "jogo" lançado pelo teste."""

    def driver_command(self, source: str, function: str, checks, timeout: float) -> tuple:
        player = self.player_file(source)
        driver = self.root / "driver.py"
        driver.write_text(DRIVER, encoding="utf-8")
        spec = self.root / "spec.json"
        spec.write_text(
            json.dumps({"player": str(player), "function": function,
                        "checks": [list(c) for c in checks], "timeout": timeout}),
            encoding="utf-8",
        )
        result = self.root / "result.json"
        return [sys.executable, "-B", str(driver), str(REPO_ROOT), str(spec), str(result)], result

    def read_result(self, result: Path, stderr: str = "") -> dict:
        self.assertTrue(result.is_file(), f"o processo do jogo não chegou a devolver um relatório: {stderr}")
        return json.loads(result.read_text(encoding="utf-8"))


class TestTupleConversionV2(RunnerCase):
    """R2: tuplos convertidos em listas também dentro de valores de dicionários."""

    def assert_equal_to_expected(self, body: str, expected) -> None:
        source = f"def f():\n    return {body}\n"
        report = self.run_source(source, code_exercise("f", [("a", (), expected)]))
        self.assertEqual(report.status, "passed", report)

    def test_cod02_tuple_in_a_dict_value_equals_expected_list(self):
        self.assert_equal_to_expected('{"a": (1, 2)}', {"a": [1, 2]})

    def test_cod02_dict_inside_a_list_has_its_tuples_converted(self):
        self.assert_equal_to_expected('[{"a": (1, 2)}, {"b": ()}]', [{"a": [1, 2]}, {"b": []}])

    def test_cod02_tuple_inside_dict_inside_dict_is_converted(self):
        self.assert_equal_to_expected('{"a": {"b": (1, (2, 3))}}', {"a": {"b": [1, [2, 3]]}})

    def test_cod02_dict_inside_a_tuple_has_its_tuples_converted(self):
        self.assert_equal_to_expected('(1, {"a": ("x", {"b": (True,)})})', [1, {"a": ["x", {"b": [True]}]}])

    def test_cod02_list_inside_a_dict_value_has_its_tuples_converted(self):
        self.assert_equal_to_expected('{"a": [(1, 2), (3, 4)]}', {"a": [[1, 2], [3, 4]]})

    def test_cod02_dict_with_a_wrong_tuple_value_still_fails(self):
        source = 'def f():\n    return {"a": (1, 2)}\n'
        report = self.run_source(source, code_exercise("f", [("a", (), {"a": [1, 3]})]))
        self.assertEqual(report.status, "failed")
        self.assertIs(report.results[0].passed, False)

    def test_cod02_dict_with_a_tuple_key_does_not_raise_nor_pass(self):
        # As chaves não são convertidas; um valor TOML nunca tem um tuplo como chave.
        source = "def f():\n    return {(1, 2): (3, 4)}\n"
        report = self.run_source(source, code_exercise("f", [("a", (), {"k": [3, 4]})]))
        self.assertEqual(report.status, "failed")
        self.assertIs(report.results[0].passed, False)


class TestSystemExitAtImportV2(RunnerCase):
    """R12: sys.exit no topo do ficheiro, com qualquer código."""

    def assert_system_exit_error(self, source: str) -> None:
        report = self.run_source(source, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertIn("SystemExit", report.message)

    def test_cod02_sys_exit_without_code_at_top_level(self):
        self.assert_system_exit_error("import sys\n\n" + DOUBLE + "\nsys.exit()\n")

    def test_cod02_sys_exit_zero_at_top_level(self):
        self.assert_system_exit_error("import sys\n\n" + DOUBLE + "\nsys.exit(0)\n")

    def test_cod02_sys_exit_with_other_codes_at_top_level(self):
        for code in ("1", "3", "'adeus'", "None"):
            with self.subTest(code=code):
                self.assert_system_exit_error("import sys\n\n" + DOUBLE + f"\nsys.exit({code})\n")

    def test_cod02_sys_exit_before_the_function_is_defined(self):
        self.assert_system_exit_error("import sys\nsys.exit(0)\n\n" + DOUBLE)

    def test_cod02_raise_system_exit_at_top_level(self):
        self.assert_system_exit_error(DOUBLE + "\nraise SystemExit\n")


class TestChildStdinV2(DriverCase):
    """R4: o stdin do processo filho está vazio, qualquer que seja o stdin do jogo."""

    TIMEOUT = 6.0

    def run_with_open_stdin(self, source: str, checks, data: bytes = b"") -> dict:
        """Corre o "jogo" com um stdin que fica aberto e nunca chega ao fim."""
        command, result = self.driver_command(source, "ask", checks, self.TIMEOUT)
        with open(self.root / "stdout.txt", "wb") as out, open(self.root / "stderr.txt", "wb") as err:
            process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=out, stderr=err)
            try:
                if data:
                    process.stdin.write(data)
                    process.stdin.flush()
                try:
                    process.wait(timeout=60)
                except subprocess.TimeoutExpired:
                    self.fail("run_checks ficou bloqueado à espera do stdin do jogo")
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdin.close()
        stderr = (self.root / "stderr.txt").read_text(encoding="utf-8", errors="replace")
        return self.read_result(result, stderr)

    def test_cod02_input_gets_end_of_file_when_the_game_stdin_stays_open(self):
        source = "def ask(n):\n    return input()\n"
        report = self.run_with_open_stdin(source, [("a", (1,), "x")])
        self.assertNotEqual(report["status"], "timeout")
        self.assertEqual(report["status"], "failed")
        self.assertIn("EOFError", report["details"][0])
        self.assertLess(report["elapsed"], self.TIMEOUT)

    def test_cod02_input_does_not_read_what_is_waiting_in_the_game_stdin(self):
        source = "def ask(n):\n    return input()\n"
        report = self.run_with_open_stdin(source, [("a", (1,), "segredo-do-jogo")], data=b"segredo-do-jogo\n")
        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["passed"], [False])
        self.assertIn("EOFError", report["details"][0])

    def test_cod02_stdin_read_at_import_does_not_block(self):
        source = "import sys\n\nDATA = sys.stdin.read()\n\ndef ask(n):\n    return DATA\n"
        report = self.run_with_open_stdin(source, [("a", (1,), "")])
        self.assertNotEqual(report["status"], "timeout")
        self.assertEqual(report["status"], "passed")
        self.assertLess(report["elapsed"], self.TIMEOUT)

    def test_cod02_stdin_read_inside_the_function_gets_nothing(self):
        source = "import sys\n\ndef ask(n):\n    return sys.stdin.read()\n"
        report = self.run_with_open_stdin(source, [("a", (1,), "")], data=b"linha do jogo\n")
        self.assertEqual(report["status"], "passed")


class TestPlayerOutputV2(DriverCase):
    """R14: nada do que o jogador escreve chega ao stdout ou ao stderr do jogo."""

    MARKERS = (
        "MARCA-IMPORT-PRINT-OUT", "MARCA-IMPORT-PRINT-ERR", "MARCA-IMPORT-FD1", "MARCA-IMPORT-FD2",
        "MARCA-FUNC-PRINT-OUT", "MARCA-FUNC-PRINT-ERR", "MARCA-FUNC-FD1", "MARCA-FUNC-FD2",
    )
    NOISY_IMPORT = (
        "import os\n"
        "import sys\n"
        "print('MARCA-IMPORT-PRINT-OUT', flush=True)\n"
        "print('MARCA-IMPORT-PRINT-ERR', file=sys.stderr, flush=True)\n"
        "os.write(1, b'MARCA-IMPORT-FD1\\n')\n"
        "os.write(2, b'MARCA-IMPORT-FD2\\n')\n\n"
    )
    NOISY_BODY = (
        "    print('MARCA-FUNC-PRINT-OUT', flush=True)\n"
        "    print('MARCA-FUNC-PRINT-ERR', file=sys.stderr, flush=True)\n"
        "    os.write(1, b'MARCA-FUNC-FD1\\n')\n"
        "    os.write(2, b'MARCA-FUNC-FD2\\n')\n"
    )

    def run_captured(self, source: str, checks, timeout: float = 10.0):
        command, result = self.driver_command(source, "double", checks, timeout)
        done = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        stdout = done.stdout.decode("utf-8", errors="replace")
        stderr = done.stderr.decode("utf-8", errors="replace")
        return self.read_result(result, stderr), stdout, stderr

    def assert_no_markers(self, stdout: str, stderr: str) -> None:
        for marker in self.MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, stdout)
                self.assertNotIn(marker, stderr)

    def test_cod02_output_of_passing_code_does_not_reach_the_game(self):
        source = self.NOISY_IMPORT + "def double(n):\n" + self.NOISY_BODY + "    return n * 2\n"
        report, stdout, stderr = self.run_captured(source, DOUBLE_CHECKS)
        self.assertEqual(report["status"], "passed")
        self.assert_no_markers(stdout, stderr)

    def test_cod02_output_of_failing_code_does_not_reach_the_game(self):
        source = self.NOISY_IMPORT + "def double(n):\n" + self.NOISY_BODY + "    raise ValueError('x')\n"
        report, stdout, stderr = self.run_captured(source, DOUBLE_CHECKS)
        self.assertEqual(report["status"], "failed")
        self.assert_no_markers(stdout, stderr)

    def test_cod02_output_before_an_import_error_does_not_reach_the_game(self):
        source = self.NOISY_IMPORT + "raise RuntimeError('rebentou')\n"
        report, stdout, stderr = self.run_captured(source, DOUBLE_CHECKS)
        self.assertEqual(report["status"], "error")
        self.assert_no_markers(stdout, stderr)

    def test_cod03_output_before_a_timeout_does_not_reach_the_game(self):
        source = (
            self.NOISY_IMPORT + "def double(n):\n" + self.NOISY_BODY
            + "    while True:\n        pass\n"
        )
        report, stdout, stderr = self.run_captured(source, DOUBLE_CHECKS, timeout=1.0)
        self.assertEqual(report["status"], "timeout")
        self.assert_no_markers(stdout, stderr)


class TestLeftoverWorkV2(RunnerCase):
    """R13: a execução termina logo que os checks acabam."""

    TIMEOUT = 12.0
    QUICK = 6.0   # muito abaixo do timeout, com folga para uma máquina ocupada

    def timed(self, source: str, checks=None):
        exercise = code_exercise("double", checks or DOUBLE_CHECKS, timeout=self.TIMEOUT)
        path = self.player_file(source)
        start = time.monotonic()
        report = self.runner.run_checks(path, exercise)
        return report, time.monotonic() - start

    def assert_passed_quickly(self, source: str) -> None:
        report, elapsed = self.timed(source)
        self.assertEqual(report.status, "passed", report)
        self.assertEqual(len(report.results), 3)
        self.assertLess(elapsed, self.QUICK)

    def test_cod03_non_daemon_thread_started_at_import_does_not_delay_the_result(self):
        source = (
            "import threading\nimport time\n\n"
            "threading.Thread(target=time.sleep, args=(60,)).start()\n\n" + DOUBLE
        )
        self.assert_passed_quickly(source)

    def test_cod03_non_daemon_thread_started_by_the_function_does_not_delay_the_result(self):
        source = (
            "import threading\nimport time\n\n"
            "def double(n):\n"
            "    threading.Thread(target=time.sleep, args=(60,)).start()\n"
            "    return n * 2\n"
        )
        self.assert_passed_quickly(source)

    def test_cod03_busy_non_daemon_thread_does_not_delay_the_result(self):
        source = (
            "import threading\n\n"
            "def spin():\n    while True:\n        pass\n\n"
            "threading.Thread(target=spin).start()\n\n" + DOUBLE
        )
        self.assert_passed_quickly(source)

    def test_cod03_sleeping_atexit_handler_does_not_delay_the_result(self):
        source = "import atexit\nimport time\n\natexit.register(time.sleep, 60)\n\n" + DOUBLE
        self.assert_passed_quickly(source)

    def test_cod03_looping_atexit_handler_does_not_delay_the_result(self):
        source = (
            "import atexit\n\n"
            "def spin():\n    while True:\n        pass\n\n"
            "atexit.register(spin)\n\n" + DOUBLE
        )
        self.assert_passed_quickly(source)

    def test_cod03_atexit_handler_cannot_turn_a_failure_into_something_else(self):
        source = (
            "import atexit\nimport os\n\n"
            "atexit.register(os._exit, 0)\n\n"
            "def double(n):\n    return n\n"
        )
        report, elapsed = self.timed(source, [("certo", (0,), 0), ("errado", (2,), 4)])
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.passed for r in report.results], [True, False])
        self.assertLess(elapsed, self.QUICK)

    def test_cod03_failed_checks_with_a_leftover_thread_are_still_failed(self):
        source = (
            "import threading\nimport time\n\n"
            "threading.Thread(target=time.sleep, args=(60,)).start()\n\n"
            "def double(n):\n    return n\n"
        )
        report, elapsed = self.timed(source, [("certo", (0,), 0), ("errado", (2,), 4)])
        self.assertEqual(report.status, "failed")
        self.assertEqual([r.passed for r in report.results], [True, False])
        self.assertLess(elapsed, self.QUICK)

    @unittest.skipUnless(os.name == "posix", "verificação do processo por PID só em POSIX")
    def test_cod03_child_with_a_leftover_thread_ends_with_the_checks(self):
        pid_file = self.root / "pid.txt"
        source = (
            "import os\nimport threading\nimport time\n\n"
            f"with open({str(pid_file)!r}, 'w') as handle:\n"
            "    handle.write(str(os.getpid()))\n\n"
            "threading.Thread(target=time.sleep, args=(60,)).start()\n\n" + DOUBLE
        )
        report, _elapsed = self.timed(source)
        self.assertEqual(report.status, "passed", report)
        pid = int(pid_file.read_text())
        deadline = time.monotonic() + 5
        alive = True
        while alive and time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                alive = False
            else:
                time.sleep(0.05)
        self.assertFalse(alive, "o processo do jogador continua a correr depois de os checks acabarem")


class TestReprLimitV2(RunnerCase):
    """REPR_LIMIT: textos longos cortados; nenhum detail ou message acima de 1000."""

    MAX_TEXT = 1000

    def single_detail(self, source: str, expected, function: str = "f", timeout: float = 10.0) -> str:
        report = self.run_source(source, code_exercise(function, [("a", (), expected)], timeout=timeout))
        self.assertEqual(report.status, "failed", report)
        (result,) = report.results
        self.assertIs(result.passed, False)
        return result.detail

    def test_cod02_repr_limit_is_200(self):
        self.assertEqual(self.runner.REPR_LIMIT, 200)

    def test_cod02_long_obtained_value_is_cut(self):
        detail = self.single_detail("def f():\n    return 'x' * 5000\n", "curto")
        self.assertLessEqual(len(detail), self.MAX_TEXT)
        self.assertIn("...", detail)
        # Ficam os primeiros 197 caracteres do repr (a plica e 196 letras) e "...".
        self.assertIn("'" + "x" * 196 + "...", detail)
        self.assertNotIn("x" * 197, detail)

    def test_cod02_short_expected_stays_whole_next_to_a_long_obtained_value(self):
        detail = self.single_detail("def f():\n    return 'x' * 5000\n", "esperado-curto")
        self.assertIn(repr("esperado-curto"), detail)

    def test_cod02_long_expected_value_is_cut(self):
        detail = self.single_detail("def f():\n    return 'obtido-curto'\n", "y" * 5000)
        self.assertLessEqual(len(detail), self.MAX_TEXT)
        self.assertIn("'" + "y" * 196 + "...", detail)
        self.assertNotIn("y" * 197, detail)
        self.assertIn(repr("obtido-curto"), detail)

    def test_cod02_both_values_long_keep_the_detail_bounded(self):
        detail = self.single_detail("def f():\n    return 'x' * 5000\n", "y" * 5000)
        self.assertLessEqual(len(detail), self.MAX_TEXT)
        self.assertIn("'" + "x" * 196 + "...", detail)
        self.assertIn("'" + "y" * 196 + "...", detail)

    def test_cod02_repr_of_exactly_200_characters_is_not_cut(self):
        # repr de 198 letras: 198 + 2 plicas = 200 caracteres, o limite.
        obtained, expected = "x" * 198, "y" * 198
        detail = self.single_detail("def f():\n    return 'x' * 198\n", expected)
        self.assertIn(repr(obtained), detail)
        self.assertIn(repr(expected), detail)

    def test_cod02_repr_of_201_characters_is_cut(self):
        detail = self.single_detail("def f():\n    return 'x' * 199\n", "y" * 199)
        self.assertNotIn("x" * 197, detail)
        self.assertNotIn("y" * 197, detail)
        self.assertIn("'" + "x" * 196 + "...", detail)
        self.assertIn("'" + "y" * 196 + "...", detail)

    def test_cod02_short_values_still_appear_in_full(self):
        detail = self.single_detail("def f():\n    return ['obtido', 12345]\n", {"esperado": [6789]})
        self.assertIn(repr({"esperado": [6789]}), detail)
        self.assertIn(repr(["obtido", 12345]), detail)

    def test_cod02_long_list_result_is_cut(self):
        detail = self.single_detail("def f():\n    return list(range(100000))\n", [0])
        self.assertLessEqual(len(detail), self.MAX_TEXT)
        self.assertIn(repr(list(range(100000)))[:197] + "...", detail)
        self.assertIn(repr([0]), detail)

    def test_cod02_exception_with_a_long_message_gives_a_bounded_detail(self):
        detail = self.single_detail("def f():\n    raise ValueError('m' * 5000)\n", 1)
        self.assertLessEqual(len(detail), self.MAX_TEXT)
        self.assertIn("ValueError", detail)
        self.assertNotIn("m" * 198, detail)

    def test_cod02_exception_with_a_short_message_keeps_the_class_name(self):
        detail = self.single_detail("def f():\n    raise KeyError('chave')\n", 1)
        self.assertIn("KeyError", detail)
        self.assertLessEqual(len(detail), self.MAX_TEXT)

    def test_cod02_every_detail_is_bounded_when_many_checks_fail(self):
        source = (
            "def f(kind):\n"
            "    if kind == 'raise':\n"
            "        raise RuntimeError('r' * 5000)\n"
            "    return {'k' * 3000: ['v' * 3000]}\n"
        )
        checks = [("valor", ("value",), "z" * 3000), ("exceção", ("raise",), 1), ("valor 2", ("value",), 2)]
        report = self.run_source(source, code_exercise("f", checks))
        self.assertEqual(report.status, "failed")
        self.assertEqual(len(report.results), 3)
        for result in report.results:
            with self.subTest(check=result.name):
                self.assertIs(result.passed, False)
                self.assertLessEqual(len(result.detail), self.MAX_TEXT)
        self.assertIn("RuntimeError", report.results[1].detail)

    def test_cod02_huge_exception_at_import_gives_a_bounded_message(self):
        source = "raise ValueError('x' * 5000)\n\ndef f():\n    return 1\n"
        report = self.run_source(source, code_exercise("f", [("a", (), 1)]))
        self.assert_error_report(report)
        self.assertLessEqual(len(report.message), self.MAX_TEXT)
        self.assertIn("ValueError", report.message)
        self.assertNotIn("x" * 198, report.message)

    def test_cod02_missing_function_message_is_bounded_and_names_the_function(self):
        report = self.run_source("VALUE = 'x' * 5000\n", code_exercise("compute_checksum", [("a", (), 1)]))
        self.assert_error_report(report)
        self.assertLessEqual(len(report.message), self.MAX_TEXT)
        self.assertIn("compute_checksum", report.message)

    def test_cod03_huge_result_does_not_delay_the_report(self):
        timeout = 2.0
        path = self.player_file("def f():\n    return 'x' * 50_000_000\n")
        exercise = code_exercise("f", [("a", (), "curto")], timeout=timeout)
        start = time.monotonic()
        report = self.runner.run_checks(path, exercise)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, timeout + 3)
        self.assertEqual(report.status, "failed", report.status)
        (result,) = report.results
        self.assertIs(result.passed, False)
        self.assertLessEqual(len(result.detail), self.MAX_TEXT)
        self.assertIn(repr("curto"), result.detail)

    def test_cod03_huge_exception_does_not_delay_the_report(self):
        timeout = 2.0
        path = self.player_file("def f():\n    raise ValueError('x' * 50_000_000)\n")
        exercise = code_exercise("f", [("a", (), 1)], timeout=timeout)
        start = time.monotonic()
        report = self.runner.run_checks(path, exercise)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, timeout + 3)
        self.assertEqual(report.status, "failed", report.status)
        (result,) = report.results
        self.assertLessEqual(len(result.detail), self.MAX_TEXT)
        self.assertIn("ValueError", result.detail)

    def test_cod03_huge_exception_at_import_does_not_delay_the_report(self):
        timeout = 2.0
        path = self.player_file("raise ValueError('x' * 50_000_000)\n")
        exercise = code_exercise("f", [("a", (), 1)], timeout=timeout)
        start = time.monotonic()
        report = self.runner.run_checks(path, exercise)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, timeout + 3)
        self.assert_error_report(report)
        self.assertLessEqual(len(report.message), self.MAX_TEXT)
        self.assertIn("ValueError", report.message)


class TestReadReportV3(RunnerCase):
    """[v3] `read_report`: o ficheiro de resultado está ao alcance do código do jogador.

    Só se testa o que não depende do formato interno (que é livre): conteúdos que
    nenhum formato pode aceitar dão sempre um relatório de erro, sem exceção.
    """

    MAX_TEXT = 1000

    def exercise(self) -> Exercise:
        return code_exercise("double", DOUBLE_CHECKS)

    def read(self, result_path: Path):
        if not hasattr(self.runner, "read_report"):
            self.fail("cyberjogo.runner não tem read_report")
        return self.runner.read_report(result_path, self.exercise())

    def read_bytes(self, data: bytes):
        path = self.root / "resultado.json"
        path.write_bytes(data)
        return self.read(path)

    def assert_unusable(self, report) -> None:
        self.assertIsInstance(report, self.runner.RunReport)
        self.assert_error_report(report)
        self.assertIsInstance(report.message, str)
        self.assertTrue(report.message.strip())
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_missing_result_file_is_an_error_report(self):
        self.assert_unusable(self.read(self.root / "nao-existe.json"))

    def test_cod02_missing_result_file_in_a_missing_folder_is_an_error_report(self):
        self.assert_unusable(self.read(self.root / "sem" / "pasta" / "resultado.json"))

    def test_cod02_missing_result_file_is_not_created(self):
        path = self.root / "nao-existe.json"
        self.read(path)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_cod02_result_path_that_is_a_folder_is_an_error_report(self):
        # "Ilegível": uma pasta no lugar do ficheiro não se consegue ler.
        folder = self.root / "resultado.json"
        folder.mkdir()
        self.assert_unusable(self.read(folder))

    def test_cod02_empty_result_file_is_an_error_report(self):
        self.assert_unusable(self.read_bytes(b""))

    def test_cod02_blank_result_file_is_an_error_report(self):
        self.assert_unusable(self.read_bytes(b"  \n\t\n"))

    def test_cod02_result_file_that_is_not_utf8_is_an_error_report(self):
        for data in (b"\xff\xfe\x00\x01", b'{"status": "pass\xe9d"}', b"\x80" * 64):
            with self.subTest(data=data[:12]):
                self.assert_unusable(self.read_bytes(data))

    def test_cod02_result_file_that_is_not_json_is_an_error_report(self):
        for text in ("isto não é JSON", "{", '{"status": ', "passed", "[1, 2,", "{'a': 1}"):
            with self.subTest(text=text):
                self.assert_unusable(self.read_bytes(text.encode("utf-8")))

    def test_cod02_deeply_nested_json_is_an_error_report(self):
        self.assert_unusable(self.read_bytes(b"[" * 200000))

    def test_cod02_deeply_nested_closed_json_is_an_error_report(self):
        self.assert_unusable(self.read_bytes(b"[" * 200000 + b"]" * 200000))

    def test_cod02_json_without_the_expected_shape_is_an_error_report(self):
        for text in ("null", "[]", "{}", '"texto"', "123"):
            with self.subTest(text=text):
                self.assert_unusable(self.read_bytes(text.encode("utf-8")))

    def test_cod02_unusable_result_file_is_left_untouched(self):
        path = self.root / "resultado.json"
        path.write_bytes(b"isto n\xc3\xa3o \xc3\xa9 JSON")
        self.read(path)
        self.assertEqual(path.read_bytes(), b"isto n\xc3\xa3o \xc3\xa9 JSON")
        self.assertEqual([entry.name for entry in self.root.iterdir()], ["resultado.json"])

    def test_cod02_huge_garbage_gives_a_bounded_message(self):
        report = self.read_bytes(b"x" * 500000)
        self.assert_unusable(report)

    def test_cod02_missing_result_file_with_a_very_long_path_gives_a_bounded_message(self):
        folder = long_folder(self, self.root)
        path = folder / "resultado.json"
        self.assertGreater(len(str(path)), self.MAX_TEXT)
        self.assert_unusable(self.read(path))


def long_folder(case: unittest.TestCase, root: Path) -> Path:
    """Pasta existente com um caminho de mais de 1000 caracteres; salta o teste se o sistema a recusar."""
    folder = root
    for letter in "abcdefgh":
        folder = folder / (letter * 180)
    try:
        folder.mkdir(parents=True)
    except OSError as error:
        case.skipTest(f"o sistema não aceita caminhos tão compridos: {type(error).__name__}")
    return folder


class TestMessageLimitV3(RunnerCase):
    """[v3] O limite de 1000 caracteres vale para todas as mensagens."""

    MAX_TEXT = 1000

    def test_cod02_missing_function_with_a_very_long_name_gives_a_bounded_message(self):
        name = "compute_" + "x" * 2992
        self.assertEqual(len(name), 3000)
        self.assertTrue(name.isidentifier())
        report = self.run_source("def another_thing(n):\n    return n\n", code_exercise(name, [("a", (1,), 1)]))
        self.assert_error_report(report)
        self.assertTrue(report.message.strip())
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_missing_function_with_a_long_name_in_an_empty_file_gives_a_bounded_message(self):
        name = "f" * 3000
        report = self.run_source("", code_exercise(name, [("a", (), 1)]))
        self.assert_error_report(report)
        self.assertTrue(report.message.strip())
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_non_callable_with_a_very_long_name_gives_a_bounded_message(self):
        name = "g" * 3000
        report = self.run_source(f"{name} = 5\n", code_exercise(name, [("a", (), 1)]))
        self.assert_error_report(report)
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_missing_function_with_a_name_under_the_limit_is_still_named(self):
        # Controlo: o corte não pode esconder um nome que cabe à vontade.
        name = "compute_" + "x" * 92
        report = self.run_source("VALUE = 1\n", code_exercise(name, [("a", (), 1)]))
        self.assert_error_report(report)
        self.assertIn(name, report.message)
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_missing_file_with_a_very_long_path_gives_a_bounded_message(self):
        path = long_folder(self, self.root) / "ex01_double.py"
        self.assertGreater(len(str(path)), self.MAX_TEXT)
        self.assertFalse(path.exists())
        report = self.runner.run_checks(path, code_exercise("double", DOUBLE_CHECKS))
        self.assert_error_report(report)
        self.assertTrue(report.message.strip())
        self.assertLessEqual(len(report.message), self.MAX_TEXT)

    def test_cod02_missing_file_with_a_very_long_path_is_not_created(self):
        folder = long_folder(self, self.root)
        self.runner.run_checks(folder / "ex01_double.py", code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(list(folder.iterdir()), [])


class TestTemporaryFilesV3(RunnerCase):
    """[v3] `run_checks` apaga os seus ficheiros temporários e não escreve em mais lado nenhum."""

    def setUp(self):
        super().setUp()
        # Pasta temporária só deste teste: tudo o que `tempfile` criar vai para aqui,
        # no processo do jogo e no processo filho (que herda as variáveis de ambiente).
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.private = Path(private.name)
        self.work = self.root / "trabalho"
        self.work.mkdir()
        for target in (
            mock.patch.object(tempfile, "tempdir", str(self.private)),
            mock.patch.dict(os.environ, {"TMPDIR": str(self.private), "TEMP": str(self.private), "TMP": str(self.private)}),
        ):
            target.start()
            self.addCleanup(target.stop)

    def run_in_work(self, source: str, exercise: Exercise):
        path = self.work / "ex01_f.py"
        path.write_bytes(source.encode("utf-8"))
        report = self.runner.run_checks(path, exercise)
        return path, report

    def assert_nothing_left(self, path: Path, source: str) -> None:
        self.assertEqual(sorted(entry.name for entry in self.private.iterdir()), [],
                         "ficou lixo na pasta temporária")
        self.assertEqual(sorted(entry.name for entry in self.work.iterdir()), [path.name],
                         "ficou lixo ao lado do ficheiro do jogador")
        self.assertEqual(sorted(entry.name for entry in self.root.iterdir()), [self.work.name])
        self.assertEqual(path.read_bytes(), source.encode("utf-8"))

    def test_private_temp_folder_is_the_one_tempfile_uses(self):
        # Controlo do próprio teste: sem isto os outros passariam por olharem para a pasta errada.
        self.assertEqual(Path(tempfile.gettempdir()), self.private)

    def test_cod02_passing_run_leaves_nothing_behind(self):
        path, report = self.run_in_work(DOUBLE, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "passed", report)
        self.assert_nothing_left(path, DOUBLE)

    def test_cod02_failing_run_leaves_nothing_behind(self):
        source = "def double(n):\n    return n + 1\n"
        path, report = self.run_in_work(source, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "failed", report)
        self.assert_nothing_left(path, source)

    def test_cod03_timeout_leaves_nothing_behind(self):
        source = "def double(n):\n    while True:\n        pass\n"
        path, report = self.run_in_work(source, code_exercise("double", DOUBLE_CHECKS, timeout=1.0))
        self.assertEqual(report.status, "timeout", report)
        self.assert_nothing_left(path, source)

    def test_cod02_import_error_leaves_nothing_behind(self):
        source = "def double(n:\n    return n * 2\n"
        path, report = self.run_in_work(source, code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "error", report)
        self.assert_nothing_left(path, source)

    def test_cod02_missing_file_leaves_nothing_behind(self):
        report = self.runner.run_checks(self.work / "ex01_f.py", code_exercise("double", DOUBLE_CHECKS))
        self.assertEqual(report.status, "error", report)
        self.assertEqual(list(self.private.iterdir()), [])
        self.assertEqual(list(self.work.iterdir()), [])

    def test_cod02_two_runs_in_a_row_leave_nothing_behind(self):
        exercise = code_exercise("double", DOUBLE_CHECKS)
        path, first = self.run_in_work(DOUBLE, exercise)
        second = self.runner.run_checks(path, exercise)
        self.assertEqual(first, second)
        self.assert_nothing_left(path, DOUBLE)


class TestEditorCommand(unittest.TestCase):
    def setUp(self):
        self.runner = load_runner()
        self.path = Path(tempfile.gettempdir()) / "trabalho" / "m01-n003" / "ex01_to_hex.py"

    def command(self, environ: dict):
        return self.runner.editor_command(self.path, environ)

    def test_cod01_spec_example(self):
        self.assertEqual(self.command({"EDITOR": "code -w"}), ["code", "-w", str(self.path)])

    def test_cod01_cyberjogo_editor_comes_first(self):
        environ = {"EDITOR": "vi", "VISUAL": "vim", "CYBERJOGO_EDITOR": "nano"}
        self.assertEqual(self.command(environ), ["nano", str(self.path)])

    def test_cod01_visual_comes_before_editor(self):
        self.assertEqual(self.command({"EDITOR": "vi", "VISUAL": "vim"}), ["vim", str(self.path)])

    def test_cod01_editor_is_the_last_resort(self):
        self.assertEqual(self.command({"EDITOR": "vi"}), ["vi", str(self.path)])

    def test_cod01_visual_alone(self):
        self.assertEqual(self.command({"VISUAL": "gedit"}), ["gedit", str(self.path)])

    def test_cod01_empty_values_are_skipped(self):
        environ = {"CYBERJOGO_EDITOR": "", "VISUAL": "", "EDITOR": "vi"}
        self.assertEqual(self.command(environ), ["vi", str(self.path)])

    def test_cod01_blank_values_are_skipped(self):
        environ = {"CYBERJOGO_EDITOR": "   ", "VISUAL": " \t", "EDITOR": "vi"}
        self.assertEqual(self.command(environ), ["vi", str(self.path)])

    def test_cod01_blank_cyberjogo_editor_falls_back_to_visual(self):
        environ = {"CYBERJOGO_EDITOR": " ", "VISUAL": "vim", "EDITOR": "vi"}
        self.assertEqual(self.command(environ), ["vim", str(self.path)])

    def test_cod01_arguments_are_split(self):
        environ = {"CYBERJOGO_EDITOR": "code --wait --new-window"}
        self.assertEqual(self.command(environ), ["code", "--wait", "--new-window", str(self.path)])

    def test_cod01_quoted_arguments_are_split_like_a_shell(self):
        environ = {"VISUAL": "'/opt/my editor/bin/edit' --wait"}
        self.assertEqual(self.command(environ), ["/opt/my editor/bin/edit", "--wait", str(self.path)])

    def test_cod01_surrounding_spaces_do_not_create_arguments(self):
        self.assertEqual(self.command({"EDITOR": "  nano  "}), ["nano", str(self.path)])

    def test_cod01_path_is_one_argument_even_with_spaces(self):
        path = Path(tempfile.gettempdir()) / "os meus jogos" / "ex01 f.py"
        command = self.runner.editor_command(path, {"EDITOR": "code -w"})
        self.assertEqual(command, ["code", "-w", str(path)])

    def test_cod01_none_when_nothing_is_set(self):
        self.assertIsNone(self.command({}))

    def test_cod01_none_when_everything_is_blank(self):
        self.assertIsNone(self.command({"CYBERJOGO_EDITOR": "", "VISUAL": "  ", "EDITOR": "\t"}))

    def test_cod01_other_variables_are_ignored(self):
        self.assertIsNone(self.command({"PAGER": "less", "GIT_EDITOR": "vim", "MY_EDITOR": "vi"}))

    def test_cod01_returns_a_list(self):
        self.assertIsInstance(self.command({"EDITOR": "vi"}), list)

    def test_cod01_does_not_read_the_real_environment(self):
        saved = os.environ.get("CYBERJOGO_EDITOR")
        os.environ["CYBERJOGO_EDITOR"] = "editor-do-ambiente-real"
        try:
            self.assertEqual(self.command({"EDITOR": "vi"}), ["vi", str(self.path)])
            self.assertIsNone(self.command({}))
        finally:
            if saved is None:
                del os.environ["CYBERJOGO_EDITOR"]
            else:
                os.environ["CYBERJOGO_EDITOR"] = saved


    # [v2] valores que o shlex não consegue dividir (secção 9.4)

    def test_cod01_unbalanced_quote_gives_none(self):
        self.assertIsNone(self.command({"EDITOR": 'code "-w'}))

    def test_cod01_unsplittable_values_give_none_in_every_variable(self):
        for name in ("CYBERJOGO_EDITOR", "VISUAL", "EDITOR"):
            for value in ('code "-w', "'vim", "nano\\"):
                with self.subTest(variable=name, value=value):
                    self.assertIsNone(self.command({name: value}))

    def test_cod01_unsplittable_first_value_gives_none_without_falling_back(self):
        # Leitura literal: usa-se o primeiro valor não vazio; se esse não puder ser
        # dividido, a função devolve None (não passa à variável seguinte).
        environ = {"CYBERJOGO_EDITOR": '"vim', "VISUAL": "gedit", "EDITOR": "vi"}
        self.assertIsNone(self.command(environ))

    def test_cod01_unsplittable_lower_priority_value_is_never_looked_at(self):
        environ = {"CYBERJOGO_EDITOR": "nano", "VISUAL": '"vim', "EDITOR": "'vi"}
        self.assertEqual(self.command(environ), ["nano", str(self.path)])

    def test_cod01_balanced_quotes_are_still_split(self):
        self.assertEqual(self.command({"EDITOR": 'code "-w"'}), ["code", "-w", str(self.path)])


if __name__ == "__main__":
    unittest.main()
