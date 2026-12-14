"""Testes de cyberjogo.cli (especificação da fase 2, secção 6.2 [v2] e [v3]).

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
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"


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
    def run_cli(self, state_path: Path) -> tuple:
        """Corre cli.run sem deixar abrir a interface; devolve (código, stderr, mock da UI, mock do load)."""
        from cyberjogo import progress
        from cyberjogo.ui.app import GameApp

        stderr = io.StringIO()
        with mock.patch.object(GameApp, "run", autospec=True, return_value=None) as ui_run, \
                mock.patch.object(progress, "load", wraps=progress.load) as load, \
                contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            code = self.cli.run(["--conteudo", str(REAL_CONTENT), "--estado", str(state_path)])
        return code, stderr.getvalue(), ui_run, load

    def state_error_lines(self, stderr: str) -> list:
        return [line for line in stderr.splitlines() if line.startswith("Erro no estado:")]

    def test_prg04_state_path_that_is_a_folder_returns_2(self):
        folder = self.root / "estado"
        folder.mkdir()
        code, _stderr, _ui_run, _load = self.run_cli(folder)
        self.assertEqual(code, 2)

    def test_prg04_state_path_that_is_a_folder_writes_the_error_line(self):
        folder = self.root / "estado"
        folder.mkdir()
        _code, stderr, _ui_run, _load = self.run_cli(folder)
        lines = self.state_error_lines(stderr)
        self.assertEqual(len(lines), 1, stderr)
        self.assertTrue(lines[0][len("Erro no estado:"):].strip())

    def test_prg04_error_line_carries_the_sentence_of_state_problem(self):
        folder = self.root / "estado"
        folder.mkdir()
        _code, stderr, _ui_run, _load = self.run_cli(folder)
        self.assertIn(f"Erro no estado: {self.cli.state_problem(folder)}", stderr.splitlines())

    def test_prg04_state_path_that_is_a_folder_does_not_start_the_ui(self):
        folder = self.root / "estado"
        folder.mkdir()
        _code, _stderr, ui_run, _load = self.run_cli(folder)
        ui_run.assert_not_called()

    def test_prg04_state_problem_is_checked_before_progress_load(self):
        folder = self.root / "estado"
        folder.mkdir()
        _code, _stderr, _ui_run, load = self.run_cli(folder)
        load.assert_not_called()

    def test_prg04_state_path_that_is_a_folder_gives_no_traceback(self):
        folder = self.root / "estado"
        folder.mkdir()
        _code, stderr, _ui_run, _load = self.run_cli(folder)
        self.assertNotIn("Traceback", stderr)

    def test_prg04_folder_used_as_state_path_is_left_as_it_was(self):
        folder = self.root / "estado"
        (folder / "trabalho").mkdir(parents=True)
        (folder / "trabalho" / "ex01_f.py").write_text("def f():\n    return 1\n", encoding="utf-8")
        before = snapshot(self.root)
        self.run_cli(folder)
        self.assertEqual(snapshot(self.root), before)

    def test_prg04_parent_that_is_a_regular_file_returns_2_without_ui(self):
        blocker = self.root / "ficheiro"
        blocker.write_text("não sou uma pasta", encoding="utf-8")
        code, stderr, ui_run, _load = self.run_cli(blocker / "progresso.json")
        self.assertEqual(code, 2)
        self.assertEqual(len(self.state_error_lines(stderr)), 1, stderr)
        self.assertNotIn("Traceback", stderr)
        ui_run.assert_not_called()
        self.assertEqual(blocker.read_text(encoding="utf-8"), "não sou uma pasta")

    def test_prg04_usable_state_path_starts_the_ui_without_a_state_error(self):
        # Controlo: com um caminho utilizável o jogo abre e não há erro de estado.
        code, stderr, ui_run, load = self.run_cli(self.root / "progresso.json")
        self.assertEqual(code, 0)
        self.assertEqual(self.state_error_lines(stderr), [])
        ui_run.assert_called_once()
        load.assert_called_once()

    def test_prg04_usable_state_path_in_a_new_folder_starts_the_ui(self):
        code, stderr, ui_run, _load = self.run_cli(self.root / "nova" / "progresso.json")
        self.assertEqual(code, 0)
        self.assertEqual(self.state_error_lines(stderr), [])
        ui_run.assert_called_once()


    # [v3] Pasta sem permissão de escrita, sem depender das permissões reais.

    def test_prg04_folder_without_write_access_returns_2(self):
        with deny_write(self.root):
            code, _stderr, _ui_run, _load = self.run_cli(self.root / "progresso.json")
        self.assertEqual(code, 2)

    def test_prg04_folder_without_write_access_writes_the_error_line(self):
        with deny_write(self.root):
            _code, stderr, _ui_run, _load = self.run_cli(self.root / "progresso.json")
        lines = [line for line in stderr.splitlines() if line.startswith("Erro no estado: ")]
        self.assertEqual(len(lines), 1, stderr)
        self.assertTrue(lines[0][len("Erro no estado: "):].strip())
        self.assertNotIn("Traceback", stderr)

    def test_prg04_folder_without_write_access_does_not_open_the_game(self):
        with deny_write(self.root):
            _code, _stderr, ui_run, load = self.run_cli(self.root / "progresso.json")
        ui_run.assert_not_called()
        load.assert_not_called()

    def test_prg04_folder_without_write_access_creates_no_state_file(self):
        with deny_write(self.root):
            self.run_cli(self.root / "progresso.json")
        self.assertEqual(snapshot(self.root), {})

    def test_prg04_existing_state_in_a_folder_without_write_access_returns_2_and_is_kept(self):
        path = self.root / "progresso.json"
        path.write_bytes(b"conte\xc3\xbado antigo")
        with deny_write(self.root):
            code, stderr, ui_run, load = self.run_cli(path)
        self.assertEqual(code, 2)
        self.assertEqual(len(self.state_error_lines(stderr)), 1, stderr)
        ui_run.assert_not_called()
        load.assert_not_called()
        self.assertEqual(snapshot(self.root), {"progresso.json": b"conte\xc3\xbado antigo"})


if __name__ == "__main__":
    unittest.main()
