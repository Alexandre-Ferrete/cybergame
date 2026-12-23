"""Programa central: segurança do servidor, arranque e fecho dos jogos (docs/central.md)."""

import http.client
import json
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

import uvicorn

from central import launcher, server
from central.launcher import Area, Launcher, LaunchError

REPO = Path(__file__).resolve().parent.parent
TOKEN = "segredo"
# Um jogo a fingir: responde a --ficha e serve uma página com a sua marca.
FAKE = '''
import http.server, json, sys
if "--ficha" in sys.argv:
    print(json.dumps({"version": 1, "args": sys.argv[1:]}))
    sys.exit()
port = int(sys.argv[sys.argv.index("--web") + 1])
class Page(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b'<meta name="PACKAGE-token">')
    def log_message(self, *args): pass
http.server.HTTPServer(("127.0.0.1", port), Page).serve_forever()
'''


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Folder(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def game(self, source=FAKE, package="jogofalso"):
        (self.root / package).mkdir()
        (self.root / package / "__main__.py").write_text(source.replace("PACKAGE", package), encoding="utf-8")
        area = Area("x", "X", package, (str(self.root),), free_port())
        started = Launcher([area], 8764, {"x": self.root})
        self.addCleanup(started.close)
        return started, area


class TestLauncher(Folder):
    def test_open_starts_the_game_once_and_close_stops_it(self):
        started, area = self.game()
        self.assertEqual(started.open("x"), f"http://localhost:{area.port}/")
        process = started.running["x"]
        started.open("x")
        self.assertIs(started.running["x"], process)
        started.close()
        self.assertIsNotNone(process.poll())

    def test_a_game_opened_elsewhere_is_reused_and_left_running(self):
        started, area = self.game()
        other = subprocess.Popen([sys.executable, "-m", area.package, "--web", str(area.port)], cwd=self.root)
        self.addCleanup(lambda: (other.kill(), other.wait()))
        limit = time.monotonic() + 20
        while not started._is_open(area) and time.monotonic() < limit:
            time.sleep(0.05)
        started.open("x")
        started.close()
        self.assertIsNone(other.poll())

    def test_a_port_taken_by_another_program_is_not_mistaken_for_the_game(self):
        started, area = self.game("import sys; sys.exit('Erro: a porta está ocupada.')")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", area.port))
            with self.assertRaisesRegex(LaunchError, "a porta está ocupada"):
                started.open("x")

    def test_problems_with_one_area_are_explained_and_do_not_hide_the_others(self):
        cases = {
            "antiga": "import sys; sys.exit('x: error: unrecognized arguments: --ficha')",
            "versões diferentes": "print('{\"version\": 99}')",
            "não devolveu a ficha": "print('olá')",
            "progresso estragado": "import sys; print('Erro: progresso estragado', file=sys.stderr); sys.exit(2)",
        }
        for number, (expected, source) in enumerate(cases.items()):
            with self.subTest(expected):
                started, _area = self.game(source, f"jogo{number}")
                started.areas.append(Area("soon", "Depois"))
                broken, soon = started.views()
                self.assertEqual((broken["status"], soon["status"]), ("problem", "soon"))
                self.assertIn(expected, broken["problem"])

    def test_a_missing_folder_says_how_to_point_to_it(self):
        view = Launcher([Area("x", "X", "naoexiste", (str(self.root),), 1)], 8764).views()[0]
        self.assertIn("--pasta x=", view["problem"])

    def test_an_area_without_a_game_cannot_be_opened(self):
        with self.assertRaises(LaunchError):
            Launcher(launcher.load_areas(), 8764).open("backend")


class TestAreas(unittest.TestCase):
    def test_there_is_room_for_more_areas(self):
        areas = launcher.load_areas()
        self.assertEqual([area.id for area in areas], ["cyber", "devops", "backend"])
        ports = [area.port for area in areas if area.package] + [8764]
        self.assertEqual(len(set(ports)), len(ports))

    def test_the_real_game_answers_with_what_the_page_needs(self):
        with tempfile.TemporaryDirectory() as folder:
            areas = [area for area in launcher.load_areas() if area.id == "cyber"]
            view = Launcher(areas, 8764, states=Path(folder)).views()[0]
        self.assertEqual((view["status"], view["problem"]), ("ready", ""))
        self.assertLessEqual({"rank", "xp", "xp_next", "next", "path", "enough", "knowledge", "tools", "reasoning",
                              "book"}, set(view["sheet"]))


class FakeLauncher:
    def __init__(self):
        self.closed = 0

    def views(self):
        return []

    def open(self, area):
        if area != "cyber":
            raise LaunchError("Essa área ainda não existe.")
        return "http://localhost:8765/"

    def close(self):
        self.closed += 1


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.launcher, cls.stopped = FakeLauncher(), threading.Event()
        sock = server.bind(0)
        cls.port = sock.getsockname()[1]
        app = server.create_app(cls.launcher, cls.port, cls.stopped.set, TOKEN)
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
        headers = {"Host": host, "X-Cyberjogo-Token": TOKEN, "Origin": f"http://{host}",
                   "Content-Type": "application/json"}
        headers |= {name.replace("_", "-"): value for name, value in changed.items()}
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, None if body is None else json.dumps(body),
                               {name: value for name, value in headers.items() if value is not None})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read().decode()
        finally:
            connection.close()

    def test_listens_only_on_this_machine(self):
        self.assertEqual(server.HOST, "127.0.0.1")

    def test_other_sites_cannot_open_or_stop_anything(self):
        before = self.launcher.closed
        for name, changed in {
            "outra origem": {"Origin": "http://mau.example"}, "sem origem": {"Origin": None},
            "sem token": {"X_Cyberjogo_Token": None}, "token errado": {"X_Cyberjogo_Token": "x"},
            "outro host": {"Host": "mau.example"}, "origem de um jogo": {"Origin": "http://localhost:8765"},
        }.items():
            for path, body in (("/api/quit", {}), ("/api/open", {"area": "cyber"})):
                with self.subTest(name, path=path):
                    self.assertIn(self.ask("POST", path, body, **changed)[0], (403, 421))
        self.assertEqual(self.launcher.closed, before)
        self.assertFalse(self.stopped.is_set())

    def test_reading_the_progress_needs_the_token(self):
        self.assertEqual(self.ask("GET", "/api/areas", X_Cyberjogo_Token=None)[0], 403)
        self.assertEqual(self.ask("GET", "/api/areas", Origin=None)[0], 200)

    def test_open_answers_with_the_address_or_the_reason(self):
        self.assertEqual(json.loads(self.ask("POST", "/api/open", {"area": "cyber"})[2])["url"], "http://localhost:8765/")
        status, _headers, text = self.ask("POST", "/api/open", {"area": "backend"})
        self.assertEqual((status, json.loads(text)["error"]), (409, "Essa área ainda não existe."))
        self.assertEqual(self.ask("POST", "/api/open", {"area": 1})[0], 400)

    def test_page_has_the_token_and_the_defences(self):
        _status, headers, text = self.ask("GET", "/", X_Cyberjogo_Token=None)
        headers = {name.lower(): value for name, value in headers.items()}
        self.assertIn(TOKEN, text)
        self.assertIn("default-src 'none'", headers["content-security-policy"])
        self.assertNotIn("access-control-allow-origin", headers)
        self.assertNotRegex(text, r"<script(?![^>]*src=)|\sstyle=|\son\w+=")
        for path in re.findall(r'(?:src|href)="(/[^"]+)"', text):
            self.assertEqual(self.ask("GET", path)[0], 200, path)

    def test_quit_closes_the_games_and_then_the_menu(self):
        self.addCleanup(self.stopped.clear)
        before = self.launcher.closed
        self.assertEqual(self.ask("POST", "/api/quit", {})[0], 200)
        self.assertTrue(self.stopped.wait(5))
        self.assertEqual(self.launcher.closed, before + 1)

    def test_script_never_builds_html_from_text(self):
        script = (REPO / "central" / "static" / "central.js").read_text(encoding="utf-8")
        code = re.sub(r"/\*.*?\*/", "", script, flags=re.DOTALL)
        for name in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(name, code)


if __name__ == "__main__":
    unittest.main()
