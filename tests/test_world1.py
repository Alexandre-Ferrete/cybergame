"""Testes do conteúdo real do Mundo 1 (especificação da fase 2, versão 6, secções 10 e 2.4, e V7.16).

[v7] Saíram as regras "os níveis 1 e 2 só usam tipos da fase 1" e "mantêm os
exercícios da fase 1" (V7.16); as regras novas desses níveis estão em
tests/test_world1_v7.py. Os textos que o jogador vê incluem agora os campos novos.

Leem a pasta `conteudo` do repositório, sem lhe tocar: as soluções de referência
são copiadas para uma pasta temporária antes de correrem.
"""

import ast
import copy
import functools
import importlib
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import content, grading, progress

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo" / "cyber"
WORLD_DIR = REAL_CONTENT / "mundo-01"
SOLUTIONS = WORLD_DIR / "solucoes"
EM_DASH = "—"

# [v2] Secção 10: expressões com que uma opção se refere à posição de outra.
POSITION_WORDS = ("anteriores", "acima", "todas as", "nenhuma das")

# [v4] Secção 10.2: argumentos obrigatórios (argumento único) dos checks.
BYTE_TO_HEX_REQUIRED = ((222, "de"), (156, "9c"), (71, "47"), (35, "23"))
MAC_REJECTED = (
    "00:1a:2b:3c:4d:5e:6f", "000:1a:2b:3c:4d:5e", "0:01a:2b:3c:4d:5e", "+a:1a:2b:3c:4d:5e", "",
    "00:1a:2b:3c:4d: e", "00:1a:2b:3c:4d:5e\n",
)
IPV4_REJECTED = (
    "1.2.3.4.5", " 1.2.3.4", "1_0.2.3.4", "-1.2.3.4", "", "1.2.3.", "1.2.3.4 ", "1.2.3.4\n",
    "1.2.3.256", "10.300.0.1",
)
MAC_METHODS = ("lower", "replace", "split")

# [v5] Bloco v5, secção 10.2: degraus antes do boss 10 e checks a mais (argumento único, esperado).
COUNT_ONES_REQUIRED = (("1011 0001", 4), ("", 0), ("0000", 0), ("1111 1111", 8))
IS_HEX_TEXT_REQUIRED = (("1f", True), ("1F", True), ("1g", False), ("", False), ("0x1f", False), ("1 f", False))
IS_WIRELESS_REJECTED_V5 = ("hdmi", "thunderbolt", "")
BYTE_TO_HEX_REQUIRED_V5 = ((86, "56"), (129, "81"), (104, "68"))
# Secção 10.2 e bloco v6: os casos de base de byte_to_hex (dois dígitos, minúsculas).
BYTE_TO_HEX_BASIC = ((0, "00"), (10, "0a"), (16, "10"), (171, "ab"), (255, "ff"))
MAC_REJECTED_V5 = ("00.1a.2b.3c.4d.5e", "00:1a:2z:3c:4d:5e", "00:1a:2b:zz:4d:5e", "001a2b3c4d5e")
IPV4_REJECTED_V5 = ("1.2.300.4", "1a.2.3.4", "10.0.x0.1", "::1")

# [v5] Bloco v5, secção 10.3: respostas `short` que passam a ser aceites.
DNS_TOOL_VARIANTS = ("dig", "host", "Resolve-DnsName")
KIB_VARIANTS = ("1 024", "1 024 bytes", "1.024")
NAT_VARIANTS = ("tradução de endereços de rede", "tradução de endereços")
PUBLIC_IP = "1.1.1.1"

# [v5] `for`, `Gi` e `Mi` como palavras inteiras: "forma", "GiB" e "Minuto" não contam.
FOR_WORD = re.compile(r"(?<![A-Za-z0-9_])for(?![A-Za-z0-9_])")
GI_UNIT = re.compile(r"(?<![A-Za-z])Gi(?![A-Za-z])")
MI_UNIT = re.compile(r"(?<![A-Za-z])Mi(?![A-Za-z])")

# [v5] Bloco v5, secção 10.1: nomes possíveis na pasta `solucoes/`.
SOLUTION_NAME = re.compile(r"\A(?P<level>[a-z0-9][a-z0-9-]*)-ex(?P<position>[0-9]{2})\.(?P<suffix>py|txt)\Z")
MAX_TITLE_CHARS = 55

# [v4] Secção 10.3: missão de rede do nível 14, textos que os patterns rejeitam e aceitam.
NETWORK_REJECTED = (
    "127.0.0.1",
    "    inet 127.0.0.1/8 scope host lo",
    "999.999.999.999",
    "255.255.255.0",
)
NETWORK_ACCEPTED = (
    "    inet 192.168.1.23/24 brd 192.168.1.255 scope global wlan0",
    "   IPv4 Address. . . . . . . . . . . : 192.168.1.23(Preferred)",
    "   Endereço IPv4. . . . . . . . . . : 10.0.0.5",
    "\tinet 172.20.3.4 netmask 0xffff0000 broadcast 172.20.255.255",
)

# [v4] Secção 10.3: respostas que o exercício do nível 12 sobre MFA também aceita.
MFA_VARIANTS = (
    "2FA", "2SV", "verificação em dois passos", "verificação em duas etapas",
    "autenticação em dois fatores", "two-step verification", "two step verification",
    "2-step verification",
)

# [v4] Secção 10.3: o que o enunciado do boss de mundo tem de conter.
WORLD_BOSS_FRAGMENTS = ("ipconfig", "ip addr", "WSL", "GiB", "getent passwd", "dscl")

# [v3] Secção 10: número binário de 8 bits escrito como dois grupos de 4.
EIGHT_BITS = re.compile(r"[01]{4} ?[01]{4}")

MAX_CARD_WORDS = 130
MAX_EXPLANATION_WORDS = 80
MAX_PRACTICAL = 2
MAX_NETWORK_PROMPT_WORDS = 90
MAX_IPV4_PROMPT_WORDS = 120   # [v6]
MAX_IPV4_PROMPT_CALLS = 5     # [v6] a apresentação e até 4 exemplos
MAX_PYTHON3_LINE = 64
LAST = 15
LESSON_NUMBERS = (1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14)
TUTORIAL_URL = "https://docs.python.org/3/tutorial"

# Comandos como palavras inteiras: "py" não conta dentro de "python" nem em "ficheiro.py".
PYTHON3_COMMAND = re.compile(r"(?<![\w.])python3(?!\w)")
PYTHON_COMMAND = re.compile(r"(?<![\w.])python(?!\w)")
PY_COMMAND = re.compile(r"(?<![\w.])py(?!\w)")

# [v4] Tabela da secção 10: número -> (tipo, tópico do roadmap).
EXPECTED = {
    1: ("lesson", "Computer Hardware Components"),
    2: ("lesson", "Connection Types and their function"),
    3: ("lesson", "Connection Types and their function"),
    4: ("lesson", "Python"),   # [v5] era "Fundamental IT Skills"
    5: ("zone_boss", "Fundamental IT Skills"),
    6: ("lesson", "Fundamental IT Skills"),
    7: ("lesson", "Fundamental IT Skills"),
    8: ("lesson", "OS-Independent Troubleshooting"),
    9: ("lesson", "OS-Independent Troubleshooting"),
    10: ("zone_boss", "Fundamental IT Skills"),
    11: ("lesson", "OS-Independent Troubleshooting"),
    12: ("lesson", "Understand Basics of Popular Suites"),
    13: ("lesson", "Basics of Computer Networking"),
    14: ("lesson", "Basics of Computer Networking"),
    15: ("world_boss", "Fundamental IT Skills"),
}

@functools.lru_cache(maxsize=None)
def world1() -> tuple:
    """Níveis do Mundo 1, por número. Um erro de carregamento falha cada teste."""
    levels = content.load_levels(REAL_CONTENT)
    return tuple(sorted((lv for lv in levels if lv.world == 1), key=lambda lv: lv.number))


def level(number: int):
    found = [lv for lv in world1() if lv.number == number]
    if len(found) != 1:
        raise AssertionError(f"o Mundo 1 devia ter exatamente um nível com o número {number}")
    return found[0]


def exercises_of(kind: str, with_patterns: bool = False) -> list:
    """Lista de (nível, posição a contar de 1, exercício) de um tipo."""
    found = []
    for lv in world1():
        for position, ex in enumerate(lv.exercises, start=1):
            if ex.type == kind and (not with_patterns or ex.patterns):
                found.append((lv, position, ex))
    return found


def solution_path(lv, position: int, suffix: str) -> Path:
    return SOLUTIONS / f"{lv.id}-ex{position:02d}{suffix}"


def player_texts(lv) -> list:
    """Todo o texto de um nível que o jogador pode ver, como (origem, texto)."""
    texts = [("title", lv.title), ("reference", lv.reference)]
    for i, card in enumerate(lv.cards, start=1):
        texts += [(f"cartão {i} title", card.title), (f"cartão {i} text", card.text)]
    for i, link in enumerate(lv.links, start=1):
        texts.append((f"ligação {i} label", link.label))
    # [v7] Campos do formato case (getattr: um nível classic não os tem preenchidos).
    texts += [("hook", getattr(lv, "hook", "")), ("teaser", getattr(lv, "teaser", ""))]
    guess = getattr(lv, "guess", None)
    if guess is not None:
        texts += [("guess prompt", guess.prompt), ("guess teach", guess.teach)]
        texts += [("guess option", option) for option in guess.options]
        texts += [("guess consequence", text) for text in guess.consequences]
        texts += diagram_texts("guess diagram", guess.diagram)
    for i, ex in enumerate(lv.exercises, start=1):
        spot = f"exercício {i}"
        texts += [(f"{spot} prompt", ex.prompt), (f"{spot} explanation", ex.explanation),
                  (f"{spot} target", ex.target), (f"{spot} starter", ex.starter)]
        for name in ("options", "answers", "items", "hints"):
            texts += [(f"{spot} {name}", value) for value in getattr(ex, name)]
        texts += [(f"{spot} check", check.name) for check in ex.checks]
        texts += [(f"{spot} {name}", getattr(ex, name, "")) for name in ("teach", "evidence", "host", "result")]
        for n, command in enumerate(getattr(ex, "commands", ()), start=1):
            texts += [(f"{spot} comando {n} input", command.input), (f"{spot} comando {n} output", command.output)]
        texts += diagram_texts(f"{spot} diagram", getattr(ex, "diagram", None))
    if lv.boss is not None:
        boss = lv.boss
        texts += [("boss statement", boss.statement), ("boss lab_node", boss.lab_node),
                  ("boss title", boss.title), ("boss tool", boss.tool), ("boss flag", boss.flag)]
        texts += [("boss criteria", criterion) for criterion in boss.criteria]
    return texts


def diagram_texts(origin: str, diagram) -> list:
    """[v7] Textos de um diagrama (labels, notes e caption), como (origem, texto)."""
    if diagram is None:
        return []
    texts = [(f"{origin} label", label) for label in diagram.labels]
    texts += [(f"{origin} note", note) for note in diagram.notes]
    return texts + [(f"{origin} caption", diagram.caption)]


def imported_modules(source: str) -> set:
    """Nomes de topo dos módulos importados por um ficheiro Python."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


def long_texts(lv) -> list:
    """Textos corridos de um nível, como (origem, texto): cartões, consulta, enunciados,
    pistas, explicações e enunciado do boss."""
    texts = [("reference", lv.reference)]
    texts += [(f"cartão {i}", card.text) for i, card in enumerate(lv.cards, start=1)]
    # [v7] gancho, linha do pedido seguinte, palpite e passos de teoria.
    texts += [("hook", getattr(lv, "hook", "")), ("teaser", getattr(lv, "teaser", ""))]
    guess = getattr(lv, "guess", None)
    if guess is not None:
        texts += [("guess prompt", guess.prompt), ("guess teach", guess.teach)]
        texts += [("guess consequence", text) for text in guess.consequences]
    for i, ex in enumerate(lv.exercises, start=1):
        texts += [(f"exercício {i} prompt", ex.prompt), (f"exercício {i} explanation", ex.explanation)]
        texts += [(f"exercício {i} teach", getattr(ex, "teach", ""))]
        texts += [(f"exercício {i} pista {n}", hint) for n, hint in enumerate(ex.hints, start=1)]
    if lv.boss is not None:
        texts.append(("boss statement", lv.boss.statement))
    return texts


def strings_in(value) -> list:
    """Todos os textos dentro de um valor de conteúdo (listas, tuplos e dicionários incluídos)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        return [text for item in value for text in strings_in(item)]
    if isinstance(value, dict):
        return [text for pair in value.items() for text in strings_in(pair)]
    return []


def card_texts(*numbers: int) -> list:
    return [f"{card.title}\n{card.text}" for number in numbers for card in level(number).cards]


class TestWorld1Structure(unittest.TestCase):
    def test_content_loads_without_error(self):
        self.assertTrue(content.load_levels(REAL_CONTENT))

    def test_has_exactly_fifteen_levels_numbered_one_to_fifteen(self):
        self.assertEqual([lv.number for lv in world1()], list(range(1, LAST + 1)))

    def test_ids_follow_the_pattern(self):
        self.assertEqual([lv.id for lv in world1()], [f"m01-n{n:03d}" for n in range(1, LAST + 1)])

    def test_files_follow_the_naming_pattern(self):
        for number in range(1, LAST + 1):
            with self.subTest(number=number):
                self.assertTrue((WORLD_DIR / f"nivel-{number:03d}.toml").is_file())

    def test_there_are_no_level_files_beyond_the_fifteen(self):
        found = sorted(path.name for path in WORLD_DIR.glob("*.toml"))
        self.assertEqual(found, [f"nivel-{n:03d}.toml" for n in range(1, LAST + 1)])

    def test_kinds_follow_the_table(self):
        self.assertEqual(
            {lv.number: lv.kind for lv in world1()},
            {number: kind for number, (kind, _roadmap) in EXPECTED.items()},
        )

    def test_cnt04_roadmap_topics_follow_the_table(self):
        self.assertEqual(
            {lv.number: lv.roadmap for lv in world1()},
            {number: roadmap for number, (_kind, roadmap) in EXPECTED.items()},
        )

    def test_every_level_has_a_title(self):
        for lv in world1():
            with self.subTest(level=lv.id):
                self.assertTrue(lv.title.strip())

    def test_prg01_every_title_has_at_most_55_characters(self):
        # [v5] para caber na linha do mapa a 80 colunas.
        for lv in world1():
            with self.subTest(level=lv.id, title=lv.title):
                self.assertLessEqual(len(lv.title), MAX_TITLE_CHARS)


def solution_problem(name: str, levels) -> str:
    """Porque é que um nome não pode estar em `solucoes/`; "" se pode ([v5], secção 10.1)."""
    match = SOLUTION_NAME.match(name)
    if match is None:
        return "o nome não tem a forma <id do nível>-exNN.py ou <id do nível>-exNN.txt"
    found = [lv for lv in levels if lv.id == match["level"]]
    if not found:
        return f"não há nenhum nível com o id {match['level']}"
    position = int(match["position"])
    exercises = found[0].exercises
    if not 1 <= position <= len(exercises):
        return f"o nível {match['level']} não tem exercício na posição {position}"
    ex = exercises[position - 1]
    if match["suffix"] == "py" and ex.type != "code":
        return f"o exercício {position} do nível {match['level']} é {ex.type}, não code"
    if match["suffix"] == "txt" and not (ex.type == "mission" and ex.patterns):
        return f"o exercício {position} do nível {match['level']} não é uma missão com patterns"
    return ""


class TestWorld1SolutionsFolder(unittest.TestCase):
    """[v5] Secção 10.1: `solucoes/` só tem ficheiros de exercícios que existem."""

    def test_solutions_folder_exists(self):
        self.assertTrue(SOLUTIONS.is_dir())

    def test_cnt03_solutions_folder_only_has_files_of_existing_exercises(self):
        entries = sorted(SOLUTIONS.iterdir())
        self.assertGreaterEqual(len(entries), 1, "a pasta solucoes/ está vazia")
        for path in entries:
            with self.subTest(name=path.name):
                self.assertTrue(path.is_file(), "em solucoes/ só pode haver ficheiros")
                self.assertEqual(solution_problem(path.name, world1()), "")

    def test_cnt03_solutions_folder_has_one_file_per_practical_exercise_and_no_more(self):
        # A mesma regra pelo outro lado: o conjunto dos nomes é exatamente o esperado.
        expected = {solution_path(lv, position, ".py").name for lv, position, _ex in exercises_of("code")}
        expected |= {
            solution_path(lv, position, ".txt").name
            for lv, position, _ex in exercises_of("mission", with_patterns=True)
        }
        self.assertGreaterEqual(len(expected), 1)
        self.assertEqual(sorted(path.name for path in SOLUTIONS.iterdir()), sorted(expected))

    def test_solution_name_rule_rejects_what_the_specification_forbids(self):
        # Controlo da própria regra, com o conteúdo real: nomes que nunca podem ser aceites.
        levels = world1()
        lesson = level(1)
        # [v7] O nível 1 passou a ter uma missão: escolhem-se posições sem code e sem missão com patterns.
        not_code = next(p for p, ex in enumerate(lesson.exercises, start=1) if ex.type != "code")
        not_mission = next(
            p for p, ex in enumerate(lesson.exercises, start=1) if not (ex.type == "mission" and ex.patterns)
        )
        for name in (
            "notas.txt", "m01-n001.py", "m01-n001-ex1.py", "m01-n001-ex001.py", "M01-N001-ex01.py",
            "m01-n001-ex01.md", "m01-n001-ex01.py.bak", "m99-n999-ex01.py", "m01-n001-ex00.py",
            f"{lesson.id}-ex{len(lesson.exercises) + 1:02d}.py", f"{lesson.id}-ex{not_code:02d}.py",
            f"{lesson.id}-ex{not_mission:02d}.txt",
        ):
            with self.subTest(name=name):
                self.assertNotEqual(solution_problem(name, levels), "")


class TestWorld1Lessons(unittest.TestCase):
    def lessons(self) -> list:
        lessons = [lv for lv in world1() if lv.kind == "lesson"]
        self.assertEqual([lv.number for lv in lessons], list(LESSON_NUMBERS))
        return lessons

    def test_lic01_lessons_have_two_to_four_cards(self):
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len(lv.cards), 2)
                self.assertLessEqual(len(lv.cards), 4)

    def test_lic01_every_lesson_card_has_at_most_130_words(self):
        for lv in self.lessons():
            for position, card in enumerate(lv.cards, start=1):
                with self.subTest(level=lv.id, card=position, title=card.title):
                    self.assertLessEqual(len(card.text.split()), MAX_CARD_WORDS)

    def test_lic02_lessons_have_four_to_eight_exercises(self):
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len(lv.exercises), 4)
                self.assertLessEqual(len(lv.exercises), 8)

    def test_lic02_lessons_have_at_most_two_practical_exercises(self):
        # [v4] code e mission somados, para a lição caber em 10 a 15 minutos.
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                practical = [ex for ex in lv.exercises if ex.type in ("code", "mission")]
                self.assertLessEqual(len(practical), MAX_PRACTICAL)

    def test_lic04_every_explanation_has_at_most_80_words(self):
        # [v4] vale para todo o Mundo 1, bosses de zona incluídos.
        count = 0
        for lv in world1():
            for position, ex in enumerate(lv.exercises, start=1):
                count += 1
                with self.subTest(level=lv.id, exercise=position):
                    self.assertLessEqual(len(ex.explanation.split()), MAX_EXPLANATION_WORDS)
        self.assertGreaterEqual(count, 1)

    def test_lessons_have_a_reference_card(self):
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertTrue(lv.reference.strip())

    def test_lic06_lessons_have_at_least_one_link(self):
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len(lv.links), 1)
                for link in lv.links:
                    self.assertTrue(link.label.strip())
                    self.assertTrue(link.url.strip())

    def test_mis01_levels_nine_and_eleven_each_have_a_mission_with_patterns(self):
        for number in (9, 11):
            with self.subTest(number=number):
                missions = [ex for ex in level(number).exercises if ex.type == "mission" and ex.patterns]
                self.assertGreaterEqual(len(missions), 1)


class TestWorld1ExerciseRules(unittest.TestCase):
    def test_lic03_no_choice_option_refers_to_the_position_of_another(self):
        choices = exercises_of("choice")
        self.assertGreaterEqual(len(choices), 1)
        for lv, position, ex in choices:
            for option in ex.options:
                for words in POSITION_WORDS:
                    with self.subTest(level=lv.id, exercise=position, option=option, words=words):
                        self.assertNotIn(words, option.lower())

    def test_lic03_truefalse_answers_in_levels_three_to_fourteen_are_balanced(self):
        answers = [
            ex.answer
            for number in range(3, 15)
            for ex in level(number).exercises
            if ex.type == "truefalse"
        ]
        # Sem exercícios truefalse o teste passava sem verificar nada.
        self.assertGreaterEqual(len(answers), 1, "os níveis 3 a 14 não têm nenhum exercício truefalse")
        true_count = sum(1 for answer in answers if answer is True)
        false_count = sum(1 for answer in answers if answer is False)
        self.assertEqual(true_count + false_count, len(answers))
        summary = f"{true_count} true e {false_count} false em {len(answers)}"
        self.assertGreaterEqual(true_count / len(answers), 0.4, summary)
        self.assertGreaterEqual(false_count / len(answers), 0.4, summary)

    def test_lic01_every_text_with_resolvectl_also_has_etc_resolv_conf(self):
        for lv in world1():
            for origin, text in long_texts(lv):
                if "resolvectl" not in text:
                    continue
                with self.subTest(level=lv.id, origin=origin):
                    self.assertIn("/etc/resolv.conf", text)


class TestWorld1CodeRules(unittest.TestCase):
    """[v4] Secção 10.2: os checks rejeitam as soluções erradas mais prováveis."""

    def code_exercise(self, number: int, function: str):
        found = [ex for ex in level(number).exercises if ex.type == "code" and ex.function == function]
        self.assertEqual(len(found), 1, f"o nível {number} devia ter um exercício code com a função {function}")
        return found[0]

    def expected_values(self, ex, argument) -> list:
        """Valores esperados dos checks cujo único argumento é `argument` (do mesmo tipo)."""
        return [
            check.expected for check in ex.checks
            if len(check.args) == 1 and type(check.args[0]) is type(argument) and check.args[0] == argument
        ]

    def test_cod02_no_check_argument_has_non_ascii_characters(self):
        codes = exercises_of("code")
        self.assertGreaterEqual(len(codes), 1)
        for lv, position, ex in codes:
            for check in ex.checks:
                for text in strings_in(check.args):
                    with self.subTest(level=lv.id, exercise=position, check=check.name, text=text):
                        self.assertTrue(text.isascii())

    # Nível 4: aquecimento

    def test_cod01_level_four_has_a_code_exercise(self):
        self.assertIn("code", [ex.type for ex in level(4).exercises])

    def test_cod02_level_four_code_exercises_have_at_most_eight_checks(self):
        # [v5] o limite era 6.
        codes = [ex for ex in level(4).exercises if ex.type == "code"]
        self.assertGreaterEqual(len(codes), 1)
        for ex in codes:
            with self.subTest(function=ex.function):
                self.assertLessEqual(len(ex.checks), 8)

    def test_cod02_is_wireless_checks_reject_cabled_names_and_the_empty_text(self):
        # [v5] "hdmi", "thunderbolt" e "" dão False.
        ex = self.code_exercise(4, "is_wireless")
        for argument in IS_WIRELESS_REJECTED_V5:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, False)

    def test_lic01_a_level_four_card_says_where_loops_and_text_methods_appear(self):
        # [v5] o `for` no nível 6, os métodos de texto no nível 7.
        texts = [text.lower() for text in card_texts(4)]
        self.assertTrue(
            any("nível 6" in text and "nível 7" in text for text in texts),
            "nenhum cartão do nível 4 contém 'nível 6' e 'nível 7'",
        )

    def test_lic01_that_level_four_card_also_points_to_boss_ten(self):
        # [v5] "tudo junto no boss 10".
        texts = [text.lower() for text in card_texts(4)]
        self.assertTrue(
            any("nível 6" in text and "nível 7" in text and re.search(r"(?<![0-9])10(?![0-9])", text)
                for text in texts),
            "o cartão do nível 4 que fala dos níveis 6 e 7 não refere o boss 10",
        )

    def test_cod05_level_four_code_exercises_have_at_least_one_hint(self):
        codes = [ex for ex in level(4).exercises if ex.type == "code"]
        self.assertGreaterEqual(len(codes), 1)
        for ex in codes:
            with self.subTest(function=ex.function):
                self.assertGreaterEqual(len(ex.hints), 1)

    def test_lic06_level_four_links_include_the_official_python_tutorial(self):
        urls = [link.url for link in level(4).links]
        self.assertTrue(any(url.startswith(TUTORIAL_URL) for url in urls), urls)

    def test_lic01_a_level_four_card_explains_the_code_exercise_keys(self):
        # Um cartão explica o ciclo dos exercícios de código: o ficheiro, F4, F5, o relatório.
        self.assertTrue(
            any("F4" in text and "F5" in text for text in card_texts(4)),
            "nenhum cartão do nível 4 contém F4 e F5",
        )

    # Nível 6: count_ones ([v5], o primeiro exercício com um ciclo for)

    def test_cod02_level_six_has_exactly_one_code_exercise_and_it_is_count_ones(self):
        codes = [ex.function for ex in level(6).exercises if ex.type == "code"]
        self.assertEqual(codes, ["count_ones"])

    def test_cod02_count_ones_has_at_most_six_checks(self):
        ex = self.code_exercise(6, "count_ones")
        self.assertGreaterEqual(len(ex.checks), 1)
        self.assertLessEqual(len(ex.checks), 6)

    def test_cod05_count_ones_has_at_least_two_hints(self):
        self.assertGreaterEqual(len(self.code_exercise(6, "count_ones").hints), 2)

    def test_cod05_a_count_ones_hint_names_the_for_loop(self):
        hints = self.code_exercise(6, "count_ones").hints
        self.assertTrue(any(FOR_WORD.search(hint) for hint in hints), hints)

    def test_cod02_count_ones_has_the_mandatory_checks(self):
        ex = self.code_exercise(6, "count_ones")
        for argument, wanted in COUNT_ONES_REQUIRED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(type(value), int)
                    self.assertEqual(value, wanted)

    def test_cod02_every_count_ones_check_has_a_single_text_argument(self):
        for check in self.code_exercise(6, "count_ones").checks:
            with self.subTest(check=check.name):
                self.assertEqual(len(check.args), 1)
                self.assertIsInstance(check.args[0], str)

    # Nível 7: is_hex_text ([v5], validação carácter a carácter antes do boss 10)

    def test_cod02_level_seven_has_only_the_is_hex_text_code_exercise(self):
        # [v6] o byte_to_hex passou para o nível 9; o is_hex_text é o único code do nível 7.
        codes = [ex.function for ex in level(7).exercises if ex.type == "code"]
        self.assertEqual(codes, ["is_hex_text"])

    def test_cod02_is_hex_text_has_at_most_eight_checks(self):
        ex = self.code_exercise(7, "is_hex_text")
        self.assertGreaterEqual(len(ex.checks), 1)
        self.assertLessEqual(len(ex.checks), 8)

    def test_cod05_is_hex_text_has_at_least_two_hints(self):
        self.assertGreaterEqual(len(self.code_exercise(7, "is_hex_text").hints), 2)

    def test_cod05_an_is_hex_text_hint_names_lower(self):
        hints = self.code_exercise(7, "is_hex_text").hints
        self.assertTrue(any("lower" in hint for hint in hints), hints)

    def test_cod02_is_hex_text_has_the_mandatory_checks(self):
        ex = self.code_exercise(7, "is_hex_text")
        for argument, wanted in IS_HEX_TEXT_REQUIRED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, wanted)

    def test_lic02_level_seven_has_four_to_six_exercises(self):
        # [v6] o limite era 7 (bloco v5); passa a 6, com o mínimo geral de 4.
        count = len(level(7).exercises)
        self.assertGreaterEqual(count, 4)
        self.assertLessEqual(count, 6)

    def test_lic05_level_seven_reference_no_longer_has_the_integer_division_line(self):
        # [v6] sai do nível 7 a linha do reference sobre //, % e format (vai para o nível 9).
        # "://" de um url não conta.
        self.assertNotRegex(level(7).reference, r"(?<!:)//")

    # Nível 9: byte_to_hex ([v6], vem do nível 7)

    def test_cod02_level_nine_has_byte_to_hex(self):
        self.code_exercise(9, "byte_to_hex")

    def test_cod02_byte_to_hex_is_the_last_exercise_of_level_nine(self):
        exercises = level(9).exercises
        self.assertGreaterEqual(len(exercises), 1)
        last = exercises[-1]
        self.assertEqual((last.type, last.function), ("code", "byte_to_hex"))

    def test_cod02_byte_to_hex_has_the_basic_checks(self):
        # Secção 10.2: "casos como 0, 10, 16, 171 e 255", com dois dígitos minúsculos.
        ex = self.code_exercise(9, "byte_to_hex")
        for argument, wanted in BYTE_TO_HEX_BASIC:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, wanted)

    def test_cod02_byte_to_hex_checks_exercise_every_hexadecimal_digit(self):
        ex = self.code_exercise(9, "byte_to_hex")
        for argument, wanted in BYTE_TO_HEX_REQUIRED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertEqual(value, wanted)

    def test_cod02_byte_to_hex_has_the_v5_checks(self):
        ex = self.code_exercise(9, "byte_to_hex")
        for argument, wanted in BYTE_TO_HEX_REQUIRED_V5:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, wanted)

    def test_cod05_byte_to_hex_has_at_least_two_hints(self):
        self.assertGreaterEqual(len(self.code_exercise(9, "byte_to_hex").hints), 2)

    def test_cod05_no_byte_to_hex_hint_contains_a_function_definition(self):
        # [v6] "nenhuma [pista] com a solução": uma pista não traz a função escrita.
        for number, hint in enumerate(self.code_exercise(9, "byte_to_hex").hints, start=1):
            with self.subTest(hint=number):
                self.assertNotIn("def byte_to_hex", hint)

    # [v6r] O enunciado do byte_to_hex é autónomo: uma lição retomada salta os cartões.

    def test_cod01_byte_to_hex_prompt_has_integer_division_and_remainder(self):
        prompt = self.code_exercise(9, "byte_to_hex").prompt
        for fragment in ("//", "%"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, prompt)

    def test_cod01_byte_to_hex_prompt_has_an_indexing_example(self):
        self.assertIn("[", self.code_exercise(9, "byte_to_hex").prompt)

    def test_cod01_byte_to_hex_prompt_does_not_refer_to_the_cards(self):
        # "cartão" e "cartões", com ou sem maiúscula.
        prompt = self.code_exercise(9, "byte_to_hex").prompt
        self.assertNotRegex(prompt.lower(), r"cart(ão|ões)")

    def test_cod01_byte_to_hex_prompt_does_not_contain_the_solution(self):
        # "hex(" é a função embutida: o "hex(" dentro de "byte_to_hex(" não conta.
        prompt = self.code_exercise(9, "byte_to_hex").prompt
        for fragment in ("def byte_to_hex", "format("):
            with self.subTest(fragment=fragment):
                self.assertNotIn(fragment, prompt)
        self.assertNotRegex(prompt, r"(?<![\w])hex\(")

    def test_cod02_level_seven_texts_never_mention_byte_to_hex(self):
        # [v6] o byte_to_hex sai do nível 7: cartões, enunciados, explicações, pistas, reference.
        for origin, text in player_texts(level(7)):
            with self.subTest(origin=origin):
                self.assertNotIn("byte_to_hex", text)

    def test_cod02_no_other_level_has_byte_to_hex(self):
        found = [lv.number for lv, _position, ex in exercises_of("code") if ex.function == "byte_to_hex"]
        self.assertEqual(found, [9])

    # Nível 10: normalise_mac

    def test_cod02_level_ten_has_normalise_mac(self):
        self.code_exercise(10, "normalise_mac")

    def test_cod02_normalise_mac_checks_reject_each_mandatory_argument(self):
        ex = self.code_exercise(10, "normalise_mac")
        for argument in MAC_REJECTED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, "")

    def test_cod02_normalise_mac_checks_reject_each_v5_argument(self):
        ex = self.code_exercise(10, "normalise_mac")
        for argument in MAC_REJECTED_V5:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, "")

    def test_cod05_normalise_mac_first_hint_names_no_method(self):
        ex = self.code_exercise(10, "normalise_mac")
        self.assertGreaterEqual(len(ex.hints), 1, "normalise_mac não tem pistas")
        for method in MAC_METHODS:
            with self.subTest(method=method):
                self.assertNotIn(method, ex.hints[0])

    def test_cod05_normalise_mac_first_hint_is_a_question(self):
        ex = self.code_exercise(10, "normalise_mac")
        self.assertGreaterEqual(len(ex.hints), 1, "normalise_mac não tem pistas")
        self.assertIn("?", ex.hints[0])

    # Nível 13: is_valid_ipv4

    def test_cod02_level_thirteen_has_is_valid_ipv4(self):
        self.code_exercise(13, "is_valid_ipv4")

    def test_cod02_is_valid_ipv4_checks_reject_each_mandatory_argument(self):
        ex = self.code_exercise(13, "is_valid_ipv4")
        for argument in IPV4_REJECTED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, False)

    def test_cod01_is_valid_ipv4_prompt_has_at_most_120_words(self):
        # [v6] o enunciado é encurtado.
        prompt = self.code_exercise(13, "is_valid_ipv4").prompt
        self.assertLessEqual(len(prompt.split()), MAX_IPV4_PROMPT_WORDS)

    def test_cod01_is_valid_ipv4_prompt_has_at_most_four_example_calls(self):
        # [v6] a apresentação da função e até 4 exemplos: de 1 a 5 vezes "is_valid_ipv4(".
        count = self.code_exercise(13, "is_valid_ipv4").prompt.count("is_valid_ipv4(")
        self.assertGreaterEqual(count, 1)
        self.assertLessEqual(count, MAX_IPV4_PROMPT_CALLS)

    def test_cod01_is_valid_ipv4_prompt_says_the_tests_only_use_ascii_digits(self):
        self.assertIn("ASCII", self.code_exercise(13, "is_valid_ipv4").prompt)

    def test_cod01_is_valid_ipv4_prompt_states_the_range_up_to_255(self):
        prompt = self.code_exercise(13, "is_valid_ipv4").prompt
        self.assertRegex(prompt, r"(?<![0-9])255(?![0-9])")

    def test_cod01_is_valid_ipv4_prompt_says_invalid_text_gives_false(self):
        self.assertIn("False", self.code_exercise(13, "is_valid_ipv4").prompt)

    def test_cod01_is_valid_ipv4_prompt_says_leading_zeros_are_not_tested(self):
        # [v6r] "01.2.3.4" é aceite pela regra lida à letra e recusado por programas rigorosos.
        self.assertIn("zeros à esquerda", self.code_exercise(13, "is_valid_ipv4").prompt)

    def test_cod01_is_valid_ipv4_prompt_states_the_four_parts(self):
        # [v6r] a regra completa: quatro partes separadas por pontos.
        self.assertIn("quatro", self.code_exercise(13, "is_valid_ipv4").prompt.lower())

    # Nível 5: o boss de zona não pede hexadecimal (secção 10.2, mantido no bloco v6)

    def test_bos01_level_five_code_exercises_do_not_ask_for_hexadecimal(self):
        codes = [ex for ex in level(5).exercises if ex.type == "code"]
        self.assertGreaterEqual(len(codes), 1)
        for ex in codes:
            with self.subTest(function=ex.function):
                self.assertNotIn(ex.function, ("byte_to_hex", "is_hex_text", "normalise_mac"))
                self.assertNotIn("hexadecimal", ex.prompt.lower())

    def test_cod02_is_valid_ipv4_checks_reject_each_v5_argument(self):
        ex = self.code_exercise(13, "is_valid_ipv4")
        for argument in IPV4_REJECTED_V5:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, False)


class TestWorld1LessonContent(unittest.TestCase):
    """[v4] Secção 10.3: lições e missões concretas."""

    def short_accepting(self, number: int, answer: str) -> list:
        """Exercícios `short` de um nível cuja lista de respostas aceites inclui `answer`."""
        wanted = grading.normalise(answer)
        found = [
            ex for ex in level(number).exercises
            if ex.type == "short" and wanted in {grading.normalise(a) for a in ex.answers}
        ]
        self.assertGreaterEqual(
            len(found), 1, f"o nível {number} devia ter um exercício short cujas respostas incluem {answer!r}"
        )
        return found

    def assert_some_short_accepts(self, number: int, answer: str, variants: tuple) -> None:
        """Um dos `short` que aceitam `answer` aceita também cada variante (com grading.grade)."""
        candidates = self.short_accepting(number, answer)
        refused = {
            ex.prompt: [variant for variant in variants if grading.grade(ex, variant) is not True]
            for ex in candidates
        }
        self.assertTrue(
            any(not missing for missing in refused.values()),
            f"respostas ainda não aceites, por enunciado: {refused}",
        )

    def network_mission(self):
        """A única missão com patterns do nível 14 cujo enunciado contém ipconfig."""
        missions = [
            ex for ex in level(14).exercises
            if ex.type == "mission" and ex.patterns and "ipconfig" in ex.prompt
        ]
        self.assertEqual(len(missions), 1, "o nível 14 devia ter exatamente uma missão com patterns e ipconfig")
        return missions[0]

    def mfa_exercise(self):
        found = [
            ex for ex in level(12).exercises
            if ex.type == "short" and grading.normalise("MFA") in {grading.normalise(a) for a in ex.answers}
        ]
        self.assertEqual(len(found), 1, "o nível 12 devia ter um exercício short cujas respostas incluem MFA")
        return found[0]

    # Nível 6

    def test_lic03_level_six_kib_exercise_accepts_other_ways_of_writing_1024(self):
        # [v5] "1 024", "1 024 bytes" e "1.024".
        self.assert_some_short_accepts(6, "1024", KIB_VARIANTS)

    def test_lic03_level_six_kib_exercise_still_rejects_other_numbers(self):
        # Controlo: as variantes novas não vêm de aceitar qualquer coisa.
        for ex in self.short_accepting(6, "1024"):
            for wrong in ("1000", "1 000", "1.000", "1025", "10 24 kg", ""):
                with self.subTest(prompt=ex.prompt, answer=wrong):
                    self.assertIs(grading.grade(ex, wrong), False)

    # Nível 7

    def test_lic03_level_seven_has_a_short_exercise_from_eight_bits_to_hexadecimal(self):
        found = []
        for ex in level(7).exercises:
            if ex.type != "short":
                continue
            accepted = {grading.normalise(answer) for answer in ex.answers}
            for match in EIGHT_BITS.finditer(ex.prompt):
                value = int(match.group().replace(" ", ""), 2)
                if grading.normalise(f"{value:02x}") in accepted:
                    found.append(ex.prompt)
        self.assertGreaterEqual(
            len(found), 1,
            "nenhum exercício short do nível 7 tem 8 bits no enunciado e o valor em hexadecimal nas respostas",
        )

    # Níveis 8, 9 e 11

    def test_lic01_a_level_eight_nine_or_eleven_card_says_where_the_system_logs_are(self):
        self.assertTrue(
            any("journalctl" in text and "Visualizador de Eventos" in text for text in card_texts(8, 9, 11)),
            "nenhum cartão dos níveis 8, 9 e 11 contém journalctl e Visualizador de Eventos",
        )

    # Nível 9

    def test_lic05_level_nine_reference_uses_top_o_cpu_on_macos(self):
        # [v5] o `top` do macOS ordena por pid; [v6] a regra passa a valer para o reference.
        self.assertIn("top -o cpu", level(9).reference)

    def test_lic05_level_nine_reference_has_integer_division_and_remainder(self):
        # [v6] a linha de Python que saiu do nível 7.
        reference = level(9).reference
        for fragment in ("//", "%"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, reference)

    def test_lic01_level_nine_has_three_or_four_cards(self):
        # [v6] ganha um cartão: fica com 3, no máximo 4.
        count = len(level(9).cards)
        self.assertGreaterEqual(count, 3)
        self.assertLessEqual(count, 4)

    def test_lic01_a_level_nine_card_teaches_integer_division_and_remainder_by_16(self):
        # [v6] o cartão que ensina o que o byte_to_hex pede contém //, % e 16.
        texts = card_texts(9)
        self.assertTrue(
            any("//" in text and "%" in text and re.search(r"(?<![0-9])16(?![0-9])", text) for text in texts),
            "nenhum cartão do nível 9 contém //, % e 16",
        )

    def test_lic02_level_nine_has_five_to_eight_exercises(self):
        count = len(level(9).exercises)
        self.assertGreaterEqual(count, 5)
        self.assertLessEqual(count, 8)

    def test_lic02_level_nine_has_exactly_one_pattern_mission_and_one_code(self):
        # [v6] exatamente 2 práticos: a missão com patterns e o code byte_to_hex.
        practical = [ex for ex in level(9).exercises if ex.type in ("code", "mission")]
        kinds = sorted(
            "mission-patterns" if ex.type == "mission" and ex.patterns else ex.type for ex in practical
        )
        self.assertEqual(kinds, ["code", "mission-patterns"])

    def test_mis01_level_nine_has_no_confirm_mission(self):
        # [v6] a missão de confirmação (ver o processo com mais CPU) sai.
        confirms = [ex for ex in level(9).exercises if ex.type == "mission" and ex.confirm]
        self.assertEqual(confirms, [])

    # Nível 11

    def test_lic01_level_eleven_df_card_says_macos_shows_gi_and_mi(self):
        # [v5] o cartão do `df -h` diz que no macOS as unidades aparecem como Gi, Mi.
        cards = [text for text in card_texts(11) if "df -h" in text]
        self.assertGreaterEqual(len(cards), 1, "nenhum cartão do nível 11 contém df -h")
        self.assertTrue(
            any(GI_UNIT.search(text) and MI_UNIT.search(text) and "macOS" in text for text in cards),
            "o cartão do df -h não diz que no macOS as unidades aparecem como Gi, Mi",
        )

    def test_lic01_some_level_eleven_card_contains_gi(self):
        self.assertTrue(any("Gi" in text for text in card_texts(11)), "nenhum cartão do nível 11 contém Gi")

    # Nível 12

    def test_lic01_level_twelve_no_longer_says_teams_is_sold_separately(self):
        # [v5] sai a frase sobre a venda do Teams à parte. As outras frases ficam
        # (por exemplo a que diz que o conjunto da Google se vende como Google Workspace).
        for origin, text in player_texts(level(12)):
            for sentence in re.split(r"[.!?\n]", text.lower()):
                if "teams" not in sentence:
                    continue
                with self.subTest(origin=origin, sentence=sentence.strip()):
                    self.assertNotIn("vend", sentence)
                    self.assertNotIn("à parte", sentence)

    def test_lic03_level_twelve_mfa_exercise_accepts_the_other_names(self):
        accepted = {grading.normalise(answer) for answer in self.mfa_exercise().answers}
        for variant in MFA_VARIANTS:
            with self.subTest(variant=variant):
                self.assertIn(grading.normalise(variant), accepted)

    def test_lic03_level_twelve_mfa_exercise_is_graded_right_for_each_name(self):
        ex = self.mfa_exercise()
        for variant in MFA_VARIANTS:
            with self.subTest(variant=variant):
                self.assertIs(grading.grade(ex, variant), True)

    def test_lic03_level_twelve_mfa_prompt_does_not_say_sigla(self):
        self.assertNotIn("sigla", self.mfa_exercise().prompt.lower())

    # Nível 13

    def test_lic03_level_thirteen_nat_exercise_accepts_the_portuguese_name(self):
        # [v5] "tradução de endereços de rede" e "tradução de endereços".
        self.assert_some_short_accepts(13, "NAT", NAT_VARIANTS)

    def test_lic03_level_thirteen_nat_exercise_still_rejects_other_answers(self):
        for ex in self.short_accepting(13, "NAT"):
            for wrong in ("DNS", "tradução", "tradução de nomes", ""):
                with self.subTest(prompt=ex.prompt, answer=wrong):
                    self.assertIs(grading.grade(ex, wrong), False)

    # Nível 14

    def test_lic01_level_fourteen_has_a_card_about_the_network_configuration(self):
        texts = [text.lower() for text in card_texts(14)]
        self.assertTrue(
            any("gateway" in text and "dns" in text and "ip" in text for text in texts),
            "nenhum cartão do nível 14 fala de endereço IP, default gateway e DNS",
        )

    def test_lic01_a_level_fourteen_card_has_ping_and_nslookup(self):
        self.assertTrue(
            any("ping" in text and "nslookup" in text for text in card_texts(14)),
            "nenhum cartão do nível 14 contém ping e nslookup",
        )

    def test_lic01_the_level_fourteen_ping_and_nslookup_card_has_a_public_ip_test(self):
        # [v5] três testes: ping ao default gateway, ping a um IP público, nslookup.
        self.assertTrue(
            any("ping" in text and "nslookup" in text and PUBLIC_IP in text for text in card_texts(14)),
            "o cartão do nível 14 com ping e nslookup não contém 1.1.1.1",
        )

    def test_lic05_level_fourteen_reference_has_the_public_ip_test(self):
        self.assertIn(PUBLIC_IP, level(14).reference)

    def test_lic05_level_fourteen_reference_has_the_three_diagnostic_tests(self):
        # [v5] "três testes, no cartão e no reference".
        reference = level(14).reference
        for fragment in ("ping", PUBLIC_IP, "nslookup"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, reference)

    def test_lic03_level_fourteen_nslookup_exercise_accepts_the_other_dns_tools(self):
        # [v5] "dig", "host" e "Resolve-DnsName".
        self.assert_some_short_accepts(14, "nslookup", DNS_TOOL_VARIANTS)

    def test_lic03_level_fourteen_nslookup_exercise_still_rejects_other_commands(self):
        for ex in self.short_accepting(14, "nslookup"):
            for wrong in ("ping", "ipconfig", "traceroute", ""):
                with self.subTest(prompt=ex.prompt, answer=wrong):
                    self.assertIs(grading.grade(ex, wrong), False)

    def test_mis01_level_fourteen_has_exactly_one_network_mission(self):
        self.network_mission()

    def test_mis01_network_mission_prompt_mentions_wsl(self):
        self.assertIn("WSL", self.network_mission().prompt)

    def test_mis01_network_mission_prompt_has_at_most_90_words(self):
        self.assertLessEqual(len(self.network_mission().prompt.split()), MAX_NETWORK_PROMPT_WORDS)

    def test_mis02_network_mission_rejects_what_the_prompt_forbids(self):
        ex = self.network_mission()
        for text in NETWORK_REJECTED:
            with self.subTest(text=text):
                self.assertIs(grading.grade(ex, text), False)

    def test_mis02_network_mission_accepts_real_command_output(self):
        ex = self.network_mission()
        for text in NETWORK_ACCEPTED:
            with self.subTest(text=text):
                self.assertIs(grading.grade(ex, text), True)


class TestWorld1Bosses(unittest.TestCase):
    def test_bos01_zone_bosses_have_eight_to_twelve_exercises(self):
        for number in (5, 10):
            with self.subTest(number=number):
                count = len(level(number).exercises)
                self.assertGreaterEqual(count, 8)
                self.assertLessEqual(count, 12)

    def test_bos01_zone_bosses_have_a_code_exercise(self):
        for number in (5, 10):
            with self.subTest(number=number):
                self.assertIn("code", [ex.type for ex in level(number).exercises])

    def test_zone_bosses_have_tool_and_flag(self):
        for number in (5, 10):
            with self.subTest(number=number):
                boss = level(number).boss
                self.assertIsNotNone(boss)
                self.assertTrue(boss.tool.strip())
                self.assertRegex(boss.flag, r"\AFLAG\{[A-Za-z0-9_-]+\}\Z")

    def test_zone_boss_flags_are_different(self):
        flags = [level(number).boss.flag for number in (5, 10)]
        self.assertEqual(len(set(flags)), 2, flags)

    def test_bos02_world_boss_has_statement_criteria_lab_node_and_title(self):
        boss = level(LAST).boss
        self.assertIsNotNone(boss)
        self.assertTrue(boss.statement.strip())
        self.assertGreaterEqual(len(boss.criteria), 1)
        for criterion in boss.criteria:
            self.assertTrue(criterion.strip())
        self.assertTrue(boss.lab_node.strip())
        self.assertTrue(boss.title.strip())

    def test_world_boss_has_no_exercises(self):
        self.assertEqual(level(LAST).exercises, ())

    def test_bos02_world_boss_statement_gives_the_starting_points(self):
        statement = level(LAST).boss.statement
        for fragment in WORLD_BOSS_FRAGMENTS:
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, statement)

    def test_bos02_world_boss_statement_says_how_to_read_the_disk_encryption_result(self):
        # [v5] como ler o resultado da cifra do disco em cada sistema.
        self.assertIn("crypto_LUKS", level(LAST).boss.statement)

    def test_lessons_have_no_boss(self):
        for lv in world1():
            if lv.kind == "lesson":
                with self.subTest(level=lv.id):
                    self.assertIsNone(lv.boss)


class TestWorld1MissionHints(unittest.TestCase):
    """[v4] Secção 10.1: nem as pistas nem o enunciado trazem um texto que a missão aceite."""

    def test_mis02_no_hint_of_a_pattern_mission_is_accepted_as_an_answer(self):
        missions = exercises_of("mission", with_patterns=True)
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            for number, hint in enumerate(ex.hints, start=1):
                with self.subTest(level=lv.id, exercise=position, hint=number):
                    self.assertIs(grading.grade(ex, hint), False)

    def test_mis02_no_prompt_of_a_pattern_mission_is_accepted_as_an_answer(self):
        missions = exercises_of("mission", with_patterns=True)
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            with self.subTest(level=lv.id, exercise=position):
                self.assertIs(grading.grade(ex, ex.prompt), False)


class TestWorld1Missions(unittest.TestCase):
    def test_mis03_every_mission_has_a_target(self):
        missions = exercises_of("mission")
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            with self.subTest(level=lv.id, exercise=position):
                self.assertTrue(ex.target.strip())

    def test_mis02_every_mission_has_patterns_or_confirm_but_not_both(self):
        for lv, position, ex in exercises_of("mission"):
            with self.subTest(level=lv.id, exercise=position):
                self.assertNotEqual(bool(ex.patterns), ex.confirm)

    def test_mis01_missions_that_run_python_name_the_three_commands_in_the_prompt(self):
        # [v2] o próprio enunciado (não só uma pista) diz python3, python ou py.
        for lv, position, ex in exercises_of("mission"):
            if "python" not in ex.prompt.lower():
                continue
            for name, command in (("python3", PYTHON3_COMMAND), ("python", PYTHON_COMMAND), ("py", PY_COMMAND)):
                with self.subTest(level=lv.id, exercise=position, command=name):
                    self.assertRegex(ex.prompt, command)

    def test_mis01_python3_command_lines_in_mission_prompts_fit_in_64_characters(self):
        # Secção 10.1: cada linha do enunciado que começa (ignorando espaços) por
        # "python3 " tem no máximo 64 caracteres, contando os espaços iniciais.
        for lv, position, ex in exercises_of("mission"):
            for number, line in enumerate(ex.prompt.splitlines(), start=1):
                if not line.lstrip().startswith("python3 "):
                    continue
                with self.subTest(level=lv.id, exercise=position, line=number):
                    self.assertLessEqual(len(line), MAX_PYTHON3_LINE)

    def test_every_pattern_mission_has_a_sample_file(self):
        missions = exercises_of("mission", with_patterns=True)
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, _ex in missions:
            with self.subTest(level=lv.id, exercise=position):
                self.assertTrue(solution_path(lv, position, ".txt").is_file())

    def test_mis02_sample_text_is_accepted(self):
        missions = exercises_of("mission", with_patterns=True)
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            with self.subTest(level=lv.id, exercise=position):
                sample = solution_path(lv, position, ".txt").read_text(encoding="utf-8")
                self.assertTrue(sample.strip())
                self.assertIs(grading.grade(ex, sample), True)

    def test_mis02_empty_text_is_rejected(self):
        missions = exercises_of("mission", with_patterns=True)
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            with self.subTest(level=lv.id, exercise=position):
                self.assertIs(grading.grade(ex, ""), False)
                self.assertIs(grading.grade(ex, "  \n "), False)


class TestWorld1Code(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def code_exercises(self) -> list:
        found = exercises_of("code")
        # [v4] Níveis 4, 5, 7, 10 e 13 têm de ter pelo menos um cada ([v6] e o nível 9). Os dois de [v5]
        # (count_ones e is_hex_text) têm testes próprios; aqui o mínimo não sobe, para a
        # falta deles não impedir estes testes de correrem os exercícios que já existem.
        self.assertGreaterEqual(len(found), 5)
        return found

    def run_copy(self, name: str, source: str, ex):
        """Corre os checks sobre uma cópia temporária, fora do repositório."""
        runner = importlib.import_module("cyberjogo.runner")
        path = self.root / name
        path.write_text(source, encoding="utf-8")
        return runner.run_checks(path, ex)

    def test_every_code_exercise_has_a_solution_file(self):
        for lv, position, _ex in self.code_exercises():
            with self.subTest(level=lv.id, exercise=position):
                self.assertTrue(solution_path(lv, position, ".py").is_file())

    def test_cod02_reference_solutions_pass_all_checks(self):
        for lv, position, ex in self.code_exercises():
            with self.subTest(level=lv.id, exercise=position):
                source = solution_path(lv, position, ".py").read_text(encoding="utf-8")
                report = self.run_copy(f"{lv.id}-ex{position:02d}-solucao.py", source, ex)
                self.assertEqual(report.status, "passed", report)
                self.assertEqual(len(report.results), len(ex.checks))
                self.assertTrue(all(result.passed for result in report.results))

    def test_cod05_starter_alone_does_not_pass(self):
        for lv, position, ex in self.code_exercises():
            with self.subTest(level=lv.id, exercise=position):
                report = self.run_copy(f"{lv.id}-ex{position:02d}-starter.py", ex.starter, ex)
                self.assertIs(report.passed, False)
                self.assertNotEqual(report.status, "passed")

    def test_code_exercises_have_checks_and_a_starter_with_the_function(self):
        for lv, position, ex in self.code_exercises():
            with self.subTest(level=lv.id, exercise=position):
                self.assertGreaterEqual(len(ex.checks), 1)
                self.assertIn(f"def {ex.function}(", ex.starter)

    @unittest.skipUnless(hasattr(sys, "stdlib_module_names"), "precisa de Python 3.10 ou mais recente")
    def test_cod04_starters_and_solutions_only_import_the_standard_library(self):
        for lv, position, ex in self.code_exercises():
            with self.subTest(level=lv.id, exercise=position):
                sources = [ex.starter, solution_path(lv, position, ".py").read_text(encoding="utf-8")]
                for source in sources:
                    self.assertLessEqual(imported_modules(source), set(sys.stdlib_module_names))


class TestWorld1Text(unittest.TestCase):
    def test_no_em_dash_in_player_facing_text(self):
        for lv in world1():
            for origin, text in player_texts(lv):
                with self.subTest(level=lv.id, origin=origin):
                    self.assertNotIn(EM_DASH, text)


class TestWorld1OldLayoutSessions(unittest.TestCase):
    """[v6] Estado guardado: uma sessão a meio dos níveis 7 ou 9 gravada com a disposição
    anterior é tratada pelas regras da secção 6.3 (índices fora do nível invalidam a sessão)."""

    NOW = datetime(2026, 12, 1, 10, 0, 0)

    def state_with_session(self, lv, queue: list, missed: list) -> tuple:
        state = progress.new_state(self.NOW)
        session = {"level_id": lv.id, "queue": queue, "missed": missed, "saved_at": self.NOW.isoformat()}
        state["session"] = session
        return state, copy.deepcopy(session)

    def test_prg05_level_seven_session_with_its_last_index_is_still_usable(self):
        # Controlo: com um índice dentro do nível, a sessão é devolvida.
        lv = level(7)
        last = len(lv.exercises) - 1
        state, session = self.state_with_session(lv, [last], [last])
        self.assertEqual(progress.get_session(state, lv), session)

    def test_prg05_level_seven_session_in_queue_with_index_six_is_discarded(self):
        # [v6] o nível 7 tem no máximo 6 exercícios: o índice 6 (base 0) fica fora.
        lv = level(7)
        state, session = self.state_with_session(lv, [6], [])
        self.assertIsNone(progress.get_session(state, lv))
        self.assertEqual(state["session"], session, "get_session não altera o estado")

    def test_prg05_level_seven_session_in_missed_with_index_six_is_discarded(self):
        lv = level(7)
        state, _session = self.state_with_session(lv, [0], [0, 6])
        self.assertIsNone(progress.get_session(state, lv))

    def test_prg05_level_nine_session_with_its_last_index_is_still_usable(self):
        lv = level(9)
        last = len(lv.exercises) - 1
        state, session = self.state_with_session(lv, [last], [])
        self.assertEqual(progress.get_session(state, lv), session)

    def test_prg05_level_nine_session_with_an_index_past_the_end_is_discarded(self):
        lv = level(9)
        state, session = self.state_with_session(lv, [len(lv.exercises)], [])
        self.assertIsNone(progress.get_session(state, lv))
        self.assertEqual(state["session"], session, "get_session não altera o estado")


if __name__ == "__main__":
    unittest.main()
