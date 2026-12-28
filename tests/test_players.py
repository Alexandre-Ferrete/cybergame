"""Vários jogadores no mesmo computador: a lista, as pastas e a troca (docs/personagens.md)."""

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

from cyberjogo import areas, cli, players, progress
from cyberjogo.web import server

NOW = datetime(2026, 5, 4, 9, 0)
AREAS = areas.load_areas(Path(__file__).resolve().parent.parent / "conteudo")


class Folder(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)


class TestRoster(Folder):
    def roster(self):
        return players.Roster(self.root / "jogadores", NOW)

    def names(self, roster):
        return [one["name"] for one in roster.players]

    def test_whoever_already_played_is_the_first_and_nothing_is_written(self):
        roster = self.roster()
        self.assertEqual((roster.players, roster.active), ([{"id": players.MAIN, "name": players.MAIN_NAME}], players.MAIN))
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertEqual(roster.state_path(players.MAIN, "cyber", Path("/casa/p.json")), Path("/casa/p.json"))

    def test_the_list_survives_a_restart(self):
        roster = self.roster()
        ana = roster.add("  Ana   Maria ")
        roster.rename(players.MAIN, "Rui")
        roster.choose(ana)
        again = self.roster()
        self.assertEqual((self.names(again), again.active), (["Rui", "Ana Maria"], ana))

    def test_each_player_has_a_folder_and_none_is_the_first_ones(self):
        roster = self.roster()
        main = Path("/casa/p.json")
        ids = [roster.add(name) for name in ("Ana", "Zé")]
        paths = {roster.state_path(one, area, main) for one in ids for area in ("base", "cyber")}
        self.assertEqual(len(paths), 4)
        for path in paths:
            self.assertIn(self.root / "jogadores", path.parents)

    def test_bad_names_are_refused(self):
        roster = self.roster()
        roster.add("Ana")
        for name in ("", "   ", "x" * 25, "a\x00b", "a\u202eb", "ANA", "jogador 1"):
            with self.subTest(name), self.assertRaises(players.PlayerError):
                roster.add(name)
        self.assertEqual(self.names(roster), [players.MAIN_NAME, "Ana"])
        roster.rename(roster.players[1]["id"], "ana")      # mudar só as maiúsculas do próprio nome pode-se
        self.assertEqual(self.names(self.roster()), [players.MAIN_NAME, "ana"])

    def test_there_is_a_limit(self):
        roster = self.roster()
        for number in range(players.MAX_PLAYERS - 1):
            roster.add(f"P{number}")
        with self.assertRaises(players.PlayerError):
            roster.add("mais um")

    def test_removing_keeps_the_files_and_nobody_inherits_them(self):
        roster = self.roster()
        ana = roster.add("Ana")
        path = roster.state_path(ana, "cyber", Path("/x"))
        path.parent.mkdir(parents=True)
        path.write_text("dela", encoding="utf-8")
        roster.remove(ana)
        self.assertEqual([one.read_text(encoding="utf-8") for one in self.root.rglob("progresso.json")], ["dela"])
        self.assertFalse(path.exists())
        self.assertNotEqual(roster.add("Ana"), ana)
        self.assertNotEqual(self.roster().add("Outra"), ana)

    def test_the_first_and_the_one_playing_cannot_be_removed(self):
        roster = self.roster()
        ana = roster.add("Ana")
        roster.choose(ana)
        for one in (players.MAIN, ana, "jogador-9", "../x"):
            with self.subTest(one), self.assertRaises(players.PlayerError):
                roster.remove(one)
        self.assertEqual(len(roster.players), 2)

    def test_a_damaged_list_is_set_aside_and_nobody_is_lost(self):
        good = {"version": 1, "active": "principal", "players": [{"id": "principal", "name": "A"}]}
        damaged = ("{", "[]", "null", json.dumps({**good, "version": 9}), json.dumps({**good, "active": "jogador-7"}),
                   json.dumps({**good, "players": []}),
                   json.dumps({**good, "players": good["players"] * 2}),
                   json.dumps({**good, "players": good["players"] + [{"id": "../../casa", "name": "B"}]}),
                   json.dumps({**good, "players": [{"id": "principal", "name": ""}]}))
        for text in damaged:
            with self.subTest(text), tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "jogador-3" / "cyber").mkdir(parents=True)
                (Path(folder) / players.INDEX).write_text(text, encoding="utf-8")
                roster = players.Roster(Path(folder), NOW)
                self.assertEqual([one["id"] for one in roster.players], [players.MAIN, "jogador-3"])
                kept = [item for item in Path(folder).iterdir() if "corrompido" in item.name]
                self.assertEqual([item.read_text(encoding="utf-8") for item in kept], [text])
                self.assertEqual(roster.add("Novo"), "jogador-4")

    def test_a_list_that_cannot_be_read_is_left_alone(self):
        self.roster().add("Ana")
        with mock.patch.object(Path, "read_text", side_effect=PermissionError), self.assertRaises(players.PlayerError):
            self.roster()
        self.assertEqual(self.names(self.roster()), [players.MAIN_NAME, "Ana"])

    def test_if_it_cannot_be_written_nothing_changes(self):
        roster = self.roster()
        ana = roster.add("Ana")
        with mock.patch.object(players.os, "replace", side_effect=OSError):
            for action in (lambda: roster.add("Rui"), lambda: roster.rename(ana, "Eva"), lambda: roster.choose(ana),
                           lambda: roster.remove(ana)):
                with self.assertRaises(players.PlayerError):
                    action()
        self.assertEqual((self.names(roster), roster.active), ([players.MAIN_NAME, "Ana"], players.MAIN))


class TestTable(Folder):
    """O jogo inteiro, como arranca na linha de comandos, com um servidor verdadeiro."""

    def setUp(self):
        super().setUp()
        self.start()

    def start(self):
        with mock.patch.object(server, "serve", return_value=None) as serve, contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(cli.run(["--web", "--estados", str(self.root)]), 0)
        self.table = serve.call_args.args[1]
        sock = server.bind(0)
        self.port = sock.getsockname()[1]
        self.table.start(lambda: server.create_app(AREAS, self.table.games, self.port, table=self.table))
        self.server = uvicorn.Server(uvicorn.Config(self.table, log_level="error"))
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [sock]}, daemon=True)
        self.thread.start()
        while not self.server.started:
            time.sleep(0.01)
        self.addCleanup(self.stop)
        self.token = self.page_token()

    def stop(self):
        self.server.should_exit = True
        self.thread.join(10)

    def ask(self, method, path, body=None, token=None, origin=True):
        host = f"localhost:{self.port}"
        headers = {"Host": host, "X-Cyberjogo-Token": token or getattr(self, "token", "-"), "Content-Type": "application/json"}
        if origin:
            headers["Origin"] = f"http://{host}"
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, None if body is None else json.dumps(body), headers)
            response = connection.getresponse()
            return response.status, response.read().decode()
        finally:
            connection.close()

    def page_token(self):
        return re.search(r'name="jogo-token" content="([^"]+)"', self.ask("GET", "/")[1])[1]

    def people(self):
        return json.loads(self.ask("GET", "/api/players")[1])["players"]

    def sit(self, name, sex="neutro"):
        self.assertEqual(self.ask("POST", "/api/players/add", {"name": name, "sex": sex})[0], 200)
        self.token = self.page_token()

    def goal(self):
        return json.loads(self.ask("GET", "/api/cyber/hub")[1])["header"]["week"]["goal"]

    def test_each_player_has_an_own_progress_and_look(self):
        self.ask("POST", "/api/cyber/week", {"goal": 3})
        self.ask("POST", "/api/look", {"look": {"cabelo": "careca"}})
        self.sit("Ana", "feminino")
        self.assertNotEqual(self.goal(), 3)
        self.ask("POST", "/api/cyber/week", {"goal": 9})
        first, ana = self.people()
        self.assertEqual([first["look"]["cabelo"], ana["look"]["cabelo"]], ["careca", "normal"])
        self.assertEqual([first["look"]["sexo"], ana["look"]["sexo"]], ["neutro", "feminino"])
        self.assertEqual([first["active"], ana["active"]], [False, True])
        self.ask("POST", "/api/players/choose", {"player": first["id"]})
        self.token = self.page_token()
        self.assertEqual(self.goal(), 3)

    def test_the_last_player_is_still_playing_after_a_restart(self):
        self.sit("Ana")
        self.ask("POST", "/api/cyber/week", {"goal": 9})
        self.stop()
        self.start()
        self.assertEqual((self.goal(), self.table.name), (9, "Ana"))

    def test_switching_and_removing_close_the_old_games_without_waiting(self):
        self.sit("Ana")
        free, closed = threading.Event(), threading.Semaphore(0)
        self.addCleanup(free.set)

        def slow():                                # como uma máquina que ainda se está a preparar
            free.wait(10)
            closed.release()

        ana = [mock.patch.object(game, "close", side_effect=slow) for game in self.table.games.values()]
        for each in ana:
            each.start()
            self.addCleanup(each.stop)
        begin = time.monotonic()
        self.assertEqual(self.ask("POST", "/api/players/choose", {"player": "principal"})[0], 200)
        self.token = self.page_token()
        self.assertEqual(self.ask("POST", "/api/players/remove", {"player": "jogador-2"})[0], 200)
        self.assertEqual(len(self.people()), 1)
        self.assertLess(time.monotonic() - begin, 5)
        free.set()
        for _each in range(2 * len(ana)):          # fechados ao trocar e outra vez ao remover
            self.assertTrue(closed.acquire(timeout=5))

    def test_coming_back_finds_the_same_games_with_nothing_repeated(self):
        listeners = len(self.table.games["base"].listeners)
        self.sit("Ana")
        for _turn in range(3):
            for player in ("principal", "jogador-2"):
                self.ask("POST", "/api/players/choose", {"player": player})
                self.token = self.page_token()
        self.assertEqual(len(self.table.games["base"].listeners), listeners)

    def test_a_player_whose_folder_cannot_be_used_is_not_chosen_nor_created(self):
        self.sit("Ana")
        self.ask("POST", "/api/players/choose", {"player": "principal"})
        self.token = self.page_token()
        self.table.opened.pop("jogador-2")
        with mock.patch.object(self.table, "load", side_effect=players.PlayerError("sem escrita")):
            self.assertEqual(self.ask("POST", "/api/players/choose", {"player": "jogador-2"})[0], 409)
            self.assertEqual(self.ask("POST", "/api/players/add", {"name": "Rui", "sex": "neutro"})[0], 409)
        self.assertEqual([(one["name"], one["active"]) for one in self.people()], [(players.MAIN_NAME, True), ("Ana", False)])
        self.assertEqual(json.loads((self.root / "jogadores/jogadores.json").read_text())["active"], "principal")
        self.sit("Rui")

    def test_a_bad_folder_of_the_last_player_does_not_stop_the_others(self):
        self.sit("Ana")
        self.stop()
        path = self.root / "jogadores/jogador-2/base/progresso.json"
        path.unlink()
        path.mkdir()                               # serve também a quem corre os testes como root
        self.start()
        self.assertEqual(self.table.name, players.MAIN_NAME)
        self.assertIn("Ana", self.table.notice)

    def test_the_same_name_at_the_same_time_makes_one_player(self):
        self.table.add("Zé", "neutro")
        found = []

        def create():
            try:
                self.table.add("Ana", "neutro")
                found.append(1)
            except Exception:
                found.append(0)

        threads = [threading.Thread(target=create) for _ in range(6)]
        for each in threads:
            each.start()
        for each in threads:
            each.join(10)
        self.assertEqual((sum(found), len(self.table.roster.players)), (1, 3))

    def test_a_tab_of_another_player_cannot_play(self):
        old = self.token
        self.sit("Ana")
        for method, path, body in (("GET", "/api/cyber/hub", None), ("POST", "/api/cyber/week", {"goal": 2}),
                                   ("POST", "/api/look", {"look": {"cor": "rosa"}}), ("GET", "/api/players", None),
                                   ("POST", "/api/players/choose", {"player": "principal"})):
            with self.subTest(path):
                self.assertEqual(self.ask(method, path, body, token=old)[0], 403)
        self.assertEqual(self.table.name, "Ana")

    def test_other_sites_cannot_see_or_change_players(self):
        for path, body in (("add", {"name": "X", "sex": "neutro"}), ("choose", {"player": "principal"}),
                           ("rename", {"player": "principal", "name": "X"}), ("remove", {"player": "principal"})):
            for changed in ({"origin": False}, {"token": "errado"}):
                with self.subTest(path, **changed):
                    self.assertEqual(self.ask("POST", "/api/players/" + path, body, **changed)[0], 403)
        self.assertEqual(self.ask("GET", "/api/players", token="errado")[0], 403)
        self.assertEqual([one["name"] for one in self.people()], [players.MAIN_NAME])

    def test_choosing_who_is_already_playing_keeps_the_session(self):
        self.assertEqual(self.ask("POST", "/api/players/choose", {"player": "principal"})[0], 200)
        self.assertEqual(self.page_token(), self.token)

    def test_a_name_is_text_and_never_html(self):
        self.sit('<b>"&{{token}}')
        for path in ("/", "/jogo/cyber"):
            page = self.ask("GET", path)[1]
            self.assertIn('content="&lt;b&gt;&quot;&amp;{{token}}"', page)
            self.assertNotIn("<b>", page)

    def test_bad_requests_change_nothing(self):
        for path, body in (("add", {"name": "Ana", "sex": "outro"}), ("add", {"name": "", "sex": "neutro"}), ("add", {"name": "Ana"}),
                           ("choose", {"player": "../principal"}), ("choose", {"player": "jogador-5"}),
                           ("remove", {"player": "principal"}), ("rename", {"player": "jogador-5", "name": "X"})):
            with self.subTest(path, body=body):
                self.assertIn(self.ask("POST", "/api/players/" + path, body)[0], (400, 404, 409))
        self.assertEqual([one["name"] for one in self.people()], [players.MAIN_NAME])
        self.assertEqual(self.page_token(), self.token)

    def test_the_card_counts_levels_of_every_area_without_opening_the_games(self):
        self.sit("Ana")
        self.ask("POST", "/api/players/choose", {"player": "principal"})
        self.token = self.page_token()
        folder = self.root / "jogadores" / "jogador-2"
        for area in ("base", "devops"):
            game = self.table.games[area]
            state = progress.new_state(NOW)
            state["levels"][game.levels[0].id] = {"first_passed_at": "2026-05-04T09:00:00", "best_stars": 1}
            progress.save(folder / area / "progresso.json", state)
        self.assertEqual([one["levels"] for one in self.people()], [0, 2])

    def test_a_damaged_progress_does_not_break_the_list(self):
        self.sit("Ana")
        self.ask("POST", "/api/players/choose", {"player": "principal"})
        self.token = self.page_token()
        for text in ("{", "[]", '{"levels": 3}', '{"levels": {"m01-n001": 1}, "personagem": 2}'):
            (self.root / "jogadores/jogador-2/base/progresso.json").write_text(text, encoding="utf-8")
            with self.subTest(text):
                self.assertEqual([one["levels"] for one in self.people()], [0, 0])

    def test_removing_through_the_page_keeps_the_progress(self):
        self.sit("Ana")
        self.ask("POST", "/api/players/choose", {"player": "principal"})
        self.token = self.page_token()
        self.assertEqual(self.ask("POST", "/api/players/remove", {"player": "jogador-2"})[0], 200)
        self.assertEqual(len(self.people()), 1)
        self.assertTrue((self.root / "jogadores/removidos/jogador-2/base/progresso.json").exists())


if __name__ == "__main__":
    unittest.main()
