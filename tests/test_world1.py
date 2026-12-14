"""Testes do conteúdo real do Mundo 1 (especificação da fase 2, secções 10 e 2.4, com [v2] e [v3]).

Leem a pasta `conteudo` do repositório, sem lhe tocar: as soluções de referência
são copiadas para uma pasta temporária antes de correrem.
"""

import ast
import functools
import importlib
import re
import sys
import tempfile
import unittest
from pathlib import Path

from cyberjogo import content, grading

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
WORLD_DIR = REAL_CONTENT / "mundo-01"
SOLUTIONS = WORLD_DIR / "solucoes"
EM_DASH = "—"
PHASE1_TYPES = {"choice", "truefalse", "short", "order"}

# [v2] Secção 10: expressões com que uma opção se refere à posição de outra.
POSITION_WORDS = ("anteriores", "acima", "todas as", "nenhuma das")

# [v2] Secção 10: argumentos obrigatórios (argumento único) dos checks.
MAC_REJECTED = ("00:1a:2b:3c:4d:5e:6f", "000:1a:2b:3c:4d:5e", "0:01a:2b:3c:4d:5e", "+a:1a:2b:3c:4d:5e", "")
IPV4_REJECTED = ("1.2.3.4.5", " 1.2.3.4", "1_0.2.3.4", "-1.2.3.4", "", "1.2.3.")

# [v3] Secção 10: casos obrigatórios acrescentados na ronda 2.
MAC_REJECTED_V3 = ("00:1a:2b:3c:4d: e", "00:1a:2b:3c:4d:5e\n")
IPV4_REJECTED_V3 = ("1.2.3.4 ", "1.2.3.4\n", "\u0661.2.3.4")  # U+0661: algarismo árabe-índico 1

# [v3] Secção 10: missão do nível 9, textos que os patterns rejeitam e aceitam.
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

# [v3] Secção 10: número binário de 8 bits escrito como dois grupos de 4.
EIGHT_BITS = re.compile(r"[01]{4} ?[01]{4}")

MAX_CARD_WORDS = 130
MAX_PYTHON3_LINE = 64

# Comandos como palavras inteiras: "py" não conta dentro de "python" nem em "ficheiro.py".
PYTHON3_COMMAND = re.compile(r"(?<![\w.])python3(?!\w)")
PYTHON_COMMAND = re.compile(r"(?<![\w.])python(?!\w)")
PY_COMMAND = re.compile(r"(?<![\w.])py(?!\w)")

# Tabela da secção 10: número -> (tipo, tópico do roadmap).
EXPECTED = {
    1: ("lesson", "Computer Hardware Components"),
    2: ("lesson", "Connection Types and their function"),
    3: ("lesson", "Fundamental IT Skills"),  # [v3] era Computer Hardware Components
    4: ("lesson", "Connection Types and their function"),
    5: ("zone_boss", "Fundamental IT Skills"),
    6: ("lesson", "OS-Independent Troubleshooting"),
    7: ("lesson", "OS-Independent Troubleshooting"),
    8: ("lesson", "Understand Basics of Popular Suites"),
    9: ("lesson", "Basics of Computer Networking"),
    10: ("world_boss", "Fundamental IT Skills"),
}

# Exercícios dos níveis 1 e 2 tal como ficaram na fase 1 ("não mudam", secção 10).
PHASE1_EXERCISES = {
    1: [
        ("choice", "Que componente perde o seu conteúdo quando o computador se desliga?"),
        ("truefalse", "O firmware (BIOS/UEFI) só começa a correr depois de o sistema operativo arrancar."),
        ("short", "Como se chama o identificador de 48 bits de uma placa de rede? (duas palavras, em inglês)"),
        ("choice", "Um investigador encontra ligado o computador de um suspeito. Porque é que copia a memória antes de o desligar?"),
        ("order", "Põe por ordem os passos do arranque de um computador."),
        ("choice", "Encontras uma pen USB no parque de estacionamento do trabalho. Qual é o maior risco de a ligares ao teu computador?"),
    ],
    2: [
        ("choice", "Qual destas tecnologias tem o menor alcance?"),
        ("truefalse", "Numa rede WiFi sem cifra, quem estiver ao alcance do sinal consegue capturar o tráfego."),
        ("short", "Que tecnologia usa um cartão contactless para pagar? (sigla)"),
        ("choice", "O que é que uma ligação por infravermelhos exige e as outras não?"),
        ("order", "Ordena pelo alcance típico, do menor para o maior."),
        ("choice", "Não estás a usar o Bluetooth do telemóvel. O que reduz mais a superfície de ataque?"),
    ],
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
    for i, ex in enumerate(lv.exercises, start=1):
        spot = f"exercício {i}"
        texts += [(f"{spot} prompt", ex.prompt), (f"{spot} explanation", ex.explanation),
                  (f"{spot} target", ex.target), (f"{spot} starter", ex.starter)]
        for name in ("options", "answers", "items", "hints"):
            texts += [(f"{spot} {name}", value) for value in getattr(ex, name)]
        texts += [(f"{spot} check", check.name) for check in ex.checks]
    if lv.boss is not None:
        boss = lv.boss
        texts += [("boss statement", boss.statement), ("boss lab_node", boss.lab_node),
                  ("boss title", boss.title), ("boss tool", boss.tool), ("boss flag", boss.flag)]
        texts += [("boss criteria", criterion) for criterion in boss.criteria]
    return texts


def imported_modules(source: str) -> set:
    """Nomes de topo dos módulos importados por um ficheiro Python."""
    names = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module.split(".")[0])
    return names


class TestWorld1Structure(unittest.TestCase):
    def test_content_loads_without_error(self):
        self.assertTrue(content.load_levels(REAL_CONTENT))

    def test_has_exactly_ten_levels_numbered_one_to_ten(self):
        self.assertEqual([lv.number for lv in world1()], list(range(1, 11)))

    def test_ids_follow_the_pattern(self):
        self.assertEqual([lv.id for lv in world1()], [f"m01-n{n:03d}" for n in range(1, 11)])

    def test_files_follow_the_naming_pattern(self):
        for number in range(1, 11):
            with self.subTest(number=number):
                self.assertTrue((WORLD_DIR / f"nivel-{number:03d}.toml").is_file())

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


class TestWorld1Lessons(unittest.TestCase):
    def lessons(self) -> list:
        lessons = [lv for lv in world1() if lv.kind == "lesson"]
        self.assertEqual(len(lessons), 8)
        return lessons

    def test_lic01_lessons_have_two_to_four_cards(self):
        # [v2] eram 2 ou 3.
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len(lv.cards), 2)
                self.assertLessEqual(len(lv.cards), 4)

    def test_lic02_lessons_have_four_to_eight_exercises(self):
        for lv in self.lessons():
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len(lv.exercises), 4)
                self.assertLessEqual(len(lv.exercises), 8)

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

    def test_levels_one_and_two_only_use_phase1_exercise_types(self):
        for number in (1, 2):
            with self.subTest(number=number):
                self.assertLessEqual({ex.type for ex in level(number).exercises}, PHASE1_TYPES)

    def test_levels_one_and_two_keep_their_phase1_exercises(self):
        for number, expected in PHASE1_EXERCISES.items():
            with self.subTest(number=number):
                found = [(ex.type, ex.prompt) for ex in level(number).exercises]
                self.assertEqual(found, expected)

    def test_levels_three_and_nine_have_a_code_exercise(self):
        for number in (3, 9):
            with self.subTest(number=number):
                self.assertIn("code", [ex.type for ex in level(number).exercises])

    def test_level_seven_has_a_mission_with_patterns(self):
        missions = [ex for ex in level(7).exercises if ex.type == "mission" and ex.patterns]
        self.assertGreaterEqual(len(missions), 1)

    def test_mis01_level_nine_has_a_mission(self):
        # [v2] missão sobre ver a configuração de rede do próprio computador.
        missions = [ex for ex in level(9).exercises if ex.type == "mission"]
        self.assertGreaterEqual(len(missions), 1)

    def test_lic01_level_nine_has_a_card_about_the_network_configuration(self):
        # [v2] um cartão sobre endereço IP, default gateway e servidores DNS.
        texts = [f"{card.title}\n{card.text}".lower() for card in level(9).cards]
        self.assertTrue(
            any("gateway" in text and "dns" in text and "ip" in text for text in texts),
            "nenhum cartão do nível 9 fala de endereço IP, default gateway e DNS",
        )


class TestWorld1ExerciseRulesV2(unittest.TestCase):
    """[v2] Regras acrescentadas depois da revisão do conteúdo."""

    def test_lic03_no_choice_option_refers_to_the_position_of_another(self):
        choices = exercises_of("choice")
        self.assertGreaterEqual(len(choices), 1)
        for lv, position, ex in choices:
            for option in ex.options:
                for words in POSITION_WORDS:
                    with self.subTest(level=lv.id, exercise=position, option=option, words=words):
                        self.assertNotIn(words, option.lower())

    def test_lic03_truefalse_answers_in_levels_three_to_nine_are_balanced(self):
        answers = [
            ex.answer
            for number in range(3, 10)
            for ex in level(number).exercises
            if ex.type == "truefalse"
        ]
        # [v3] sem exercícios truefalse o teste passava sem verificar nada.
        self.assertGreaterEqual(len(answers), 1, "os níveis 3 a 9 não têm nenhum exercício truefalse")
        true_count = sum(1 for answer in answers if answer is True)
        false_count = sum(1 for answer in answers if answer is False)
        self.assertEqual(true_count + false_count, len(answers))
        summary = f"{true_count} true e {false_count} false em {len(answers)}"
        self.assertGreaterEqual(true_count / len(answers), 0.4, summary)
        self.assertGreaterEqual(false_count / len(answers), 0.4, summary)


class TestWorld1MandatoryChecksV2(unittest.TestCase):
    """[v2] Os checks rejeitam as soluções erradas mais prováveis."""

    def code_exercise(self, number: int, function: str):
        found = [ex for ex in level(number).exercises if ex.type == "code" and ex.function == function]
        self.assertEqual(len(found), 1, f"o nível {number} devia ter um exercício code com a função {function}")
        return found[0]

    def expected_values(self, ex, argument: str) -> list:
        """Valores esperados dos checks cujo único argumento é `argument`."""
        return [check.expected for check in ex.checks if check.args == (argument,)]

    def test_cod02_level_five_has_normalise_mac(self):
        self.code_exercise(5, "normalise_mac")

    def test_cod02_normalise_mac_checks_reject_each_mandatory_argument(self):
        ex = self.code_exercise(5, "normalise_mac")
        for argument in MAC_REJECTED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, "")

    def test_cod02_level_nine_has_is_valid_ipv4(self):
        self.code_exercise(9, "is_valid_ipv4")

    def test_cod02_is_valid_ipv4_checks_reject_each_mandatory_argument(self):
        ex = self.code_exercise(9, "is_valid_ipv4")
        for argument in IPV4_REJECTED:
            with self.subTest(argument=argument):
                expected = self.expected_values(ex, argument)
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, False)


def long_texts(lv) -> list:
    """Textos corridos de um nível, como (origem, texto): cartões, consulta, enunciados,
    pistas, explicações e enunciado do boss."""
    texts = [("reference", lv.reference)]
    texts += [(f"cartão {i}", card.text) for i, card in enumerate(lv.cards, start=1)]
    for i, ex in enumerate(lv.exercises, start=1):
        texts += [(f"exercício {i} prompt", ex.prompt), (f"exercício {i} explanation", ex.explanation)]
        texts += [(f"exercício {i} pista {n}", hint) for n, hint in enumerate(ex.hints, start=1)]
    if lv.boss is not None:
        texts.append(("boss statement", lv.boss.statement))
    return texts


class TestWorld1RulesV3(unittest.TestCase):
    """[v3] Regras acrescentadas depois da revisão da ronda 2 (secção 10)."""

    def code_exercise(self, number: int, function: str):
        found = [ex for ex in level(number).exercises if ex.type == "code" and ex.function == function]
        self.assertEqual(len(found), 1, f"o nível {number} devia ter um exercício code com a função {function}")
        return found[0]

    def network_mission(self):
        """A missão do nível 9 sobre a configuração de rede (a única com patterns, ou a que fala em ipconfig)."""
        missions = [ex for ex in level(9).exercises if ex.type == "mission" and ex.patterns]
        self.assertGreaterEqual(len(missions), 1, "o nível 9 não tem nenhuma missão com patterns")
        if len(missions) > 1:
            missions = [ex for ex in missions if "ipconfig" in ex.prompt]
            self.assertEqual(len(missions), 1, "não se consegue identificar a missão da configuração de rede")
        return missions[0]

    # Cartões

    def test_lic01_every_lesson_card_has_at_most_130_words(self):
        lessons = [lv for lv in world1() if lv.kind == "lesson"]
        self.assertEqual(len(lessons), 8)
        for lv in lessons:
            self.assertGreaterEqual(len(lv.cards), 1)
            for position, card in enumerate(lv.cards, start=1):
                with self.subTest(level=lv.id, card=position, title=card.title):
                    self.assertLessEqual(len(card.text.split()), MAX_CARD_WORDS)

    # Missões

    def test_mis01_python3_lines_in_mission_prompts_have_at_most_64_characters(self):
        missions = exercises_of("mission")
        self.assertGreaterEqual(len(missions), 1)
        for lv, position, ex in missions:
            for line in ex.prompt.splitlines():
                if not line.lstrip(" ").startswith("python3 "):
                    continue
                with self.subTest(level=lv.id, exercise=position, line=line):
                    self.assertLessEqual(len(line), MAX_PYTHON3_LINE)

    # Checks obrigatórios

    def test_cod02_normalise_mac_checks_reject_each_v3_argument(self):
        ex = self.code_exercise(5, "normalise_mac")
        for argument in MAC_REJECTED_V3:
            with self.subTest(argument=argument):
                expected = [check.expected for check in ex.checks if check.args == (argument,)]
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIsInstance(value, str)
                    self.assertEqual(value, "")

    def test_cod02_is_valid_ipv4_checks_reject_each_v3_argument(self):
        ex = self.code_exercise(9, "is_valid_ipv4")
        for argument in IPV4_REJECTED_V3:
            with self.subTest(argument=argument):
                expected = [check.expected for check in ex.checks if check.args == (argument,)]
                self.assertGreaterEqual(len(expected), 1, "falta um check com este argumento")
                for value in expected:
                    self.assertIs(value, False)

    def test_cod05_is_valid_ipv4_has_a_hint_that_names_isdigit(self):
        ex = self.code_exercise(9, "is_valid_ipv4")
        self.assertTrue(any("isdigit" in hint for hint in ex.hints), "nenhuma pista fala em isdigit")

    # Missão do nível 9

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

    def test_mis01_network_mission_prompt_brings_the_commands_and_wsl(self):
        prompt = self.network_mission().prompt
        for fragment in ("WSL", "ipconfig"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, prompt)

    # Nível 3

    def test_lic03_level_three_has_a_short_exercise_from_eight_bits_to_hexadecimal(self):
        found = []
        for ex in level(3).exercises:
            if ex.type != "short":
                continue
            accepted = {grading.normalise(answer) for answer in ex.answers}
            for match in EIGHT_BITS.finditer(ex.prompt):
                value = int(match.group().replace(" ", ""), 2)
                if grading.normalise(f"{value:02x}") in accepted:
                    found.append(ex.prompt)
        self.assertGreaterEqual(
            len(found), 1,
            "nenhum exercício short do nível 3 tem 8 bits no enunciado e o valor em hexadecimal nas respostas",
        )

    # Cobertura de "OS-Independent Troubleshooting"

    def test_lic01_a_level_nine_card_has_ping_and_nslookup(self):
        texts = [f"{card.title}\n{card.text}" for card in level(9).cards]
        self.assertTrue(
            any("ping" in text and "nslookup" in text for text in texts),
            "nenhum cartão do nível 9 contém ping e nslookup",
        )

    def test_lic01_a_level_six_or_seven_card_says_where_the_system_logs_are(self):
        texts = [f"{card.title}\n{card.text}" for number in (6, 7) for card in level(number).cards]
        self.assertTrue(
            any("journalctl" in text and "Visualizador de Eventos" in text for text in texts),
            "nenhum cartão dos níveis 6 e 7 contém journalctl e Visualizador de Eventos",
        )

    # resolvectl

    def test_lic01_every_text_with_resolvectl_also_has_etc_resolv_conf(self):
        for lv in world1():
            for origin, text in long_texts(lv):
                if "resolvectl" not in text:
                    continue
                with self.subTest(level=lv.id, origin=origin):
                    self.assertIn("/etc/resolv.conf", text)

    # truefalse

    def test_lic03_levels_three_to_nine_have_at_least_one_truefalse_exercise(self):
        kinds = [ex.type for number in range(3, 10) for ex in level(number).exercises]
        self.assertIn("truefalse", kinds)


class TestWorld1Bosses(unittest.TestCase):
    def test_bos01_zone_boss_has_eight_to_twelve_exercises(self):
        count = len(level(5).exercises)
        self.assertGreaterEqual(count, 8)
        self.assertLessEqual(count, 12)

    def test_bos01_zone_boss_has_a_code_exercise(self):
        self.assertIn("code", [ex.type for ex in level(5).exercises])

    def test_zone_boss_has_tool_and_flag(self):
        boss = level(5).boss
        self.assertIsNotNone(boss)
        self.assertTrue(boss.tool.strip())
        self.assertRegex(boss.flag, r"\AFLAG\{[A-Za-z0-9_-]+\}\Z")

    def test_flags_are_unique(self):
        flags = [lv.boss.flag for lv in world1() if lv.kind == "zone_boss"]
        self.assertGreaterEqual(len(flags), 1)
        self.assertEqual(len(flags), len(set(flags)))

    def test_bos02_world_boss_has_statement_criteria_lab_node_and_title(self):
        boss = level(10).boss
        self.assertIsNotNone(boss)
        self.assertTrue(boss.statement.strip())
        self.assertGreaterEqual(len(boss.criteria), 1)
        for criterion in boss.criteria:
            self.assertTrue(criterion.strip())
        self.assertTrue(boss.lab_node.strip())
        self.assertTrue(boss.title.strip())

    def test_world_boss_has_no_exercises(self):
        self.assertEqual(level(10).exercises, ())

    def test_bos02_world_boss_statement_gives_the_starting_commands(self):
        # [v2] comandos de partida por sistema e o caso de quem usa WSL2.
        statement = level(10).boss.statement
        for fragment in ("ipconfig", "ip addr", "WSL"):
            with self.subTest(fragment=fragment):
                self.assertIn(fragment, statement)

    def test_lessons_have_no_boss(self):
        for lv in world1():
            if lv.kind == "lesson":
                with self.subTest(level=lv.id):
                    self.assertIsNone(lv.boss)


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
        # Níveis 3, 5 e 9 têm de ter pelo menos um cada.
        self.assertGreaterEqual(len(found), 3)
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


if __name__ == "__main__":
    unittest.main()
