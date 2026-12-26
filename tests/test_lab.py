"""O laboratório sem Docker: formato, máquina do ticket e servidor (docs/laboratorio.md)."""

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

    def test_only_in_case_levels(self):
        with self.assertRaisesRegex(content.ContentError, "case"):
            self.parse(case=False)

    def test_the_solution_is_never_shown_nor_graded_by_text(self):
        for call in (lambda: grading.grade(self.parse(), "x"), lambda: grading.correct_answer_text(self.parse())):
            with self.assertRaises(ValueError):
                call()

    def test_every_lab_has_hints_and_a_reference_solution(self):
        for level in LEVELS:
            for index, exercise in enumerate(level.exercises, start=1):
                with self.subTest(level=level.id, index=index):
                    self.assertTrue(exercise.hints)
                    self.assertTrue((BASE / "mundo-01" / "solucoes" / f"{level.id}-ex{index:02d}.sh").exists())

    def test_hints_never_contain_a_line_of_the_solution(self):
        for level in LEVELS:
            for index, exercise in enumerate(level.exercises, start=1):
                solution = (BASE / "mundo-01" / "solucoes" / f"{level.id}-ex{index:02d}.sh").read_text(encoding="utf-8")
                for line in solution.splitlines():
                    if len(line.split()) > 2:
                        self.assertNotIn(line, "\n".join(exercise.hints))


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
            def __init__(self, setup):
                self.setup, self.open, self.terminal = setup, True, None
                engine.machines.append(self)

            def alive(self):
                return self.open

            def open_terminal(self, columns, rows):
                self.terminal = self.terminal or FakeTerminal()
                return self.terminal

            def check(self, goals):
                return [lab.GoalResult(goal.name, i in engine.passed) for i, goal in enumerate(goals)]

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

        def slow(setup):
            started.set()
            go_on.wait(5)
            return real(setup)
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
        for state in ("missing", "stopped", "denied", "build"):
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

    def test_solving_every_machine_finishes_the_area(self):
        self.engine.passed = range(10)
        for level in LEVELS:
            self.assertEqual(self.game.hub()["header"]["levels_done"], level.number - 1)
            attempt = self.game.open_level(level.id)["attempt"]
            if self.game.attempt.phase == "intro":
                self.game.advance(attempt)
                self.game.guess(attempt, 0)
                self.game.advance(attempt)
            for _ in level.exercises:
                self.assertEqual(self.game.lab_open(attempt, 80, 24)["status"], "ready")
                self.assertEqual(self.game.lab_check(attempt)["phase"], "feedback")
                view = self.game.advance(attempt)
            self.assertEqual(view["phase"], "done")
            self.assertTrue(view["result"]["passed"])
        self.settle()
        self.assertEqual(self.engine.running(), [])


class TestEngine(unittest.TestCase):
    def test_status_tells_each_problem_apart(self):
        done = lambda code, said="": mock.Mock(returncode=code, stderr=said)
        for outcome, expected in ((FileNotFoundError(), "missing"), ([done(1)], "stopped"),
                                  ([done(1, "permission denied while trying to connect")], "denied"),
                                  ([done(0), done(1)], "build"), ([done(0), done(0)], "ready")):
            with self.subTest(expected), mock.patch.object(lab, "_docker", side_effect=outcome):
                self.assertEqual(lab.status(), expected)

    def test_a_new_recipe_gives_a_new_image(self):
        before = lab.image_name()
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(lab, "IMAGE_DIR", Path(folder)):
            (Path(folder) / "Dockerfile").write_text("FROM x\n", encoding="utf-8")
            self.assertNotEqual(lab.image_name(), before)

    def test_a_failed_setup_removes_the_machine(self):
        calls = []

        def docker(*args, **_kwargs):
            calls.append(args[0])
            return mock.Mock(returncode=1 if args[0] == "exec" else 0)
        with mock.patch.object(lab, "_docker", side_effect=docker), self.assertRaises(lab.LabError):
            lab.Machine("false")
        self.assertEqual(calls, ["run", "exec", "rm"])

    def test_the_machine_has_no_network_no_mounts_and_limits(self):
        with mock.patch.object(lab, "_docker", return_value=mock.Mock(returncode=0)) as docker:
            lab.Machine("true")
        args = docker.call_args_list[0].args
        self.assertEqual(args[args.index("--network") + 1], "none")
        self.assertEqual(args[args.index("--cap-drop") + 1], "ALL")
        for option in ("--memory", "--pids-limit", "--rm"):
            self.assertIn(option, args)
        for option in ("-v", "--volume", "--mount", "--privileged", "-p", "--publish", "--pid"):
            self.assertNotIn(option, args)
        self.assertNotIn("docker.sock", " ".join(args))


if __name__ == "__main__":
    unittest.main()
