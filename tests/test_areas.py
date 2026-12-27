"""Um só jogo com várias áreas: conteúdo, textos, linha de comandos e servidor (docs/areas.md)."""

import contextlib
import http.client
import io
import json
import re
import tempfile
import threading
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

import uvicorn

from cyberjogo import areas, cli, content, intro_content, progress, rewards, tag_content
from cyberjogo.ui.app import GameApp
from cyberjogo.web import game as web_game
from cyberjogo.web import server
from tests import ui_helpers as ui

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "conteudo"
AREAS = areas.load_areas(CONTENT)
BY_ID = {area.id: area for area in AREAS}
NOW = datetime(2026, 5, 4, 9, 0)
LAB_ROUTES = ("open", "prepare", "read", "write", "resize", "check")
SOURCES = "\n".join(path.read_text(encoding="utf-8") for path in (ROOT / "cyberjogo").rglob("*")
                    if path.suffix in (".py", ".js"))


class TestAreas(unittest.TestCase):
    def write(self, **files):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name, text in files.items():
            (Path(folder.name) / name).mkdir()
            (Path(folder.name) / name / "area.toml").write_text(text, encoding="utf-8")
        return Path(folder.name)

    def test_order_and_room_for_more(self):
        self.assertEqual([(area.id, area.soon) for area in AREAS],
                         [("base", False), ("cyber", False), ("devops", False), ("backend", True), ("frontend", True),
                          ("ai-engineer", True)])
        self.assertEqual([area.id for area in AREAS if area.common], ["base"])

    def test_progress_stays_where_each_game_already_kept_it(self):
        with mock.patch.object(Path, "home", return_value=Path("/casa")):
            self.assertEqual(BY_ID["cyber"].state_path, Path("/casa/.cyberjogo/progresso.json"))
            self.assertEqual(BY_ID["devops"].state_path, Path("/casa/.devopsjogo/progresso.json"))

    def test_two_areas_never_share_the_progress(self):
        same = 'nome = "X"\nordem = 1\nestado = ".x"\n'
        with self.assertRaisesRegex(areas.AreaError, "mesma pasta"):
            areas.load_areas(self.write(a=same, b=same))

    def test_a_broken_area_is_reported_with_its_file(self):
        for text in ("nome", 'nome = "X"\nordem = 1\n', 'nome = "X"\nordem = 1\nestado = ".x"\noutro = 1\n'):
            with self.subTest(text), self.assertRaisesRegex(areas.AreaError, "area.toml"):
                areas.load_areas(self.write(a=text))

    def test_chapters_must_exist_and_come_from_a_shared_folder(self):
        shared = 'nome = "C"\nordem = 0\nestado = ".c"\ncomum = true\n[mundos]\n1 = "Um"\n'
        other = 'nome = "O"\nordem = 1\nestado = ".o"\n[mundos]\n1 = "Um"\n'
        area = 'nome = "X"\nordem = 2\nestado = ".x"\ncapitulos = %s\n[mundos]\n1 = "Um"\n'
        self.assertEqual(areas.load_areas(self.write(c=shared, o=other, x=area % '["c:1", "1"]'))[2].chapters, ("c:1", "1"))
        for wrong in ('["c:2"]', '["o:1"]', '["z:1"]', '["2"]', '["c:um"]', '["c:1", "c:1"]', "[1.5]"):
            with self.subTest(wrong), self.assertRaisesRegex(areas.AreaError, "capítulo"):
                areas.load_areas(self.write(c=shared, o=other, x=area % wrong))

    def test_every_replaced_text_exists_in_the_engine(self):
        # Um texto mudado no motor e esquecido no area.toml voltaria a falar de atacantes em DevOps.
        for area in AREAS:
            for text in area.texts:
                with self.subTest(area=area.id, text=text):
                    self.assertTrue(f'"{text}"' in SOURCES or f"'{text}'" in SOURCES)

    def test_every_rank_has_a_name_in_devops(self):
        names = [BY_ID["devops"].say(name) for _threshold, name in rewards.RANKS]
        self.assertEqual(names, ["Estagiário", "Operador L1", "Operador L2", "Operador L3", "SRE",
                                 "Arquiteto de Plataforma"])

    def test_every_area_has_tags_intros_and_faces(self):
        page = (ROOT / "cyberjogo/web/templates/game.html").read_text(encoding="utf-8")
        for area in AREAS:
            if area.soon:
                continue
            with self.subTest(area.id):
                levels = content.load_levels(area.folder)
                tags = tag_content.load_tags(area.folder, levels)
                self.assertEqual(set(tags), {level.id for level in levels if level.exercises})
                self.assertEqual(set(intro_content.load_intros(area.folder, levels)), {level.id for level in levels})
                game = web_game.WebGame(levels, [], progress.new_state(NOW), self.write() / "p.json", area=area)
                if any((area.folder / "revisoes").glob("*.toml")):
                    self.assertIn(area.reviewer, game.narrative.characters)
                for who in game.narrative.characters:
                    self.assertIn(f'id="av-{who}"', page)


class TestTerminal(unittest.IsolatedAsyncioTestCase):
    async def test_the_terminal_speaks_the_language_of_the_area(self):
        area = BY_ID["devops"]
        areas.use(area)
        self.addCleanup(areas.use, None)
        state = progress.new_state(NOW)
        state["xp"] = 1500
        with tempfile.TemporaryDirectory() as folder:
            app = GameApp(content.load_levels(area.folder), state, Path(folder) / "p.json", None)
            app.clock, app.animations = (lambda: NOW), False
            async with app.run_test(size=ui.SIZE) as pilot:
                await pilot.pause()
                text = "\n".join("".join(part.text for part in strip) for strip in app.screen._compositor.render_strips())
        self.assertIn("Operador L1", text)
        self.assertNotIn("Analista", text)


class TestCommand(unittest.TestCase):
    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = cli.run(list(argv))
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_validate_covers_every_area(self):
        code, out, _err = self.run_cli("--validar")
        self.assertEqual((code, out.count("Conteúdo válido: 15 níveis.")), (0, 2))
        self.assertEqual(self.run_cli("--validar", "--area", "devops")[1].count("Conteúdo válido"), 1)

    def test_unknown_or_empty_areas_are_refused(self):
        for name in ("outra", "backend"):
            code, _out, err = self.run_cli("--area", name, "--validar")
            self.assertEqual(code, 2)
            self.assertIn("cyber, devops", err)

    def test_an_area_of_labs_only_opens_in_the_browser(self):
        with mock.patch.object(GameApp, "run") as opened:
            code, _out, err = self.run_cli("--area", "base")
        self.assertEqual(code, 2)
        self.assertIn("--web", err)
        opened.assert_not_called()

    def test_options_of_one_area_do_not_go_with_the_browser(self):
        for extra in (("--area", "cyber"), ("--estado", "x"), ("--conteudo", "x")):
            with self.subTest(extra), mock.patch.object(cli, "run_web") as opened:
                self.assertEqual(self.run_cli("--web", *extra)[0], 2)
                opened.assert_not_called()

    def test_the_browser_opens_every_area_with_its_own_progress(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(server, "serve", return_value=None) as serve:
            self.assertEqual(self.run_cli("--web", "--estados", folder)[0], 0)
            _found, games, port, maps = serve.call_args.args
            self.assertEqual({name: game.state_path for name, game in games.items()},
                             {name: Path(folder) / name / "progresso.json" for name in ("base", "cyber", "devops")})
            self.assertEqual(set(maps) & {"cyber", "devops"}, {"cyber", "devops"})
            self.assertEqual(port, server.DEFAULT_PORT)


class TestServer(unittest.TestCase):
    TOKEN = "segredo"

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.stopped = threading.Event()
        cls.games = {}
        for area in AREAS[:3]:
            levels = content.load_levels(area.folder)
            path = Path(folder.name) / area.id / "progresso.json"
            path.parent.mkdir()
            cls.games[area.id] = web_game.WebGame(
                levels, [], progress.new_state(NOW), path, area=area, clock=lambda: NOW,
                intros=intro_content.load_intros(area.folder, levels), tags=tag_content.load_tags(area.folder, levels))
        sock = server.bind(0)
        cls.addClassCleanup(sock.close)
        cls.port = sock.getsockname()[1]
        app = server.create_app(AREAS, cls.games, cls.port, cls.TOKEN, cls.stopped.set)
        cls.server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
        cls.thread = threading.Thread(target=cls.server.run, kwargs={"sockets": [sock]}, daemon=True)
        cls.thread.start()
        while not cls.server.started:
            time.sleep(0.01)

    @classmethod
    def tearDownClass(cls):
        cls.server.should_exit = True
        cls.thread.join(10)

    def ask(self, method, path, body=None, **changed):
        host = f"localhost:{self.port}"
        headers = {"Host": host, "X-Cyberjogo-Token": self.TOKEN, "Origin": f"http://{host}",
                   "Content-Type": "application/json"}
        headers |= {name.replace("_", "-"): value for name, value in changed.items()}
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, None if body is None else json.dumps(body),
                               {name: value for name, value in headers.items() if value is not None})
            response = connection.getresponse()
            return response.status, response.headers, response.read().decode()
        finally:
            connection.close()

    def test_one_address_has_the_menu_and_every_area(self):
        for path, script in (("/", "menu.js"), ("/jogo/cyber", "app.js"), ("/jogo/devops", "app.js")):
            with self.subTest(path):
                status, headers, text = self.ask("GET", path, X_Cyberjogo_Token=None)
                self.assertEqual(status, 200)
                self.assertIn(script, text)
                self.assertIn(self.TOKEN, text)
                self.assertNotIn("{{", text)
                self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
                self.assertNotRegex(text, r"<script(?![^>]*src=)|\sstyle=|\son\w+=")
                for link in re.findall(r'(?:src|href)="(/[^"]+)"', text):
                    self.assertEqual(self.ask("GET", link)[0], 200, link)

    def test_areas_without_a_game_have_no_page_and_no_api(self):
        for path in ("/jogo/backend", "/jogo/base", "/jogo/outra", "/jogo/%3Cscript%3E", "/api/backend/hub",
                     "/api/base/hub"):
            with self.subTest(path):
                status, _headers, text = self.ask("GET", path)
                self.assertEqual(status, 404)
                self.assertNotIn(self.TOKEN, text)

    def test_the_sheet_has_every_area_in_order(self):
        found = json.loads(self.ask("GET", "/api/areas")[2])["areas"]
        self.assertEqual([area["id"] for area in found], ["cyber", "devops", "backend", "frontend", "ai-engineer"])
        self.assertEqual([area["sheet"] is None for area in found], [False, False, True, True, True])
        self.assertEqual([len(area["chapters"]) for area in found], [3, 3, 2, 1, 0])
        self.assertLessEqual({"rank", "xp", "xp_next", "next", "path", "enough", "knowledge", "tools", "reasoning",
                              "book"}, set(found[0]["sheet"]))

    def test_playing_one_area_changes_only_that_area(self):
        before = json.dumps(self.games["cyber"].state, sort_keys=True)
        self.assertEqual(self.ask("POST", "/api/devops/week", {"goal": 3})[0], 200)
        self.assertEqual(self.games["devops"].state["weekly"]["goal"], 3)
        self.assertEqual(json.dumps(self.games["cyber"].state, sort_keys=True), before)

    def test_a_level_open_in_each_area_at_the_same_time(self):
        views = {name: json.loads(self.ask("POST", f"/api/{name}/level/open", {"level": "m01-n001"})[2])
                 for name in ("cyber", "devops")}
        self.assertNotEqual(views["cyber"]["speaker"]["id"], views["devops"]["speaker"]["id"])
        self.assertIsNotNone(self.games["cyber"].attempt)
        self.assertIsNotNone(self.games["devops"].attempt)

    def test_other_sites_cannot_read_play_or_stop(self):
        for name, changed in {
            "outra origem": {"Origin": "http://mau.example"}, "sem origem": {"Origin": None},
            "sem token": {"X_Cyberjogo_Token": None}, "token errado": {"X_Cyberjogo_Token": "x"},
            "outro host": {"Host": "mau.example"},
        }.items():
            for path, body in (("/api/quit", {}), ("/api/devops/chapter/skip", {"chapter": "base:1", "skipped": True}), ("/api/devops/week", {"goal": 9}),
                               *((f"/api/devops/lab/{name}", {"attempt": "x", "text": "ls\n"}) for name in LAB_ROUTES)):
                with self.subTest(name, path=path):
                    self.assertIn(self.ask("POST", path, body, **changed)[0], (403, 421))
        for path in ("/api/areas", "/api/devops/hub", "/qualquer"):
            self.assertEqual(self.ask("GET", path, X_Cyberjogo_Token=None)[0], 403, path)
        self.assertFalse(self.stopped.is_set())
        self.assertNotEqual(self.games["devops"].state["weekly"]["goal"], 9)

    def test_quit_stops_the_server_after_answering(self):
        self.addCleanup(self.stopped.clear)
        self.assertEqual(self.ask("POST", "/api/quit", {})[0], 200)
        self.assertTrue(self.stopped.wait(5))


if __name__ == "__main__":
    unittest.main()
