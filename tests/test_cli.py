"""Testes de cyberjogo.cli (especificação da fase 2, secção 6.2 [v2] e [v3], e V7.7).

`state_problem` diz se o ficheiro de estado pode ser usado; `run` chama-a antes
de `progress.load` e, havendo problema, termina com o código 2 sem abrir o jogo.

Os casos de erro são estruturais (uma pasta no lugar do ficheiro, um ficheiro no
lugar da pasta), para não dependerem de permissões: a suite pode correr como root.
[v3] A pasta sem permissão de escrita é testada substituindo `os.access`, que é a
função que a especificação manda usar para essa verificação.
"""

import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


def load_cli():
    return importlib.import_module("cyberjogo.cli")


def snapshot(folder: Path) -> dict:
    """Tudo o que existe debaixo de uma pasta: caminho relativo -> conteúdo (None nas pastas)."""
    found = {}
    for path in sorted(folder.rglob("*")):
        found[str(path.relative_to(folder))] = path.read_bytes() if path.is_file() else None
    return found


REAL_ACCESS = os.access


def deny_write(folder: Path, calls: list | None = None):
    """Substituto de `os.access`: nega a escrita em `folder` e delega tudo o resto na função real.

    Só responde False quando o modo pedido inclui `os.W_OK`, como diz a secção 6.2 [v3].
    """
    denied = os.path.realpath(folder)

    def fake_access(path, mode, **kwargs):
        try:
            same = os.path.realpath(os.fspath(path)) == denied
        except (TypeError, ValueError):
            same = False
        if calls is not None:
            calls.append((same, mode))
        if same and mode & os.W_OK:
            return False
        return REAL_ACCESS(path, mode, **kwargs)

    return mock.patch("os.access", side_effect=fake_access)


class CliCase(unittest.TestCase):
    def setUp(self):
        self.cli = load_cli()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)


class TestStateProblemUsable(CliCase):
    def problem(self, path: Path):
        if not hasattr(self.cli, "state_problem"):
            self.fail("cyberjogo.cli não tem state_problem")
        return self.cli.state_problem(path)

    def test_prg04_missing_file_in_a_writable_folder_is_usable(self):
        self.assertIsNone(self.problem(self.root / "progresso.json"))

    def test_prg04_missing_file_is_not_created(self):
        path = self.root / "progresso.json"
        self.problem(path)
        self.assertFalse(path.exists())

    def test_prg04_existing_file_is_usable(self):
        path = self.root / "progresso.json"
        path.write_text('{"schema_version": 3}', encoding="utf-8")
        self.assertIsNone(self.problem(path))

    def test_prg04_existing_file_is_left_untouched(self):
        path = self.root / "progresso.json"
        path.write_bytes(b"conte\xc3\xbado que n\xc3\xa3o \xc3\xa9 JSON")
        before = snapshot(self.root)
        self.problem(path)
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_missing_parent_folder_that_can_be_created_is_usable(self):
        self.assertIsNone(self.problem(self.root / "nova" / "progresso.json"))

    def test_prg04_several_missing_parent_folders_are_usable(self):
        self.assertIsNone(self.problem(self.root / "a" / "b" / "c" / "progresso.json"))

    def test_prg04_missing_parent_case_does_not_create_the_file(self):
        path = self.root / "nova" / "progresso.json"
        self.problem(path)
        # Pode criar a pasta; não cria mais nada.
        self.assertFalse(path.exists())
        leftovers = [p for p in self.root.rglob("*") if p.is_file()]
        self.assertEqual(leftovers, [])

    def test_prg04_folder_with_other_files_is_usable_and_untouched(self):
        (self.root / "trabalho").mkdir()
        (self.root / "trabalho" / "ex01_f.py").write_text("def f():\n    pass\n", encoding="utf-8")
        (self.root / "notas.txt").write_text("as minhas notas", encoding="utf-8")
        before = snapshot(self.root)
        self.assertIsNone(self.problem(self.root / "progresso.json"))
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_calling_twice_gives_the_same_answer(self):
        path = self.root / "nova" / "progresso.json"
        self.assertIsNone(self.problem(path))
        self.assertIsNone(self.problem(path))


class TestStateProblemUnusable(CliCase):
    def problem(self, path: Path):
        if not hasattr(self.cli, "state_problem"):
            self.fail("cyberjogo.cli não tem state_problem")
        return self.cli.state_problem(path)

    def assert_sentence(self, value) -> None:
        self.assertIsInstance(value, str)
        self.assertTrue(value.strip())

    def test_prg04_existing_folder_is_a_problem(self):
        path = self.root / "progresso.json"
        path.mkdir()
        self.assert_sentence(self.problem(path))

    def test_prg04_existing_empty_folder_is_not_renamed_or_removed(self):
        path = self.root / "estado"
        path.mkdir()
        before = snapshot(self.root)
        self.problem(path)
        self.assertTrue(path.is_dir())
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_existing_folder_with_files_keeps_its_contents(self):
        path = self.root / "estado"
        (path / "trabalho").mkdir(parents=True)
        (path / "trabalho" / "ex01_f.py").write_text("def f():\n    return 1\n", encoding="utf-8")
        (path / "progresso.json").write_text("{}", encoding="utf-8")
        before = snapshot(self.root)
        self.assert_sentence(self.problem(path))
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_the_temp_folder_itself_is_a_problem(self):
        self.assert_sentence(self.problem(self.root))

    def test_prg04_parent_that_is_a_regular_file_is_a_problem(self):
        blocker = self.root / "ficheiro"
        blocker.write_text("não sou uma pasta", encoding="utf-8")
        self.assert_sentence(self.problem(blocker / "progresso.json"))

    def test_prg04_parent_that_is_a_regular_file_is_left_untouched(self):
        blocker = self.root / "ficheiro"
        blocker.write_text("não sou uma pasta", encoding="utf-8")
        before = snapshot(self.root)
        self.problem(blocker / "progresso.json")
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_ancestor_that_is_a_regular_file_is_a_problem(self):
        blocker = self.root / "ficheiro"
        blocker.write_text("não sou uma pasta", encoding="utf-8")
        before = snapshot(self.root)
        self.assert_sentence(self.problem(blocker / "a" / "b" / "progresso.json"))
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_unusable_paths_never_raise(self):
        blocker = self.root / "ficheiro"
        blocker.write_bytes(b"")
        folder = self.root / "pasta"
        folder.mkdir()
        for path in (folder, blocker / "x.json", blocker / "a" / "x.json"):
            with self.subTest(path=str(path.relative_to(self.root))):
                self.assert_sentence(self.problem(path))

    @unittest.skipUnless(
        os.name == "posix" and hasattr(os, "geteuid") and os.geteuid() != 0,
        "as permissões não travam o root; só corre em POSIX com um utilizador normal",
    )
    def test_prg04_folder_without_write_permission_is_a_problem(self):
        folder = self.root / "so-leitura"
        folder.mkdir()
        folder.chmod(0o500)
        self.addCleanup(folder.chmod, 0o700)
        self.assert_sentence(self.problem(folder / "progresso.json"))


class TestStateProblemWriteCheckV3(CliCase):
    """[v3] A verificação de escrita usa `os.access(<pasta de path>, modo com os.W_OK)`."""

    def problem(self, path: Path):
        if not hasattr(self.cli, "state_problem"):
            self.fail("cyberjogo.cli não tem state_problem")
        return self.cli.state_problem(path)

    def assert_sentence(self, value) -> None:
        self.assertIsInstance(value, str)
        self.assertTrue(value.strip())

    def test_prg04_folder_where_os_access_denies_writing_is_a_problem(self):
        with deny_write(self.root):
            self.assert_sentence(self.problem(self.root / "progresso.json"))

    def test_prg04_existing_state_file_in_a_folder_without_write_access_is_a_problem(self):
        path = self.root / "progresso.json"
        path.write_text('{"schema_version": 3}', encoding="utf-8")
        with deny_write(self.root):
            self.assert_sentence(self.problem(path))

    def test_prg04_subfolder_where_os_access_denies_writing_is_a_problem(self):
        folder = self.root / "so-leitura"
        folder.mkdir()
        with deny_write(folder):
            self.assert_sentence(self.problem(folder / "progresso.json"))

    def test_prg04_new_folder_where_os_access_denies_writing_is_a_problem(self):
        # A pasta ainda não existe: pode ser criada, mas depois não permite escrita.
        folder = self.root / "nova"
        with deny_write(folder):
            self.assert_sentence(self.problem(folder / "progresso.json"))

    def test_prg04_os_access_is_asked_about_the_folder_with_a_mode_that_includes_w_ok(self):
        calls = []
        with deny_write(self.root, calls):
            self.problem(self.root / "progresso.json")
        modes = [mode for same, mode in calls if same]
        self.assertTrue(modes, "state_problem não chamou os.access para a pasta do ficheiro de estado")
        self.assertTrue(any(mode & os.W_OK for mode in modes), modes)

    def test_prg04_denied_folder_is_left_untouched(self):
        (self.root / "notas.txt").write_text("as minhas notas", encoding="utf-8")
        before = snapshot(self.root)
        with deny_write(self.root):
            self.problem(self.root / "progresso.json")
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_write_denied_in_another_folder_is_not_a_problem(self):
        # Controlo: só conta a pasta do ficheiro de estado.
        other = self.root / "outra"
        other.mkdir()
        mine = self.root / "minha"
        mine.mkdir()
        with deny_write(other):
            self.assertIsNone(self.problem(mine / "progresso.json"))

    def test_prg04_same_folder_is_usable_again_when_os_access_allows_writing(self):
        path = self.root / "progresso.json"
        with deny_write(self.root):
            self.assert_sentence(self.problem(path))
        self.assertIsNone(self.problem(path))


class TestRunStateCheck(CliCase):
    """Um progresso que não pode ser guardado é dito antes de abrir o jogo, em qualquer das áreas."""

    def run_cli(self, folder: Path) -> tuple:
        """Joga com `--estados folder`, sem abrir o servidor: (código, stderr, mock do servidor, mock do load)."""
        from cyberjogo import progress
        from cyberjogo.web import server

        stderr = io.StringIO()
        with mock.patch.object(server, "serve", return_value=None) as serve, \
                mock.patch.object(progress, "load", wraps=progress.load) as load, \
                contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            code = self.cli.run(["--estados", str(folder)])
        return code, stderr.getvalue(), serve, load

    def assert_refused(self, folder: Path, state: Path) -> None:
        code, stderr, serve, _load = self.run_cli(folder)
        self.assertEqual(code, 2)
        self.assertEqual(stderr.splitlines(), [f"Erro no estado: {self.cli.state_problem(state)}"])
        serve.assert_not_called()

    def test_prg04_a_folder_in_place_of_the_state_is_refused_and_kept(self):
        for area in ("base", "cyber", "devops", "backend", "frontend"):
            with self.subTest(area):
                root = self.root / area
                work = root / area / "progresso.json" / "trabalho"
                work.mkdir(parents=True)
                (work / "ex01_f.py").write_text("def f():\n    return 1\n", encoding="utf-8")
                self.assert_refused(root, root / area / "progresso.json")
                self.assertEqual((work / "ex01_f.py").read_text(encoding="utf-8"), "def f():\n    return 1\n")

    def test_prg04_a_file_in_place_of_the_folder_is_refused_and_kept(self):
        blocker = self.root / "ficheiro"
        blocker.write_text("não sou uma pasta", encoding="utf-8")
        self.assert_refused(blocker, blocker / "base" / "progresso.json")
        self.assertEqual(blocker.read_text(encoding="utf-8"), "não sou uma pasta")

    def test_prg04_the_state_is_checked_before_it_is_read(self):
        (self.root / "base" / "progresso.json").mkdir(parents=True)
        self.run_cli(self.root)[3].assert_not_called()

    def test_prg04_a_usable_folder_opens_the_game(self):
        for folder in (self.root, self.root / "nova" / "outra"):
            with self.subTest(folder):
                code, stderr, serve, load = self.run_cli(folder)
                self.assertEqual((code, stderr), (0, ""))
                serve.assert_called_once()
                self.assertEqual(load.call_count, 5)

    def test_prg04_a_folder_without_write_access_is_refused_and_the_state_is_kept(self):
        # [v3] Sem depender das permissões reais.
        path = self.root / "base" / "progresso.json"
        path.parent.mkdir()
        path.write_bytes(b"conte\xc3\xbado antigo")
        with deny_write(path.parent):
            self.assert_refused(self.root, path)
        self.assertEqual(path.read_bytes(), b"conte\xc3\xbado antigo")


# --------------------------------------------------------------------------
# V7.7: argumentos novos
# --------------------------------------------------------------------------

REPO = Path(__file__).resolve().parent.parent

CLASSIC_LEVEL_TOML = """
id = "t1"
world = 1
number = 1
title = "Nível de teste"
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
"""

CASE_LEVEL_TOML = """
id = "t1"
world = 1
number = 1
title = "Pedido de teste"
kind = "lesson"
roadmap = "Tópico"
reference = "Cartão de consulta."
format = "case"
ticket = 1
hook = "{hook}"
minutes = 8

[[cards]]
title = "Cartão"
text = "Texto"

[guess]
prompt = "Desligo o portátil?"
options = ["Sim", "Não"]
consequences = ["A memória perde-se.", "A memória fica."]
teach = "A RAM é volátil."

[[exercises]]
type = "choice"
prompt = "Que componente perde o conteúdo?"
options = ["RAM", "Disco"]
answer = 0
explanation = "A RAM é volátil."
"""


def words(n: int) -> str:
    return " ".join(["palavra"] * n)


class V7CliCase(CliCase):
    def setUp(self):
        super().setUp()
        self.content_dir = self.root / "conteudo"
        self.content_dir.mkdir()
        self.data_dir = self.root / "dados"
        self.data_dir.mkdir()
        self.state_path = self.data_dir / "progresso.json"

    def write_level(self, text: str, name: str = "nivel-001.toml") -> Path:
        path = self.content_dir / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args: str) -> tuple:
        """Corre cli.run com o servidor substituído; devolve (código, stdout, stderr, servidor, load)."""
        from cyberjogo import progress
        from cyberjogo.web import server

        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(server, "serve", return_value=None) as ui_run, \
                mock.patch.object(progress, "load", wraps=progress.load) as load, \
                contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(stdout):
            code = self.cli.run(list(args))
        return code, stdout.getvalue(), stderr.getvalue(), ui_run, load


class TestEventSummaryV7(V7CliCase):
    def write_events(self) -> None:
        base = "2026-12-20T10:00:"
        lines = [
            {"ts": base + "00.000", "kind": "app_start", "level": None},
            {"ts": base + "01.000", "kind": "level_start", "level": "t1", "format": "classic", "resumed": False},
            {"ts": base + "05.000", "kind": "decision", "level": "t1", "index": 0, "type": "choice",
             "scored": True, "correct": True, "skipped": False},
            {"ts": base + "30.000", "kind": "level_end", "level": "t1", "passed": True, "score": 1.0,
             "first_try": 1, "total": 1},
        ]
        text = "".join(json.dumps(line, ensure_ascii=False, sort_keys=True) + "\n" for line in lines)
        (self.data_dir / "eventos.jsonl").write_text(text, encoding="utf-8")

    def test_v7_prints_the_summary_and_returns_0(self):
        self.write_level(CLASSIC_LEVEL_TOML)
        self.write_events()
        code, stdout, _stderr, ui_run, _load = self.run_cli(
            "--resumo-registo", "--conteudo", str(self.content_dir), "--estado", str(self.state_path)
        )
        self.assertEqual(code, 0)
        self.assertIn("t1", stdout)
        self.assertIn("Nível de teste", stdout)
        self.assertNotIn("Ainda não há", stdout)
        ui_run.assert_not_called()

    def test_v7_creates_and_changes_no_file(self):
        self.write_level(CLASSIC_LEVEL_TOML)
        self.write_events()
        before = snapshot(self.root)
        self.run_cli("--resumo-registo", "--conteudo", str(self.content_dir), "--estado", str(self.state_path))
        self.assertEqual(snapshot(self.root), before)

    def test_v7_without_a_log_says_there_is_nothing_yet(self):
        self.write_level(CLASSIC_LEVEL_TOML)
        before = snapshot(self.root)
        code, stdout, _stderr, ui_run, _load = self.run_cli(
            "--resumo-registo", "--conteudo", str(self.content_dir), "--estado", str(self.state_path)
        )
        self.assertEqual(code, 0)
        self.assertIn("Ainda não há", stdout)
        ui_run.assert_not_called()
        self.assertEqual(snapshot(self.root), before)

    def test_v7_content_error_returns_2(self):
        self.write_level("id = ")
        self.write_events()
        code, _stdout, _stderr, ui_run, _load = self.run_cli(
            "--resumo-registo", "--conteudo", str(self.content_dir), "--estado", str(self.state_path)
        )
        self.assertEqual(code, 2)
        ui_run.assert_not_called()


class TestEventSummaryOfADamagedLogV717(V7CliCase):
    """V7.17: `--resumo-registo` nunca rebenta com um registo editado à mão."""

    GOOD = [
        {"ts": "2026-12-20T10:00:00.000", "kind": "app_start", "level": None},
        {"ts": "2026-12-20T10:00:01.000", "kind": "level_start", "level": "t1", "format": "classic",
         "resumed": False},
        {"ts": "2026-12-20T10:00:05.000", "kind": "decision", "level": "t1", "index": 0, "type": "choice",
         "scored": True, "correct": True, "skipped": False},
        {"ts": "2026-12-20T10:00:30.000", "kind": "level_end", "level": "t1", "passed": True, "score": 1.0,
         "first_try": 1, "total": 1},
    ]
    BAD = [
        "[" * 200_000,
        json.dumps({"ts": "2026-12-20T10:00:03.000+00:00", "kind": "decision", "level": "t1", "index": 1,
                    "type": "choice", "scored": True, "correct": False, "skipped": False}),
    ]

    def setUp(self):
        super().setUp()
        self.write_level(CLASSIC_LEVEL_TOML)
        good = [json.dumps(line, ensure_ascii=False, sort_keys=True) for line in self.GOOD]
        lines = good[:2] + [self.BAD[0]] + good[2:3] + [self.BAD[1]] + good[3:]
        text = "".join(line + "\n" for line in lines)
        (self.data_dir / "eventos.jsonl").write_text(text, encoding="utf-8")

    def args(self) -> list:
        return ["--resumo-registo", "--conteudo", str(self.content_dir), "--estado", str(self.state_path)]

    def test_v7_17_returns_0_and_prints_the_summary_of_the_valid_lines(self):
        from cyberjogo import events

        code, stdout, stderr, ui_run, _load = self.run_cli(*self.args())
        self.assertEqual(code, 0, stderr)
        expected = events.format_summary(events.summarise(self.GOOD), {"t1": "Nível de teste"})
        self.assertIn(expected.strip(), stdout)
        self.assertNotIn("Ainda não há", stdout)
        self.assertNotIn("Traceback", stdout + stderr)
        ui_run.assert_not_called()

    def test_v7_17_command_line_run_shows_no_traceback(self):
        done = subprocess.run(
            [sys.executable, "-B", "-m", "cyberjogo", *self.args()],
            cwd=REPO, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
        )
        self.assertEqual(done.returncode, 0, done.stderr[-2000:])
        self.assertNotIn("Traceback", done.stdout + done.stderr)
        self.assertIn("t1", done.stdout)
        self.assertNotIn("Ainda não há", done.stdout)

    def test_v7_17_damaged_log_is_not_changed(self):
        before = snapshot(self.root)
        self.run_cli(*self.args())
        self.assertEqual(snapshot(self.root), before)


class TestValidateCaseLevelV7(V7CliCase):
    def test_v7_hook_over_the_word_cap_returns_2_with_a_message(self):
        path = self.write_level(CASE_LEVEL_TOML.format(hook=words(31)))
        code, stdout, stderr, ui_run, _load = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 2)
        output = stdout + stderr
        self.assertIn(path.name, output)
        self.assertIn("'hook'", output)
        self.assertNotIn("Conteúdo válido", output)
        ui_run.assert_not_called()

    def test_v7_valid_case_level_is_accepted(self):
        self.write_level(CASE_LEVEL_TOML.format(hook=words(25)))
        code, stdout, stderr, _ui_run, _load = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 0, stderr)
        self.assertIn("Conteúdo válido", stdout)


if __name__ == "__main__":
    unittest.main()
