import tempfile
import unittest
from pathlib import Path

from cyberjogo import content

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"

VALID = """
id = "t1"
world = 1
number = 1
title = "Teste"
kind = "lesson"
roadmap = "Tópico"

[[cards]]
title = "Cartão"
text = "Texto"

[[exercises]]
type = "choice"
prompt = "?"
options = ["a", "b"]
answer = 0
"""


class TestLoadLevels(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name: str, text: str) -> None:
        (self.root / name).write_text(text, encoding="utf-8")

    def assert_error(self, fragment: str) -> None:
        with self.assertRaises(content.ContentError) as caught:
            content.load_levels(self.root)
        self.assertIn(fragment, str(caught.exception))

    def test_valid_level(self):
        self.write("a.toml", VALID)
        (level,) = content.load_levels(self.root)
        self.assertEqual(level.id, "t1")
        self.assertEqual(level.exercises[0].options, ("a", "b"))

    def test_empty_folder(self):
        self.assert_error("não há ficheiros")

    def test_invalid_toml_names_the_file(self):
        self.write("a.toml", "id = ")
        self.assert_error("a.toml")

    def test_missing_field_is_named(self):
        self.write("a.toml", VALID.replace('title = "Teste"\n', ""))
        self.assert_error("'title'")

    def test_answer_out_of_range(self):
        self.write("a.toml", VALID.replace("answer = 0", "answer = 2"))
        self.assert_error("exercício 1")

    def test_boolean_is_not_an_index(self):
        self.write("a.toml", VALID.replace("answer = 0", "answer = true"))
        self.assert_error("'answer'")

    def test_unknown_exercise_type(self):
        self.write("a.toml", VALID.replace('type = "choice"', 'type = "essay"'))
        self.assert_error("desconhecido")

    def test_level_without_exercises(self):
        self.write("a.toml", VALID.split("[[exercises]]")[0])
        self.assert_error("não tem exercícios")

    def test_duplicate_id(self):
        self.write("a.toml", VALID)
        self.write("b.toml", VALID.replace("number = 1", "number = 2"))
        self.assert_error("id de nível repetido")

    def test_levels_sorted_by_number(self):
        self.write("a.toml", VALID.replace("number = 1", "number = 2"))
        self.write("b.toml", VALID.replace('id = "t1"', 'id = "t0"'))
        self.assertEqual([lv.id for lv in content.load_levels(self.root)], ["t0", "t1"])


class TestRealContent(unittest.TestCase):
    def test_shipped_content_is_valid(self):
        levels = content.load_levels(REAL_CONTENT)
        self.assertGreaterEqual(len(levels), 2)
        self.assertEqual([lv.number for lv in levels], list(range(1, len(levels) + 1)))
