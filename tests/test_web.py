"""Interface web local: regras do adaptador e segurança do servidor, por HTTP real."""

import ast
import dataclasses
import http.client
import json
import re
import tempfile
import threading
import time
import tomllib
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import uvicorn

from cyberjogo import areas, cli, content, events, grading, progress, raid_content, rewards, workspace
from cyberjogo.web import game as web_game
from cyberjogo.web import narrative, server

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "conteudo" / "cyber"
WEB = ROOT / "cyberjogo" / "web"
AREAS = areas.load_areas(CONTENT.parent)
LEVELS = content.load_levels(CONTENT)
RAIDS = raid_content.load_raids(CONTENT)
NOW = datetime(2026, 3, 4, 10, 0)


def solution(level, index):
    return next((CONTENT / "mundo-01" / "solucoes").glob(f"{level.id}-ex{index + 1:02d}.*")).read_text(encoding="utf-8")


class GameCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.state_path = Path(folder.name) / "progresso.json"
        self.game = self.new_game(progress.new_state(NOW))

    def new_game(self, state):
        return web_game.WebGame(LEVELS, RAIDS, state, self.state_path, clock=lambda: NOW,
                                area=dataclasses.replace(areas.load_area(CONTENT), replaced={}))

    def pass_until(self, number):
        """Marca como concluídos os níveis anteriores a `number`."""
        for level in LEVELS[: number - 1]:
            self.game.state["levels"][level.id] = {
                "best_stars": 1, "best_score": 0.8, "attempts": 1,
                "first_passed_at": "2026-03-01T10:00:00", "last_played_at": "2026-03-01T10:00:00"}

    def to_ticket(self, view):
        while view["phase"] in ("intro", "guess", "feedback"):
            if view["phase"] == "guess" and view["guess"]["feedback"] is None:
                view = self.game.guess(view["attempt"], 0)
            view = self.game.advance(view["attempt"])
        return view

    def reply(self, view, right=True):
        """Responde ao ticket mostrado, só com o que o browser recebeu e a solução do conteúdo."""
        attempt = self.game.attempt
        level, index, ticket = attempt.level, attempt.queue[0], view["ticket"]
        exercise = level.exercises[index]
        kind = exercise.type
        if kind == "choice":
            wanted = ticket["options"].index(exercise.options[exercise.answer])
            return self.game.answer(attempt.id, choice=wanted if right else (wanted + 1) % len(ticket["options"]))
        if kind == "truefalse":
            return self.game.answer(attempt.id, value=exercise.answer if right else not exercise.answer)
        if kind in ("short", "shell"):
            return self.game.answer(attempt.id, text=exercise.answers[0] if right else "zzz")
        if kind == "order":
            order = [ticket["items"].index(item) for item in exercise.items]
            return self.game.answer(attempt.id, order=order if right else order[::-1])
        if not right:
            return self.game.skip(attempt.id)
        if kind == "mission":
            return self.game.mission(attempt.id, solution(level, index))
        self.game.save_code(attempt.id, solution(level, index))
        return self.game.check_code(attempt.id)

    def play(self, level_id, wrong=0):
        """Joga um nível até ao resultado, falhando à primeira os `wrong` primeiros tickets."""
        view = self.to_ticket(self.game.open_level(level_id))
        for _step in range(60):       # com limite: um erro no jogo não pode prender os testes
            if view["phase"] == "done":
                return view
            view = self.reply(view, right=wrong <= 0)
            wrong -= 1
            view = self.to_ticket(view)
        self.fail(f"{level_id} não chega ao resultado")


class TestLevels(GameCase):
    def test_whole_world_can_be_played_and_pays_the_same_xp_as_the_terminal(self):
        for level in LEVELS[:-1]:
            with self.subTest(level=level.id):
                view = self.play(level.id)
                self.assertTrue(view["result"]["passed"])
                self.assertEqual(view["result"]["failed"], [])
        self.game.open_level("m01-n015")
        self.game.deliver("m01-n015", confirm=True)
        # 12 lições x 20, 2 bosses x 80, boss de mundo 400 (README: 800 XP no total).
        self.assertEqual(self.game.state["xp"], 800)
        stored, warning = progress.load(self.state_path, NOW)
        self.assertIsNone(warning)
        self.assertEqual(stored, self.game.state)

    def test_locked_and_unknown_levels_are_refused(self):
        for level_id, status in (("m01-n002", 403), ("m01-n015", 403), ("nada", 404)):
            with self.subTest(level=level_id), self.assertRaises(web_game.GameError) as caught:
                self.game.open_level(level_id)
            self.assertEqual(caught.exception.status, status)
        with self.assertRaises(web_game.GameError):
            self.game.deliver("m01-n015", confirm=True)
        self.assertEqual(self.game.state["world_bosses"], {})

    def test_nothing_sent_before_answering_gives_the_answer_away(self):
        self.pass_until(16)
        hidden = {"answer", "answers", "patterns", "checks", "explanation", "correct", "teach", "result", "starter"}

        def field_names(value):
            if isinstance(value, dict):
                return set(value) | {name for item in value.values() for name in field_names(item)}
            if isinstance(value, list):
                return {name for item in value for name in field_names(item)}
            return set()

        for level in LEVELS[:-1]:
            view = self.to_ticket(self.game.open_level(level.id))
            while view["phase"] == "ticket":
                index = self.game.attempt.queue[0]
                exercise = level.exercises[index]
                with self.subTest(level=level.id, exercise=index + 1):
                    self.assertEqual(field_names(view["ticket"]) & hidden, set())
                    sent = json.dumps(view["ticket"], ensure_ascii=False)
                    for secret in (exercise.explanation.strip(), exercise.teach.strip()):
                        if secret:
                            self.assertNotIn(json.dumps(secret, ensure_ascii=False)[1:-1], sent)
                    if exercise.type == "order":
                        self.assertNotEqual(tuple(view["ticket"]["items"]), exercise.items)
                view = self.to_ticket(self.reply(view))

    def test_wrong_answer_shows_the_solution_and_the_ticket_comes_back(self):
        view = self.to_ticket(self.game.open_level("m01-n001"))
        view = self.reply(view, right=False)
        self.assertEqual(view["feedback"]["result"], "wrong")
        self.assertEqual(view["prompt"], LEVELS[0].exercises[0].prompt.strip())
        self.assertEqual(view["feedback"]["correct_text"], grading.correct_answer_text(LEVELS[0].exercises[0]))
        self.assertEqual(self.game.attempt.queue[-1], 0)
        self.assertEqual(view["first_try_missed"], 1)

    def test_a_double_answer_does_not_count_twice(self):
        view = self.to_ticket(self.game.open_level("m01-n001"))
        self.reply(view)
        with self.assertRaises(web_game.GameError):
            self.game.answer(view["attempt"], choice=0)
        self.assertEqual(self.game.attempt.queue[0], 1)

    def test_opening_a_level_again_invalidates_the_old_tab(self):
        old = self.game.open_level("m01-n001")["attempt"]
        self.game.open_level("m01-n001")
        with self.assertRaises(web_game.GameError):
            self.game.advance(old)

    def test_a_level_left_halfway_is_resumed_after_a_restart(self):
        view = self.to_ticket(self.game.open_level("m01-n001"))
        self.reply(view, right=False)
        self.game.leave(view["attempt"])
        self.game = self.new_game(progress.load(self.state_path, NOW)[0])
        self.assertEqual(self.game.hub()["session"], "m01-n001")
        view = self.game.open_level("m01-n001")
        self.assertEqual((view["phase"], view["resumed"], view["first_try_missed"]), ("ticket", True, 1))

    def test_invalid_answers_do_not_consume_the_ticket(self):
        self.pass_until(3)
        view = self.to_ticket(self.game.open_level("m01-n003"))   # começa por uma escolha múltipla
        for answer in ({}, {"choice": -1}, {"choice": 99}, {"text": "x"}, {"value": True}):
            with self.subTest(answer=answer), self.assertRaises(web_game.GameError) as caught:
                self.game.answer(view["attempt"], **answer)
            self.assertEqual(caught.exception.status, 400)
        self.assertEqual(self.game.attempt.phase, "ticket")

    def test_second_skip_drops_the_ticket(self):
        self.pass_until(4)
        view = self.to_ticket(self.game.open_level("m01-n004"))
        skipped = []
        while view["phase"] == "ticket":
            practical = view["ticket"]["type"] == "code"
            view = self.reply(view, right=not practical)
            if practical:
                skipped.append(view["feedback"]["result"])
                self.assertEqual(view["feedback"]["why"], "")
            view = self.to_ticket(view)
        self.assertEqual(skipped, ["skipped", "skipped", "dropped", "dropped"])
        self.assertEqual(view["result"]["first_try"], len(LEVELS[3].exercises) - 2)
        self.assertEqual(view["result"]["unsolved"], 2)

    def test_what_was_given_up_is_still_unsolved_after_a_restart(self):
        self.pass_until(4)
        view = self.to_ticket(self.game.open_level("m01-n004"))
        while not self.game.attempt.dropped:
            view = self.to_ticket(self.reply(view, right=view["ticket"]["type"] != "code"))
        dropped = set(self.game.attempt.dropped)
        self.game.open_level("m01-n004")
        self.assertEqual(self.game.attempt.dropped, dropped)


class TestMoveOn(GameCase):
    def status(self, view, number):
        return view["levels"][number - 1]["status"]

    def test_it_opens_the_next_level_and_gives_nothing(self):
        view = self.to_ticket(self.game.open_level(LEVELS[0].id))
        self.assertTrue(view["can_move_on"])
        hub = self.game.move_on(view["attempt"])
        self.assertEqual((self.status(hub, 1), self.status(hub, 2), self.status(hub, 3)), ("left", "open", "locked"))
        self.assertEqual((hub["next"], hub["session"], hub["header"]["xp"]), (LEVELS[1].id, None, 0))
        self.assertEqual(hub["header"]["levels_done"], 0)

    def test_the_choice_survives_a_restart_and_the_level_can_still_be_passed(self):
        self.game.move_on(self.game.open_level(LEVELS[0].id)["attempt"])
        kept, warning = progress.load(self.state_path, self.game.clock())
        self.assertIsNone(warning)
        self.assertTrue(progress.is_left(kept, LEVELS[0].id))
        view = self.play(LEVELS[0].id)
        self.assertEqual((view["result"]["passed"], view["result"]["stars"]), (True, 2))
        self.assertEqual(self.status(self.game.hub(), 1), "done")

    def test_when_only_left_levels_remain_they_are_next(self):
        self.pass_until(len(LEVELS) + 1)
        del self.game.state["levels"][LEVELS[2].id]
        progress.leave_behind(self.game.state, LEVELS[2].id)
        self.assertEqual(self.game.hub()["next"], LEVELS[2].id)

    def test_the_final_project_needs_the_whole_world_done(self):
        boss = LEVELS[-1]
        self.assertEqual(boss.kind, "world_boss")
        for level in LEVELS[:-1]:
            hub = self.game.move_on(self.game.open_level(level.id)["attempt"])
        self.assertEqual((self.status(hub, boss.number), hub["next"]), ("locked", LEVELS[0].id))
        for call in (lambda: self.game.open_level(boss.id), lambda: self.game.deliver(boss.id, confirm=True)):
            with self.assertRaises(web_game.GameError):
                call()
        self.assertEqual(self.game.state["xp"], 0)
        self.pass_until(boss.number)
        self.assertEqual(self.game.hub()["next"], boss.id)

    def test_leaving_a_boss_after_mistakes_does_not_give_the_bonus_back(self):
        boss = LEVELS[4]
        for mistakes, xp in ((0, 80), (1, 60)):
            with self.subTest(mistakes=mistakes):
                self.setUp()
                self.pass_until(boss.number)
                view = self.to_ticket(self.game.open_level(boss.id))
                if mistakes:
                    self.reply(view, right=False)
                self.game.move_on(view["attempt"])
                self.assertEqual(self.play(boss.id)["result"]["xp"], xp)

    def test_a_boss_lost_to_another_level_after_mistakes_also_counts_as_an_attempt(self):
        boss = LEVELS[4]
        self.pass_until(boss.number)
        self.reply(self.to_ticket(self.game.open_level(boss.id)), right=False)
        self.reply(self.to_ticket(self.game.open_level(LEVELS[0].id)))
        self.assertEqual(self.play(boss.id)["result"]["xp"], 60)

    def test_only_a_level_followed_by_an_ordinary_one_promises_to_open_it(self):
        self.pass_until(len(LEVELS))
        opens = {level.number: self.game.open_level(level.id)["opens_next"] for level in LEVELS[:-1]}
        self.assertEqual([number for number, value in opens.items() if not value], [len(LEVELS) - 1])

    def test_coming_back_to_a_left_level_points_to_the_first_one_undone(self):
        self.game.move_on(self.game.open_level(LEVELS[0].id)["attempt"])
        self.play(LEVELS[1].id)
        self.assertEqual(self.play(LEVELS[0].id)["result"]["next"]["id"], LEVELS[2].id)

    def test_a_passed_level_is_never_left(self):
        view = self.play(LEVELS[0].id)
        self.assertFalse(view["can_move_on"])
        with self.assertRaises(web_game.GameError):
            self.game.move_on(view["attempt"])
        again = self.game.open_level(LEVELS[0].id)
        self.game.move_on(again["attempt"])
        self.assertEqual(self.status(self.game.hub(), 1), "done")


class TestNeeded(unittest.TestCase):
    def test_how_many_have_to_be_solved(self):
        self.assertEqual({total: web_game.needed_to_pass(total) for total in (1, 3, 4, 10, 12)},
                         {1: 1, 3: 3, 4: 3, 10: 7, 12: 9})


class TestBoss(GameCase):
    def test_integrity_follows_the_seventy_percent_rule(self):
        for total in range(1, 21):
            allowed = web_game.misses_allowed(total)
            self.assertGreaterEqual((total - allowed) / total, 0.7)
            self.assertLess((total - allowed - 1) / total, 0.7)

    def test_a_boss_solved_after_mistakes_passes_and_only_loses_the_bonus(self):
        level = LEVELS[4]
        allowed = web_game.misses_allowed(len(level.exercises))
        for wrong, xp in ((allowed, 80), (allowed + 1, 60)):
            with self.subTest(wrong=wrong):
                self.setUp()
                self.pass_until(level.number)
                view = self.play(level.id, wrong=wrong)
                self.assertEqual((view["result"]["passed"], view["result"]["xp"]), (True, xp))
                self.assertEqual(view["integrity"]["percent"] > 0, wrong == allowed)

    def test_a_boss_needs_its_code_solved_and_a_lesson_does_not(self):
        for number, passes in ((5, False), (4, True)):
            with self.subTest(number=number):
                self.setUp()
                self.pass_until(number)
                view = self.to_ticket(self.game.open_level(LEVELS[number - 1].id))
                while view["phase"] == "ticket":
                    code = view["ticket"]["type"] == "code"
                    if code and view["ticket"]["skip"] == "last":
                        self.assertEqual(view["ticket"]["skip_fails"], not passes)
                    view = self.to_ticket(self.reply(view, right=not code))
                self.assertEqual((view["result"]["passed"], view["can_pass"]), (passes, passes))
                self.assertEqual(view["result"]["required_left"], not passes)

    def test_boss_code_stays_last_in_the_case_format(self):
        self.pass_until(5)
        view = self.to_ticket(self.game.open_level("m01-n005"))
        self.reply(view, right=False)
        self.assertEqual(LEVELS[4].exercises[self.game.attempt.queue[-1]].type, "code")


class TestCodeFiles(GameCase):
    def setUp(self):
        super().setUp()
        self.pass_until(4)
        view = self.to_ticket(self.game.open_level("m01-n004"))
        while view["ticket"]["type"] != "code":
            view = self.to_ticket(self.reply(view))
        self.view = view
        self.path = Path(view["ticket"]["code_file"]["path"])
        self.assertEqual(view["ticket"]["code_file"]["start"], self.path.read_text(encoding="utf-8"))   # para «Voltar ao início»

    def test_code_is_written_to_the_players_file(self):
        self.assertEqual(self.path, workspace.code_file(self.state_path, LEVELS[3], self.game.attempt.queue[0]))
        self.game.save_code(self.view["attempt"], "def nada():\n    pass\n")
        view = self.game.check_code(self.view["attempt"])
        self.assertEqual(view["phase"], "ticket")
        self.assertFalse(view["report"]["results"])
        self.assertEqual(self.path.read_text(encoding="utf-8"), "def nada():\n    pass\n")

    def test_work_done_in_another_editor_is_not_overwritten_without_asking(self):
        self.path.write_text("# feito no nano\n", encoding="utf-8")
        with self.assertRaises(web_game.GameError) as caught:
            self.game.save_code(self.view["attempt"], "# feito no browser\n")
        self.assertEqual(caught.exception.status, 412)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "# feito no nano\n")
        self.game.save_code(self.view["attempt"], "# feito no browser\n", force=True)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "# feito no browser\n")

    def test_code_written_in_another_editor_is_what_gets_tested(self):
        self.path.write_text(solution(LEVELS[3], self.game.attempt.queue[0]), encoding="utf-8")
        self.assertEqual(self.game.check_code(self.view["attempt"])["phase"], "feedback")

    def test_leaving_stops_a_running_check_and_other_requests_still_answer(self):
        failure = []
        self.game.save_code(self.view["attempt"], "while True:\n    pass\n")

        def check():
            try:
                self.game.check_code(self.view["attempt"])
            except web_game.GameError as exc:
                failure.append(exc)

        thread = threading.Thread(target=check)
        start = time.monotonic()
        thread.start()
        while self.game.attempt.cancel is None:
            time.sleep(0.01)
        self.game.hub()
        self.game.leave(self.view["attempt"])
        thread.join(10)
        self.assertLess(time.monotonic() - start, 4)     # o tempo limite do exercício é 5 s
        self.assertEqual(len(failure), 1)


class TestWorldBossAndRaid(GameCase):
    def test_delivery_needs_an_answer_or_a_confirmation_and_pays_once(self):
        self.pass_until(15)
        view = self.game.open_level("m01-n015")
        with self.assertRaises(web_game.GameError) as caught:
            self.game.deliver("m01-n015")
        self.assertEqual(caught.exception.status, 412)
        self.game.save_delivery("m01-n015", view["text"] + "O meu relatório.\n", view["text"])
        self.assertEqual(self.game.deliver("m01-n015")["outcome"]["xp"], 400)
        again = self.game.deliver("m01-n015", grade="Bom", note="Continua")
        self.assertEqual((again["outcome"]["xp"], again["delivered"]["grade"]), (0, "Bom"))

    def test_raid_never_touches_progress_and_hides_the_profile(self):
        before = json.dumps(self.game.state)
        ids = {profile.id for profile in RAIDS[0].profiles}
        draft = self.game.raid_draft()
        view = self.game.raid_begin([control["id"] for control in draft["controls"][:2]])
        while not view["finished"]:
            sent = json.dumps([draft, view])
            self.assertFalse([i for i in ids if i in sent])
            action = next((a for a in view["actions"] if a["status"] == "available"), None)
            if action:
                view = self.game.raid_act(action["id"])
            view = self.game.raid_end_turn()
        self.assertIn(view["summary"]["outcome"], ("contido", "contido_com_perdas", "comprometido"))
        self.assertEqual(json.dumps(self.game.state), before)
        with self.assertRaises(web_game.GameError):
            self.game.raid_end_turn()

    def test_events_are_logged_and_summarised_as_web(self):
        self.play("m01-n001")
        self.game.survey("m01-n001", "continuar", 4)
        row = events.summarise(events.read(self.game.events_path))[0]
        self.assertEqual((row["format"], row["passed"], row["survey"]), ("web", True, {"continuar": 4}))


class TestNarrative(unittest.TestCase):
    def test_every_level_has_an_opening_and_known_characters(self):
        story = narrative.Narrative(CONTENT / "narrativa.toml")
        for level in LEVELS:
            with self.subTest(level=level.id):
                self.assertIn(level.id, story.levels)
                self.assertTrue(story.opening(level.id)["line"])
                self.assertLessEqual(set(story.levels[level.id]["elenco"]), set(story.characters))

    def test_every_character_has_an_avatar(self):
        page = (WEB / "templates" / "game.html").read_text(encoding="utf-8")
        for who in narrative.Narrative(CONTENT / "narrativa.toml").characters:
            self.assertIn(f'id="av-{who}"', page)

    def test_lines_are_short(self):
        data = tomllib.loads((CONTENT / "narrativa.toml").read_text(encoding="utf-8"))
        lines = [entry["fala"] for entry in data["niveis"].values()] + list(data["geral"].values())
        lines += [line for person in data["personagens"].values() for key in ("certo", "errado") for line in person[key]]
        for line in lines:
            with self.subTest(line=line):
                self.assertLessEqual(len(line.split()), 25)


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.folder.cleanup)
        cls.game = web_game.WebGame(LEVELS, RAIDS, progress.new_state(NOW), Path(cls.folder.name) / "p.json")
        cls.sock = server.bind(0)
        cls.addClassCleanup(cls.sock.close)
        cls.port = cls.sock.getsockname()[1]
        cls.server = uvicorn.Server(uvicorn.Config(server.create_app(AREAS, {"cyber": cls.game}, cls.port), log_level="error"))
        cls.thread = threading.Thread(target=cls.server.run, kwargs={"sockets": [cls.sock]}, daemon=True)
        cls.thread.start()
        cls.addClassCleanup(cls.stop)
        while not cls.server.started:
            time.sleep(0.01)
        cls.token = re.search(r'token" content="([^"]+)"', cls.call("GET", "/", token=None)[1])[1]

    @classmethod
    def stop(cls):
        cls.server.should_exit = True
        cls.thread.join(10)

    @classmethod
    def call(cls, method, path, body=None, host=None, origin="own", token="own", headers=None):
        host = host or f"127.0.0.1:{cls.port}"
        sent = {"Host": host, **(headers or {})}
        if token is not None:
            sent["X-Cyberjogo-Token"] = cls.token if token == "own" else token
        if origin is not None and method == "POST":
            sent["Origin"] = f"http://{host}" if origin == "own" else origin
        data = None if body is None else json.dumps(body) if not isinstance(body, bytes) else body
        if data is not None:
            sent["Content-Type"] = "application/json"
        connection = http.client.HTTPConnection("127.0.0.1", cls.port, timeout=10)
        try:
            connection.request(method, path, data, sent)
            response = connection.getresponse()
            cls.headers = response.headers
            return response.status, response.read().decode("utf-8")
        finally:
            connection.close()

    def test_listens_only_on_loopback(self):
        self.assertEqual(server.HOST, "127.0.0.1")
        self.assertEqual(self.sock.getsockname()[0], "127.0.0.1")

    def test_the_page_itself_can_use_the_api(self):
        for host in ("127.0.0.1", "localhost"):
            with self.subTest(host=host):
                self.assertEqual(self.call("GET", "/api/cyber/hub", host=f"{host}:{self.port}")[0], 200)
                self.assertEqual(self.call("POST", "/api/cyber/week", {"goal": 6}, host=f"{host}:{self.port}")[0], 200)

    def test_api_refuses_missing_or_wrong_token(self):
        for token in (None, "", "errado", "é"):
            for method, path in (("GET", "/api/cyber/hub"), ("GET", "/api/cyber/inventory"), ("POST", "/api/cyber/week")):
                with self.subTest(token=token, path=path):
                    given = token.encode("utf-8").decode("latin-1") if token else token
                    self.assertEqual(self.call(method, path, {} if method == "POST" else None, token=given)[0], 403)

    def test_posts_from_other_origins_are_refused_even_with_the_token(self):
        for origin in (None, "null", "http://evil.example", f"http://127.0.0.1:{self.port + 1}",
                       f"https://127.0.0.1:{self.port}", f"http://localhost:{self.port}"):
            with self.subTest(origin=origin):
                self.assertEqual(self.call("POST", "/api/cyber/week", {"goal": 9}, origin=origin)[0], 403)
        self.assertEqual(self.game.state["weekly"]["goal"], 6)

    def test_other_hosts_are_refused_even_for_the_page(self):
        for host in ("evil.example", f"evil.example:{self.port}", "127.0.0.1", f"127.0.0.1:{self.port}.evil.example"):
            with self.subTest(host=host):
                status, text = self.call("GET", "/", host=host)
                self.assertEqual(status, 421)
                self.assertNotIn(self.token, text)

    def test_no_cors_and_strict_headers(self):
        for path in ("/", "/api/cyber/hub", "/static/js/app.js"):
            self.call("GET", path, headers={"Origin": "http://evil.example"} if path != "/api/cyber/hub" else {})
            with self.subTest(path=path):
                self.assertIsNone(self.headers["Access-Control-Allow-Origin"])
                self.assertIn("default-src 'none'", self.headers["Content-Security-Policy"])
                self.assertNotIn("unsafe", self.headers["Content-Security-Policy"])
                self.assertEqual(self.headers["X-Frame-Options"], "DENY")
        status, _ = self.call("OPTIONS", "/api/cyber/week", headers={"Origin": "http://evil.example"}, token=None)
        self.assertEqual(status, 403)

    def test_bad_bodies_are_refused(self):
        for body in (b"{", b"[]", {"goal": "6"}, {"goal": True}, {"goal": 0}, {"outro": 1}):
            with self.subTest(body=body):
                self.assertEqual(self.call("POST", "/api/cyber/week", body)[0], 400)
        self.assertEqual(self.call("POST", "/api/cyber/week", b" " * (server.MAX_BODY + 1))[0], 413)

    def test_api_documentation_and_files_outside_static_are_not_served(self):
        for path in ("/docs", "/openapi.json", "/static/../server.py", "/static/%2e%2e/game.py"):
            with self.subTest(path=path):
                self.assertEqual(self.call("GET", path)[0], 404)

    def test_game_errors_become_messages(self):
        status, text = self.call("POST", "/api/cyber/level/open", {"level": "m01-n002"})
        self.assertEqual(status, 403)
        self.assertIn("bloqueado", json.loads(text)["error"])

    def test_the_spaced_review_answers_by_http_and_is_as_protected_as_the_rest(self):
        rewards.record_lesson(self.game.state, "m01-n001", 1.0, 2, datetime.now() - timedelta(days=4))
        self.addCleanup(self.game.state["levels"].clear)
        self.assertEqual(self.call("POST", "/api/cyber/spaced/open", origin="http://evil.example")[0], 403)
        self.assertEqual(self.call("POST", "/api/cyber/spaced/open", token="x")[0], 403)
        status, text = self.call("POST", "/api/cyber/spaced/open", {})
        view = json.loads(text)
        self.assertEqual((status, view["view"], view["phase"]), (200, "spaced", "question"))
        for body in ({"attempt": view["attempt"]}, {"attempt": view["attempt"], "sure": "sim"},
                     {"attempt": view["attempt"], "sure": True}, {"attempt": "outra", "sure": True}):
            with self.subTest(body):
                self.assertIn(self.call("POST", "/api/cyber/spaced/answer", body)[0], (400, 409))
        self.assertEqual(self.call("POST", "/api/cyber/spaced/machine", {"level": "m01-n001"})[0], 403)
        status, text = self.call("POST", "/api/cyber/spaced/leave", {"attempt": view["attempt"]})
        self.assertEqual((status, json.loads(text)["spaced"]["due"]), (200, 1))

    def test_a_busy_port_is_explained(self):
        self.assertIn("ocupada", server.serve(AREAS, {}, self.port))


class TestSource(unittest.TestCase):
    def test_script_never_builds_html_from_text(self):
        script = "".join(path.read_text(encoding="utf-8") for path in (WEB / "static" / "js").glob("*.js"))
        code = re.sub(r"/\*.*?\*/", "", script, flags=re.DOTALL)
        for name in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            self.assertNotIn(name, code)

    def test_page_loads_nothing_from_the_internet(self):
        for path in [*(WEB / "templates").glob("*.html"), *(WEB / "static").rglob("*.css")]:
            with self.subTest(file=path.name):
                self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?:src|href)=\"https?:|url\(|@import")

    def test_adapter_knows_neither_fastapi_nor_textual(self):
        for name in ("game", "narrative"):
            tree = ast.parse((WEB / f"{name}.py").read_text(encoding="utf-8"))
            imported = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
            imported |= {n.module.split(".")[0] for n in ast.walk(tree)
                         if isinstance(n, ast.ImportFrom) and n.module and n.level == 0}
            self.assertEqual(imported & {"fastapi", "starlette", "uvicorn", "pydantic", "textual", "rich"}, set())

    def test_port_option(self):
        parse = cli.build_parser().parse_args
        self.assertIsNone(parse([]).web)
        self.assertEqual(parse(["--web"]).web, server.DEFAULT_PORT)
        self.assertEqual(parse(["--web", "9000"]).web, 9000)


if __name__ == "__main__":
    unittest.main()
