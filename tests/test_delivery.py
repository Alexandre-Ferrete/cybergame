"""Testes de cyberjogo.delivery (especificação da fase 2, secção 5; BOS-02)."""

import importlib
import tempfile
import unittest
from pathlib import Path

from cyberjogo.model import Exercise, Level

HEADING = "## A minha resposta"

STATEMENT = (
    "Faz o inventário do hardware do teu computador.\n\n"
    "Depois escreve um plano de diagnóstico para quando ele não arranca."
)
CRITERIA = (
    "Lista CPU, RAM e armazenamento",
    "Indica como obtiveste cada valor",
    "O plano tem pelo menos cinco passos ordenados",
)


def world_boss(
    level_id: str = "m01-n010",
    title: str = "Inventário e plano de diagnóstico",
    statement: str = STATEMENT,
    criteria: tuple = CRITERIA,
) -> Level:
    from cyberjogo.model import Boss

    boss = Boss(statement=statement, criteria=criteria, lab_node="Posto de trabalho", title="Técnico")
    return Level(level_id, 1, 10, title, "world_boss", "Fundamental IT Skills", boss=boss)


def lesson() -> Level:
    ex = Exercise("choice", "?", options=("a", "b"), answer=0)
    return Level("m01-n001", 1, 1, "Lição", "lesson", "Tópico", exercises=(ex,), reference="Consulta")


def zone_boss() -> Level:
    from cyberjogo.model import Boss

    ex = Exercise("choice", "?", options=("a", "b"), answer=0)
    boss = Boss(tool="Conversor", flag="FLAG{zona_1}")
    return Level("m01-n005", 1, 5, "Boss de zona", "zone_boss", "Tópico", exercises=(ex,), boss=boss)


def criterion_line(text: str, criterion: str) -> int:
    """Índice da linha começada por "- " que contém o critério; -1 se não houver."""
    for index, line in enumerate(text.splitlines()):
        if line.startswith("- ") and criterion in line:
            return index
    return -1


def heading_line(text: str) -> int:
    return text.splitlines().index(HEADING)


class DeliveryCase(unittest.TestCase):
    def setUp(self):
        self.delivery = importlib.import_module("cyberjogo.delivery")


class TestDeliveryText(DeliveryCase):
    def test_bos02_contains_the_level_title(self):
        self.assertIn("Inventário e plano de diagnóstico", self.delivery.delivery_text(world_boss()))

    def test_bos02_contains_the_statement(self):
        text = self.delivery.delivery_text(world_boss())
        self.assertIn("Faz o inventário do hardware do teu computador.", text)
        self.assertIn("Depois escreve um plano de diagnóstico para quando ele não arranca.", text)

    def test_bos02_each_criterion_is_on_its_own_line_starting_with_dash(self):
        text = self.delivery.delivery_text(world_boss())
        for criterion in CRITERIA:
            with self.subTest(criterion=criterion):
                self.assertGreaterEqual(criterion_line(text, criterion), 0)

    def test_bos02_criteria_are_on_different_lines_in_their_order(self):
        text = self.delivery.delivery_text(world_boss())
        positions = [criterion_line(text, criterion) for criterion in CRITERIA]
        self.assertNotIn(-1, positions)
        self.assertEqual(positions, sorted(set(positions)))

    def test_bos02_single_criterion(self):
        text = self.delivery.delivery_text(world_boss(criteria=("Só um critério",)))
        self.assertGreaterEqual(criterion_line(text, "Só um critério"), 0)
        self.assertNotIn("Lista CPU", text)

    def test_bos02_has_exactly_one_answer_heading_line(self):
        lines = self.delivery.delivery_text(world_boss()).splitlines()
        self.assertEqual(lines.count(HEADING), 1)

    def test_bos02_answer_heading_is_followed_only_by_blank_space(self):
        text = self.delivery.delivery_text(world_boss())
        lines = text.splitlines(keepends=True)
        index = [line.rstrip("\r\n") for line in lines].index(HEADING)
        rest = lines[index][len(HEADING):] + "".join(lines[index + 1:])
        self.assertNotEqual(rest, "", "depois do cabeçalho tem de haver espaço em branco")
        self.assertEqual(rest.strip(), "")

    def test_bos02_order_title_statement_criteria_answer(self):
        text = self.delivery.delivery_text(world_boss())
        lines = text.splitlines()

        def line_of(fragment: str) -> int:
            return next(i for i, line in enumerate(lines) if fragment in line)

        title = line_of("Inventário e plano de diagnóstico")
        statement_start = line_of("Faz o inventário do hardware do teu computador.")
        statement_end = line_of("Depois escreve um plano de diagnóstico para quando")
        criteria = [criterion_line(text, criterion) for criterion in CRITERIA]
        self.assertLess(title, statement_start)
        self.assertLess(statement_start, statement_end)
        self.assertLess(statement_end, criteria[0])
        self.assertLess(criteria[-1], heading_line(text))

    def test_bos02_text_depends_on_the_level(self):
        other = world_boss(
            level_id="m02-n040",
            title="Auditoria de permissões",
            statement="Escreve um script de auditoria.",
            criteria=("Corre sem erros",),
        )
        text = self.delivery.delivery_text(other)
        self.assertIn("Auditoria de permissões", text)
        self.assertIn("Escreve um script de auditoria.", text)
        self.assertGreaterEqual(criterion_line(text, "Corre sem erros"), 0)
        self.assertNotIn("Inventário e plano de diagnóstico", text)
        self.assertNotIn("Faz o inventário", text)
        self.assertEqual(text.splitlines().count(HEADING), 1)

    def test_bos02_returns_text(self):
        self.assertIsInstance(self.delivery.delivery_text(world_boss()), str)

    def test_value_error_for_a_lesson(self):
        with self.assertRaises(ValueError):
            self.delivery.delivery_text(lesson())

    def test_value_error_for_a_zone_boss(self):
        with self.assertRaises(ValueError):
            self.delivery.delivery_text(zone_boss())


class TestWriteDelivery(DeliveryCase):
    def setUp(self):
        super().setUp()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "dados" / "entregas" / "m01-n010.md"

    def test_bos02_creates_folders_and_file(self):
        level = world_boss()
        self.assertIs(self.delivery.write_delivery(self.path, level), True)
        self.assertTrue(self.path.is_file())
        self.assertEqual(self.path.read_text(encoding="utf-8"), self.delivery.delivery_text(level))

    def test_bos02_file_is_utf8(self):
        self.delivery.write_delivery(self.path, world_boss())
        text = self.path.read_bytes().decode("utf-8")
        self.assertIn("Inventário e plano de diagnóstico", text)
        self.assertIn("- Lista CPU, RAM e armazenamento", text)
        self.assertIn(HEADING, text)

    def test_bos02_creates_the_file_in_an_existing_folder(self):
        self.path.parent.mkdir(parents=True)
        self.assertIs(self.delivery.write_delivery(self.path, world_boss()), True)
        self.assertTrue(self.path.is_file())

    def test_bos02_second_call_returns_false_and_keeps_the_file(self):
        level = world_boss()
        self.assertIs(self.delivery.write_delivery(self.path, level), True)
        before = self.path.read_bytes()
        self.assertIs(self.delivery.write_delivery(self.path, level), False)
        self.assertEqual(self.path.read_bytes(), before)

    def test_bos02_never_overwrites_the_player_answer(self):
        level = world_boss()
        self.delivery.write_delivery(self.path, level)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write("\nO meu computador tem 16 GB de RAM.\n")
        edited = self.path.read_bytes()
        self.assertIs(self.delivery.write_delivery(self.path, level), False)
        self.assertEqual(self.path.read_bytes(), edited)
        self.assertIn("O meu computador tem 16 GB de RAM.", self.path.read_text(encoding="utf-8"))

    def test_bos02_existing_file_written_by_the_player_is_left_alone(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_text("notas minhas", encoding="utf-8")
        self.assertIs(self.delivery.write_delivery(self.path, world_boss()), False)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "notas minhas")

    def test_bos02_existing_empty_file_is_left_alone(self):
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b"")
        self.assertIs(self.delivery.write_delivery(self.path, world_boss()), False)
        self.assertEqual(self.path.read_bytes(), b"")


if __name__ == "__main__":
    unittest.main()
