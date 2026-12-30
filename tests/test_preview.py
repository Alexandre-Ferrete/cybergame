"""A página do jogador, servida noutra porta: o que mostra, a quem, e o que não deixa fazer."""

import http.client
import re
import socket
import unittest
from pathlib import Path

from cyberjogo import content, lab
from cyberjogo.web.errors import GameError
from cyberjogo.web.editor import Editor
from cyberjogo.web.lab_desk import LabDesk
from cyberjogo.web.preview import MAX_BODY, Preview, with_spy

from .test_lab import FakeEngine

FRONTEND = Path(content.__file__).resolve().parent.parent / "conteudo" / "frontend"


class Site:
    """Faz as vezes da máquina: guarda o que lhe pedem e responde sempre o mesmo."""

    def __init__(self, answer=(200, "text/html; charset=utf-8", b"<h1>Quase</h1>", "")):
        self.answer, self.asked = answer, []

    def fetch(self, *asked):
        self.asked.append(asked)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


class TestPreview(unittest.TestCase):
    def setUp(self):
        self.site, self.preview = Site(), Preview()
        self.address = self.preview.show(self.site)
        self.port = int(self.address.split(":")[2].strip("/"))
        self.addCleanup(lambda: self.preview.hide(self.preview.machine))

    def ask(self, method="GET", path="/", body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            connection.request(method, path, body, {name.replace("_", "-"): value for name, value in headers.items()})
            answer = connection.getresponse()
            return answer.status, dict(answer.getheaders()), answer.read()
        finally:
            connection.close()

    def test_shows_what_the_machine_answers(self):
        status, headers, body = self.ask("GET", "/visita/salas.html?a=1")
        self.assertEqual((status, headers["Content-Type"], body), (200, "text/html; charset=utf-8", b"<h1>Quase</h1>"))
        self.assertEqual(self.site.asked, [("GET", "/visita/salas.html?a=1", b"", "")])

    def test_forms_reach_the_machine(self):
        self.ask("POST", "/reservas", b"nome=Rosa", Content_Type="application/x-www-form-urlencoded", Origin=f"http://127.0.0.1:{self.port}")
        self.assertEqual(self.site.asked, [("POST", "/reservas", b"nome=Rosa", "application/x-www-form-urlencoded")])

    def test_listens_only_on_this_computer(self):
        self.assertTrue(self.address.startswith("http://127.0.0.1:"))
        self.assertEqual(self.preview._server.server_address[0], "127.0.0.1")
        with socket.socket() as other:                          # outro endereço desta máquina não chega lá
            other.settimeout(1)
            self.assertNotEqual(other.connect_ex(("127.0.0.2", self.port)), 0)

    def test_other_names_and_other_sites_are_refused(self):
        for headers in ({"Host": f"mau.exemplo:{self.port}"}, {"Host": f"127.0.0.2:{self.port}"}, {"Host": f"localhost:{self.port}", "Origin": f"http://127.0.0.1:{self.port}"}, {"Origin": "http://mau.exemplo"}, {"Origin": "http://127.0.0.1:1"}, {"Origin": "null"}):
            with self.subTest(headers):
                self.assertEqual(self.ask(**headers)[0], 403)
        self.assertEqual(self.site.asked, [])

    def test_the_page_can_only_talk_to_itself(self):
        headers = self.ask()[1]
        policy = headers["Content-Security-Policy"]
        for part in ("connect-src 'self'", "form-action 'self'", "object-src 'none'", "sandbox "):
            self.assertIn(part, policy)
        self.assertNotIn("allow-top-navigation", policy)
        self.assertFalse([name for name in headers if name.lower().startswith("access-control")])

    def test_no_service_worker_can_answer_in_our_place(self):
        self.assertIn("worker-src 'none'", self.ask()[1]["Content-Security-Policy"])
        self.site.asked.clear()
        self.assertEqual(self.ask("GET", "/sw.js", Service_Worker="script")[0], 403)
        self.assertEqual(self.site.asked, [])

    def test_remembers_the_page_the_player_is_looking_at(self):
        self.ask("GET", "/bule.html", Sec_Fetch_Dest="iframe")
        self.assertEqual((self.preview.path, self.preview.viewport), ("/bule.html", False))
        self.site.answer = (200, "text/html", b'<meta content="width=device-width" name="viewport">', "")
        self.ask("GET", "/salas.html", Sec_Fetch_Dest="iframe")
        self.assertEqual((self.preview.path, self.preview.viewport), ("/salas.html", True))
        self.ask("GET", "/outra.html", Sec_Fetch_Dest="document")            # aberta à parte
        self.site.answer = (404, "text/html", b"", "")
        self.ask("GET", "/falta.html", Sec_Fetch_Dest="iframe")
        self.assertEqual(self.preview.path, "/salas.html")
        self.preview.show(Site())
        self.assertEqual(self.preview.path, "/")

    def test_the_console_goes_only_with_the_page_in_the_panel(self):
        page = b"<!DOCTYPE html>\n<html>\n<head>\n<title>Quase</title></head>"
        self.site.answer = (200, "text/html; charset=utf-8", page, "")
        self.assertEqual(self.ask()[2], page)                                      # aberta à parte, vai como está
        shown = self.ask("GET", "/", Sec_Fetch_Dest="iframe")[2]
        self.assertEqual(shown.count(b"\n"), page.count(b"\n"))                    # as linhas não mudam de número
        self.assertTrue(shown.startswith(b"<!DOCTYPE html>\n<html>\n<head><script>"))
        self.site.answer = (200, "text/css", b"h1 {}", "")
        self.assertEqual(self.ask("GET", "/estilo.css", Sec_Fetch_Dest="iframe")[2], b"h1 {}")

    def test_the_console_never_comes_before_the_doctype(self):
        for page, start in ((b"<!doctype html><p>a", b"<!doctype html><script>"), (b"<p>a", b"<script>")):
            with self.subTest(page):
                self.assertTrue(with_spy(page).startswith(start))

    def test_big_requests_never_reach_the_machine(self):
        for size in (str(MAX_BODY + 1), "-1", "muito"):
            with self.subTest(size):
                self.assertEqual(self.ask("POST", "/", None, Content_Length=size)[0], 413)
        self.assertEqual(self.site.asked, [])

    def test_a_machine_that_fails_says_so(self):
        self.site.answer = lab.LabError("O servidor da página não respondeu.")
        status, _headers, body = self.ask()
        self.assertEqual((status, body.decode()), (502, "O servidor da página não respondeu."))

    def test_closes_the_door_with_its_machine_and_not_with_another(self):
        self.preview.hide(Site())
        self.assertEqual(self.ask()[0], 200)
        self.preview.hide(self.site)
        with self.assertRaises(OSError):
            self.ask()

    def test_a_new_machine_takes_the_place_of_the_old(self):
        new = Site((200, "text/plain", b"nova", ""))
        self.assertEqual(self.preview.show(new), self.address)
        self.preview.hide(self.site)
        self.assertEqual(self.ask()[2], b"nova")


class TestDeskPage(unittest.TestCase):
    def setUp(self):
        levels = content.load_levels(FRONTEND)
        self.exercise = levels[0].exercises[0]
        self.engine = FakeEngine()
        self.desk = LabDesk(self.engine)
        self.desk.preview, self.desk.editor = Preview(), Editor(0)
        self.addCleanup(self.desk.close)

    def test_only_exercises_with_a_site_have_a_page(self):
        self.assertTrue(self.exercise.page)
        others = [e for level in content.load_levels(FRONTEND.parent / "devops") for e in level.exercises if e.type == "lab"]
        self.assertFalse([e for e in others if e.page])

    def test_the_page_belongs_to_the_open_ticket(self):
        with self.assertRaises(GameError):
            self.desk.page(("a", 0), self.exercise)
        self.desk.open(("a", 0), self.exercise, 80, 24)
        found = self.desk.page(("a", 0), self.exercise)
        self.assertRegex(found["address"], r"^http://127\.0\.0\.1:\d+/$")
        self.assertEqual(found["stamp"], "marca")
        with self.assertRaises(GameError):
            self.desk.page(("b", 0), self.exercise)

    def test_leaving_closes_the_page(self):
        self.desk.open(("a", 0), self.exercise, 80, 24)
        self.desk.page(("a", 0), self.exercise)
        self.desk.close()
        self.assertIsNone(self.desk.preview._server)
        self.assertIsNone(self.desk.editor._server)

    def test_front_end_opens_the_editor_and_no_terminal(self):
        found = self.desk.open(("a", 0), self.exercise, 80, 24)["editor"]
        self.assertEqual((found["token"], found["file"]), ("token-da-maquina", "index.html"))
        self.assertEqual(found["port"], self.desk.editor._server.server_address[1])
        self.assertIsNone(self.engine.machines[0].terminal)

    def test_every_front_end_lab_opens_on_a_file_its_setup_makes(self):
        for level in content.load_levels(FRONTEND):
            for number, exercise in enumerate(level.exercises, 1):
                if exercise.type == "lab":
                    with self.subTest(level.id, exercise=number):
                        self.assertTrue(any(f"/home/ops/site/{name}" in exercise.setup for name in exercise.site_files), exercise.site_files)

    def test_every_front_end_lab_opens_on_a_file_to_change_or_says_which(self):
        """Quem começa escreve no ficheiro que lhe aparece à frente."""
        for level in content.load_levels(FRONTEND):
            for number, exercise in enumerate(level.exercises, 1):
                if exercise.type != "lab":
                    continue
                solution = (FRONTEND / f"mundo-{level.world:02d}" / "solucoes" / f"{level.id}-ex{number:02d}.sh").read_text(encoding="utf-8")
                shown = next(name for name in exercise.site_files if f"/home/ops/site/{name}" in exercise.setup)
                with self.subTest(level.id, exercise=number):
                    self.assertTrue(shown in solution or re.search(r"À esquerda, clica|Cria o ficheiro", exercise.prompt), shown)


if __name__ == "__main__":
    unittest.main()
