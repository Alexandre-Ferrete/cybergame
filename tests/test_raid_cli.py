"""Testes das opções do raid em cyberjogo.cli (especificação da fase 2, V8.8).

A interface nunca abre: `GameApp.run` é substituído. Os cenários de raid são escritos
como TOML numa pasta de conteúdo temporária (`raids/`, V8.4).
"""

import contextlib
import importlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parent.parent
REAL_CONTENT = REPO / "conteudo" / "cyber"

LEVEL_TOML = """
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

# O exemplo normativo de V8.5 em TOML: estruturalmente válido (V8.4), mas não cumpre
# as regras de equilíbrio (V8.5 diz que `balance_problems` dá uma frase EQ3).
# `@pa@` e `@pb@` são os ids dos dois perfis.
EXAMPLE_TOML = """
id = "exemplo"
title = "Auditoria de exemplo"
briefing = "O cliente pediu uma auditoria a rede do escritorio. Tens quatro turnos."
turns = 4
action_points = 2
contained_max_damage = 1

[[devices]]
id = "router"
name = "Router"

[[devices]]
id = "pc"
name = "PC"

[[devices]]
id = "nas"
name = "NAS"

[[devices]]
id = "imp"
name = "Impressora"

[[controls]]
id = "c_log"
name = "Registo do router"
text = "Guarda as ligacoes ao router."

[[controls]]
id = "c_wpa3"
name = "WPA3"
text = "Protege melhor a palavra-passe do WiFi."

[[controls]]
id = "c_usb"
name = "Bloqueio de USB"
text = "Impede pens USB desconhecidas."

[[controls]]
id = "c_inv"
name = "Inventario"
text = "Lista dos equipamentos conhecidos."

[[controls]]
id = "c_bkp"
name = "Copias de seguranca"
text = "Uma copia diaria dos ficheiros do NAS."

[[actions]]
id = "ver_wifi"
kind = "investigate"
label = "Ver clientes WiFi"
device = "router"
cost = 1
intel = "O router guarda a lista dos clientes ligados, com o MAC address de cada um."
  [[actions.variants]]
  when = ["step:a1"]
  evidence = "192.168.1.66  08:00:27:4e:66:a1  desconhecido"
  marks = { router = "suspect" }
  [[actions.variants]]
  evidence = "192.168.1.20  3c:22:fb:10:aa:01  portatil"
  marks = { router = "clean" }

[[actions]]
id = "ver_inventario"
kind = "investigate"
label = "Ver inventario"
device = "router"
cost = 1
requires = ["control:c_inv"]
intel = "O inventario diz que equipamentos deviam existir na rede."
  [[actions.variants]]
  when = ["profile:@pb@"]
  evidence = "PC da rececao: pen USB nova"
  marks = { pc = "suspect" }
  [[actions.variants]]
  evidence = "Sem novidades no inventario"

[[actions]]
id = "ver_pc"
kind = "investigate"
label = "Ver o PC"
device = "pc"
cost = 1
intel = "O dmesg mostra as mensagens do kernel, incluindo os USB ligados."
  [[actions.variants]]
  when = ["step:b1", "!done:desligar_pc"]
  evidence = "usb 1-1: new high-speed USB device number 5"
  marks = { pc = "suspect" }
  [[actions.variants]]
  evidence = "Nada de invulgar no dmesg"
  marks = { pc = "clean" }

[[actions]]
id = "mudar_wifi"
kind = "contain"
label = "Mudar a palavra-passe WiFi"
device = "router"
cost = 2
result = "Todos os clientes WiFi tiveram de voltar a ligar."
resolves = ["a1"]

[[actions]]
id = "desligar_pc"
kind = "contain"
label = "Desligar o PC"
device = "pc"
cost = 1
result = "O PC ficou desligado."
isolates = ["pc"]
damage = 1
loss = "Perdeu-se o que estava na RAM."

[[actions]]
id = "isolar_nas"
kind = "contain"
label = "Isolar o NAS"
device = "nas"
cost = 2
requires = ["done:ver_wifi"]
result = "O NAS ficou sem rede."
isolates = ["nas"]

[[actions]]
id = "repor_copia"
kind = "contain"
label = "Repor a copia"
device = "nas"
cost = 1
requires = ["control:c_bkp"]
result = "Os ficheiros voltaram ao estado de ontem."
resolves = ["a3", "b3"]

[[profiles]]
id = "@pa@"
name = "O vizinho"
tactics = ["Entra pela rede sem fios.", "Procura ficheiros partilhados."]
  [[profiles.steps]]
  id = "a1"
  text = "Entrou na rede WiFi."
  weakness = "A palavra-passe do WiFi era fraca."
  device = "router"
  debt = "A palavra-passe do WiFi continua conhecida."
  delayed_by = ["control:c_wpa3"]
  alert = "Cliente novo no router."
  blocked_alert = "O router recusou uma ligacao."
  alert_if = ["control:c_log"]
  [[profiles.steps]]
  id = "a2"
  text = "Encontrou o NAS."
  weakness = "O NAS estava aberto a toda a rede."
  device = "nas"
  damage = 1
  loss = "Lista de clientes vista."
  blocked_by = ["done:mudar_wifi"]
  [[profiles.steps]]
  id = "a3"
  text = "Copiou os ficheiros do NAS."
  weakness = "Os ficheiros nao tinham copia."
  device = "nas"
  damage = 2
  loss = "Ficheiros copiados."
  debt = "Ficheiros fora do escritorio."
  compromises = ["nas"]
  blocked_by = ["done:isolar_nas"]

[[profiles]]
id = "@pb@"
name = "A pen esquecida"
tactics = ["Usa uma pen USB.", "Fica no PC da rececao."]
  [[profiles.steps]]
  id = "b1"
  text = "A pen correu no PC."
  weakness = "O PC aceitava qualquer pen."
  device = "pc"
  debt = "O PC continua com o programa da pen."
  compromises = ["pc"]
  blocked_by = ["done:desligar_pc"]
  delayed_by = ["control:c_usb"]
  alert = "Pen USB montada no PC."
  [[profiles.steps]]
  id = "b2"
  text = "Leu os ficheiros do PC."
  weakness = "O PC tinha ficheiros sem cifra."
  device = "pc"
  damage = 1
  loss = "Ficheiros do PC lidos."
  blocked_by = ["done:desligar_pc"]
  [[profiles.steps]]
  id = "b3"
  text = "Chegou ao NAS."
  weakness = "O PC via o NAS."
  device = "nas"
  damage = 2
  loss = "Ficheiros do NAS copiados."
  debt = "Ficheiros do NAS fora do escritorio."
  compromises = ["nas"]
  blocked_by = ["done:isolar_nas"]
"""


def example_toml(pa: str = "a", pb: str = "b") -> str:
    return EXAMPLE_TOML.replace("@pa@", pa).replace("@pb@", pb)


def load_cli():
    return importlib.import_module("cyberjogo.cli")


def snapshot(folder: Path) -> dict:
    found = {}
    for path in sorted(folder.rglob("*")):
        found[str(path.relative_to(folder))] = path.read_bytes() if path.is_file() else None
    return found


class RaidCliCase(unittest.TestCase):
    """Pasta de conteúdo temporária com um nível válido e, se pedido, cenários em `raids/`."""

    def setUp(self):
        self.cli = load_cli()
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.content_dir = self.root / "conteudo"
        self.content_dir.mkdir()
        (self.content_dir / "nivel-001.toml").write_text(LEVEL_TOML, encoding="utf-8")
        self.data_dir = self.root / "dados"
        self.data_dir.mkdir()
        self.state_path = self.data_dir / "progresso.json"

    def write_raid(self, text: str, name: str = "exemplo.toml") -> Path:
        folder = self.content_dir / "raids"
        folder.mkdir(exist_ok=True)
        path = folder / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args: str) -> tuple:
        """Corre cli.run com a interface substituída; devolve (código, stdout, stderr, mock de GameApp.run)."""
        from cyberjogo.ui.app import GameApp

        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(GameApp, "run", autospec=True, return_value=None) as ui_run, \
                contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(stdout):
            code = self.cli.run(list(args))
        return code, stdout.getvalue(), stderr.getvalue(), ui_run

    def start(self, *extra: str) -> tuple:
        return self.run_cli("--conteudo", str(self.content_dir), "--estado", str(self.state_path), *extra)

    def started_app(self, *extra: str):
        """Arranca o jogo (sem interface) e devolve a aplicação que ia correr."""
        code, _stdout, stderr, ui_run = self.start(*extra)
        self.assertEqual(code, 0, stderr)
        ui_run.assert_called_once()
        return ui_run.call_args.args[0]

    def content_errors(self, stderr: str) -> list:
        return [line for line in stderr.splitlines() if line.startswith("Erro no conteúdo:")]


# =============================================================================
# Conteúdo de raid estragado
# =============================================================================

class TestBrokenRaidFileV88(RaidCliCase):
    def setUp(self):
        super().setUp()
        self.write_raid("id = ", name="mau.toml")

    def test_v8_normal_start_reports_a_content_error_and_returns_2(self):
        code, _stdout, stderr, ui_run = self.start()
        self.assertEqual(code, 2)
        self.assertTrue(self.content_errors(stderr), stderr)
        ui_run.assert_not_called()

    def test_v8_validate_reports_a_content_error_and_returns_2(self):
        code, stdout, stderr, ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 2)
        self.assertTrue(self.content_errors(stderr), stderr)
        self.assertNotIn("Conteúdo válido", stdout + stderr)
        ui_run.assert_not_called()

    def test_v8_event_summary_reports_a_content_error_and_returns_2(self):
        code, _stdout, stderr, ui_run = self.start("--resumo-registo")
        self.assertEqual(code, 2)
        self.assertTrue(self.content_errors(stderr), stderr)
        ui_run.assert_not_called()

    def test_v8_raid_option_reports_a_content_error_and_returns_2(self):
        code, _stdout, stderr, ui_run = self.start("--raid")
        self.assertEqual(code, 2)
        self.assertTrue(self.content_errors(stderr), stderr)
        ui_run.assert_not_called()

    def test_v8_glyph_test_ignores_the_broken_raid(self):
        from cyberjogo.ui import glyphs

        with mock.patch.object(glyphs.GlyphApp, "run", autospec=True, return_value=None) as glyph_run, \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            code = self.cli.run(["--teste-glifos", "--conteudo", str(self.content_dir),
                                 "--estado", str(self.state_path)])
        self.assertEqual(code, 0)
        glyph_run.assert_called_once()


# =============================================================================
# --validar
# =============================================================================

class TestValidateRaidsV88(RaidCliCase):
    def test_v8_without_raids_prints_only_the_usual_line(self):
        code, stdout, stderr, _ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stdout.strip().splitlines(), ["Conteúdo válido: 1 níveis."])
        self.assertNotIn("Raids", stdout)

    def test_v8_real_content_prints_levels_and_raids_and_returns_0(self):
        code, stdout, stderr, ui_run = self.run_cli("--validar", "--conteudo", str(REAL_CONTENT))
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stdout.strip().splitlines(), ["Conteúdo válido: 15 níveis.", "Raids válidos: 1.",
                          "Relatórios de revisão válidos: 12.", "Intros válidas: 15.",
                          "Exercícios com etiqueta: 112."])
        ui_run.assert_not_called()

    def test_v8_unbalanced_scenario_returns_2(self):
        self.write_raid(example_toml())
        code, _stdout, _stderr, ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 2)
        ui_run.assert_not_called()

    def test_v8_unbalanced_scenario_prints_raid_lines_with_an_eq_code(self):
        self.write_raid(example_toml())
        _code, _stdout, stderr, _ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        lines = [line for line in stderr.splitlines() if line.startswith("Erro no conteúdo: raid ")]
        self.assertTrue(lines, stderr)
        for line in lines:
            with self.subTest(line=line):
                self.assertTrue(line.startswith("Erro no conteúdo: raid exemplo: EQ"), line)
        # V8.5: o exemplo tem uma frase EQ3 e uma EQ8, e nenhuma EQ2 nem EQ7 (os perfis têm nomes diferentes).
        for code in ("EQ3", "EQ8"):
            with self.subTest(code=code):
                self.assertTrue(any(line.startswith(f"Erro no conteúdo: raid exemplo: {code}: ") for line in lines),
                                stderr)
        for code in ("EQ2", "EQ7"):
            with self.subTest(code=code):
                self.assertFalse(any(line.startswith(f"Erro no conteúdo: raid exemplo: {code}") for line in lines),
                                 stderr)

    def test_v8_same_name_and_tactics_give_an_eq7_line_with_both_ids(self):
        # V8.5: uma cópia do exemplo em que b fica com o name e as tactics de a tem uma frase EQ7.
        text = example_toml("vizinho", "intruso")
        text = text.replace('name = "A pen esquecida"', 'name = "O vizinho"')
        text = text.replace('tactics = ["Usa uma pen USB.", "Fica no PC da rececao."]',
                            'tactics = ["Entra pela rede sem fios.", "Procura ficheiros partilhados."]')
        self.write_raid(text)
        code, _stdout, stderr, _ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertEqual(code, 2)
        eq7 = [line for line in stderr.splitlines() if line.startswith("Erro no conteúdo: raid exemplo: EQ7: ")]
        self.assertTrue(eq7, stderr)
        self.assertTrue(any("vizinho" in line and "intruso" in line for line in eq7), eq7)

    def test_v8_unbalanced_scenario_does_not_say_the_content_is_valid(self):
        self.write_raid(example_toml())
        _code, stdout, stderr, _ui_run = self.run_cli("--validar", "--conteudo", str(self.content_dir))
        self.assertNotIn("Conteúdo válido", stdout + stderr)
        self.assertNotIn("Raids válidos", stdout + stderr)

    def test_v8_validate_does_not_import_textual(self):
        script = (
            "import sys\n"
            "from cyberjogo import cli\n"
            f"code = cli.run(['--validar', '--conteudo', {str(REAL_CONTENT)!r}])\n"
            "print('CODE', code)\n"
            "print('TEXTUAL', any(n == 'textual' or n.startswith('textual.') for n in sys.modules))\n"
        )
        done = subprocess.run(
            [sys.executable, "-B", "-c", script], cwd=REPO, capture_output=True, text=True, timeout=120,
            stdin=subprocess.DEVNULL,
        )
        self.assertIn("CODE 0", done.stdout, done.stderr[-2000:])
        self.assertIn("Raids válidos", done.stdout)
        self.assertIn("TEXTUAL False", done.stdout)


# =============================================================================
# --resumo-registo
# =============================================================================

LEVEL_EVENTS = [
    {"ts": "2026-12-20T10:00:00.000", "kind": "app_start", "level": None},
    {"ts": "2026-12-20T10:00:01.000", "kind": "level_start", "level": "t1", "format": "classic", "resumed": False},
    {"ts": "2026-12-20T10:00:05.000", "kind": "decision", "level": "t1", "index": 0, "type": "choice",
     "scored": True, "correct": True, "skipped": False},
    {"ts": "2026-12-20T10:00:30.000", "kind": "level_end", "level": "t1", "passed": True, "score": 1.0,
     "first_try": 1, "total": 1},
]
RAID_EVENTS = [
    {"ts": "2026-12-20T10:01:00.000", "kind": "raid_start", "level": "exemplo", "profile": "a"},
    {"ts": "2026-12-20T10:01:05.000", "kind": "raid_draft", "level": "exemplo", "control": "c_log", "index": 0},
    {"ts": "2026-12-20T10:01:05.000", "kind": "raid_draft", "level": "exemplo", "control": "c_inv", "index": 1},
    {"ts": "2026-12-20T10:01:10.000", "kind": "raid_action", "level": "exemplo", "turn": 1, "action": "ver_wifi",
     "type": "investigate", "ap": 1},
    {"ts": "2026-12-20T10:01:20.000", "kind": "raid_turn", "level": "exemplo", "turn": 1, "attacker": "advanced",
     "ap": 1},
    {"ts": "2026-12-20T10:01:40.000", "kind": "raid_end", "level": "exemplo", "profile": "a",
     "outcome": "contido", "damage": 0, "debt": 0},
]


class TestEventSummaryWithRaidsV88(RaidCliCase):
    TITLES = {"t1": "Nível de teste"}

    def write_events(self, log) -> None:
        text = "".join(json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n" for event in log)
        (self.data_dir / "eventos.jsonl").write_text(text, encoding="utf-8")

    def test_v8_output_is_unchanged_without_raid_events(self):
        from cyberjogo import events

        self.write_events(LEVEL_EVENTS)
        code, stdout, stderr, ui_run = self.start("--resumo-registo")
        self.assertEqual(code, 0, stderr)
        expected = events.format_summary(events.summarise(LEVEL_EVENTS), self.TITLES)
        self.assertEqual(stdout.rstrip("\n"), expected.rstrip("\n"))
        ui_run.assert_not_called()

    def test_v8_output_is_unchanged_with_raid_content_but_no_raid_events(self):
        from cyberjogo import events

        self.write_raid(example_toml())
        self.write_events(LEVEL_EVENTS)
        code, stdout, stderr, _ui_run = self.start("--resumo-registo")
        self.assertEqual(code, 0, stderr)
        expected = events.format_summary(events.summarise(LEVEL_EVENTS), self.TITLES)
        self.assertEqual(stdout.rstrip("\n"), expected.rstrip("\n"))

    def test_v8_raid_summary_follows_a_blank_line(self):
        from cyberjogo import events

        log = LEVEL_EVENTS + RAID_EVENTS
        self.write_events(log)
        code, stdout, stderr, ui_run = self.start("--resumo-registo")
        self.assertEqual(code, 0, stderr)
        levels = events.format_summary(events.summarise(log), self.TITLES).rstrip("\n")
        raids = events.format_raid_summary(events.summarise_raids(log)).rstrip("\n")
        self.assertEqual(stdout.rstrip("\n"), f"{levels}\n\n{raids}")
        self.assertIn("c_log+c_inv", stdout)
        ui_run.assert_not_called()

    def test_v8_raid_summary_creates_and_changes_no_file(self):
        self.write_events(LEVEL_EVENTS + RAID_EVENTS)
        before = snapshot(self.root)
        self.start("--resumo-registo")
        self.assertEqual(snapshot(self.root), before)


# =============================================================================
# --raid e arranque normal
# =============================================================================

class TestRaidOptionV88(RaidCliCase):
    def setUp(self):
        super().setUp()
        self.write_raid(example_toml("vizinho", "intruso"))

    def test_v8_raid_sets_the_scenarios_on_the_app(self):
        from cyberjogo import raid_content

        app = self.started_app("--raid")
        self.assertEqual(list(app.raids), raid_content.load_raids(self.content_dir))
        self.assertEqual([scenario.id for scenario in app.raids], ["exemplo"])

    def test_v8_raid_sets_start_raid(self):
        self.assertIs(self.started_app("--raid").start_raid, True)

    def test_v8_raid_without_profile_starts_the_rotation_at_0(self):
        self.assertEqual(self.started_app("--raid").raid_round, 0)

    def test_v8_raid_with_the_first_profile_gives_round_0(self):
        app = self.started_app("--raid", "vizinho")
        self.assertEqual(app.raid_round, 0)
        self.assertIs(app.start_raid, True)

    def test_v8_raid_with_the_second_profile_gives_its_position(self):
        app = self.started_app("--raid", "intruso")
        self.assertEqual(app.raid_round, 1)
        self.assertIs(app.start_raid, True)

    def test_v8_raid_profile_before_the_other_options(self):
        code, _stdout, stderr, ui_run = self.run_cli(
            "--raid", "intruso", "--conteudo", str(self.content_dir), "--estado", str(self.state_path))
        self.assertEqual(code, 0, stderr)
        self.assertEqual(ui_run.call_args.args[0].raid_round, 1)

    def test_v8_unknown_profile_returns_2_and_lists_the_valid_ids(self):
        code, _stdout, stderr, ui_run = self.start("--raid", "fantasma")
        self.assertEqual(code, 2)
        self.assertIn("vizinho", stderr)
        self.assertIn("intruso", stderr)
        ui_run.assert_not_called()

    def test_v8_normal_start_sets_the_scenarios_and_not_start_raid(self):
        app = self.started_app()
        self.assertEqual([scenario.id for scenario in app.raids], ["exemplo"])
        self.assertIs(app.start_raid, False)
        self.assertEqual(app.raid_round, 0)


class TestRaidOptionRealContentV88(RaidCliCase):
    """`--raid PERFIL` com o conteúdo entregue; os ids válidos vêm do cenário carregado."""

    def real_profile_ids(self) -> list:
        from cyberjogo import raid_content

        scenarios = raid_content.load_raids(REAL_CONTENT)
        self.assertTrue(scenarios, "o conteúdo entregue não tem cenários de raid")
        return [profile.id for profile in scenarios[0].profiles]

    def start_real(self, *extra: str) -> tuple:
        return self.run_cli("--conteudo", str(REAL_CONTENT), "--estado", str(self.state_path), *extra)

    def test_v8_each_real_profile_gives_its_position(self):
        ids = self.real_profile_ids()
        self.assertGreaterEqual(len(ids), 2)
        for position, profile_id in enumerate(ids):
            with self.subTest(profile=profile_id):
                code, _stdout, stderr, ui_run = self.start_real("--raid", profile_id)
                self.assertEqual(code, 0, stderr)
                app = ui_run.call_args.args[0]
                self.assertEqual(app.raid_round, position)
                self.assertIs(app.start_raid, True)

    def test_v8_unknown_profile_lists_every_real_id(self):
        ids = self.real_profile_ids()
        code, _stdout, stderr, ui_run = self.start_real("--raid", "zz_desconhecido")
        self.assertEqual(code, 2)
        for profile_id in ids:
            self.assertIn(profile_id, stderr)
        ui_run.assert_not_called()


class TestRaidOptionWithoutRaidsV88(RaidCliCase):
    def test_v8_raid_without_scenarios_returns_2_with_the_message(self):
        code, _stdout, stderr, ui_run = self.start("--raid")
        self.assertEqual(code, 2)
        self.assertTrue(any(line.startswith("Erro no conteúdo:") and "não há raids" in line
                            for line in stderr.splitlines()), stderr)
        self.assertIn(str(self.content_dir), stderr)
        ui_run.assert_not_called()

    def test_v8_normal_start_without_scenarios_sets_an_empty_list(self):
        app = self.started_app()
        self.assertEqual(list(app.raids), [])
        self.assertIs(app.start_raid, False)

    def test_v8_empty_raids_folder_counts_as_no_scenarios(self):
        (self.content_dir / "raids").mkdir()
        code, _stdout, stderr, ui_run = self.start("--raid")
        self.assertEqual(code, 2)
        self.assertIn("não há raids", stderr)
        ui_run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
