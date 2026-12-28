"""O terminal a fingir da introdução: responde como o Linux e deixa errar (cyberjogo/practice.py)."""

import unittest

from cyberjogo import content, grading, practice
from cyberjogo.model import Exercise
from tests.test_career import LOADED, CareerCase

FILES = {"avisos.txt": "Olá\n", "livros/lista.txt": "Um\nDois"}


def run(line, folder=practice.HOME):
    return practice.run(FILES, folder, line)


class TestTerminal(unittest.TestCase):
    def test_what_works_shows_what_linux_would_show(self):
        for line, output in (("ls", "avisos.txt\nlivros"), ("ls livros", "lista.txt"), ("ls ..", "tu"), ("pwd", "/home/tu"),
                             ("cat avisos.txt", "Olá"), ("cat livros/lista.txt", "Um\nDois"), ("cd livros", "")):
            with self.subTest(line):
                self.assertEqual(run(line).output, output)
                self.assertTrue(run(line).did)

    def test_what_fails_says_what_linux_says_and_gives_a_tip(self):
        missing = "No such file or directory"
        for line, output in (("LS", "LS: command not found"), ("cdlivros", "cdlivros: command not found"), ("dir", "dir: command not found"),
                             ("cat avisos", f"cat: avisos: {missing}"), ("cat Avisos.txt", f"cat: Avisos.txt: {missing}"),
                             ("cat livros", "cat: livros: Is a directory"), ("cd avisos.txt", "bash: cd: avisos.txt: Not a directory"),
                             ("cd Livros", f"bash: cd: Livros: {missing}"), ("ls nada", f"ls: cannot access 'nada': {missing}"),
                             ("cat avisos.txt/", "cat: avisos.txt/: Not a directory"), ("ls -l", ""), ("cat", ""), ("cat 'a", ""),
                             ("cat nada/../avisos.txt", f"cat: nada/../avisos.txt: {missing}"), ("pwd -x", ""), ("cat ''", ""),
                             ("cat *.txt", ""), ("cd $HOME", ""), ("ls; pwd", ""), ("ls avisos.txt livros", "")):
            with self.subTest(line):
                reply = run(line)
                self.assertEqual((reply.output, reply.did, reply.folder), (output, (), practice.HOME))
                self.assertTrue(reply.tip)

    def test_the_tip_talks_about_what_went_wrong(self):
        for line, part in (("LS", "minúsculas"), ("cdlivros", "espaço a seguir a cd"), ("catavisos.txt", "espaço a seguir a cat"),
                           ("cd..", "espaço a seguir a cd"), ("cat *.txt", "sinal *"), ("ls;", "sinal ;"), ("cat a b", "um só nome"),
                           ("lss", "não conhece esse comando"), ("lsblk", "não conhece esse comando"), ("cat livros", "é uma pasta"),
                           ("cat avisos", "Repara nas letras")):
            with self.subTest(line):
                self.assertIn(part, run(line).tip)
        self.assertEqual(run("cat avisos.txt", "/home/tu/livros").tip, practice.NOT_HERE)
        self.assertEqual(run("ls avisos.txt").output, "avisos.txt")

    def test_away_from_home_the_tip_is_always_how_to_come_back(self):
        for folder in ("/home/tu/livros", "/home", "/"):
            for tries in (1, practice.TRIES_BEFORE_ANSWER, 9):
                self.assertEqual(practice.tip("ls", run("ls", folder), tries), practice.BACK)
        self.assertEqual(practice.tip("ls", run("cat avisos.txt"), 1), practice.ELSEWHERE)
        self.assertEqual(practice.tip("ls", run("cat avisos.txt"), practice.TRIES_BEFORE_ANSWER), "O comando é: ls")

    def test_the_prompt_says_where_you_are(self):
        for line, shown in (("cd livros", "tu@bibi:~/livros$"), ("cd ..", "tu@bibi:/home$"), ("cd /", "tu@bibi:/$"), ("cd", "tu@bibi:~$")):
            self.assertEqual(practice.prompt("tu@bibi:~$", run(line).folder), shown)

    def test_every_way_of_writing_it_is_accepted_and_nothing_else(self):
        exercise = Exercise("shell", "?", answers=("cd livros",), expect="command", files=FILES)
        for line in ("cd livros", "cd livros/", "cd ./livros", 'cd "livros"', "cd ~/livros", "cd /home/tu/livros", "  cd   livros "):
            self.assertTrue(grading.grade(exercise, line), line)
        for line in ("CD LIVROS", "cd lívros", "cd livros?", "cd", "cd ..", "ls livros", "livros", ""):
            self.assertFalse(grading.grade(exercise, line), line)


class TestInTheGame(CareerCase):
    knows_the_basics = False

    def setUp(self):
        super().setUp()
        for level in LOADED["base"][0]:
            if level.world == 10 and level.number < 98:
                self.play(self.cyber, f"base:{level.id}")
        self.attempt = self.cyber.open_level("base:m10-n098")["attempt"]
        self.cyber.advance(self.attempt)
        self.cyber.guess(self.attempt, 0)
        self.cyber.advance(self.attempt)

    def test_a_mistake_stays_on_the_screen_and_costs_nothing(self):
        view = self.cyber.answer(self.attempt, text="LS")
        self.assertEqual(view["phase"], "ticket")
        last = view["ticket"]["shell"]["commands"][-1]
        self.assertEqual((last["input"], last["output"]), ("LS", "LS: command not found"))
        self.assertEqual(self.cyber.answer(self.attempt, text="ls")["feedback"]["result"], "correct")
        self.assertEqual(self.games["base"].attempt.missed, set())

    def test_the_terminal_remembers_where_you_went(self):
        view = self.cyber.answer(self.attempt, text="cd livros")
        self.assertEqual(view["ticket"]["shell"]["host"], "tu@bibi:~/livros$")
        lost = self.cyber.answer(self.attempt, text="ls")                                     # não é a pasta pedida
        self.assertEqual((lost["phase"], lost["ticket"]["shell"]["commands"][-1]["tip"]), ("ticket", practice.BACK))
        self.assertEqual(self.cyber.answer(self.attempt, text="ls ~")["phase"], "feedback")
        shell = self.cyber.advance(self.attempt)["ticket"]["shell"]
        self.assertEqual((shell["host"], len(shell["commands"])), ("tu@bibi:~$", 1))         # cada pedido começa em casa

    def test_nobody_gets_stuck(self):
        for _try in range(practice.TRIES_BEFORE_ANSWER):
            view = self.cyber.answer(self.attempt, text="dir")
        self.assertIn("ls", view["ticket"]["shell"]["commands"][-1]["tip"])

    def test_an_answer_that_does_not_work_in_it_is_refused(self):
        data = {"type": "shell", "prompt": "?", "explanation": "x", "expect": "command", "host": "a:~$", "answers": ["cat nada"],
                "files": FILES, "commands": [{"input": "ls"}]}
        with self.assertRaises(content.ContentError):
            content.parse_exercise(data, "aqui", case=True)


if __name__ == "__main__":
    unittest.main()
