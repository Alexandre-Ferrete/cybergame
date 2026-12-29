"""Regras de arquitetura (especificação da fase 2, versão 4, secção 0, V7.1 e V8.1).

O código-fonte é lido com `ast`, sem importar nem executar nenhum módulo do jogo:
dependências entre módulos, que bibliotecas de fora se usam e a proibição de
ler o relógio nos módulos de lógica.
"""

import ast
import sys
import unittest
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent.parent / "cyberjogo"

# Secção 0, V7.1 e V8.1: módulos do jogo que cada módulo de lógica pode importar.
ALLOWED = {
    "areas": set(),
    "raid_balance": {"raid"},
    "model": set(),
    "art": {"model"},
    "events": set(),
    "content": {"model", "art", "practice"},
    "grading": {"model", "practice"},
    "practice": set(),
    "runner": {"model"},
    "delivery": {"model"},
    "workspace": {"model"},
    "weekly": set(),
    "rewards": {"weekly"},
    "progress": {"model", "weekly", "rewards"},
    "raid": set(),                      # V8.12
    "raid_content": {"raid", "content"},
    "review": set(),
    "spaced": {"progress"},
    "review_content": {"review", "content", "model"},
    "intro_content": {"content", "model"},
    "tag_content": {"content", "model"},
    "results": set(),
    "players": set(),
    "lab": set(),                       # o único módulo que fala com o Docker
    "roadmap": {"content", "tag_content"},
    "sheet": {"model", "progress", "rewards", "tag_content"},
}
LOGIC_MODULES = tuple(ALLOWED)
FREE_MODULES = ("cli", "__main__")          # podem importar tudo
CLOCK_ATTRIBUTES = {"now", "today", "utcnow"}
TIME_FUNCTIONS = {"time", "localtime"}
DYNAMIC_IMPORTERS = {"import_module", "__import__"}


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def dynamic_import_names(tree: ast.AST) -> list:
    """Nomes pedidos com `importlib.import_module("...")` ou `__import__("...")` com texto literal."""
    names = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        called = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        first = node.args[0]
        if called in DYNAMIC_IMPORTERS and isinstance(first, ast.Constant) and isinstance(first.value, str):
            names.append(first.value)
    return names


def absolute_imports(tree: ast.AST) -> list:
    """Nomes completos dos módulos importados de forma absoluta (`import a.b`, `from a.b import c`)."""
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names += [f"{node.module}.{alias.name}" for alias in node.names]
    return names + dynamic_import_names(tree)


def game_imports(tree: ast.AST) -> set:
    """Módulos do jogo importados por um ficheiro que está diretamente em `cyberjogo/`.

    Devolve o primeiro nome depois de `cyberjogo` (por exemplo `model`, `web`). Os
    imports relativos (`from . import x`, `from .x import y`) contam da mesma forma.
    """
    found = set()
    for name in absolute_imports(tree):
        parts = name.split(".")
        if parts[0] == "cyberjogo" and len(parts) > 1:
            found.add(parts[1])
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level >= 1:
            if node.module:
                found.add(node.module.split(".")[0])
            else:
                found.update(alias.name for alias in node.names)
    return found


def top_level_libraries(tree: ast.AST) -> set:
    """Primeiro nome de cada módulo importado de forma absoluta."""
    return {name.split(".")[0] for name in absolute_imports(tree)}


def clock_calls(tree: ast.AST) -> list:
    """Chamadas que leem o relógio, como texto `linha N: nome`.

    Contam `.now(`, `.today(` e `.utcnow(` sobre qualquer objeto, e `time.time(` e
    `time.localtime(`.
    """
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
            continue
        func = node.func
        on_time_module = isinstance(func.value, ast.Name) and func.value.id == "time"
        if func.attr in CLOCK_ATTRIBUTES:
            found.append(f"linha {node.lineno}: .{func.attr}()")
        elif func.attr in TIME_FUNCTIONS and on_time_module:
            found.append(f"linha {node.lineno}: time.{func.attr}()")
    return found


class TestCheckers(unittest.TestCase):
    """Os próprios verificadores apanham o que devem (senão os testes de baixo passavam sempre)."""

    def test_game_imports_finds_every_form_of_import(self):
        cases = {
            "import cyberjogo.model": {"model"},
            "import cyberjogo.web.game as g": {"web"},
            "from cyberjogo import weekly, rewards": {"weekly", "rewards"},
            "from cyberjogo.model import Level": {"model"},
            "from . import progress": {"progress"},
            "from .content import load_levels": {"content"},
            "def f():\n    from cyberjogo import runner\n": {"runner"},
            "import importlib\nm = importlib.import_module('cyberjogo.grading')": {"grading"},
            "m = __import__('cyberjogo.delivery')": {"delivery"},
            "import json\nfrom pathlib import Path\nimport cyberjogo": set(),
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(game_imports(ast.parse(source)), expected)

    def test_top_level_libraries_finds_textual_and_rich(self):
        cases = {
            "import textual": {"textual"},
            "from textual.app import App": {"textual"},
            "import rich.text as t": {"rich"},
            "from rich import print": {"rich"},
            "def f():\n    import textual.widgets\n": {"textual"},
            "import importlib\nimportlib.import_module('textual.app')": {"importlib", "textual"},
            "import json": {"json"},
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(top_level_libraries(ast.parse(source)), expected)

    def test_clock_calls_finds_each_forbidden_form(self):
        sources = (
            "from datetime import datetime\nx = datetime.now()",
            "import datetime\nx = datetime.datetime.now()",
            "import datetime as dt\nx = dt.datetime.utcnow()",
            "from datetime import date\nx = date.today()",
            "from datetime import datetime\nx = datetime.today()",
            "import time\nx = time.time()",
            "import time\nx = time.localtime()",
            "def f(clock):\n    return clock.now().date()",
        )
        for source in sources:
            with self.subTest(source=source):
                self.assertEqual(len(clock_calls(ast.parse(source))), 1)

    def test_clock_calls_ignores_what_is_allowed(self):
        sources = (
            "def f(now):\n    return now.isoformat(timespec='seconds')",
            "def f(today):\n    return today.isoformat()",
            "import time\nx = time.monotonic()\ntime.sleep(0)",
            "def f(now, today):\n    return now.date() == today",
            "from datetime import date\nx = date.fromisoformat('2026-01-05')",
            "now = 1\ntoday = 2\nx = {'now': now}",
        )
        for source in sources:
            with self.subTest(source=source):
                self.assertEqual(clock_calls(ast.parse(source)), [])


class TestModuleDependencies(unittest.TestCase):
    def test_v7_new_modules_are_in_the_rules(self):
        # V7.1: art e events entram nas regras de dependências, do Textual e do relógio.
        self.assertIn("art", LOGIC_MODULES)
        self.assertIn("events", LOGIC_MODULES)
        self.assertEqual(ALLOWED["content"], {"model", "art", "practice"})

    def test_v7_art_does_no_io(self):
        # V7.1: art não faz I/O (não abre ficheiros nem importa os módulos de I/O habituais).
        tree = parse(PACKAGE / "art.py")
        self.assertEqual(top_level_libraries(tree) & {"os", "pathlib", "io", "json", "shutil"}, set())
        calls = [
            node.func.id for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        ]
        self.assertNotIn("open", calls)
        self.assertNotIn("print", calls)

    def test_v8_raid_modules_are_in_the_rules(self):
        # V8.1 e V8.12: raid não importa nenhum módulo do jogo; raid_content importa raid e content.
        self.assertIn("raid", LOGIC_MODULES)
        self.assertIn("raid_content", LOGIC_MODULES)
        self.assertEqual(ALLOWED["raid"], set())
        self.assertEqual(ALLOWED["raid_content"], {"raid", "content"})

    def test_v8_raid_does_no_io(self):
        # V8.1: raid não importa os módulos de I/O habituais nem chama open ou print.
        tree = parse(PACKAGE / "raid.py")
        self.assertEqual(top_level_libraries(tree) & {"os", "pathlib", "io", "json", "tomllib"},
                         set())
        calls = [
            node.func.id for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        ]
        self.assertNotIn("open", calls)
        self.assertNotIn("print", calls)

    def test_every_logic_module_exists(self):
        for name in LOGIC_MODULES + FREE_MODULES:
            with self.subTest(module=name):
                self.assertTrue((PACKAGE / f"{name}.py").is_file())

    def test_logic_modules_only_import_the_game_modules_they_are_allowed(self):
        for name, allowed in ALLOWED.items():
            with self.subTest(module=name):
                imported = game_imports(parse(PACKAGE / f"{name}.py"))
                self.assertLessEqual(imported, allowed, f"{name} importa {sorted(imported - allowed)}")

    def test_no_logic_module_imports_the_interface(self):
        for name in LOGIC_MODULES:
            with self.subTest(module=name):
                self.assertNotIn("web", game_imports(parse(PACKAGE / f"{name}.py")))

    def test_allowed_dependencies_have_no_cycles(self):
        # Controlo da própria tabela: seguir as dependências permitidas nunca volta ao início.
        def reachable(name: str) -> set:
            seen, todo = set(), list(ALLOWED[name])
            while todo:
                current = todo.pop()
                if current not in seen:
                    seen.add(current)
                    todo += ALLOWED[current]
            return seen

        for name in ALLOWED:
            with self.subTest(module=name):
                self.assertNotIn(name, reachable(name))


# Corre dentro do contentor dos exercícios, com as bibliotecas que o Dockerfile lá instala, e nunca no computador do jogador.
INSIDE_THE_LAB = {PACKAGE / "lab_image" / "nuvem.py": {"boto3", "botocore", "moto", "werkzeug"},
                  PACKAGE / "lab_image" / "corre.py": {"app", "werkzeug"}, PACKAGE / "lab_image" / "prova.py": {"app"},
                  PACKAGE / "lab_image" / "pagina.py": {"sitio"}}


class TestLibraries(unittest.TestCase):
    def test_only_the_server_uses_libraries_from_outside(self):
        for path in sorted(PACKAGE.rglob("*.py")):
            if path == PACKAGE / "web" / "server.py":
                continue
            with self.subTest(file=str(path.relative_to(PACKAGE))):
                self.assertEqual(top_level_libraries(parse(path)) - sys.stdlib_module_names - {"cyberjogo"} - INSIDE_THE_LAB.get(path, set()), set())

    def test_the_game_never_imports_what_only_runs_inside_the_lab(self):
        for path in sorted(PACKAGE.rglob("*.py")):
            if path.parent.name != "lab_image":
                with self.subTest(file=str(path.relative_to(PACKAGE))):
                    self.assertNotIn("lab_image", " ".join(ast.unparse(node) for node in ast.walk(parse(path)) if isinstance(node, (ast.Import, ast.ImportFrom))))


class TestLogicDoesNotReadTheClock(unittest.TestCase):
    def test_logic_modules_never_call_now_today_utcnow_or_time(self):
        for name in LOGIC_MODULES:
            with self.subTest(module=name):
                self.assertEqual(clock_calls(parse(PACKAGE / f"{name}.py")), [])


if __name__ == "__main__":
    unittest.main()
