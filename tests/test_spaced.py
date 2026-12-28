"""Revisão espaçada: datas, terceira estrela, sessão e as duas áreas (docs/revisao-espacada.md)."""

import json
import random
import tempfile
import time
import tomllib
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from cyberjogo import content, progress, review, review_content, rewards, spaced, weekly
from cyberjogo.web.career import Career
from cyberjogo.web.errors import GameError
from cyberjogo.web.game import PRACTICAL_TYPES, WebGame
from cyberjogo.web.lab_desk import LabDesk
from cyberjogo.web.spaced_desk import questions
from tests.test_career import AREAS, LOADED
from tests.test_lab import FakeEngine

START = datetime(2026, 5, 4, 9, 0)        # uma segunda-feira
TODAY = START.date()
REVIEWS = {name: review_content.load_reviews(AREAS[name].folder, LOADED[name][0]) for name in ("cyber", "devops")}
OWN = "m01-n001"
SHARED = "base:m01-n001"


def passed(state, *level_ids, when=START, stars=2):
    for level_id in level_ids:
        rewards.record_lesson(state, level_id, 1.0, stars, when)
    return state


def fresh(*level_ids, when=START):
    return passed(progress.new_state(when), *level_ids, when=when)


class TestDates(unittest.TestCase):
    """As regras, num dia de cada vez."""

    def setUp(self):
        self.state, self.day = fresh("a"), 0

    def due(self):
        return (spaced.card(self.state, "a", TODAY + timedelta(days=self.day)).due - TODAY).days

    def reply(self, day, correct=True, sure=False, item="x"):
        self.day = day
        return spaced.answer(self.state, "a", item, correct, sure, TODAY + timedelta(days=day))

    def test_right_answers_come_back_after_3_10_and_30_days_and_stay_at_30(self):
        self.assertEqual(self.due(), 3)
        for day, interval, following in ((3, 3, 13), (13, 10, 43), (43, 30, 73), (73, 30, 103)):
            self.assertEqual(self.reply(day), interval)
            self.assertEqual(self.due(), following)

    def test_a_late_review_counts_from_the_day_it_is_done(self):
        self.reply(20)
        self.assertEqual(self.due(), 30)

    def test_a_wrong_answer_goes_back_to_three_days(self):
        for day in (3, 13):
            self.reply(day)
        self.reply(43, correct=False)
        self.assertEqual(self.due(), 46)
        self.reply(46)
        self.assertEqual(self.due(), 56)

    def test_wrong_and_sure_comes_back_tomorrow_and_then_climbs_from_the_bottom(self):
        self.reply(3)
        self.reply(13, correct=False, sure=True)
        self.assertEqual(self.due(), 14)
        self.reply(14, sure=True)
        self.assertEqual(self.due(), 17)

    def test_before_the_date_nothing_counts(self):
        before = json.dumps(self.state)
        for day in (0, 1, 2):
            self.assertIsNone(self.reply(day))
        self.reply(3)
        after = json.dumps(self.state)
        self.assertIsNone(self.reply(3, correct=False, sure=True))      # duas vezes no mesmo dia
        self.assertNotEqual(before, after)
        self.assertEqual(json.dumps(self.state), after)

    def test_a_lesson_not_passed_has_no_date(self):
        rewards.entry_of(self.state, "b")["left"] = True
        for level_id in ("b", "c"):
            self.assertIsNone(spaced.card(self.state, level_id, TODAY))
            self.assertIsNone(spaced.answer(self.state, level_id, "x", True, True, TODAY + timedelta(days=99)))

    def test_the_most_overdue_come_first(self):
        cards = [(name, spaced.Card(3, TODAY + timedelta(days=day))) for name, day in
                 (("hoje", 0), ("velha", -9), ("amanhã", 1), ("ontem", -1))]
        self.assertEqual(spaced.due(cards, TODAY), ["velha", "ontem", "hoje"])
        self.assertEqual(spaced.following(cards), TODAY - timedelta(days=9))

    def test_the_star_needs_a_right_answer_after_ten_days_or_more(self):
        for interval, correct, wins in ((1, True, False), (3, True, False), (10, True, True), (30, True, True),
                                        (10, False, False), (None, True, False)):
            self.assertIs(spaced.earns_star(interval, correct), wins, (interval, correct))


    def test_what_was_wrong_and_sure_and_what_can_win_the_star_do_not_wait_for_the_rest(self):
        def late(interval, days):
            return spaced.Card(interval, TODAY - timedelta(days=days))

        cards = [("nova1", late(3, 90)), ("nova2", late(3, 80)), ("com estrela", late(30, 70)), ("vale estrela", late(10, 2)),
                 ("com certeza", late(1, 1)), ("ainda não", spaced.Card(10, TODAY + timedelta(days=1)))]
        self.assertEqual(spaced.due(cards, TODAY, lambda ref: ref == "com estrela"),
                         ["vale estrela", "com certeza", "nova1", "nova2", "com estrela"])

    def test_the_rest_takes_turns_between_chapters(self):
        cards = [(name, spaced.Card(3, TODAY - timedelta(days=days))) for name, days in
                 (("a1", 9), ("a2", 8), ("a3", 7), ("b1", 6), ("b2", 5), ("c1", 4))]
        self.assertEqual(spaced.due(cards, TODAY, group=lambda ref: ref[0]), ["a1", "b1", "c1", "a2", "b2", "a3"])


class TestOldAndDamagedStates(unittest.TestCase):
    def test_an_impossible_date_is_due_today_instead_of_never(self):
        far = date(2026, 9, 1)
        state = fresh("a")
        spaced.answer(state, "a", "x", True, False, far)                 # respondido com o relógio adiantado
        self.assertEqual(spaced.card(state, "a", TODAY).due, TODAY)
        self.assertEqual(spaced.answer(state, "a", "x", True, False, TODAY), 10)
        self.assertEqual(spaced.card(state, "a", TODAY).due, TODAY + timedelta(days=30))
        for when in ("9999-12-31T00:00:00", "2027-01-01T00:00:00", {}, 3):
            state = fresh("a")
            state["levels"]["a"]["first_passed_at"] = when
            with self.subTest(when):
                self.assertEqual(spaced.card(state, "a", TODAY).due, TODAY)

    def test_an_old_state_is_due_three_days_after_the_first_pass(self):
        state = fresh("a")
        self.assertNotIn(spaced.KEY, state)
        passed(state, "a", when=START + timedelta(days=30))              # repetir não muda a data
        self.assertEqual(spaced.card(state, "a", TODAY).due, date(2026, 5, 7))

    def test_a_damaged_record_counts_as_never_reviewed(self):
        good = {"interval": 10, "due": "2026-06-01", "seen": ["x"]}
        for bad in (None, 7, [], "x", {"a": None}, {"a": []}, {"a": {}}, {"a": {**good, "interval": 7}},
                    {"a": {**good, "interval": True}}, {"a": {**good, "interval": "10"}}, {"a": {**good, "due": 5}},
                    {"a": {**good, "due": "ontem"}}, {"a": {"interval": 10}}, {"a": {**good, "due": {}}},
                    {"a": {**good, "due": ["2026-06-01"]}}, {"a": {**good, "interval": {}}}, {"a": {**good, "seen": {}, "due": None}}):
            state = {**fresh("a"), spaced.KEY: bad}
            with self.subTest(bad):
                self.assertEqual(spaced.card(state, "a", TODAY).due, date(2026, 5, 7))
                self.assertFalse(spaced.owes_machine(state, "a"))
                self.assertEqual(spaced.answer(state, "a", "x", True, False, date(2026, 5, 7)), 3)
                self.assertEqual(spaced.card(state, "a", date(2026, 5, 7)).due, date(2026, 5, 17))

    def test_damaged_questions_and_flags_are_ignored(self):
        state = fresh("a")
        state[spaced.KEY] = {"a": {"interval": 10, "due": "2026-06-01", "seen": [1, "x", None], "machine": "sim"}}
        self.assertEqual(spaced.card(state, "a", date(2026, 5, 25)), spaced.Card(10, date(2026, 6, 1), ("x",)))
        self.assertFalse(spaced.owes_machine(state, "a"))
        state["levels"]["a"]["review_star"] = "sim"
        self.assertEqual(progress.best_stars(state, "a"), 2)

    def test_a_pass_without_a_readable_date_is_due_now(self):
        state = fresh("a")
        state["levels"]["a"]["first_passed_at"] = "há muito"
        self.assertEqual(spaced.due([("a", spaced.card(state, "a", TODAY))], TODAY), ["a"])

    def test_a_state_with_reviews_survives_the_disk_and_so_does_a_damaged_one(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "p.json"
            for kept in ({"a": {"interval": 10, "due": "2026-06-01", "seen": []}}, "estragado"):
                state = {**fresh("a"), spaced.KEY: kept}
                progress.save(path, state)
                loaded, warning = progress.load(path, START)
                self.assertEqual((loaded, warning), (state, None))


class TestThirdStar(unittest.TestCase):
    def test_it_pays_ten_once_and_replaying_the_lesson_neither_loses_nor_repays_it(self):
        state = passed(progress.new_state(START), "a", stars=1)
        self.assertEqual(rewards.record_review_star(state, "a", START), 10)
        self.assertEqual((progress.best_stars(state, "a"), state["xp"]), (2, 20))
        self.assertEqual(rewards.record_review_star(state, "a", START), 0)
        self.assertEqual(rewards.record_lesson(state, "a", 1.0, 2, START)["xp"], 10)
        rewards.record_lesson(state, "a", 0.0, 0, START)
        self.assertEqual((progress.best_stars(state, "a"), state["xp"]), (3, 30))
        self.assertEqual(rewards.balance(state["ledger"]), state["xp"])

    def test_only_a_passed_lesson_can_have_it(self):
        with self.assertRaises(ValueError):
            rewards.record_review_star(progress.new_state(START), "a", START)


class TestVariety(unittest.TestCase):
    def test_every_question_comes_out_before_any_repeats_and_never_twice_in_a_row(self):
        items, seen = ["a", "b", "c", "d"], []
        for turn in range(12):
            item = spaced.pick(items, seen, random.Random(turn))
            self.assertNotEqual(seen[-1:], [item])
            seen = [old for old in seen if old != item] + [item]
            if turn == 3:
                self.assertEqual(sorted(seen), items)

    def test_every_lesson_has_something_to_ask(self):
        for name, (levels, _intros, _tags) in LOADED.items():
            game = type("Game", (), {"review": type("Desk", (), {"reports": REVIEWS.get(name, [])})})
            for level in levels:
                if level.kind == "lesson":
                    with self.subTest(area=name, level=level.id):
                        found = questions(game, level)
                        self.assertTrue(found)
                        self.assertFalse([one for one in found.values() if getattr(one, "type", "") in PRACTICAL_TYPES])

    def test_every_lesson_has_at_least_two_questions_and_the_thin_ones_three(self):
        for name, (levels, _intros, _tags) in LOADED.items():
            game = type("Game", (), {"review": type("Desk", (), {"reports": REVIEWS.get(name, [])})})
            for level in levels:
                if level.kind == "lesson":
                    self.assertGreaterEqual(len(questions(game, level)), 3 if level.review else 2, (name, level.id))

    def test_a_badly_written_review_question_is_refused(self):
        good = {"prompt": "P?", "options": ["a", "b", "c"], "answer": 0, "explanation": "E."}
        self.assertEqual(len(content._parse_review({"review": [good]}, "x", "lesson")), 1)
        for bad in ({"answer": 3}, {"answer": -1}, {"answer": True}, {"options": ["a", "b"]}, {"options": ["a", "a", "b"]},
                    {"prompt": ""}, {"explanation": ""}, {"hints": ["x"]}):
            with self.subTest(bad), self.assertRaises(content.ContentError):
                content._parse_review({"review": [{**good, **bad}]}, "x", "lesson")
        with self.assertRaises(content.ContentError):
            content._parse_review({"review": [good]}, "x", "zone_boss")

    def test_every_shared_lesson_says_which_guess_is_best(self):
        for level in LOADED["base"][0]:
            if level.kind == "lesson":
                self.assertIn(level.guess.best, range(len(level.guess.options)), level.id)

    def test_a_best_guess_out_of_range_is_refused(self):
        source = next(AREAS["base"].folder.glob("mundo-01/nivel-001*.toml"))
        data = tomllib.loads(source.read_text(encoding="utf-8"))
        for best in (-1, 2, "1", True):
            with self.subTest(best), self.assertRaises(content.ContentError):
                content._parse_guess({"guess": {**data["guess"], "best": best}}, "x", "")

    def test_a_lesson_of_machines_only_must_mark_the_best_guess(self):
        source = AREAS["base"].folder
        level = next(level for level in LOADED["base"][0] if level.kind == "lesson"
                     and all(exercise.type == "lab" for exercise in level.exercises))
        original = next(path for path in source.glob("mundo-*/nivel-*.toml")
                        if f'id = "{level.id}"' in path.read_text(encoding="utf-8"))
        text = "\n".join(line for line in original.read_text(encoding="utf-8").splitlines() if not line.startswith("best ="))
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / original.name
            copy.write_text(text, encoding="utf-8")
            with self.assertRaisesRegex(content.ContentError, "best"):
                content.load_levels(Path(folder))


class SessionCase(unittest.TestCase):
    """O jogo com o conteúdo a sério, máquinas a fingir e um relógio que os testes adiantam."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.now = START
        self.start()

    def start(self):
        self.games, self.engines = {}, {}
        for name, (levels, intros, tags) in LOADED.items():
            path = self.folder / name / "progresso.json"
            path.parent.mkdir(exist_ok=True)
            state, _warning = progress.load(path, self.now)
            self.engines[name] = FakeEngine()
            self.games[name] = WebGame(levels, [], state, path, clock=lambda: self.now, area=AREAS[name], intros=intros,
                                       tags=tags, reviews=REVIEWS.get(name, ()), rng=random.Random(1),
                                       lab_desk=LabDesk(self.engines[name]))
            self.addCleanup(self.games[name].close)
        self.cyber, self.devops = (Career(AREAS[name], self.games) for name in ("cyber", "devops"))

    def passed(self, public_id):
        owner, _, level_id = public_id.rpartition(":")
        passed(self.games[owner or "cyber"].state, level_id, when=self.now)
        self.games[owner or "cyber"].save()

    def later(self, days):
        self.now += timedelta(days=days)

    def card(self, career):
        return career.hub()["spaced"]

    def reply(self, career, view, right=True, sure=False):
        """Responde certo ou errado, como o browser: só com o que lá aparece."""
        desk = career.spaced
        _lesson, _ref, question = desk._question()
        if isinstance(question, review.Report):
            body = {"line": question.wrong if right else (question.wrong + 1) % (len(question.lines) + 1)}
        elif question.type == "choice":
            answer = question.options[question.answer]
            body = {"choice": next(i for i, text in enumerate(view["ticket"]["options"]) if (text == answer) is right)}
        elif question.type == "truefalse":
            body = {"value": question.answer is right}
        elif question.type == "order":
            order = [view["ticket"]["items"].index(item) for item in question.items]
            body = {"order": order if right else order[::-1]}
        else:
            body = {"text": question.answers[0] if right else "zzz"}
        return desk.answer(view["attempt"], sure=sure, **body)

    def session(self, career, right=True, sure=False):
        view = career.spaced.open()
        while view["phase"] != "done":
            view = self.reply(career, view, right, sure)
            self.assertIs(view["feedback"]["correct"], right)
            view = career.spaced.advance(view["attempt"])
        return view

    def stars(self, career, public_id):
        return next(level["stars"] for level in career.hub()["levels"] if level["id"] == public_id)


class TestSession(SessionCase):
    def test_the_hub_says_when_and_never_locks_anything(self):
        self.assertIsNone(self.card(self.cyber))
        with self.assertRaises(GameError):
            self.cyber.spaced.open()
        self.passed(OWN)
        self.assertEqual(self.card(self.cyber), {"due": 0, "size": 0, "days": 10, "machines": [], "next": "2026-05-07"})
        open_before = [level["status"] for level in self.cyber.hub()["levels"]]
        self.later(200)
        hub = self.cyber.hub()
        self.assertEqual((hub["spaced"]["due"], hub["spaced"]["size"], hub["spaced"]["next"]), (1, 1, None))
        self.assertEqual([level["status"] for level in hub["levels"]], open_before)
        self.assertEqual(self.stars(self.cyber, OWN), 2)

    def asked(self):
        view = self.session(self.cyber)
        return [answer["lesson"]["id"] for answer in view["result"]["answers"]]

    def test_a_star_within_reach_comes_first_and_chapters_take_turns(self):
        shared = {world: [f"base:{level.id}" for level in LOADED["base"][0] if level.world == world and level.kind == "lesson"]
                  for world in (1, 2)}
        self.passed(shared[2][5])
        self.later(3)
        self.session(self.cyber)                       # volta daqui a 10 dias, já a contar para a estrela
        for public_id in shared[1][:6] + shared[2][:3]:
            self.passed(public_id)
        self.later(10)
        one, two = shared[1], shared[2]
        self.assertEqual(self.asked(), [two[5], one[0], two[0], one[1], two[1]])

    def test_without_ever_doing_a_machine_every_lesson_is_still_reviewed(self):
        chapters = [chapter for chapter in self.cyber.chapters if chapter.shared]
        lessons = [chapter.public_id(level.id) for chapter in chapters for level in chapter.levels if level.kind == "lesson"]
        for public_id in lessons:
            self.passed(public_id)
        seen = set()
        for _week in range(60):
            self.later(7)
            if self.card(self.cyber)["due"]:
                seen.update(self.asked())
        self.assertEqual(seen, set(lessons))

    def test_a_damaged_record_never_closes_the_hub(self):
        self.passed(SHARED)
        for damaged in ({"interval": 10, "due": {}}, [], 3):
            self.games["base"].state[spaced.KEY] = {"m01-n001": damaged}
            with self.subTest(damaged):
                self.assertEqual(self.card(self.cyber)["next"], "2026-05-07")

    def test_an_old_tab_can_leave_without_touching_the_review_of_the_other(self):
        self.passed(OWN)
        self.later(3)
        old = self.cyber.spaced.open()["attempt"]
        view = self.cyber.spaced.open()
        self.assertEqual(self.cyber.spaced_leave(old)["view"], "hub")
        with self.assertRaises(GameError):
            self.cyber.spaced.answer(old, sure=True, choice=0)
        self.assertTrue(self.reply(self.cyber, view)["feedback"]["correct"])
        self.cyber.spaced_leave(view["attempt"])
        self.assertEqual(self.cyber.spaced_leave(view["attempt"])["view"], "hub")

    def test_it_says_when_the_next_review_can_win_the_star(self):
        self.passed(OWN)
        for right, worth in ((True, True), (False, False)):
            self.later(31)
            view = self.reply(self.cyber, self.cyber.spaced.open(), right)
            self.assertIs(view["feedback"]["worth"], worth)

    def test_at_most_five_one_per_lesson_the_oldest_first(self):
        shared = [f"base:{level.id}" for level in LOADED["base"][0] if level.world == 1 and level.kind == "lesson"][:7]
        for public_id in reversed(shared):
            self.passed(public_id)
            self.later(1)
        self.later(10)
        view = self.session(self.cyber)
        self.assertEqual([answer["lesson"]["id"] for answer in view["result"]["answers"]], shared[::-1][:5])
        self.assertEqual(self.card(self.cyber)["due"], 2)

    def test_nothing_gives_the_answer_away_before_the_player_answers(self):
        for level in LOADED["cyber"][0]:
            if level.kind == "lesson" and level.id not in AREAS["cyber"].replaced:
                self.passed(level.id)
        for _ in range(12):
            self.later(31)
            view = self.cyber.spaced.open()
            while view["phase"] != "done":
                self.assertNotIn("wiki", view)
                self.assertNotIn("feedback", view)
                self.assertNotIn("lesson", view)
                _lesson, _ref, question = self.cyber.spaced._question()
                self.assertLessEqual(set(view), {"view", "header", "attempt", "phase", "total", "decided", "texts", "area",
                                                 "speaker", "ticket", "report"})
                self.assertLessEqual(set(view.get("ticket", ())), {"from", "type", "prompt", "evidence", "channel", "options",
                                                                   "items", "shell"})
                self.assertLessEqual(set(view.get("ticket", {}).get("shell", ())), {"host", "commands", "expect"})
                self.assertLessEqual(set(view.get("report", ())), {"title", "evidence", "lines", "from"})
                shown = json.dumps(view, ensure_ascii=False)
                self.assertNotIn(json.dumps(question.why if isinstance(question, review.Report)
                                            else question.explanation.strip(), ensure_ascii=False)[1:-1], shown)
                view = self.reply(self.cyber, view)
                self.assertIn("wiki", view)
                self.assertTrue(view["feedback"]["why"])
                view = self.cyber.spaced.advance(view["attempt"])

    def test_the_question_changes_from_time_to_time_and_reports_come_too(self):
        self.passed(OWN)
        refs = []
        for _ in range(12):
            self.later(31)
            view = self.cyber.spaced.open()
            refs.append(self.cyber.spaced._question()[1])
            self.reply(self.cyber, view)
        known = questions(self.games["cyber"], LOADED["cyber"][0][0])
        self.assertEqual(set(refs[:len(known)]), set(known))
        self.assertTrue(any(ref.startswith("report:") for ref in known))
        self.assertTrue(all(one != other for one, other in zip(refs, refs[1:])))

    def test_months_of_right_answers_give_one_star_in_a_lesson_without_machines(self):
        self.passed(OWN)
        for days, stars, xp in ((3, 2, 0), (10, 3, 10), (30, 3, 0), (30, 3, 0)):
            self.later(days - 1)
            self.assertEqual(self.card(self.cyber)["due"], 0)
            self.later(1)
            before = self.cyber.header()["xp"]
            self.session(self.cyber)
            self.assertEqual((self.stars(self.cyber, OWN), self.cyber.header()["xp"] - before), (stars, xp))
        self.start()
        self.assertEqual(self.stars(self.cyber, OWN), 3)

    def test_wrong_answers_take_nothing_away(self):
        self.passed(OWN)
        for sure, days in ((False, 3), (True, 1)):
            self.later(5)
            before = self.cyber.header()["xp"]
            self.session(self.cyber, right=False, sure=sure)
            self.assertEqual((self.stars(self.cyber, OWN), self.cyber.header()["xp"]), (2, before))
            self.assertEqual(self.card(self.cyber)["next"], (self.now.date() + timedelta(days=days)).isoformat())

    def test_leaving_half_way_keeps_the_answers_and_the_rest_waits(self):
        for level_id in ("m01-n001", "m01-n002", "m01-n003"):
            self.passed(level_id)
        self.later(7)
        view = self.reply(self.cyber, self.cyber.spaced.open())
        hub = self.cyber.spaced_leave(view["attempt"])
        self.assertEqual((hub["spaced"]["due"], hub["header"]["week"]["done"]), (2, 0))
        with self.assertRaises(GameError):
            self.cyber.spaced.advance(view["attempt"])
        self.start()
        self.assertEqual(self.card(self.cyber)["due"], 2)

    def test_bad_answers_change_nothing(self):
        self.passed(OWN)
        self.later(3)
        view = self.cyber.spaced.open()
        for body in ({}, {"choice": 99}, {"choice": -1}, {"line": 99}, {"line": -1}, {"order": [0]}, {"text": " "}):
            with self.subTest(body), self.assertRaises(GameError):
                self.cyber.spaced.answer(view["attempt"], sure=True, **body)
        self.assertEqual(self.card(self.cyber)["due"], 1)
        self.reply(self.cyber, view)
        with self.assertRaises(GameError):
            self.reply(self.cyber, view)

    def test_bosses_and_skipped_chapters_do_not_come(self):
        rewards.record_zone_boss(self.games["cyber"].state, "m01-n005", 1.0, True, self.now)
        self.assertIsNone(self.card(self.cyber))
        self.passed(SHARED)
        self.cyber.skip_chapter("base:1", True)
        self.later(60)
        self.assertIsNone(self.card(self.cyber))
        self.cyber.skip_chapter("base:1", False)
        self.assertEqual(self.card(self.cyber)["due"], 1)


class TestWeek(SessionCase):
    def week(self, career):
        return career.hub()["header"]["week"]["done"]

    def test_a_finished_session_counts_once_a_week(self):
        for level_id in ("m01-n001", "m01-n002"):
            self.passed(level_id)
        self.later(7)
        self.assertTrue(self.session(self.cyber, right=False, sure=True)["result"]["week_counted"])
        self.assertEqual((self.week(self.cyber), self.week(self.devops)), (1, 0))
        self.later(1)
        self.assertFalse(self.session(self.cyber)["result"]["week_counted"])
        self.assertEqual(self.week(self.cyber), 1)
        self.later(7)
        self.assertTrue(self.session(self.cyber)["result"]["week_counted"])
        self.assertEqual(self.week(self.cyber), 1)

    def test_a_shared_lesson_makes_it_count_in_both_areas(self):
        self.passed(SHARED)
        self.later(7)
        self.session(self.devops)
        self.assertEqual((self.week(self.cyber), self.week(self.devops)), (1, 1))


class TestTwoAreas(SessionCase):
    def test_a_shared_review_shows_in_both_and_is_asked_once(self):
        self.passed(SHARED)
        self.later(3)
        self.assertEqual([self.card(career)["due"] for career in (self.cyber, self.devops)], [1, 1])
        self.session(self.devops)
        for career in (self.cyber, self.devops):
            self.assertEqual((self.card(career)["due"], self.card(career)["next"]), (0, "2026-05-17"))

    def test_an_own_review_stays_in_its_area(self):
        self.passed(OWN)
        self.later(3)
        self.assertEqual(self.card(self.cyber)["due"], 1)
        self.assertIsNone(self.card(self.devops))

    def test_open_in_both_areas_only_the_first_answer_counts(self):
        self.passed(SHARED)
        self.later(3)
        one, other = self.cyber.spaced.open(), self.devops.spaced.open()
        self.assertTrue(self.reply(self.cyber, one)["feedback"]["counted"])
        late = self.reply(self.devops, other, right=False, sure=True)
        self.assertFalse(late["feedback"]["counted"])
        self.assertEqual(self.card(self.devops)["next"], "2026-05-17")
        self.assertFalse(self.devops.spaced.advance(late["attempt"])["result"]["week_counted"])


class TestMachine(SessionCase):
    def owed(self):
        self.passed(SHARED)
        for days in (3, 10):
            self.later(days)
            view = self.session(self.cyber)
        return view

    def running(self):
        until = time.monotonic() + 3
        while self.engines["base"].running() and time.monotonic() < until:
            time.sleep(0.01)
        return self.engines["base"].running()

    def test_the_star_waits_for_a_new_machine_without_hints(self):
        view = self.owed()
        self.assertEqual([lesson["id"] for lesson in view["result"]["machines"]], [SHARED])
        self.assertEqual(self.stars(self.cyber, SHARED), 2)
        view = self.cyber.spaced.open_machine(SHARED)
        exercise = self.cyber.spaced.machine[0].level.exercises[self.cyber.spaced.machine[1]]
        shown = json.dumps(view, ensure_ascii=False)
        for secret in (*exercise.hints, exercise.example, exercise.setup, exercise.explanation.strip(),
                       *(goal.test for goal in exercise.goals)):
            if secret:
                self.assertNotIn(json.dumps(secret, ensure_ascii=False)[1:-1], shown)
        self.assertNotIn("wiki", view)
        attempt, engine = view["attempt"], self.engines["base"]
        self.assertEqual(self.cyber.lab_open(attempt, 80, 24)["status"], "ready")
        self.assertEqual(len(engine.machines), 1)
        engine.passed = ()
        self.assertEqual(self.cyber.lab_check(attempt)["phase"], "ticket")
        self.assertEqual(self.stars(self.cyber, SHARED), 2)
        engine.passed = range(10)
        before = self.devops.header()["xp"]
        view = self.cyber.lab_check(attempt)
        self.assertEqual((view["phase"], view["result"]["won"]["xp"], view["result"]["machines"]), ("done", 10, []))
        self.assertEqual(self.running(), [])
        for career in (self.cyber, self.devops):
            self.assertEqual((self.stars(career, SHARED), self.card(career)["machines"]), (3, []))
        self.assertEqual(self.devops.header()["xp"], before + 10)
        with self.assertRaises(GameError):
            self.cyber.spaced.open_machine(SHARED)

    def test_leaving_it_for_later_costs_nothing_and_survives_a_restart_and_a_wrong_answer(self):
        self.owed()
        view = self.cyber.spaced.open_machine(SHARED)
        self.cyber.lab_open(view["attempt"], 80, 24)
        self.cyber.spaced_leave(view["attempt"])
        self.assertEqual(self.running(), [])
        self.later(30)
        self.session(self.devops, right=False, sure=True)
        self.start()
        for career in (self.cyber, self.devops):
            self.assertEqual([lesson["id"] for lesson in self.card(career)["machines"]], [SHARED])

    def test_without_docker_the_machine_waits(self):
        self.owed()
        self.engines["base"].state = "stopped"
        view = self.cyber.spaced.open_machine(SHARED)
        self.assertEqual(self.cyber.lab_open(view["attempt"], 80, 24)["status"], "stopped")
        self.assertEqual(len(self.cyber.spaced_leave(view["attempt"])["spaced"]["machines"]), 1)

    def test_no_machine_before_its_time(self):
        self.passed(SHARED)
        self.later(3)
        self.session(self.cyber)
        for public_id in (SHARED, OWN, "base:nada", "nada"):
            with self.subTest(public_id), self.assertRaises(GameError):
                self.cyber.spaced.open_machine(public_id)

    def test_leaving_does_not_touch_the_machine_of_a_level(self):
        self.owed()
        view = self.cyber.spaced.open_machine(SHARED)
        self.cyber.lab_open(view["attempt"], 80, 24)
        lab = self.games["base"].lab
        exercise = next(e for level in LOADED["base"][0] for e in level.exercises if e.type == "lab")
        lab.open(("outra",), exercise, 80, 24)
        self.cyber.spaced_leave(view["attempt"])
        time.sleep(0.1)
        self.assertEqual(len(self.engines["base"].running()), 1)


class TestResultScreen(SessionCase):
    def test_the_result_explains_the_third_star(self):
        level = self.games["base"].levels[0]
        self.games["base"].open_level(level.id)
        attempt = self.games["base"].attempt
        attempt.queue, attempt.phase = [], "feedback"
        view = self.cyber.advance(attempt.id)
        self.assertEqual(view["result"]["review"], {"star": False, "days": 10, "machine": True})


if __name__ == "__main__":
    unittest.main()
