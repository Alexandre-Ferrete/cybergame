"""Testes do conteúdo real do Mundo 1.

Leem a pasta `conteudo` do repositório, sem lhe tocar: as soluções de referência
são copiadas para uma pasta temporária antes de correrem.

Três perguntas: a estrutura está como o jogo precisa; o que se pede já foi ensinado;
e a correção aceita as formas razoáveis de acertar e recusa os enganos prováveis.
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

REAL_CONTENT = Path(__file__).resolve().parents[2] / "conteudo" / "devops"
WORLD_DIR = REAL_CONTENT / "mundo-01"
SOLUTIONS = WORLD_DIR / "solucoes"
EM_DASH = "—"

# Expressões com que uma opção se refere à posição de outra.
POSITION_WORDS = ("anteriores", "acima", "todas as", "nenhuma das")
SOLUTION_NAME = re.compile(r"\A(?P<level>[a-z0-9][a-z0-9-]*)-ex(?P<position>[0-9]{2})\.(?P<suffix>py|txt)\Z")
MAX_TITLE_CHARS = 55
MAX_CARD_WORDS = 130
MAX_EXPLANATION_WORDS = 80
MAX_PRACTICAL = 2
LAST = 15
LESSON_NUMBERS = (1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14)
WORLD_BOSS_FRAGMENTS = ("/saude", "PORT", "127.0.0.1", "deploy.sh", "unittest", ".gitignore",
                        "runbook", "postmortem", "~/devops-lab")

# Número -> (tipo, tópico do roadmap).
EXPECTED = {
    1: ("lesson", "Terminal Knowledge"),
    2: ("lesson", "Operating System"),
    3: ("lesson", "Operating System"),
    4: ("lesson", "Learn a Programming Language"),
    5: ("zone_boss", "Operating System"),
    6: ("lesson", "Version Control Systems"),
    7: ("lesson", "Version Control Systems"),
    8: ("lesson", "Learn a Programming Language"),
    9: ("lesson", "Secret Management"),
    10: ("zone_boss", "Version Control Systems"),
    11: ("lesson", "Networking & Protocols"),
    12: ("lesson", "Containers"),
    13: ("lesson", "CI / CD Tools"),
    14: ("lesson", "Logs Management"),
    15: ("world_boss", "CI / CD Tools"),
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


class TestWorld1ExerciseRules(unittest.TestCase):
    def test_lic03_no_choice_option_refers_to_the_position_of_another(self):
        choices = exercises_of("choice")
        self.assertGreaterEqual(len(choices), 1)
        for lv, position, ex in choices:
            for option in ex.options:
                for words in POSITION_WORDS:
                    with self.subTest(level=lv.id, exercise=position, option=option, words=words):
                        self.assertNotIn(words, option.lower())

    def test_lic03_truefalse_answers_in_every_level_are_balanced(self):
        answers = [
            ex.answer
            for number in range(1, 15)
            for ex in level(number).exercises
            if ex.type == "truefalse"
        ]
        # Sem exercícios truefalse o teste passava sem verificar nada.
        self.assertGreaterEqual(len(answers), 1, "o mundo não tem nenhum exercício truefalse")
        true_count = sum(1 for answer in answers if answer is True)
        false_count = sum(1 for answer in answers if answer is False)
        self.assertEqual(true_count + false_count, len(answers))
        summary = f"{true_count} true e {false_count} false em {len(answers)}"
        self.assertGreaterEqual(true_count / len(answers), 0.4, summary)
        self.assertGreaterEqual(false_count / len(answers), 0.4, summary)


class TestWorld1Variety(unittest.TestCase):
    def test_every_exercise_type_is_used(self):
        used = {ex.type for lv in world1() for ex in lv.exercises}
        self.assertEqual(used, {"choice", "truefalse", "short", "order", "shell", "code", "mission"})

    def test_every_level_with_exercises_mixes_at_least_four_types(self):
        for lv in world1()[:-1]:
            with self.subTest(level=lv.id):
                self.assertGreaterEqual(len({ex.type for ex in lv.exercises}), 4)

    def test_neither_position_nor_length_gives_the_choice_away(self):
        choices = [ex for _lv, _position, ex in exercises_of("choice")]
        for position in range(4):
            with self.subTest(position=position):
                share = sum(ex.answer == position for ex in choices) / len(choices)
                self.assertGreaterEqual(share, 0.15)
                self.assertLessEqual(share, 0.4)
        longest = sum(len(ex.options[ex.answer]) == max(map(len, ex.options)) for ex in choices)
        self.assertLessEqual(longest / len(choices), 0.4)


def flat(text: str) -> str:
    return " ".join(text.lower().split())


def exercise_material(ex) -> list:
    """O que um exercício já feito deixou à vista do jogador."""
    parts = [ex.prompt, ex.evidence, ex.explanation, ex.teach, ex.result, *ex.options, *ex.items, *ex.hints]
    return parts + [part for command in ex.commands for part in (command.input, command.output)]


def level_material(lv, before: int | None = None) -> list:
    """Texto de um nível, até ao exercício `before` (a contar de 1), exclusive."""
    parts = [lv.hook] + [card.text for card in lv.cards]
    if lv.guess is not None:
        parts += [lv.guess.prompt, *lv.guess.options, *lv.guess.consequences, lv.guess.teach]
    done = lv.exercises if before is None else lv.exercises[:before - 1]
    if before is None:
        parts.append(lv.reference)
    return parts + [part for ex in done for part in exercise_material(ex)]


def taught_before(lv, position: int) -> str:
    parts = [part for other in world1() if other.number < lv.number for part in level_material(other)]
    return flat("\n".join(parts + level_material(lv, position)))


def has_word(word: str, text: str) -> bool:
    return re.search(rf"(?<![\w.-]){re.escape(word.lower())}(?![\w-])", text) is not None


# Partes de um comando que são o nome da coisa em causa, e não matéria a ensinar.
def command_parts(command: str) -> list:
    """Programa, subcomando e opções de um comando; `-la` conta como `-l` e `-a` separados."""
    words = command.split()
    return [words[0]] + [w for w in words[1:] if w.startswith("-")]


class TestWorld1OnlyAsksWhatWasTaught(unittest.TestCase):
    def shells(self) -> list:
        found = [(lv, p, ex) for lv, p, ex in exercises_of("shell") if ex.expect == "command"]
        self.assertGreaterEqual(len(found), 10)
        return found

    def test_the_program_and_options_of_each_command_were_shown_before(self):
        for lv, position, ex in self.shells():
            seen = taught_before(lv, position) + "\n" + flat(ex.prompt)
            for part in command_parts(ex.answers[0]):
                with self.subTest(level=lv.id, position=position, part=part):
                    self.assertTrue(has_word(part, seen), f"{part!r} nunca apareceu antes")

    def test_the_subcommand_was_shown_with_its_program(self):
        # `git show`, `docker logs`, `git rm --cached`: o par tem de ter aparecido junto.
        for lv, position, ex in self.shells():
            words = ex.answers[0].split()
            if words[0] not in ("git", "docker", "systemctl"):
                continue
            seen = taught_before(lv, position) + "\n" + flat(ex.prompt)
            with self.subTest(level=lv.id, position=position, answer=ex.answers[0]):
                self.assertIn(f"{words[0]} {words[1]}", seen)

    def test_short_answers_were_shown_or_are_in_the_evidence(self):
        for lv, position, ex in exercises_of("short"):
            seen = taught_before(lv, position) + "\n" + flat(ex.evidence)
            with self.subTest(level=lv.id, position=position, answer=ex.answers[0]):
                self.assertIn(flat(ex.answers[0]), seen)

    def test_the_whole_answer_is_never_in_its_own_prompt(self):
        for kind in ("short", "shell"):
            for lv, position, ex in exercises_of(kind):
                with self.subTest(level=lv.id, position=position):
                    self.assertNotIn(flat(ex.answers[0]), flat(ex.prompt))

    def test_answers_read_from_an_output_are_in_that_output(self):
        for lv, position, ex in exercises_of("shell"):
            if ex.expect != "answer" or (lv.number, position) == (4, 5):   # 4.5: prever a saída
                continue
            shown = flat("\n".join(command.output for command in ex.commands))
            with self.subTest(level=lv.id, position=position):
                self.assertIn(flat(ex.answers[0]), shown)

    def test_reused_topics_of_the_bosses_come_from_their_zone(self):
        # Um boss não apresenta comandos novos: o programa e as opções vêm de níveis anteriores.
        for number in (5, 10):
            for position, ex in enumerate(level(number).exercises, start=1):
                if ex.type != "shell" or ex.expect != "command":
                    continue
                seen = flat("\n".join(p for lv in world1() if lv.number < number for p in level_material(lv)))
                for part in command_parts(ex.answers[0]):
                    with self.subTest(level=number, position=position, part=part):
                        self.assertTrue(has_word(part, seen))


# (nível, exercício): (formas razoáveis que têm de passar, enganos prováveis que não podem)
SHELL_ANSWERS = {
    (3, 4): (("journalctl -u merenda -n 20", "sudo journalctl -u merenda.service -n 20",
              "journalctl -n 20 -u merenda --no-pager", "journalctl --unit=merenda --lines=20"),
             ("journalctl", "journalctl -u merenda", "journalctl -n 20", "journalctl -u nginx -n 20",
              "journalctl -u merenda -n 200", "systemctl status merenda", "journalctl -u merenda -n 20 | grep x")),
    (4, 2): (("echo $?", "echo ${?}", 'echo "$?"'), ("echo ?", "echo $!", "echo", "$?", "./copia.sh")),
    (5, 1): (("journalctl -u merenda -n 20",), ("journalctl -u merenda", "systemctl restart merenda")),
    (5, 3): (("du -sh /var/lib/merenda/*", "sudo du -sh /var/lib/merenda/*", "du -hs /var/lib/merenda/* | sort -h",
              "du -h -d1 /var/lib/merenda", "du -h --max-depth=1 /var/lib/merenda/"),
             ("df -h", "du -sh /var/lib/merenda", "ls -l /var/lib/merenda", "du -sh /var/*",
              "rm /var/lib/merenda/*", "du -sh /var/lib/merenda/* ; rm x")),
    (5, 6): (("chmod u+x limpa-copias.sh", "chmod +x ./limpa-copias.sh", "chmod 744 limpa-copias.sh",
              "sudo chmod u+x limpa-copias.sh"),
             ("chmod 777 limpa-copias.sh", "chmod u+x", "chmod u-x limpa-copias.sh", "chmod 644 limpa-copias.sh",
              "chown ops limpa-copias.sh", "chmod o+x limpa-copias.sh")),
    (6, 2): (("git show a33a78e",), ("git show", "git log", "git show 1921021", "git diff", "git revert a33a78e")),
    (6, 3): (("git switch -c corrige-sopa", "git checkout -b corrige-sopa", "git switch --create corrige-sopa"),
             ("git switch corrige-sopa", "git branch", "git checkout corrige-sopa", "git switch -c main",
              "git switch -c corrige sopa")),
    (7, 3): (("git merge --abort",), ("git merge", "git merge corrige-sopa", "git reset --hard", "git abort")),
    (8, 1): (("python3 -m json.tool config.json", "python -m json.tool ./config.json"),
             ("python3 json.tool config.json", "python3 -m json.tool", "cat config.json",
              "python3 -m json.tool servico.yaml", "python3 config.json")),
    (9, 2): (("export DB_HOST=db1", 'export DB_HOST="db1"', "DB_HOST=db1; export DB_HOST"),
             ("DB_HOST=db1", "export DB_HOST", "export DB_HOST = db1", "export DB_HOST=db2", "set DB_HOST=db1",
              "export DB_HOST=\"db1'")),
    (9, 5): (("git rm --cached .env", "git rm --cached -- .env"),
             ("git rm .env", "rm .env", "git rm --cached app.py", "git rm --cached", "git add .env")),
    (10, 2): (("git show 7be0c12", "git show", "git show HEAD"), ("git log", "git show 22d90e9", "git revert 7be0c12")),
    (10, 5): (("git revert 7be0c12", "git revert --no-edit 7be0c12"),
              ("git revert", "git revert 22d90e9", "git reset --hard 22d90e9", "git show 7be0c12")),
    (11, 3): (("curl -I http://localhost/saude", "curl -i http://localhost/saude", "curl -sI localhost/saude",
               "curl --head http://localhost:80/saude"),
              ("curl http://localhost/saude", "curl -I http://localhost", "curl -I http://localhost:8080/saude",
               "ping localhost", "curl -I http://merenda/saude")),
    (12, 2): (("docker ps -a", "docker ps --all", "sudo docker ps -a", "docker container ls -a"),
              ("docker ps", "docker images", "docker logs menu", "docker ps -q")),
    (12, 3): (("docker logs menu", "docker logs --tail 20 menu", "docker container logs menu"),
              ("docker logs", "docker logs pedidos", "docker ps -a", "docker log menu", "docker rm menu")),
    (14, 1): (("grep -c ERROR app.log", "grep ERROR app.log | wc -l", "cat app.log | grep -c ERROR",
               "grep -c 'ERROR' app.log"),
              ("grep ERROR app.log", "wc -l app.log", "grep -c ERROR", "grep -cv ERROR app.log", "grep -c WARN app.log")),
}


class TestWorld1ShellAnswers(unittest.TestCase):
    def test_every_command_shell_after_level_two_is_in_the_table(self):
        found = {(lv.number, p) for lv, p, ex in exercises_of("shell") if ex.expect == "command" and lv.number > 2}
        self.assertEqual(found, set(SHELL_ANSWERS))

    def test_reasonable_ways_are_accepted_and_likely_mistakes_refused(self):
        for (number, position), (good, bad) in SHELL_ANSWERS.items():
            ex = level(number).exercises[position - 1]
            for answer in good:
                with self.subTest(level=number, position=position, accepted=answer):
                    self.assertIs(grading.grade(ex, answer), True)
            for answer in bad:
                with self.subTest(level=number, position=position, refused=answer):
                    self.assertIs(grading.grade(ex, answer), False)

    def test_other_values_of_the_same_output_are_refused(self):
        # Quem lê a linha ou a coluna errada não pode passar.
        for number, position, wrong in (
            (1, 2, ("/", "/home", "100%")), (3, 1, ("702", "2231", "98.7", "nadia")), (3, 3, ("disabled", "active", "loaded")),
            (5, 2, ("/", "/var", "/dev/sdc1", "100%")), (5, 8, ("702", "3190", "8080", "baltasar")),
            (6, 1, ("1921021", "Atualiza coisas", "menu.yaml")), (7, 1, ("corrige-sopa", "HEAD")),
            (8, 7, ("8", "10", "20", "2")), (10, 1, ("22d90e9", "161a833", "2.5.0")), (10, 9, ("menu.yaml", "notas.txt")),
            (12, 4, ("8000", "80", "0.0.0.0")), (14, 2, ("/menu", "/", "38")), (4, 5, ("publicado", "1", "parado publicado")),
        ):
            ex = level(number).exercises[position - 1]
            for answer in wrong:
                with self.subTest(level=number, position=position, refused=answer):
                    self.assertIs(grading.grade(ex, answer), False)


# Enganos prováveis nas missões: saídas de quem saltou ou trocou um passo.
MISSION_WRONG = {
    (3, 8): ("154 00:00 sleep 300\nsaida 137", "saida 143", "154 00:00 sleep 300\nsaida 0"),
    (6, 7): ("fatal: your current branch 'master' does not have any commits yet", "6bdfca3 Atualiza coisas",
             "Cria o menu"),
    (9, 7): ("sem export: [sopa]\ncom export: [sopa]", "sem export: []\ncom export: []", "sem export: []"),
    (11, 7): ("curl: (7) Failed to connect to 127.0.0.1 port 8123", "HTTP/1.0 404 File not found\nServer: SimpleHTTP/0.6",
              "HTTP/1.1 200 OK\nServer: nginx"),
    (12, 8): ("pid:[4026531836]", "readlink: missing operand", "pid:[]\nnet:[]"),
    (13, 7): ("[master (root-commit) 1a2b3c4] Tenta passar\n1a2b3c4 Tenta passar", "Testes: FALHOU",
              "fatal: your current branch 'master' does not have any commits yet"),
    (14, 8): ("     60 200", "     51 200\n      9 500", "     8 500"),
}


class TestWorld1MissionMistakes(unittest.TestCase):
    def test_outputs_of_a_skipped_or_wrong_step_are_refused(self):
        for (number, position), samples in MISSION_WRONG.items():
            ex = level(number).exercises[position - 1]
            for sample in samples:
                with self.subTest(level=number, position=position, sample=sample):
                    self.assertIs(grading.grade(ex, sample), False)

    def test_missions_stay_inside_the_practice_folder(self):
        # Nenhuma missão pede sudo, apaga, instala ou escreve fora de ~/devops-lab.
        for lv, position, ex in exercises_of("mission"):
            commands = [line.strip() for line in ex.prompt.splitlines()]
            text = "\n".join(commands)
            with self.subTest(level=lv.id, position=position):
                for pattern in (r"^\s*sudo\b", r"\brm\b", r"\bdd\b", r"\bmkfs", r"--global", r"\bapt\b", r"\bchown\b"):
                    self.assertIsNone(re.search(pattern, text, re.M), pattern)
                if re.search(r"(^|[^2&])>\s*\S|\bmkdir\b|\bgit init\b", text, re.M):
                    self.assertIn("~/devops-lab", text)


# Soluções com um engano provável: os checks têm de apanhar cada uma.
WRONG_CODE = {
    "disk_status": (
        "def disk_status(percent):\n    if percent > 90:\n        return 'critico'\n"
        "    if percent > 80:\n        return 'aviso'\n    return 'ok'\n",
        "def disk_status(percent):\n    if percent >= 80:\n        return 'aviso'\n"
        "    if percent >= 90:\n        return 'critico'\n    return 'ok'\n",
    ),
    "used_percent": (
        "def used_percent(line):\n    return line.split()[4].rstrip('%')\n",
        "def used_percent(line):\n    return int(line.split(' ')[4].rstrip('%'))\n",
        "def used_percent(line):\n    return int(line[-10:].split('%')[0])\n",
    ),
    "incident_level": (
        "def incident_level(d, s):\n    if s != 'active' and d >= 95:\n        return 'critico'\n"
        "    return 'aviso' if d >= 80 else 'ok'\n",
        "def incident_level(d, s):\n    if s == 'failed' or d >= 95:\n        return 'critico'\n"
        "    return 'aviso' if d >= 80 else 'ok'\n",
        "def incident_level(d, s):\n    if 80 <= d < 95:\n        return 'aviso'\n"
        "    return 'critico' if s != 'active' or d >= 95 else 'ok'\n",
    ),
    "has_conflict": (
        "def has_conflict(text):\n    return '<<<<<<<' in text\n",
        "def has_conflict(text):\n    return text.startswith('<<<<<<<')\n",
        "def has_conflict(text):\n    for line in text.splitlines():\n        return line.startswith('<<<<<<<')\n",
    ),
    "missing_keys": (
        "def missing_keys(c):\n    return [k for k in ('nome', 'porta', 'replicas') if not c.get(k)]\n",
        "def missing_keys(c):\n    return [k for k in ('nome', 'replicas', 'porta') if k not in c]\n",
    ),
    "is_valid_port": (
        "def is_valid_port(v):\n    return 1 <= int(v) <= 65535\n",
        "def is_valid_port(v):\n    return isinstance(v, int) and 0 <= v <= 65535\n",
        "def is_valid_port(v):\n    return isinstance(v, int) and v < 65535 and v > 0\n",
    ),
    "load_config": (
        "def load_config(e):\n    return {'host': e['DB_HOST'], 'port': int(e['DB_PORT'])}\n",
        "def load_config(e):\n    return {'host': e.get('DB_HOST', 'localhost'), 'port': e.get('DB_PORT', 5432)}\n",
    ),
    "release_problems": (
        "def release_problems(r):\n    p = []\n    if 'version' not in r:\n        p.append('falta a versao')\n"
        "    elif not isinstance(r.get('port'), int):\n        p.append('porta invalida')\n"
        "    elif not r.get('tests_ok'):\n        p.append('testes falhados')\n    return p\n",
        "def release_problems(r):\n    p = []\n    if 'version' not in r:\n        p.append('falta a versao')\n"
        "    if 'port' not in r:\n        p.append('porta invalida')\n"
        "    if not r.get('tests_ok'):\n        p.append('testes falhados')\n    return p\n",
    ),
    "status_family": (
        "def status_family(c):\n    return {2: 'ok', 3: 'redirecionamento', 4: 'erro do pedido'}.get(c // 100, 'erro do servidor')\n",
        "def status_family(c):\n    if c == 200:\n        return 'ok'\n    if c < 400:\n        return 'redirecionamento'\n"
        "    if c < 500:\n        return 'erro do pedido'\n    return 'erro do servidor'\n",
    ),
    "can_deploy": (
        "def can_deploy(r):\n    return all(s == 'success' for s in r.values())\n",
        "def can_deploy(r):\n    return 'failure' not in r.values() and bool(r)\n",
        "def can_deploy(r):\n    return 'success' in r.values()\n",
        "def can_deploy(r):\n    for s in r.values():\n        return s == 'success'\n    return False\n",
    ),
    "count_server_errors": (
        "def count_server_errors(lines):\n    return sum(' 500 ' in l for l in lines)\n",
        "def count_server_errors(lines):\n    return sum('500' in l for l in lines)\n",
        "def count_server_errors(lines):\n    return sum(int(l.split()[3]) >= 400 for l in lines)\n",
    ),
}


class TestWorld1WrongCode(unittest.TestCase):
    def test_every_code_exercise_has_wrong_versions_and_the_checks_catch_them(self):
        runner = importlib.import_module("cyberjogo.runner")
        exercises = {ex.function: ex for _lv, _position, ex in exercises_of("code")}
        self.assertEqual(set(exercises), set(WRONG_CODE))
        with tempfile.TemporaryDirectory() as folder:
            for function, sources in WRONG_CODE.items():
                for number, source in enumerate(sources):
                    path = Path(folder) / f"{function}{number}.py"
                    path.write_text(source, encoding="utf-8")
                    with self.subTest(function=function, number=number):
                        self.assertNotEqual(runner.run_checks(path, exercises[function]).status, "passed")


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
        self.assertGreaterEqual(len(found), 11)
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
    """Estado guardado: uma sessão a meio de um nível que entretanto mudou de tamanho é
    tratada pelas regras do progresso (índices fora do nível invalidam a sessão)."""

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

    def test_prg05_level_seven_session_in_queue_with_an_index_past_the_end_is_discarded(self):
        lv = level(7)
        state, session = self.state_with_session(lv, [len(lv.exercises)], [])
        self.assertIsNone(progress.get_session(state, lv))
        self.assertEqual(state["session"], session, "get_session não altera o estado")

    def test_prg05_level_seven_session_in_missed_with_an_index_past_the_end_is_discarded(self):
        lv = level(7)
        state, _session = self.state_with_session(lv, [0], [0, len(lv.exercises)])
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
