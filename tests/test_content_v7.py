"""Testes de cyberjogo.content para o formato `case` (especificação da fase 2, V7.3).

Cada regra da tabela de V7.3 tem um caso que passa e um que falha, com os limites
de palavras testados na fronteira. Os casos inválidos violam uma só regra de cada
vez. Das mensagens só se verifica o que a especificação fixa: contêm o caminho do
ficheiro e o nome do campo entre plicas; nos limites de palavras também o número
encontrado e o limite.
"""

import copy
import tempfile
import unittest
from pathlib import Path

from cyberjogo import content

WHERE = "pasta-de-teste/nivel-xyz.toml"
REMOVE = object()
STARTER = "def is_even(n):\n    # escreve aqui o teu código\n    pass\n"


def words(n: int, word: str = "palavra") -> str:
    return " ".join([word] * n)


def changed(base: dict, changes: dict) -> dict:
    data = copy.deepcopy(base)
    for key, value in changes.items():
        if value is REMOVE:
            data.pop(key, None)
        else:
            data[key] = value
    return data


def choice_data(**changes) -> dict:
    base = {"type": "choice", "prompt": "Qual?", "options": ["a", "b"], "answer": 0,
            "explanation": "Porque sim."}
    return changed(base, changes)


def truefalse_data(**changes) -> dict:
    base = {"type": "truefalse", "prompt": "Certo?", "answer": True, "explanation": "Sim."}
    return changed(base, changes)


def short_data(**changes) -> dict:
    base = {"type": "short", "prompt": "Nome?", "answers": ["RAM"], "explanation": "RAM."}
    return changed(base, changes)


def order_data(**changes) -> dict:
    base = {"type": "order", "prompt": "Ordena.", "items": ["um", "dois", "três"],
            "explanation": "Por ordem."}
    return changed(base, changes)


def code_data(**changes) -> dict:
    base = {
        "type": "code",
        "prompt": "Implementa is_even(n).",
        "function": "is_even",
        "starter": STARTER,
        "checks": [{"name": "Número par", "args": [4], "expected": True}],
        "explanation": "n % 2 == 0.",
    }
    return changed(base, changes)


def mission_data(**changes) -> dict:
    base = {
        "type": "mission",
        "prompt": "Corre o comando hostname e cola aqui o resultado.",
        "target": "O teu próprio computador",
        "patterns": [r"\S+"],
        "explanation": "O hostname é o nome da máquina.",
    }
    return changed(base, changes)


def shell_data(**changes) -> dict:
    base = {
        "type": "shell",
        "prompt": "Que rede não tem cifra? Escreve o nome (SSID).",
        "explanation": "A rede sem cifra mostra -- em SECURITY.",
        "expect": "answer",
        "answers": ["CafeLivre"],
        "commands": [
            {
                "input": "nmcli -f SSID,SECURITY device wifi list",
                "output": "SSID       SECURITY\nEscritorio WPA2\nCafeLivre  --\n",
            }
        ],
    }
    return changed(base, changes)


def guess_data(**changes) -> dict:
    base = {
        "prompt": "O agente pergunta: desligo-o para o levar?",
        "options": ["Sim, desliga já", "Não, primeiro copia-se a memória"],
        "consequences": ["Ao desligar, o que estava em memória perde-se.",
                         "Certo instinto: a memória só existe ligada."],
        "teach": "A RAM é volátil: perde o conteúdo sem energia. O disco é persistente.",
    }
    return changed(base, changes)


def case_lesson_data(**changes) -> dict:
    base = {
        "id": "m01-n001",
        "world": 1,
        "number": 1,
        "title": "Teste",
        "kind": "lesson",
        "roadmap": "Tópico",
        "reference": "Cartão de consulta.",
        "cards": [{"title": "Cartão", "text": "Texto"}],
        "format": "case",
        "ticket": 1,
        "hook": words(25),
        "minutes": 8,
        "guess": guess_data(),
        "exercises": [choice_data()],
    }
    return changed(base, changes)


def case_boss_data(**changes) -> dict:
    base = {
        "id": "m01-n005",
        "world": 1,
        "number": 5,
        "title": "Auditoria",
        "kind": "zone_boss",
        "roadmap": "Tópico",
        "format": "case",
        "ticket": 5,
        "hook": words(22),
        "minutes": 30,
        "guess": guess_data(),
        "exercises": [choice_data(), code_data()],
        "boss": {"tool": "Conversor", "flag": "FLAG{zona_1}", "emblem": ["#..#", "####"]},
    }
    return changed(base, changes)


def classic_lesson_data(**changes) -> dict:
    base = {
        "id": "m01-n003",
        "world": 1,
        "number": 3,
        "title": "Clássico",
        "kind": "lesson",
        "roadmap": "Tópico",
        "reference": "Cartão de consulta.",
        "cards": [{"title": "Cartão", "text": "Texto"}],
        "exercises": [{"type": "choice", "prompt": "?", "options": ["a", "b"], "answer": 0}],
    }
    return changed(base, changes)


def classic_boss_data(**changes) -> dict:
    base = {
        "id": "m01-n010",
        "world": 1,
        "number": 10,
        "title": "Boss clássico",
        "kind": "zone_boss",
        "roadmap": "Tópico",
        "exercises": [{"type": "truefalse", "prompt": "?", "answer": True}],
        "boss": {"tool": "Ferramenta", "flag": "FLAG{zona_2}"},
    }
    return changed(base, changes)


def world_boss_data(**changes) -> dict:
    base = {
        "id": "m01-n015",
        "world": 1,
        "number": 15,
        "title": "Boss de mundo",
        "kind": "world_boss",
        "roadmap": "Tópico",
        "boss": {
            "statement": "Faz o inventário do teu computador.",
            "criteria": ["Lista o hardware"],
            "lab_node": "Posto de trabalho",
            "title": "Técnico de bancada",
        },
    }
    return changed(base, changes)


def with_exercise(exercise: dict, **changes) -> dict:
    return case_lesson_data(exercises=[exercise], **changes)


def with_guess(**guess_changes) -> dict:
    return case_lesson_data(guess=guess_data(**guess_changes))


def with_diagram(diagram: dict) -> dict:
    return with_exercise(choice_data(diagram=diagram))


class CaseContentTest(unittest.TestCase):
    def check_message(self, message: str, fields, numbers=()) -> None:
        self.assertIn(WHERE, message)
        names = (fields,) if isinstance(fields, str) else tuple(fields)
        if names:
            self.assertTrue(
                any(f"'{name}'" in message for name in names),
                f"a mensagem devia nomear {' ou '.join(names)} entre plicas: {message}",
            )
        for number in numbers:
            self.assertIn(str(number), message)

    def assert_level_error(self, data: dict, fields=(), numbers=()) -> None:
        with self.assertRaises(content.ContentError) as caught:
            content.parse_level(data, WHERE)
        self.check_message(str(caught.exception), fields, numbers)

    def assert_exercise_error(self, data: dict, fields=(), numbers=(), case=True) -> None:
        with self.assertRaises(content.ContentError) as caught:
            content.parse_exercise(data, WHERE, case=case)
        self.check_message(str(caught.exception), fields, numbers)

    def parse(self, data: dict):
        return content.parse_level(data, WHERE)


# --------------------------------------------------------------------------
# API e constantes
# --------------------------------------------------------------------------


class TestWordCount(unittest.TestCase):
    def test_v7_word_count_is_len_of_split(self):
        cases = {
            "": 0,
            "   ": 0,
            "uma": 1,
            "uma duas": 2,
            "  a  b\tc\n d ": 4,
            "desligo-o para o levar?": 4,
            "A RAM é volátil.": 4,
            "a , b .": 4,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(content.word_count(text), expected)


class TestConstants(unittest.TestCase):
    def test_v7_word_limit_constants(self):
        self.assertEqual(content.HOOK_MIN_WORDS, 20)
        self.assertEqual(content.HOOK_MAX_WORDS, 30)
        self.assertEqual(content.TEACH_MAX_WORDS, 45)
        self.assertEqual(content.CASE_PROMPT_MAX_WORDS, 40)


class TestParseExerciseSignature(CaseContentTest):
    def test_v7_case_defaults_to_false(self):
        ex = content.parse_exercise({"type": "choice", "prompt": "?", "options": ["a", "b"], "answer": 0}, WHERE)
        self.assertEqual(ex.type, "choice")

    def test_v7_case_false_rejects_teach(self):
        self.assert_exercise_error(choice_data(teach="Ensina."), "teach", case=False)

    def test_v7_case_false_rejects_shell(self):
        with self.assertRaises(content.ContentError) as caught:
            content.parse_exercise(shell_data(), WHERE)
        self.assertIn(WHERE, str(caught.exception))

    def test_v7_case_true_accepts_teach(self):
        ex = content.parse_exercise(choice_data(teach="Ensina isto."), WHERE, case=True)
        self.assertEqual(ex.teach, "Ensina isto.")

    def test_v7_case_true_requires_explanation(self):
        self.assert_exercise_error(choice_data(explanation=REMOVE), "explanation")

    def test_v7_case_true_accepts_shell(self):
        ex = content.parse_exercise(shell_data(), WHERE, case=True)
        self.assertEqual(ex.type, "shell")


# --------------------------------------------------------------------------
# Formato e campos de topo
# --------------------------------------------------------------------------


class TestFormat(CaseContentTest):
    def test_v7_missing_format_is_classic(self):
        level = self.parse(classic_lesson_data())
        self.assertEqual(level.format, "classic")
        self.assertEqual(level.ticket, 0)
        self.assertEqual(level.hook, "")
        self.assertEqual(level.minutes, 0)
        self.assertEqual(level.teaser, "")
        self.assertIsNone(level.guess)

    def test_v7_explicit_classic(self):
        self.assertEqual(self.parse(classic_lesson_data(format="classic")).format, "classic")

    def test_v7_case_is_parsed(self):
        level = self.parse(case_lesson_data(teaser="Um pedido novo."))
        self.assertEqual(level.format, "case")
        self.assertEqual(level.ticket, 1)
        self.assertEqual(level.hook, words(25))
        self.assertEqual(level.minutes, 8)
        self.assertEqual(level.teaser, "Um pedido novo.")

    def test_v7_case_keeps_the_usual_fields(self):
        level = self.parse(case_lesson_data(links=[{"label": "Doc", "url": "https://example.org"}]))
        self.assertEqual(level.id, "m01-n001")
        self.assertEqual(level.reference, "Cartão de consulta.")
        self.assertEqual(level.cards[0].title, "Cartão")
        self.assertEqual(level.links[0].url, "https://example.org")
        self.assertEqual(len(level.exercises), 1)

    def test_v7_other_format_values_are_errors(self):
        for value in ("Case", "novo", "", 1, True, ["case"]):
            with self.subTest(value=value):
                self.assert_level_error(case_lesson_data(format=value), "format")

    def test_v7_world_boss_cannot_be_case(self):
        data = world_boss_data(format="case", ticket=15, hook=words(25), minutes=30, guess=guess_data())
        self.assert_level_error(data, ("format", "kind"))

    def test_v7_world_boss_classic_is_still_valid(self):
        self.assertEqual(self.parse(world_boss_data()).format, "classic")

    def test_v7_case_zone_boss_is_parsed(self):
        level = self.parse(case_boss_data())
        self.assertEqual(level.format, "case")
        self.assertEqual(level.boss.emblem, ("#..#", "####"))
        self.assertEqual(level.boss.flag, "FLAG{zona_1}")


class TestMinutes(CaseContentTest):
    def test_v7_minutes_optional_in_classic(self):
        self.assertEqual(self.parse(classic_lesson_data()).minutes, 0)

    def test_v7_minutes_bounds_accepted_in_both_formats(self):
        for value in (1, 60):
            with self.subTest(value=value):
                self.assertEqual(self.parse(classic_lesson_data(minutes=value)).minutes, value)
                self.assertEqual(self.parse(case_lesson_data(minutes=value)).minutes, value)

    def test_v7_minutes_out_of_bounds_or_not_int(self):
        for value in (0, 61, -1, "8", 8.0, True):
            with self.subTest(value=value):
                self.assert_level_error(classic_lesson_data(minutes=value), "minutes")
                self.assert_level_error(case_lesson_data(minutes=value), "minutes")

    def test_v7_minutes_required_in_case(self):
        self.assert_level_error(case_lesson_data(minutes=REMOVE), "minutes")


class TestTicket(CaseContentTest):
    def test_v7_valid_tickets(self):
        for value in (1, 2, 999):
            with self.subTest(value=value):
                self.assertEqual(self.parse(case_lesson_data(ticket=value)).ticket, value)

    def test_v7_ticket_required(self):
        self.assert_level_error(case_lesson_data(ticket=REMOVE), "ticket")

    def test_v7_invalid_tickets(self):
        for value in (0, -1, "1", 1.5, True):
            with self.subTest(value=value):
                self.assert_level_error(case_lesson_data(ticket=value), "ticket")


class TestHook(CaseContentTest):
    def test_v7_hook_bounds_accepted(self):
        for n in (20, 30):
            with self.subTest(words=n):
                self.assertEqual(self.parse(case_lesson_data(hook=words(n))).hook, words(n))

    def test_v7_hook_with_19_words(self):
        self.assert_level_error(case_lesson_data(hook=words(19)), "hook", (19, 20))

    def test_v7_hook_with_31_words(self):
        self.assert_level_error(case_lesson_data(hook=words(31)), "hook", (31, 30))

    def test_v7_hook_required(self):
        self.assert_level_error(case_lesson_data(hook=REMOVE), "hook")

    def test_v7_hook_must_be_text(self):
        self.assert_level_error(case_lesson_data(hook=25), "hook")


class TestTeaser(CaseContentTest):
    def test_v7_teaser_optional(self):
        self.assertEqual(self.parse(case_lesson_data()).teaser, "")

    def test_v7_teaser_with_20_words(self):
        self.assertEqual(self.parse(case_lesson_data(teaser=words(20))).teaser, words(20))

    def test_v7_teaser_with_21_words(self):
        self.assert_level_error(case_lesson_data(teaser=words(21)), "teaser", (21, 20))


# --------------------------------------------------------------------------
# Palpite
# --------------------------------------------------------------------------


GUESS_PROMPT = ("prompt", "guess.prompt", "guess")
GUESS_OPTIONS = ("options", "guess.options", "guess")
GUESS_CONSEQUENCES = ("consequences", "guess.consequences", "guess")
GUESS_TEACH = ("teach", "guess.teach", "guess")


class TestGuess(CaseContentTest):
    def test_v7_guess_is_parsed(self):
        guess = self.parse(case_lesson_data()).guess
        self.assertEqual(guess.prompt, "O agente pergunta: desligo-o para o levar?")
        self.assertEqual(guess.options, ("Sim, desliga já", "Não, primeiro copia-se a memória"))
        self.assertEqual(len(guess.consequences), 2)
        self.assertIsInstance(guess.consequences, tuple)
        self.assertIn("volátil", guess.teach)
        self.assertIsNone(guess.diagram)

    def test_v7_guess_required_in_lessons(self):
        self.assert_level_error(case_lesson_data(guess=REMOVE), "guess")

    def test_v7_guess_required_in_zone_boss(self):
        self.assert_level_error(case_boss_data(guess=REMOVE), "guess")

    def test_v7_guess_must_be_a_table(self):
        self.assert_level_error(case_lesson_data(guess="palpite"), "guess")

    def test_v7_prompt_bounds(self):
        data = case_lesson_data(hook=words(20), guess=guess_data(prompt="Desligo?"))
        self.assertEqual(self.parse(data).guess.prompt, "Desligo?")
        data = case_lesson_data(hook=words(15 + 5), guess=guess_data(prompt=words(25)))
        self.assertEqual(self.parse(data).guess.prompt, words(25))

    def test_v7_prompt_with_31_words(self):
        # O gancho tem no mínimo 20 palavras e o conjunto no máximo 45: um palpite com
        # mais de 25 palavras viola sempre também a regra do conjunto.
        data = case_lesson_data(hook=words(20), guess=guess_data(prompt=words(31)))
        self.assert_level_error(data, GUESS_PROMPT + ("hook",))

    def test_v7_empty_prompt(self):
        self.assert_level_error(with_guess(prompt=""), GUESS_PROMPT)

    def test_v7_hook_and_prompt_with_45_words(self):
        data = case_lesson_data(hook=words(25), guess=guess_data(prompt=words(20)))
        self.assertEqual(self.parse(data).guess.prompt, words(20))

    def test_v7_hook_and_prompt_with_46_words(self):
        data = case_lesson_data(hook=words(25), guess=guess_data(prompt=words(21)))
        self.assert_level_error(data, GUESS_PROMPT + ("hook",), (46, 45))

    def test_v7_options_two_to_four(self):
        for n in (2, 4):
            with self.subTest(n=n):
                options = [f"opção {i}" for i in range(n)]
                consequences = [f"consequência {i}" for i in range(n)]
                guess = self.parse(case_lesson_data(guess=guess_data(options=options, consequences=consequences))).guess
                self.assertEqual(len(guess.options), n)

    def test_v7_options_one_or_five(self):
        for n in (1, 5):
            with self.subTest(n=n):
                options = [f"opção {i}" for i in range(n)]
                consequences = [f"consequência {i}" for i in range(n)]
                self.assert_level_error(with_guess(options=options, consequences=consequences), GUESS_OPTIONS)

    def test_v7_empty_option(self):
        self.assert_level_error(with_guess(options=["Sim", ""]), GUESS_OPTIONS)

    def test_v7_options_must_be_a_list(self):
        self.assert_level_error(with_guess(options="Sim"), GUESS_OPTIONS)

    def test_v7_consequences_count_must_match_options(self):
        self.assert_level_error(with_guess(consequences=["Só uma."]), GUESS_CONSEQUENCES)
        self.assert_level_error(with_guess(consequences=["Um.", "Dois.", "Três."]), GUESS_CONSEQUENCES)

    def test_v7_consequence_with_25_words(self):
        data = with_guess(consequences=[words(25), "Certo."], teach=words(20))
        self.assertEqual(self.parse(data).guess.consequences[0], words(25))

    def test_v7_consequence_with_26_words(self):
        data = with_guess(consequences=[words(26), "Certo."], teach=words(5))
        self.assert_level_error(data, GUESS_CONSEQUENCES, (26, 25))

    def test_v7_empty_consequence(self):
        self.assert_level_error(with_guess(consequences=["", "Certo."]), GUESS_CONSEQUENCES)

    def test_v7_teach_required(self):
        self.assert_level_error(with_guess(teach=REMOVE), GUESS_TEACH)
        self.assert_level_error(with_guess(teach=""), GUESS_TEACH)

    def test_v7_teach_with_one_word(self):
        self.assertEqual(self.parse(with_guess(teach="Volátil.")).guess.teach, "Volátil.")

    def test_v7_consequence_and_teach_with_45_words(self):
        data = with_guess(consequences=[words(10), words(3)], teach=words(35))
        self.assertEqual(self.parse(data).guess.teach, words(35))

    def test_v7_consequence_and_teach_with_46_words(self):
        data = with_guess(consequences=[words(10), words(3)], teach=words(36))
        self.assert_level_error(data, GUESS_TEACH + GUESS_CONSEQUENCES, (46, 45))

    def test_v7_consequence_and_teach_checked_for_every_option(self):
        data = with_guess(consequences=[words(3), words(11)], teach=words(35))
        self.assert_level_error(data, GUESS_TEACH + GUESS_CONSEQUENCES, (46, 45))

    def test_v7_teach_with_46_words(self):
        data = with_guess(consequences=["a", "b"], teach=words(46))
        self.assert_level_error(data, GUESS_TEACH + GUESS_CONSEQUENCES, (45,))

    def test_v7_guess_diagram_is_parsed(self):
        diagram = {"kind": "boxes", "labels": ["RAM", "Disco"], "notes": ["volátil", "persistente"],
                   "arrows": False}
        guess = self.parse(with_guess(diagram=diagram)).guess
        self.assertEqual(guess.diagram.kind, "boxes")
        self.assertEqual(guess.diagram.labels, ("RAM", "Disco"))
        self.assertEqual(guess.diagram.notes, ("volátil", "persistente"))
        self.assertIs(guess.diagram.arrows, False)

    def test_v7_invalid_guess_diagram_is_an_error(self):
        self.assert_level_error(with_guess(diagram={"kind": "pie", "labels": ["a", "b"]}), "kind")


# --------------------------------------------------------------------------
# Exercícios num nível case
# --------------------------------------------------------------------------


class TestCaseExercises(CaseContentTest):
    def test_v7_explanation_required(self):
        self.assert_level_error(with_exercise(choice_data(explanation=REMOVE)), "explanation")

    def test_v7_explanation_not_empty(self):
        self.assert_level_error(with_exercise(choice_data(explanation="")), "explanation")

    def test_v7_explanation_required_in_every_type(self):
        for data in (truefalse_data(), short_data(), order_data(), code_data(), mission_data(), shell_data()):
            with self.subTest(type=data["type"]):
                self.assert_level_error(with_exercise(changed(data, {"explanation": REMOVE})), "explanation")

    def test_v7_every_type_is_accepted(self):
        for data in (choice_data(), truefalse_data(), short_data(), order_data(), code_data(),
                     mission_data(), shell_data()):
            with self.subTest(type=data["type"]):
                level = self.parse(with_exercise(data))
                self.assertEqual(level.exercises[0].type, data["type"])

    def test_v7_teach_is_parsed(self):
        level = self.parse(with_exercise(choice_data(teach="Quem controla o firmware controla tudo.")))
        self.assertEqual(level.exercises[0].teach, "Quem controla o firmware controla tudo.")

    def test_v7_teach_is_optional(self):
        self.assertEqual(self.parse(case_lesson_data()).exercises[0].teach, "")

    def test_v7_explanation_and_teach_with_45_words(self):
        data = with_exercise(choice_data(explanation=words(20), teach=words(25)))
        self.assertEqual(self.parse(data).exercises[0].teach, words(25))

    def test_v7_explanation_and_teach_with_46_words(self):
        data = with_exercise(choice_data(explanation=words(20), teach=words(26)))
        self.assert_level_error(data, ("teach", "explanation"), (46, 45))

    def test_v7_diagram_is_parsed(self):
        diagram = {"kind": "chain", "labels": ["Botão", "Firmware", "Bootloader", "SO"]}
        ex = self.parse(with_exercise(order_data(diagram=diagram))).exercises[0]
        self.assertEqual(ex.diagram.kind, "chain")
        self.assertEqual(ex.diagram.labels, ("Botão", "Firmware", "Bootloader", "SO"))

    def test_v7_diagram_is_optional(self):
        self.assertIsNone(self.parse(case_lesson_data()).exercises[0].diagram)

    def test_v7_choice_with_four_options(self):
        data = with_exercise(choice_data(options=["a", "b", "c", "d"], answer=3))
        self.assertEqual(len(self.parse(data).exercises[0].options), 4)

    def test_v7_choice_with_five_options(self):
        data = with_exercise(choice_data(options=["a", "b", "c", "d", "e"], answer=0))
        self.assert_level_error(data, "options")


class TestEvidence(CaseContentTest):
    def test_v7_evidence_is_parsed(self):
        evidence = "12:01 login falhado\n12:02 login falhado"
        ex = self.parse(with_exercise(choice_data(evidence=evidence))).exercises[0]
        self.assertEqual(ex.evidence, evidence)

    def test_v7_evidence_defaults_to_empty(self):
        self.assertEqual(self.parse(case_lesson_data()).exercises[0].evidence, "")

    def test_v7_twelve_lines_of_72_characters(self):
        evidence = "\n".join("x" * 72 for _ in range(12))
        ex = self.parse(with_exercise(choice_data(evidence=evidence))).exercises[0]
        self.assertEqual(ex.evidence, evidence)

    def test_v7_thirteen_lines(self):
        evidence = "\n".join("linha" for _ in range(13))
        self.assert_level_error(with_exercise(choice_data(evidence=evidence)), "evidence")

    def test_v7_line_of_73_characters(self):
        evidence = "curta\n" + "x" * 73
        self.assert_level_error(with_exercise(choice_data(evidence=evidence)), "evidence")

    def test_v7_evidence_does_not_count_for_word_limits(self):
        evidence = "\n".join(words(10, "w") for _ in range(12))  # 120 palavras
        data = with_exercise(choice_data(prompt=words(40), evidence=evidence,
                                         explanation=words(20), teach=words(25)))
        self.assertEqual(self.parse(data).exercises[0].evidence, evidence)

    def test_v7_evidence_not_allowed_in_shell(self):
        self.assert_level_error(with_exercise(shell_data(evidence="registo")), "evidence")


class TestPromptLimits(CaseContentTest):
    def test_v7_forty_words_for_short_types(self):
        for maker in (choice_data, truefalse_data, short_data, order_data, shell_data):
            with self.subTest(type=maker()["type"]):
                level = self.parse(with_exercise(maker(prompt=words(40))))
                self.assertEqual(level.exercises[0].prompt, words(40))

    def test_v7_forty_one_words_for_short_types(self):
        for maker in (choice_data, truefalse_data, short_data, order_data, shell_data):
            with self.subTest(type=maker()["type"]):
                self.assert_level_error(with_exercise(maker(prompt=words(41))), "prompt", (41, 40))

    def test_v7_ninety_words_for_mission(self):
        level = self.parse(with_exercise(mission_data(prompt=words(90))))
        self.assertEqual(level.exercises[0].prompt, words(90))

    def test_v7_ninety_one_words_for_mission(self):
        self.assert_level_error(with_exercise(mission_data(prompt=words(91))), "prompt", (91, 90))

    def test_v7_hundred_fifty_words_for_code(self):
        level = self.parse(with_exercise(code_data(prompt=words(150))))
        self.assertEqual(level.exercises[0].prompt, words(150))

    def test_v7_hundred_fifty_one_words_for_code(self):
        self.assert_level_error(with_exercise(code_data(prompt=words(151))), "prompt", (151, 150))


# --------------------------------------------------------------------------
# Boss de zona case
# --------------------------------------------------------------------------


class TestCaseZoneBoss(CaseContentTest):
    def test_v7_emblem_required(self):
        data = case_boss_data(boss={"tool": "Conversor", "flag": "FLAG{zona_1}"})
        self.assert_level_error(data, "emblem")

    def test_v7_invalid_emblem(self):
        for emblem in (["#.#"], ["#.", "#"], ["#x", "##"], [], ["#" * 17, "#" * 17]):
            with self.subTest(emblem=emblem):
                data = case_boss_data(boss={"tool": "Conversor", "flag": "FLAG{zona_1}", "emblem": emblem})
                self.assert_level_error(data, "emblem")

    def test_v7_emblem_bounds_accepted(self):
        for emblem in (["#", "."], ["#" * 16] * 8):
            with self.subTest(emblem=emblem):
                data = case_boss_data(boss={"tool": "Conversor", "flag": "FLAG{zona_1}", "emblem": emblem})
                self.assertEqual(self.parse(data).boss.emblem, tuple(emblem))

    def test_v7_exactly_one_code_and_last(self):
        level = self.parse(case_boss_data(exercises=[choice_data(), truefalse_data(), code_data()]))
        self.assertEqual(level.exercises[-1].type, "code")

    def test_v7_without_code(self):
        self.assert_level_error(case_boss_data(exercises=[choice_data(), truefalse_data()]),
                                ("exercises", "code", "type"))

    def test_v7_code_not_last(self):
        self.assert_level_error(case_boss_data(exercises=[code_data(), choice_data()]),
                                ("exercises", "code", "type"))

    def test_v7_two_codes(self):
        other = code_data(function="is_odd", starter="def is_odd(n):\n    pass\n")
        self.assert_level_error(case_boss_data(exercises=[other, choice_data(), code_data()]),
                                ("exercises", "code", "type"))

    def test_v7_case_lesson_needs_no_code(self):
        self.assertEqual(self.parse(case_lesson_data()).exercises[0].type, "choice")


# --------------------------------------------------------------------------
# Campos proibidos no formato classic
# --------------------------------------------------------------------------


class TestClassicForbidsCaseFields(CaseContentTest):
    def test_v7_level_fields(self):
        for name, value in (("ticket", 1), ("hook", words(25)), ("teaser", "Um."), ("guess", guess_data())):
            with self.subTest(field=name):
                self.assert_level_error(classic_lesson_data(**{name: value}), name)
                self.assert_level_error(classic_lesson_data(format="classic", **{name: value}), name)

    def test_v7_exercise_fields(self):
        base = {"type": "choice", "prompt": "?", "options": ["a", "b"], "answer": 0}
        for name, value in (("teach", "Ensina."), ("diagram", {"kind": "chain", "labels": ["a", "b"]}),
                            ("evidence", "registo")):
            with self.subTest(field=name):
                self.assert_level_error(classic_lesson_data(exercises=[dict(base, **{name: value})]), name)

    def test_v7_boss_emblem(self):
        data = classic_boss_data(boss={"tool": "Ferramenta", "flag": "FLAG{zona_2}", "emblem": ["#", "#"]})
        self.assert_level_error(data, "emblem")

    def test_v7_shell_exercise(self):
        with self.assertRaises(content.ContentError) as caught:
            content.parse_level(classic_lesson_data(exercises=[shell_data()]), WHERE)
        self.assertIn(WHERE, str(caught.exception))

    def test_v7_classic_is_validated_as_before(self):
        # Sem explanation, 5 opções e um enunciado longo: as regras de case não se aplicam.
        exercise = {"type": "choice", "prompt": words(100), "options": ["a", "b", "c", "d", "e"], "answer": 4}
        level = self.parse(classic_lesson_data(exercises=[exercise]))
        self.assertEqual(len(level.exercises[0].options), 5)
        self.assertEqual(level.exercises[0].explanation, "")

    def test_v7_classic_zone_boss_needs_no_code_nor_emblem(self):
        level = self.parse(classic_boss_data())
        self.assertEqual(level.boss.emblem, ())

    def test_v7_minutes_allowed_in_classic(self):
        self.assertEqual(self.parse(classic_boss_data(minutes=20)).minutes, 20)


# --------------------------------------------------------------------------
# Tabela de diagrama
# --------------------------------------------------------------------------


class TestDiagramTable(CaseContentTest):
    def ok(self, diagram: dict):
        return self.parse(with_diagram(diagram)).exercises[0].diagram

    def test_v7_kind_required_and_known(self):
        self.assert_level_error(with_diagram({"labels": ["a", "b"]}), "kind")
        self.assert_level_error(with_diagram({"kind": "pie", "labels": ["a", "b"]}), "kind")

    def test_v7_labels_two_to_six(self):
        self.assertEqual(self.ok({"kind": "chain", "labels": ["a", "b"]}).labels, ("a", "b"))
        six = [f"l{i}" for i in range(6)]
        self.assertEqual(self.ok({"kind": "chain", "labels": six}).labels, tuple(six))
        self.assertEqual(len(self.ok({"kind": "bars", "labels": six, "values": [1, 2, 3, 4, 5, 6]}).labels), 6)

    def test_v7_labels_one_or_seven(self):
        self.assert_level_error(with_diagram({"kind": "chain", "labels": ["a"]}), "labels")
        self.assert_level_error(with_diagram({"kind": "chain", "labels": [f"l{i}" for i in range(7)]}), "labels")

    def test_v7_labels_required_and_not_empty(self):
        self.assert_level_error(with_diagram({"kind": "chain"}), "labels")
        self.assert_level_error(with_diagram({"kind": "chain", "labels": ["a", ""]}), "labels")

    def test_v7_caption_is_optional_and_parsed(self):
        self.assertEqual(self.ok({"kind": "chain", "labels": ["a", "b"]}).caption, "")
        self.assertEqual(self.ok({"kind": "chain", "labels": ["a", "b"], "caption": "Legenda."}).caption,
                         "Legenda.")

    def test_v7_boxes_defaults(self):
        diagram = self.ok({"kind": "boxes", "labels": ["a", "b"]})
        self.assertEqual(diagram.notes, ())
        self.assertIs(diagram.arrows, True)

    def test_v7_boxes_notes_may_be_empty_texts(self):
        self.assertEqual(self.ok({"kind": "boxes", "labels": ["a", "b"], "notes": ["x", ""]}).notes, ("x", ""))

    def test_v7_boxes_notes_count_must_match(self):
        self.assert_level_error(with_diagram({"kind": "boxes", "labels": ["a", "b"], "notes": ["x"]}), "notes")

    def test_v7_boxes_arrows_must_be_bool(self):
        self.assertIs(self.ok({"kind": "boxes", "labels": ["a", "b"], "arrows": False}).arrows, False)
        self.assert_level_error(with_diagram({"kind": "boxes", "labels": ["a", "b"], "arrows": "no"}), "arrows")

    def test_v7_boxes_four_at_most(self):
        self.assertEqual(len(self.ok({"kind": "boxes", "labels": ["a", "b", "c", "d"]}).labels), 4)
        self.assert_level_error(with_diagram({"kind": "boxes", "labels": ["a", "b", "c", "d", "e"]}),
                                ("labels", "kind"))

    def test_v7_chain_only_labels_and_caption(self):
        for extra in ({"notes": ["x", "y"]}, {"values": [1, 2]}, {"arrows": True}):
            with self.subTest(extra=extra):
                data = with_diagram(dict({"kind": "chain", "labels": ["a", "b"]}, **extra))
                self.assert_level_error(data, tuple(extra))

    def test_v7_bars_values_parsed(self):
        diagram = self.ok({"kind": "bars", "labels": ["NFC", "WiFi"], "values": [1, 1000], "notes": ["cm", ""]})
        self.assertEqual(diagram.values, (1, 1000))
        self.assertEqual(diagram.notes, ("cm", ""))

    def test_v7_bars_values_required(self):
        self.assert_level_error(with_diagram({"kind": "bars", "labels": ["a", "b"]}), "values")

    def test_v7_bars_values_count_must_match(self):
        self.assert_level_error(with_diagram({"kind": "bars", "labels": ["a", "b"], "values": [1]}), "values")

    def test_v7_bars_values_one_to_thousand_integers(self):
        for bad in (0, 1001, -5, "3", 2.5, True):
            with self.subTest(value=bad):
                data = with_diagram({"kind": "bars", "labels": ["a", "b"], "values": [1, bad]})
                self.assert_level_error(data, "values")

    def test_v7_bars_notes_count_must_match(self):
        data = with_diagram({"kind": "bars", "labels": ["a", "b"], "values": [1, 2], "notes": ["x"]})
        self.assert_level_error(data, "notes")

    def test_v7_boxes_with_values_is_an_error(self):
        self.assert_level_error(with_diagram({"kind": "boxes", "labels": ["a", "b"], "values": [1, 2]}), "values")

    def test_v7_bars_with_arrows_is_an_error(self):
        data = with_diagram({"kind": "bars", "labels": ["a", "b"], "values": [1, 2], "arrows": False})
        self.assert_level_error(data, "arrows")

    def test_v7_unknown_field_is_an_error(self):
        self.assert_level_error(with_diagram({"kind": "chain", "labels": ["a", "b"], "cor": "verde"}), "cor")

    def test_v7_texts_without_control_wide_or_combining_characters(self):
        bad_texts = ("a\nb", "a\tb", "中", "ＲＡＭ", "e\u0301")
        for text in bad_texts:
            for where in ("labels", "notes", "caption"):
                with self.subTest(text=repr(text), field=where):
                    diagram = {"kind": "boxes", "labels": ["a", "b"]}
                    if where == "labels":
                        diagram["labels"] = ["a", text]
                    elif where == "notes":
                        diagram["notes"] = ["x", text]
                    else:
                        diagram["caption"] = text
                    self.assert_level_error(with_diagram(diagram), where)

    def test_v7_accented_text_is_fine(self):
        diagram = self.ok({"kind": "boxes", "labels": ["Memória", "Disco"], "notes": ["volátil", "ç"],
                           "caption": "Ação à distância."})
        self.assertEqual(diagram.labels, ("Memória", "Disco"))

    def test_v7_diagram_must_fit(self):
        labels = ["y" * 15] * 4  # 4 * 19 + 3 * 5 = 91 colunas
        with self.assertRaises(content.ContentError) as caught:
            content.parse_level(with_diagram({"kind": "boxes", "labels": labels}), WHERE)
        self.assertIn(WHERE, str(caught.exception))

    def test_v7_long_caption_does_not_fit(self):
        with self.assertRaises(content.ContentError) as caught:
            content.parse_level(with_diagram({"kind": "chain", "labels": ["a", "b"], "caption": "z" * 73}), WHERE)
        self.assertIn(WHERE, str(caught.exception))

    def test_v7_diagram_must_be_a_table(self):
        self.assert_level_error(with_exercise(choice_data(diagram="caixas")), "diagram")


# --------------------------------------------------------------------------
# Exercício shell
# --------------------------------------------------------------------------


class TestShellExercise(CaseContentTest):
    def parse_shell(self, **changes):
        return self.parse(with_exercise(shell_data(**changes))).exercises[0]

    def assert_shell_error(self, fields, numbers=(), **changes):
        self.assert_level_error(with_exercise(shell_data(**changes)), fields, numbers)

    def test_v7_valid_shell_is_parsed(self):
        ex = self.parse_shell(teach="Sem cifra, qualquer um lê o tráfego.", result="Ligado a CafeLivre")
        self.assertEqual(ex.type, "shell")
        self.assertEqual(ex.expect, "answer")
        self.assertEqual(ex.answers, ("CafeLivre",))
        self.assertEqual(len(ex.commands), 1)
        self.assertEqual(ex.commands[0].input, "nmcli -f SSID,SECURITY device wifi list")
        self.assertIn("CafeLivre  --", ex.commands[0].output)
        self.assertEqual(ex.result, "Ligado a CafeLivre")
        self.assertEqual(ex.teach, "Sem cifra, qualquer um lê o tráfego.")

    def test_v7_host_defaults(self):
        self.assertEqual(self.parse_shell().host, "analista@soc:~$")

    def test_v7_host_bounds(self):
        self.assertEqual(self.parse_shell(host="$").host, "$")
        self.assertEqual(self.parse_shell(host="h" * 24).host, "h" * 24)

    def test_v7_invalid_host(self):
        for host in ("", "h" * 25, "a\nb", 3):
            with self.subTest(host=host):
                self.assert_shell_error("host", host=host)

    def test_v7_commands_one_to_four(self):
        four = [{"input": f"cmd{i}"} for i in range(4)]
        ex = self.parse_shell(commands=four)
        self.assertEqual([c.input for c in ex.commands], ["cmd0", "cmd1", "cmd2", "cmd3"])
        self.assertEqual(ex.commands[0].output, "")

    def test_v7_commands_none_or_five(self):
        self.assert_shell_error("commands", commands=REMOVE)
        self.assert_shell_error("commands", commands=[])
        self.assert_shell_error("commands", commands=[{"input": f"cmd{i}"} for i in range(5)])

    def test_v7_command_input_rules(self):
        for command in ({"output": "x"}, {"input": ""}, {"input": "a\nb"}, {"input": 3}):
            with self.subTest(command=command):
                self.assert_shell_error(("input", "commands"), commands=[command])

    def test_v7_command_output_may_be_empty(self):
        self.assertEqual(self.parse_shell(commands=[{"input": "ls", "output": ""}]).commands[0].output, "")

    def test_v7_command_line_width(self):
        # host por omissão (15 caracteres), espaço e input: 15 + 1 + 56 = 72.
        self.assertEqual(self.parse_shell(commands=[{"input": "x" * 56}]).commands[0].input, "x" * 56)
        self.assert_shell_error(("input", "commands"), commands=[{"input": "x" * 57}])

    def test_v7_command_line_width_uses_the_host(self):
        self.parse_shell(host="h" * 24, commands=[{"input": "x" * 47}])
        self.assert_shell_error(("input", "commands", "host"), host="h" * 24, commands=[{"input": "x" * 48}])

    def test_v7_output_line_width(self):
        self.parse_shell(commands=[{"input": "ls", "output": "o" * 72}])
        self.assert_shell_error(("output", "commands"), commands=[{"input": "ls", "output": "ok\n" + "o" * 73}])

    def test_v7_total_lines(self):
        # 2 comandos e 11 linhas de saída: 13 linhas, cabe em 14 qualquer que seja a contagem.
        fits = [{"input": "a", "output": "\n".join("o" for _ in range(6))},
                {"input": "b", "output": "\n".join("o" for _ in range(5))}]
        self.assertEqual(len(self.parse_shell(commands=fits).commands), 2)
        too_many = [{"input": "a", "output": "\n".join("o" for _ in range(7))},
                    {"input": "b", "output": "\n".join("o" for _ in range(6))}]
        self.assert_shell_error(("commands", "output"), commands=too_many)

    def test_v7_expect_values(self):
        self.assertEqual(self.parse_shell(expect="command", answers=["ip link"]).expect, "command")
        for bad in (REMOVE, "", "texto", 1):
            with self.subTest(expect=bad):
                self.assert_shell_error("expect", expect=bad)

    def test_v7_answers_required(self):
        self.assert_shell_error("answers", answers=REMOVE)
        self.assert_shell_error("answers", answers=[])

    def test_v7_patterns_optional_and_validated(self):
        self.assertEqual(self.parse_shell().patterns, ())
        self.assertEqual(self.parse_shell(patterns=[r"cafe\s*livre"]).patterns, (r"cafe\s*livre",))
        self.assert_shell_error("patterns", patterns=["("])

    def test_v7_result_limits(self):
        self.assertEqual(self.parse_shell(result="\n".join("r" * 72 for _ in range(8))).result.count("\n"), 7)
        self.assert_shell_error("result", result="\n".join("r" for _ in range(9)))
        self.assert_shell_error("result", result="r" * 73)

    def test_v7_hints_target_and_confirm_are_errors(self):
        for name, value in (("hints", ["pista"]), ("target", "O teu computador"), ("confirm", True)):
            with self.subTest(field=name):
                self.assert_shell_error(name, **{name: value})

    def test_v7_shell_diagram_allowed(self):
        ex = self.parse_shell(diagram={"kind": "chain", "labels": ["a", "b"]})
        self.assertEqual(ex.diagram.kind, "chain")


# --------------------------------------------------------------------------
# load_levels: ficheiros TOML
# --------------------------------------------------------------------------


CASE_TOML = '''
id = "{id}"
world = 1
number = {number}
title = "Pedido"
kind = "lesson"
roadmap = "Tópico"
reference = "Cartão de consulta."
format = "case"
ticket = {ticket}
hook = "A polícia apreendeu o portátil de um suspeito. Está ligado e desbloqueado, em cima da mesa. O agente no local telefona e pergunta o que deve fazer."
minutes = 8
teaser = "Uma linha sobre este pedido, mostrada no resultado do nível anterior."

[[cards]]
title = "Cartão"
text = "Texto"

[guess]
prompt = "O agente pergunta: desligo-o para o levar?"
options = ["Sim, desliga já", "Não, primeiro copia-se a memória"]
consequences = ["Ao desligar, o que estava em memória perde-se.", "Certo instinto: a memória só existe com o computador ligado."]
teach = "A RAM é volátil: perde o conteúdo sem energia. O disco é persistente."
[guess.diagram]
kind = "boxes"
labels = ["RAM", "Disco"]
notes = ["volátil", "persistente"]
arrows = false

[[exercises]]
type = "order"
prompt = "Põe por ordem os passos do arranque."
items = ["Botão de ligar", "Firmware", "Bootloader", "Sistema operativo"]
explanation = "O firmware corre primeiro."
teach = "Quem controla o firmware controla tudo o que arranca depois."
[exercises.diagram]
kind = "chain"
labels = ["Botão de ligar", "Firmware", "Bootloader", "Sistema operativo"]

[[exercises]]
type = "shell"
prompt = "Que rede não tem cifra? Escreve o nome (SSID)."
host = "analista@soc:~$"
expect = "answer"
answers = ["CafeLivre"]
explanation = "A rede CafeLivre não mostra cifra."
[[exercises.commands]]
input = "nmcli -f SSID,SECURITY device wifi list"
output = """
SSID       SECURITY
Escritorio WPA2
CafeLivre  --
"""
'''

CLASSIC_TOML = '''
id = "{id}"
world = 1
number = {number}
title = "Clássico"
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
'''


class TestLoadLevelsV7(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_v7_spec_example_loads(self):
        self.write("a.toml", CASE_TOML.format(id="m01-n001", number=1, ticket=1))
        (level,) = content.load_levels(self.root)
        self.assertEqual(level.format, "case")
        self.assertEqual(level.guess.diagram.labels, ("RAM", "Disco"))
        self.assertIs(level.guess.diagram.arrows, False)
        order, shell = level.exercises
        self.assertEqual(order.diagram.kind, "chain")
        self.assertEqual(shell.host, "analista@soc:~$")
        self.assertEqual(shell.commands[0].output.splitlines()[-1], "CafeLivre  --")

    def test_v7_case_and_classic_levels_together(self):
        self.write("a.toml", CASE_TOML.format(id="m01-n001", number=1, ticket=1))
        self.write("b.toml", CLASSIC_TOML.format(id="m01-n002", number=2))
        levels = content.load_levels(self.root)
        self.assertEqual([level.format for level in levels], ["case", "classic"])

    def test_v7_different_tickets_are_valid(self):
        self.write("a.toml", CASE_TOML.format(id="m01-n001", number=1, ticket=1))
        self.write("b.toml", CASE_TOML.format(id="m01-n002", number=2, ticket=2))
        self.assertEqual([level.ticket for level in content.load_levels(self.root)], [1, 2])

    def test_v7_duplicate_ticket_across_levels(self):
        self.write("a.toml", CASE_TOML.format(id="m01-n001", number=1, ticket=7))
        self.write("b.toml", CASE_TOML.format(id="m01-n002", number=2, ticket=7))
        with self.assertRaises(content.ContentError) as caught:
            content.load_levels(self.root)
        message = str(caught.exception)
        self.assertIn("'ticket'", message)
        self.assertTrue("a.toml" in message or "b.toml" in message, message)

    def test_v7_word_limit_error_names_the_file(self):
        text = CASE_TOML.format(id="m01-n001", number=1, ticket=1).replace(
            'hook = "A polícia', 'hook = "Curto. A polícia'
        ).replace("pergunta o que deve fazer.", "pergunta o que deve fazer agora mesmo e já hoje.")
        self.write("mundo-01/m01-n001.toml", text)
        with self.assertRaises(content.ContentError) as caught:
            content.load_levels(self.root)
        message = str(caught.exception)
        self.assertIn("m01-n001.toml", message)
        self.assertIn("'hook'", message)


if __name__ == "__main__":
    unittest.main()
