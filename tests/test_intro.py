"""Intros dos níveis: formato, conteúdo e o que chega ao browser (docs/intros.md)."""

import random
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import content, intro_content, progress
from cyberjogo.web import game as web_game

CONTENT = Path(__file__).resolve().parent.parent / "conteudo" / "cyber"
LEVELS = content.load_levels(CONTENT)
INTROS = intro_content.load_intros(CONTENT, LEVELS)
NOW = datetime(2026, 3, 4, 10, 0)
VALID = """
[[intros]]
level = "m01-n001"
[[intros.scenes]]
kind = "terminal"
title = "Um"
text = "Uma frase."
items = [{ label = "pwd", output = "/srv" }]
[[intros.scenes]]
kind = "compare"
title = "Dois"
text = "Outra frase."
items = [{ label = "A", note = "a" }, { label = "B", note = "b", tone = "good" }]
"""


class TestLoader(unittest.TestCase):
    def load(self, text):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / intro_content.INTROS_DIR
            target.mkdir()
            (target / "x.toml").write_text(text, encoding="utf-8")
            return intro_content.load_intros(Path(folder), LEVELS)

    def test_valid_intro(self):
        scenes = self.load(VALID)["m01-n001"]
        self.assertEqual([scene.kind for scene in scenes], ["terminal", "compare"])
        self.assertEqual(scenes[0].items[0].output, "/srv")

    def test_no_folder_means_no_intros(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(intro_content.load_intros(Path(folder), LEVELS), {})

    def test_mistakes_are_refused(self):
        cases = {
            "nível desconhecido": ('"m01-n001"', '"m09-n001"'),
            "tipo desconhecido": ('kind = "compare"', 'kind = "video"'),
            "campo desconhecido": ('title = "Um"', 'title = "Um"\ncor = "azul"'),
            "texto comprido": ("Uma frase.", "palavra " * 31),
            "output fora do terminal": ('note = "a"', 'note = "a", output = "x"'),
            "elemento sem explicação": (', note = "a"', ""),
            "tom desconhecido": ('tone = "good"', 'tone = "azul"'),
            "output com linhas a mais": ('"/srv"', '"' + "a\\n" * 8 + 'b"'),
            "nível repetido": ("\n[[intros]]", VALID + "\n[[intros]]"),
        }
        for name, (old, new) in cases.items():
            with self.subTest(name):
                self.assertIn(old, VALID)
                with self.assertRaises(content.ContentError):
                    self.load(VALID.replace(old, new, 1))

    def test_a_single_scene_or_five_are_refused(self):
        head, first, second = VALID.partition("[[intros.scenes]]\nkind = \"terminal\"")
        scene = VALID[VALID.index('[[intros.scenes]]\nkind = "compare"'):]
        for count in (1, 5):
            with self.subTest(count), self.assertRaises(content.ContentError):
                self.load(head + scene * count)


class TestContent(unittest.TestCase):
    def test_every_level_has_an_intro(self):
        self.assertEqual(set(INTROS), {level.id for level in LEVELS})

    def test_intros_do_not_show_the_answer_to_a_ticket(self):
        """Comandos com argumentos do nível e valores pedidos não podem aparecer já feitos."""
        for level in LEVELS:
            shown = "\n".join(text for scene in INTROS[level.id] for item in scene.items
                              for text in (item.label, item.output, item.note))
            theory = "\n".join([level.reference, *(card.text for card in level.cards)])
            for number, exercise in enumerate(level.exercises, start=1):
                if exercise.type not in ("shell", "short"):
                    continue
                for answer in exercise.answers:
                    # "menu", "2" ou "os testes" são palavras comuns e aparecem por acaso.
                    # Um comando completo ou um valor com algarismos (hash, caminho, porta) não.
                    command = exercise.type == "shell" and exercise.expect == "command" and " " in answer
                    # O que a teoria do nível já diz não é segredo.
                    if answer in theory:
                        continue
                    if command or len(answer) >= 4 and any(char.isdigit() for char in answer):
                        with self.subTest(level=level.id, ticket=number, answer=answer):
                            self.assertNotIn(answer, shown)


class TestGame(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "progresso.json"
        self.state = progress.new_state(NOW)

    def game(self, intros):
        return web_game.WebGame(LEVELS, [], self.state, self.path, clock=lambda: NOW,
                                rng=random.Random(1), intros=intros)

    def test_scenes_arrive_with_the_intro_and_stay_in_the_manual(self):
        game = self.game(INTROS)
        view = game.open_level("m01-n001")
        self.assertEqual(view["phase"], "intro")
        titles = [scene.title for scene in INTROS["m01-n001"]]
        self.assertEqual([scene["title"] for scene in view["wiki"]["scenes"]], titles)
        view = game.advance(view["attempt"])
        self.assertEqual([scene["title"] for scene in view["wiki"]["scenes"]], titles)

    def test_one_step_leaves_the_intro_whatever_was_seen(self):
        game = self.game(INTROS)
        view = game.advance(game.open_level("m01-n001")["attempt"])
        self.assertNotEqual(view["phase"], "intro")

    def test_a_level_without_intro_still_opens(self):
        view = self.game({}).open_level("m01-n001")
        self.assertEqual((view["phase"], view["wiki"]["scenes"]), ("intro", []))

    def test_a_saved_session_goes_straight_to_the_ticket(self):
        game = self.game(INTROS)
        view = game.open_level("m01-n001")
        while view["phase"] != "ticket":
            view = game.guess(view["attempt"], 0) if view["phase"] == "guess" and not view["guess"]["feedback"] \
                else game.advance(view["attempt"])
        game.answer(view["attempt"], choice=0)
        game.leave(view["attempt"])
        self.assertEqual(self.game(INTROS).open_level("m01-n001")["phase"], "ticket")


if __name__ == "__main__":
    unittest.main()
