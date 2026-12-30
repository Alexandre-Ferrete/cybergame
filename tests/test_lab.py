"""O laboratório sem Docker: formato, máquina do ticket e servidor (docs/laboratorio.md)."""

import ipaddress
import itertools
import json
import os
import re
import subprocess
import tempfile
import threading
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from cyberjogo import areas, content, grading, intro_content, lab, progress, results, tag_content
from cyberjogo.web import game as web_game
from cyberjogo.web.errors import GameError
from cyberjogo.web.lab_desk import LabDesk

BASE = Path(__file__).resolve().parent.parent / "conteudo" / "base"
AREA = areas.load_area(BASE)
LEVELS = content.load_levels(BASE)
TAGS = tag_content.load_tags(BASE, LEVELS)
NOW = datetime(2026, 5, 4, 9, 0)
GOOD = {"type": "lab", "prompt": "Arranja.", "setup": "true", "explanation": "Porque sim.",
        "goals": [{"name": "Está arranjado", "test": "true"}]}


NETWORK = {"network": "10.9.1.0/24", "address": "10.9.1.20",
           "hosts": [{"name": "outra", "address": "10.9.1.30", "setup": "true"}]}


def labs(level):
    return [(index, exercise) for index, exercise in enumerate(level.exercises, start=1) if exercise.type == "lab"]


class TestNote(unittest.TestCase):
    def test_a_note_starts_with_a_capital_but_never_changes_a_file_name(self):
        self.assertEqual("Falta o sudo.", lab._note("nota: falta o sudo.\n"))
        for text in ("ana.txt está vazio.", "~/ana.txt está vazio.", "./ola.sh não corre."):
            self.assertEqual(text, lab._note(f"nota: {text}\n"))


class TestTypeErrors(unittest.TestCase):
    def test_what_the_machine_says_is_not_trusted(self):
        good = {"line": 2, "code": 2322, "text": "x" * 900}
        self.assertEqual(lab._type_errors(json.dumps([good])), [{"line": 2, "code": 2322, "text": "x" * 400}])
        self.assertEqual(len(lab._type_errors(json.dumps([good] * 50))), 20)
        half = lab._type_errors('[{"line": 1, "code": 2, "text": "a\\ud83d"}]')       # um emoji cortado ao meio
        self.assertEqual(half[0]["text"].encode("utf-8"), b"a?")
        for bad in ("", "[", "3", "null", "{}", "[1]", '[{"line": 1}]', '[{"line": "a", "code": 1, "text": ""}]', "[" * 9000):
            with self.subTest(bad=bad[:30]):
                self.assertEqual(lab._type_errors(bad), [])


class TestFormat(unittest.TestCase):
    def parse(self, case=True, **changed):
        data = {**GOOD, **changed}
        return content.parse_exercise({k: v for k, v in data.items() if v is not None}, "x", case=case)

    def test_a_lab_has_a_setup_and_goals(self):
        self.assertEqual(self.parse().goals, (content.Goal("Está arranjado", "true"),))
        for wrong in ({"setup": None}, {"setup": " "}, {"goals": []}, {"goals": None}, {"goals": [{"name": "x"}]},
                      {"answers": ["x"]}, {"patterns": ["x"]}, {"goals": [{"name": "a " * 17, "test": "true"}]}):
            with self.subTest(wrong), self.assertRaises(content.ContentError):
                self.parse(**wrong)

    def test_a_network_lab_describes_the_other_machines(self):
        goals = [{"name": "Lá", "test": "true", "host": "outra"}, {"name": "Cá", "test": "true"}]
        got = self.parse(**NETWORK, goals=goals)
        self.assertEqual(got.network, content.Network("10.9.1.0/24", "10.9.1.20",
                                                      (content.Host("outra", "10.9.1.30", "true", False),)))
        self.assertEqual([goal.host for goal in got.goals], ["outra", ""])
        self.assertIsNone(self.parse().network)

    def test_a_network_that_cannot_work_is_refused(self):
        host = NETWORK["hosts"][0]
        for wrong in ({"network": None}, {"address": None}, {"hosts": None}, {"hosts": []},
                      {"network": "10.9.1.5/24"}, {"network": "192.168.1.0/24"}, {"network": "x"},
                      {"address": "10.9.2.20"}, {"address": "10.9.1.0"}, {"address": "10.9.1.1"},
                      {"address": "10.9.1.255"}, {"address": "10.9.1.30"}, {"address": "x"},
                      {"hosts": [host, {**host, "address": "10.9.1.31"}]}, {"hosts": [{**host, "name": "A B"}]},
                      {"hosts": [{**host, "router": "sim"}]}, {"hosts": [{**host, "setup": ""}]},
                      {"hosts": [{**host, "name": f"m{i}", "address": f"10.9.1.{40 + i}"} for i in range(5)]},
                      {"goals": [{"name": "x", "test": "true", "host": "ninguem"}]}):
            with self.subTest(wrong), self.assertRaises(content.ContentError):
                self.parse(**{**NETWORK, **wrong})
        with self.assertRaises(content.ContentError):
            self.parse(goals=[{"name": "x", "test": "true", "host": "outra"}])

    def test_no_two_exercises_share_a_network(self):
        """O Docker recusa redes sobrepostas, e os laboratórios podem correr ao mesmo tempo nos testes."""
        found = [ipaddress.ip_network(exercise.network.subnet)
                 for level in LEVELS for _, exercise in labs(level) if exercise.network]
        self.assertTrue(found)
        for one, other in itertools.combinations(found, 2):
            self.assertFalse(one.overlaps(other), (one, other))

    def test_only_in_case_levels(self):
        with self.assertRaisesRegex(content.ContentError, "case"):
            self.parse(case=False)

    def test_the_style_check_names_the_line_and_what_is_missing(self):
        for css, piece in (("h1 {\n  color: green;\n  margin: 0\n}\n", ""), ("@media (min-width: 9px) {\n  .a {\n    color: #fff;\n  }\n}\n", ""),
                           ("/* cor */\nh1 { color: red }\n\na:hover {\n  color: red;\n}\n", ""),
                           ("h1 {\n  color: green\n  margin: 0;\n}\n", "linha 2, falta o sinal ;"),
                           ("h1 {\n  color: 7c2d12;\n}\n", "linha 2, falta o sinal #"),
                           ("h1 {\n  color green;\n}\n", "linha 2, falta o sinal :"),
                           ("h1 {\n  color: green;\n\np {\n  color: red;\n}\n", "falta a chaveta }"),
                           ("h1\n{\n  color: red;\n}\n", ""), ("h1,\nh2 {\n  color: red;\n}\n", ""), ('@import "a.css";\nli:hover { color: red; }\n', ""),
                           ("<p> {\n  color: red;\n}\n", "sem os sinais < e >"),
                           ("h1 {\n  color: red;\n}\nfont-size: 4px;\n", "linha 4: essa linha está fora"),
                           ("li\n  color: red;\n}\n", "linha 1, falta a chaveta {"), ("p (\n  color: red;\n)\n", "linha 1, falta a chaveta {"),
                           ("h1 {\n  color: red;\n", "a chaveta } que fecha")):
            with self.subTest(css), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "e.css").write_text(css, encoding="utf-8")
                done = subprocess.run(["bash", "-c", lab.CHECKS.replace("/home/ops/site", folder) + "\ncss_bem_escrito e.css"],
                                      capture_output=True, text=True)
                self.assertEqual((done.returncode, piece in done.stdout, bool(done.stdout)), (int(bool(piece)), True, bool(piece)))

    def test_the_check_functions_hide_no_program_of_the_exercises(self):
        """Vão à frente de todos os testes: com o nome de um programa, corriam em vez dele."""
        folder = Path(lab.__file__).resolve().parent
        used = "".join(path.read_text(encoding="utf-8") for path in folder.parent.glob("conteudo/*/mundo-*/*.toml") if "/frontend/" not in path.as_posix())
        for name in re.findall(r"^(\w+)\(\)", lab.CHECKS, re.MULTILINE):
            with self.subTest(name):
                self.assertNotRegex(used, rf"\b{name}\b")
                self.assertFalse((folder / "lab_image" / name).exists())

    def test_the_solution_is_never_shown_nor_graded_by_text(self):
        for call in (lambda: grading.grade(self.parse(), "x"), lambda: grading.correct_answer_text(self.parse())):
            with self.assertRaises(ValueError):
                call()

    def test_every_lab_has_hints_and_a_reference_solution(self):
        for level in LEVELS:
            for index, exercise in labs(level):
                with self.subTest(level=level.id, index=index):
                    self.assertTrue(exercise.hints)
                    self.assertTrue((BASE / f"mundo-{level.world:02d}" / "solucoes" / f"{level.id}-ex{index:02d}.sh").exists())

    def test_every_linux_lab_ends_with_a_similar_case(self):
        for level in LEVELS:
            for index, exercise in labs(level):
                if level.world == 1:
                    with self.subTest(level=level.id, index=index):
                        self.assertIn("$ ", exercise.example)

    def test_hints_never_contain_a_line_of_the_solution(self):
        for level in LEVELS:
            if level.world in (11, 12, 14, 15, 16):
                continue        # capítulos de passagem: a terceira pista mostra a resposta, para ninguém ficar parado
            for index, exercise in labs(level):
                solution = (BASE / f"mundo-{level.world:02d}" / "solucoes" / f"{level.id}-ex{index:02d}.sh").read_text(encoding="utf-8")
                for line in solution.splitlines():
                    if len(line.split()) > 2:
                        self.assertNotIn(line, "\n".join((*exercise.hints, exercise.example)))


class FakeTerminal:
    closed = False

    def __init__(self):
        self.written, self.sizes = [], []

    def read(self, position, wait):
        return {"text": "ola"[position:], "position": 3, "closed": False}

    def write(self, text):
        self.written.append(text)

    def resize(self, columns, rows):
        self.sizes.append((columns, rows))


class FakeEngine:
    """Faz as vezes de cyberjogo.lab: conta máquinas e deixa escolher o estado."""

    def __init__(self, state="ready"):
        self.state, self.machines, self.passed = state, [], ()
        engine = self

        class Machine:
            def __init__(self, setup, network=None, cluster=False):
                self.setup, self.open, self.terminal = setup, True, None
                engine.machines.append(self)

            def alive(self):
                return self.open

            def open_terminal(self, columns, rows):
                self.terminal = self.terminal or FakeTerminal()
                return self.terminal

            def check(self, goals):
                return [lab.GoalResult(goal.name, i in engine.passed) for i, goal in enumerate(goals)]

            type_errors = []

            def page_stamp(self):
                return "marca"

            def open_editor(self):
                return "token-da-maquina"

            def first_file(self, names):
                return names[0]

            def close(self):
                self.open = False

        self.Machine = Machine

    def status(self):
        return self.state

    def build(self):
        self.state = "ready"

    def running(self):
        return [machine for machine in self.machines if machine.open]


class TestDesk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "p.json"
        self.engine = FakeEngine()
        self.game = web_game.WebGame(LEVELS, [], progress.new_state(NOW), self.path, clock=lambda: NOW, area=AREA,
                                     intros=intro_content.load_intros(BASE, LEVELS), tags=TAGS,
                                     lab_desk=LabDesk(self.engine))
        self.addCleanup(self.game.close)
        self.start()

    def start(self):
        self.attempt = self.game.open_level("m01-n001")["attempt"]
        if self.game.attempt.phase == "intro":      # retomar o nível já vem no ticket
            self.game.advance(self.attempt)
            self.game.guess(self.attempt, 0)
            self.game.advance(self.attempt)
        self.view = self.game.level_view()

    def settle(self):
        for thread in threading.enumerate():
            if thread is not threading.current_thread() and thread.daemon:
                thread.join(2)

    def test_a_failed_goal_can_say_what_is_missing(self):
        self.assertEqual(lab._note("nota: Falta a barra.\n"), "Falta a barra.")
        self.assertEqual(lab._note("lixo\nlinha 9: <em> ficou por fechar\n1 problema.\n"), "Linha 9: <em> ficou por fechar")
        for silent in ("", "erro interno\n", "a linha 9: x\n", "nota:\n"):
            self.assertEqual(lab._note(silent), "")

    def test_the_first_note_reaches_the_browser(self):
        found = [lab.GoalResult("a", True), lab.GoalResult("b", False, "Falta a barra."), lab.GoalResult("c", False, "Outra.")]
        with mock.patch.object(self.game.lab, "check", return_value=found):
            view = self.game.lab_check(self.attempt)
        self.assertEqual((view["goals"], view["note"]), ([True, False, False], "Falta a barra."))

    def test_the_browser_gets_the_goals_but_not_the_tests_or_the_setup(self):
        ticket = self.view["ticket"]
        exercise = LEVELS[0].exercises[0]
        self.assertEqual(ticket["goals"], [goal.name for goal in exercise.goals])
        text = repr(self.view)
        self.assertNotIn(exercise.setup[:40], text)
        for goal in exercise.goals:
            self.assertNotIn(goal.test, text)

    def test_reopening_the_same_ticket_keeps_the_machine(self):
        for _ in range(2):
            self.assertEqual(self.game.lab_open(self.attempt, 80, 24)["status"], "ready")
        self.assertEqual(len(self.engine.machines), 1)
        self.game.lab_open(self.attempt, 80, 24, fresh=True)
        self.assertEqual((len(self.engine.machines), len(self.engine.running())), (2, 1))

    def test_missing_goals_cost_nothing_and_all_goals_close_the_ticket(self):
        self.game.lab_open(self.attempt, 80, 24)
        self.engine.passed = (1,)
        view = self.game.lab_check(self.attempt)
        self.assertEqual((view["phase"], view["goals"], view["first_try_missed"]), ("ticket", [False, True], 0))
        self.assertEqual(view["note"], "")
        self.engine.passed = (0, 1)
        self.assertEqual(self.game.lab_check(self.attempt)["phase"], "feedback")
        saved = results.read(results.results_file(self.path))
        self.assertTrue(saved[TAGS["m01-n001"][0].id]["first"])
        self.settle()
        self.assertEqual(self.engine.running(), [])

    def test_every_way_out_removes_the_machine(self):
        for leave in (lambda: self.game.leave(self.attempt), lambda: self.game.skip(self.attempt),
                      lambda: self.game.open_level("m01-n001"), self.game.close):
            self.start()
            self.game.lab_open(self.attempt, 80, 24)
            leave()
            self.settle()
            with self.subTest(leave):
                self.assertEqual(self.engine.running(), [])

    def test_leaving_while_the_machine_starts_does_not_leave_it_running(self):
        started, go_on = threading.Event(), threading.Event()
        real = self.engine.Machine

        def slow(setup, network=None, cluster=False):
            started.set()
            go_on.wait(5)
            return real(setup, network, cluster)
        self.engine.Machine = slow
        problems = []

        def opening():
            try:
                self.game.lab_open(self.attempt, 80, 24)
            except GameError as exc:
                problems.append(exc)
        thread = threading.Thread(target=opening)
        thread.start()
        started.wait(5)
        self.game.leave(self.attempt)
        go_on.set()
        thread.join(5)
        self.settle()
        self.assertEqual((len(problems), self.engine.running()), (1, []))

    def test_without_docker_the_player_is_told_what_to_do(self):
        for state in ("missing", "stopped", "denied", "buildx", "build"):
            self.engine.state = state
            got = self.game.lab_open(self.attempt, 80, 24)
            self.assertEqual(got["status"], state)
            self.assertTrue(got["message"])
        self.assertEqual(self.engine.machines, [])
        self.assertEqual(self.game.lab_prepare(self.attempt)["status"], "ready")

    def test_the_terminal_belongs_to_the_open_ticket(self):
        with self.assertRaises(GameError):
            self.game.lab_write(self.attempt, "ls\n")
        self.game.lab_open(self.attempt, 80, 24)
        self.game.lab_write(self.attempt, "ls\n")
        self.assertEqual(self.engine.machines[0].terminal.written, ["ls\n"])
        self.assertEqual(self.game.lab_read(self.attempt, 1)["text"], "la")
        for call in (lambda: self.game.lab_write("outra", "x"), lambda: self.game.lab_read("outra", 0),
                     lambda: self.game.lab_check("outra"), lambda: self.game.lab_write(self.attempt, "x" * 20_001)):
            with self.assertRaises(GameError):
                call()

    def solve(self, attempt, exercise):
        if exercise.type == "lab":
            self.assertEqual(self.game.lab_open(attempt, 80, 24)["status"], "ready")
            return self.game.lab_check(attempt)
        shown = self.game.attempt
        if exercise.type == "choice":
            return self.game.answer(attempt, choice=list(shown.options).index(exercise.answer))
        if exercise.type == "truefalse":
            return self.game.answer(attempt, value=exercise.answer)
        if exercise.type == "shell":
            return self.game.answer(attempt, text=exercise.answers[0])
        if exercise.type == "code":
            level = self.game.attempt.level
            index = level.exercises.index(exercise) + 1
            solution = BASE / f"mundo-{level.world:02d}" / "solucoes" / f"{level.id}-ex{index:02d}.py"
            self.game.save_code(attempt, solution.read_text(encoding="utf-8"))
            return self.game.check_code(attempt)
        self.assertEqual(exercise.type, "order")
        return self.game.answer(attempt, order=[shown.items.index(item) for item in exercise.items])

    def test_solving_everything_finishes_the_area(self):
        self.engine.passed = range(10)
        for done, level in enumerate(LEVELS):
            self.assertEqual(self.game.hub()["header"]["levels_done"], done)
            attempt = self.game.open_level(level.id)["attempt"]
            if self.game.attempt.phase == "intro":
                self.game.advance(attempt)
                self.game.guess(attempt, 0)
                self.game.advance(attempt)
            for exercise in level.exercises:
                self.assertEqual(self.solve(attempt, exercise)["phase"], "feedback")
                view = self.game.advance(attempt)
            self.assertEqual(view["phase"], "done")
            self.assertTrue(view["result"]["passed"])
        self.settle()
        self.assertEqual(self.engine.running(), [])


def fake_docker(calls, fails=lambda args: False, listed=""):
    def docker(*args, **_kwargs):
        calls.append(args)
        return mock.Mock(returncode=int(fails(args)), stderr="", stdout=listed if args[0] == "ps" else "")
    return mock.patch.object(lab, "_docker", side_effect=docker)


class TestEngine(unittest.TestCase):
    def setUp(self):
        swept = mock.patch.object(lab, "_swept", threading.Event())
        swept.start()
        self.addCleanup(swept.stop)
        self.calls = []

    def network(self):
        return content.parse_exercise({**GOOD, **NETWORK}, "x", case=True).network

    def test_status_tells_each_problem_apart(self):
        done = lambda code, said="": mock.Mock(returncode=code, stderr=said)
        for outcome, expected in ((FileNotFoundError(), "missing"), ([done(1)], "stopped"),
                                  ([done(1, "permission denied while trying to connect")], "denied"),
                                  ([done(0), done(1), done(0)], "build"), ([done(0), done(1), done(1)], "buildx"), ([done(0), done(0)], "ready")):
            with self.subTest(expected), mock.patch.object(lab, "_docker", side_effect=outcome):
                self.assertEqual(lab.status(), expected)

    def test_a_new_recipe_gives_a_new_image(self):
        before = lab.image_name()
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(lab, "IMAGE_DIR", Path(folder)):
            (Path(folder) / "Dockerfile").write_text("FROM x\n", encoding="utf-8")
            changed = lab.image_name()
            self.assertNotEqual(changed, before)
            (Path(folder) / "programa.py").write_text("1\n", encoding="utf-8")       # os outros ficheiros também contam
            self.assertNotEqual(lab.image_name(), changed)

    def test_preparing_the_machine_removes_only_its_older_versions(self):
        name = lab.image_name()
        for listed, removed in ((f"{name}\ncyberjogo-lab:antiga\n", [("rmi", "cyberjogo-lab:antiga")]), (f"{name}\n", [])):
            calls = []
            answer = lambda *args, **_kwargs: (calls.append(args), mock.Mock(returncode=0, stderr="", stdout=listed))[1]
            with self.subTest(listed), mock.patch.object(lab, "_docker", side_effect=answer):
                lab.build()
                self.assertEqual([args for args in calls if args[0] == "rmi"], removed)

    def test_a_failed_setup_removes_the_machine(self):
        with fake_docker(self.calls, lambda args: args[0] == "exec"), self.assertRaises(lab.LabError):
            lab.Machine("false")
        started = next(args for args in self.calls if args[0] == "run")
        self.assertEqual(self.calls[-1], ("rm", "-f", started[started.index("--name") + 1]))

    def test_a_failed_network_removes_every_machine_and_the_network(self):
        with fake_docker(self.calls, lambda args: args[0] == "exec"), self.assertRaises(lab.LabError):
            lab.Machine("true", self.network())
        names = {args[args.index("--name") + 1] for args in self.calls if args[0] == "run"}
        self.assertEqual(len(names), 2)
        self.assertEqual(set(self.calls[-2][2:]), names)
        self.assertEqual(self.calls[-1][:2], ("network", "rm"))

    def test_leftovers_of_a_dead_game_are_removed_and_of_a_live_one_are_not(self):
        with mock.patch.object(lab, "_running", side_effect=lambda pid: pid == 200), \
                fake_docker(self.calls, listed="aaa 100\nbbb 200\nccc\n"):
            lab.Machine("true")
            lab.Machine("true")
        self.assertEqual([args for args in self.calls if args[0] == "rm"], [("rm", "-f", "aaa")])
        self.assertTrue(lab._running(os.getpid()))

    def test_the_machine_has_no_network_no_mounts_and_limits(self):
        with fake_docker(self.calls):
            lab.Machine("true")
            alone = len([args for args in self.calls if args[0] == "run"])
            lab.Machine("true", self.network())
        runs = [args for args in self.calls if args[0] == "run"]
        self.assertEqual((alone, len(runs)), (1, 3))
        self.assertEqual(runs[0][runs[0].index("--network") + 1], "none")
        self.assertNotIn("NET_ADMIN", runs[0])
        made = next(args for args in self.calls if args[:2] == ("network", "create"))
        self.assertIn("--internal", made)
        self.assertIn("com.docker.network.bridge.inhibit_ipv4=true", made)
        for args in runs:
            self.assertEqual(args[args.index("--cap-drop") + 1], "ALL")
            for option in ("--memory", "--pids-limit", "--rm"):
                self.assertIn(option, args)
            for option in ("-v", "--volume", "--mount", "--privileged", "-p", "--publish", "--pid", "SYS_ADMIN"):
                self.assertNotIn(option, args)
            self.assertNotIn("docker.sock", " ".join(args))
        for args in runs[1:]:
            self.assertEqual(args[args.index("--network") + 1], made[-1])

    def test_a_cluster_gets_more_memory_and_still_no_way_out(self):
        exercise = content.parse_exercise({**GOOD, "cluster": True}, "x", case=True)
        with fake_docker(self.calls):
            lab.Machine(exercise.setup, exercise.network, exercise.cluster)
        run = next(args for args in self.calls if args[0] == "run")
        last = {name: run[len(run) - 1 - run[::-1].index(name) + 1] for name in ("--memory", "--network", "--cap-drop")}
        self.assertEqual(last, {"--memory": "1g", "--network": "none", "--cap-drop": "ALL"})
        for option in ("-v", "--mount", "--privileged", "-p", "SYS_ADMIN"):
            self.assertNotIn(option, run)

    def test_a_cluster_is_yes_or_no_and_has_no_other_machines(self):
        self.assertFalse(content.parse_exercise(GOOD, "x", case=True).cluster)
        for wrong in ({"cluster": "sim"}, {"cluster": 1}, {"cluster": True, **NETWORK}):
            with self.subTest(wrong), self.assertRaises(content.ContentError):
                content.parse_exercise({**GOOD, **wrong}, "x", case=True)


if __name__ == "__main__":
    unittest.main()
