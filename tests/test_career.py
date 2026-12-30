"""Os capítulos comuns: fazem-se uma vez, contam em todas as áreas e podem ser saltados (docs/areas.md)."""

import json
import tempfile
import tomllib
import unittest
from datetime import datetime
from pathlib import Path

from cyberjogo import areas, content, intro_content, progress, tag_content
from cyberjogo.web.career import Career, chapters_of
from cyberjogo.web.errors import GameError
from cyberjogo.web.game import Attempt as WebGameAttempt
from cyberjogo.web.game import WebGame
from cyberjogo.web.lab_desk import LabDesk
from tests.test_lab import FakeEngine

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
AREAS = {area.id: area for area in areas.load_areas(CONTENT)}
NOW = datetime(2026, 5, 4, 9, 0)
LOADED = {}
for _name in ("base", "cyber", "devops"):
    _levels = content.load_levels(AREAS[_name].folder)
    LOADED[_name] = (_levels, intro_content.load_intros(AREAS[_name].folder, _levels),
                     tag_content.load_tags(AREAS[_name].folder, _levels))


INTRO = "base:10"              # o capítulo para quem começa do zero, o primeiro de todas as áreas


class CareerCase(unittest.TestCase):
    knows_the_basics = True    # a maioria dos testes começa no Linux, com a introdução saltada

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.start()
        if self.knows_the_basics:
            for key in (INTRO, "base:11", "base:12", "base:13", "base:14"):
                self.devops.skip_chapter(key, True)

    def start(self):
        """Abre o jogo com o que estiver guardado, como num arranque a sério."""
        self.games = {}
        for name, (levels, intros, tags) in LOADED.items():
            path = self.folder / name / "progresso.json"
            path.parent.mkdir(exist_ok=True)
            state, _warning = progress.load(path, NOW)
            engine = FakeEngine()
            engine.passed = range(10)
            self.games[name] = WebGame(levels, [], state, path, clock=lambda: NOW, area=AREAS[name], intros=intros,
                                       tags=tags, lab_desk=LabDesk(engine))
            self.addCleanup(self.games[name].close)
        self.cyber, self.devops = (Career(AREAS[name], self.games) for name in ("cyber", "devops"))

    def play(self, career, level_id, right=True):
        """Joga um nível pelos pedidos do browser e devolve a última vista."""
        view = career.open_level(level_id)
        attempt = view["attempt"]
        career.advance(attempt)
        career.guess(attempt, 0)
        view = career.advance(attempt)
        while view["phase"] != "done":
            self.assertEqual(view["phase"], "ticket")
            game = career._playing(attempt)
            now = game.attempt
            exercise = now.level.exercises[now.queue[0]]
            if exercise.type == "lab":
                career.lab_open(attempt, 80, 24)
                career.lab_check(attempt)
            elif exercise.type == "choice":
                career.answer(attempt, choice=now.options.index(exercise.answer))
            elif exercise.type == "order":
                career.answer(attempt, order=[now.items.index(item) for item in exercise.items])
            elif exercise.type == "truefalse":
                career.answer(attempt, value=exercise.answer)
            elif exercise.type == "shell":
                career.answer(attempt, text=exercise.answers[0])
            else:
                self.fail(exercise.type)
            view = career.advance(attempt)
        return view

    def chapter(self, career, key):
        return next(chapter for chapter in career.hub()["chapters"] if chapter["key"] == key)

    def finish(self, key):
        """Marca um capítulo inteiro como feito, sem o jogar."""
        for chapter in self.devops.chapters:
            if chapter.key == key:
                for level in chapter.levels:
                    progress.record_result(chapter.game.state, level.id, 1.0, 2, NOW)


class TestCast(unittest.TestCase):
    def test_nobody_talks_about_themselves_by_name(self):
        area = AREAS["base"].folder
        story = tomllib.loads((area / "narrativa.toml").read_text(encoding="utf-8"))
        for level in LOADED["base"][0]:
            cast = story["niveis"].get(level.id, {}).get("elenco", [])
            for number, (exercise, who) in enumerate(zip(level.exercises, cast), start=1):
                with self.subTest(level=level.id, exercise=number):
                    self.assertNotRegex(exercise.prompt, rf"\b{story['personagens'][who]['nome']}\b")


class TestOnce(CareerCase):
    def test_each_area_shows_its_chapters_in_its_own_order(self):
        keys = lambda career: [chapter["key"] for chapter in career.hub()["chapters"]]
        for career, area in ((self.cyber, "cyber"), (self.devops, "devops")):
            self.assertEqual(keys(career), [key if ":" in key else f"{area}:{key}" for key in AREAS[area].chapters])
        self.assertEqual(keys(self.cyber)[:7], [INTRO, "base:11", "base:1", "base:12", "base:2", "base:13", "cyber:1"])
        self.assertEqual(keys(self.devops)[:9], [INTRO, "base:11", "base:1", "base:12", "base:2", "base:13", "devops:1", "base:14", "base:3"])

    def test_a_shared_level_done_in_one_area_is_done_in_the_others(self):
        view = self.play(self.devops, "base:m01-n001")
        self.assertTrue(view["result"]["passed"])
        for career in (self.cyber, self.devops):
            hub = career.hub()
            card = next(level for level in hub["levels"] if level["id"] == "base:m01-n001")
            self.assertEqual((card["status"], self.chapter(career, "base:1")["done"]), ("done", 1))
            self.assertEqual((hub["header"]["levels_done"], hub["header"]["week"]["done"]), (1, 1))
            self.assertEqual(hub["header"]["xp"], view["result"]["xp"])
            self.assertEqual(career.sheet()["path"]["done"], 1)
        self.start()
        self.assertEqual(self.chapter(self.cyber, "base:1")["done"], 1)

    def test_an_own_level_stays_in_its_area(self):
        progress.record_result(self.games["cyber"].state, "m01-n001", 1.0, 2, NOW)
        self.assertEqual(self.cyber.hub()["header"]["levels_done"], 1)
        self.assertEqual(self.devops.hub()["header"]["levels_done"], 0)

    def test_the_shared_xp_counts_for_the_rank_of_the_area(self):
        self.games["devops"].state["xp"] = 295
        self.assertEqual(self.devops.hub()["header"]["rank"], "Estagiário")
        view = self.play(self.devops, "base:m01-n001")
        self.assertEqual(view["result"]["rank_up"], view["header"]["rank"])
        self.assertEqual(view["header"]["rank"], self.devops.sheet()["rank"])
        self.assertEqual(self.games["devops"].state["xp"], 295)      # o XP comum não fica gravado duas vezes


class TestMoveOn(CareerCase):
    def test_a_shared_level_left_behind_opens_the_next_one_in_every_area(self):
        hub = self.devops.move_on(self.devops.open_level("base:m01-n001")["attempt"])
        self.assertEqual(hub["next"], "base:m01-n002")
        for career in (self.cyber, self.devops):
            status = {level["id"]: level["status"] for level in career.hub()["levels"]}
            self.assertEqual((status["base:m01-n001"], status["base:m01-n002"]), ("left", "open"))
        self.play(self.devops, "base:m01-n002")
        view = self.play(self.devops, "base:m01-n001")
        self.assertEqual(view["result"]["next"]["id"], "base:m01-n003")

    def test_giving_up_a_machine_warns_when_the_level_can_no_longer_pass(self):
        attempt = self.devops.open_level("base:m01-n001")["attempt"]
        for _step in range(12):
            view = self.devops.advance(attempt) if self.games["base"].attempt.phase != "guess" else self.devops.guess(attempt, 0)
            if view["phase"] == "guess" and view["guess"]["feedback"]:
                view = self.devops.advance(attempt)
            if view["phase"] != "ticket":
                continue
            last = view["ticket"]["skip"] == "last"
            self.assertEqual((view["ticket"]["skip_fails"], view["can_pass"], view["needed"]), (True, True, 3))
            view = self.devops.skip(attempt)
            if last:
                break
        self.assertFalse(view["can_pass"])


class TestReplaced(CareerCase):
    """Níveis próprios que um capítulo comum já ensina: fora do percurso, sem apagar o que se fez."""

    def test_they_are_not_on_the_map_nor_open_and_keep_their_xp(self):
        progress.record_result(self.games["devops"].state, "m01-n001", 1.0, 2, NOW)
        xp = self.games["devops"].state["xp"]
        hub = self.devops.hub()
        self.assertNotIn("m01-n001", [level["id"] for level in hub["levels"]])
        self.assertEqual((hub["header"]["xp"], hub["header"]["levels_done"]), (xp, 0))
        with self.assertRaises(GameError):
            self.devops.open_level("m01-n001")
        self.assertEqual(self.chapter(self.devops, "devops:1")["total"], 13)

    def test_their_reports_come_with_the_shared_level_that_replaces_them(self):
        game = self.games["devops"]
        for own, shared in AREAS["devops"].replaced.items():
            self.assertFalse(game.stands_in(own))
            progress.record_result(self.games["base"].state, shared.partition(":")[2], 1.0, 2, NOW)
            self.assertTrue(game.stands_in(own))


class TestMachines(CareerCase):
    def ticket(self, level_id="base:m01-n001"):
        attempt = self.devops.open_level(level_id)["attempt"]
        self.devops.advance(attempt)
        if self.games["base"].attempt.phase == "guess":
            self.devops.guess(attempt, 0)
            self.devops.advance(attempt)
        return attempt

    def solve(self, attempt):
        self.devops.lab_open(attempt, 80, 24)
        self.devops.lab_check(attempt)
        return self.devops.advance(attempt)

    def test_postponing_a_machine_once_is_not_a_failure_and_twice_is(self):
        attempt = self.ticket()
        now = self.games["base"].attempt
        first = now.queue[0]
        self.assertEqual(self.devops.skip(attempt)["first_try_missed"], 0)
        self.assertEqual(now.queue[-1], first)
        view = self.devops.advance(attempt)
        while now.queue[0] != first:
            self.assertEqual(view["ticket"]["skip"], "free")
            view = self.solve(attempt)
        self.assertEqual(view["ticket"]["skip"], "last")
        self.assertEqual(self.devops.skip(attempt)["feedback"]["result"], "dropped")
        self.assertEqual(self.devops.advance(attempt)["result"]["first_try"], len(now.level.exercises) - 1)

    def test_a_machine_solved_after_postponing_counts_as_first_try(self):
        attempt = self.ticket()
        self.devops.skip(attempt)
        view = self.devops.advance(attempt)
        while view["phase"] == "ticket":
            view = self.solve(attempt)
        self.assertEqual((view["result"]["passed"], view["result"]["failed"]), (True, []))

    def test_failing_a_level_does_not_ask_again_for_solved_machines(self):
        attempt = self.ticket()
        now, solved = self.games["base"].attempt, self.games["base"].attempt.queue[0]
        view = self.solve(attempt)
        while view["phase"] == "ticket":
            self.devops.skip(attempt)
            view = self.devops.advance(attempt)
        self.assertFalse(view["result"]["passed"])
        self.start()
        view = self.devops.open_level("base:m01-n001")
        again = self.games["base"].attempt
        self.assertEqual((again.kept, view["intro"]["kept"]), ([solved], 1))
        self.assertEqual(sorted([solved, *again.queue]), list(range(len(now.level.exercises))))

    def test_replaying_a_passed_level_brings_every_machine(self):
        self.play(self.devops, "base:m01-n001")
        self.devops.open_level("base:m01-n001")
        self.assertEqual(self.games["base"].attempt.kept, [])


class TestGuess(CareerCase):
    def test_options_are_mixed_and_the_consequence_is_the_chosen_one(self):
        places = set()
        for level in LOADED["base"][0]:
            if level.guess is None:
                continue
            shown = [level.guess.options[i] for i in WebGameAttempt(level, None).guess_order]
            self.assertEqual(sorted(shown), sorted(level.guess.options))
            places.add(shown.index(level.guess.options[0]))
        self.assertGreater(len(places), 1)
        level = next(level for level in LOADED["base"][0] if level.guess)
        attempt = self.devops.open_level(f"base:{level.id}")["attempt"]
        view = self.devops.advance(attempt)
        said = self.devops.guess(attempt, 0)["guess"]["feedback"]["consequence"]
        self.assertEqual(said, level.guess.consequences[level.guess.options.index(view["guess"]["options"][0])])


class TestPath(CareerCase):
    def test_the_first_level_of_every_chapter_is_open_and_the_others_wait(self):
        for career in (self.cyber, self.devops):
            hub = career.hub()
            for chapter in hub["chapters"]:
                states = [level["status"] for level in hub["levels"] if level["chapter"] == chapter["key"]]
                self.assertEqual(states, ["open"] + ["locked"] * (len(states) - 1))
        with self.assertRaises(GameError):
            self.devops.open_level("base:m02-n012")
        self.assertEqual(self.devops.open_level("base:m02-n011")["level"]["chapter"], "Redes")

    def test_after_the_last_level_of_a_chapter_comes_the_next_chapter(self):
        self.finish("base:1")
        view = self.play(self.devops, "base:m01-n010")
        self.assertEqual(view["result"]["next"]["id"], "base:m02-n011")
        before = [chapter.key for chapter in self.devops.chapters]
        for key in before[1:before.index("devops:1")]:
            self.finish(key)
        self.assertEqual(self.devops.hub()["next"], "m01-n003")

    def test_a_level_left_halfway_is_resumed_from_any_area(self):
        attempt = self.devops.open_level("base:m01-n001")["attempt"]
        self.devops.advance(attempt)
        self.devops.guess(attempt, 0)
        self.devops.advance(attempt)
        self.devops.lab_open(attempt, 80, 24)
        self.devops.lab_check(attempt)
        self.devops.leave(attempt)
        self.assertEqual(self.cyber.hub()["sessions"], ["base:m01-n001"])
        self.assertTrue(self.cyber.sheet()["next"]["resume"])
        self.assertTrue(self.cyber.open_level("base:m01-n001")["resumed"])

    def test_unknown_or_foreign_levels_are_refused(self):
        for level in ("base:m09-n001", "cyber:m01-n001", "x:y", "base:"):
            with self.subTest(level), self.assertRaises(GameError):
                self.devops.open_level(level)

    def test_an_area_with_own_levels_done_is_not_idle_while_shared_ones_wait(self):
        for level in self.games["devops"].levels:
            progress.record_result(self.games["devops"].state, level.id, 1.0, 2, NOW)
        self.assertFalse(self.devops.hub()["header"]["week"]["idle"])
        for chapter in self.devops.chapters:
            if chapter.key != "devops:1":
                self.devops.skip_chapter(chapter.key, True)
        self.assertTrue(self.devops.hub()["header"]["week"]["idle"])


class TestSkip(CareerCase):
    def test_skipping_moves_on_in_every_area_and_can_be_undone(self):
        self.assertEqual(self.devops.hub()["next"], "base:m01-n001")
        total = self.devops.hub()["header"]["levels_total"]
        hub = self.devops.skip_chapter("base:1", True)
        self.assertEqual((hub["next"], hub["header"]["levels_total"]), ("base:m02-n011", total - 10))
        self.assertEqual(self.chapter(self.cyber, "base:1")["state"], "skipped")
        self.start()
        self.assertEqual(self.chapter(self.devops, "base:1")["state"], "skipped")
        self.assertEqual(self.devops.skip_chapter("base:1", False)["next"], "base:m01-n001")

    def test_skipping_keeps_what_was_done_and_teaches_nothing(self):
        self.play(self.devops, "base:m01-n001")
        before = json.dumps(self.games["base"].results.entries, sort_keys=True)
        known, total = self.devops.sheet()["knowledge"], self.devops.sheet()["path"]["total"]
        self.devops.skip_chapter("base:1", True)
        self.assertEqual(json.dumps(self.games["base"].results.entries, sort_keys=True), before)
        self.assertEqual(self.devops.sheet()["knowledge"], known)
        self.assertEqual(self.devops.hub()["header"]["levels_done"], 1)
        self.assertEqual(self.devops.sheet()["path"], {"done": 1, "total": total - 9})

    def test_a_skipped_chapter_can_still_be_played(self):
        self.devops.skip_chapter("base:1", True)
        self.assertTrue(self.play(self.devops, "base:m01-n001")["result"]["passed"])

    def test_own_chapters_can_be_skipped_and_unknown_ones_cannot(self):
        self.devops.skip_chapter("devops:1", True)
        self.assertEqual(self.chapter(self.devops, "devops:1")["state"], "skipped")
        for key in ("cyber:1", "base:8", "base:99", ""):
            with self.subTest(key), self.assertRaises(GameError):
                self.devops.skip_chapter(key, True)

    def test_a_damaged_mark_is_ignored(self):
        for damaged in ("base", 3, {"1": True}, ["x", None]):
            self.games["base"].state["skipped_worlds"] = damaged
            self.assertEqual(self.chapter(self.devops, "base:1")["state"], "open")
            self.devops.skip_chapter("base:1", True)
            self.assertEqual(self.chapter(self.devops, "base:1")["state"], "skipped")


class TestIntro(CareerCase):
    """O capítulo de quem nunca tocou na área: abre o percurso, e não empurra para trás quem já joga."""
    knows_the_basics = False

    def states(self):
        return {self.chapter(career, INTRO)["state"] for career in (self.cyber, self.devops)}

    def before_the_intro(self):
        """O progresso de quem jogou uma versão ainda sem este capítulo."""
        self.games["base"].state.pop("intro_checked")
        self.games["base"].save()

    def test_a_new_player_starts_from_zero_in_every_area(self):
        for career in (self.cyber, self.devops):
            self.assertEqual(career.hub()["next"], "base:m10-n091")
        self.assertEqual(self.play(self.cyber, "base:m10-n091")["result"]["next"]["id"], "base:m10-n092")

    def test_it_never_asks_for_a_machine_nor_for_code(self):
        levels = [level for level in LOADED["base"][0] if level.world == 10]
        self.assertGreaterEqual(len(levels), 8)
        kinds = {exercise.type for level in levels for exercise in level.exercises}
        self.assertLessEqual(kinds, {"choice", "truefalse", "order", "shell"})

    def test_who_already_played_finds_it_skipped_whatever_the_area(self):
        for name, level in (("base", "m02-n011"), ("devops", "m01-n001"), ("cyber", "m01-n001")):
            with self.subTest(name):
                self.setUp()
                progress.record_result(self.games[name].state, level, 1.0, 2, NOW)
                self.games[name].save()
                self.before_the_intro()
                self.start()
                self.assertEqual(self.states(), {"skipped"})
                self.assertNotEqual(self.devops.hub()["next"], "base:m10-n091")

    def test_who_goes_back_to_it_is_not_sent_away_again(self):
        progress.record_result(self.games["base"].state, "m01-n001", 1.0, 2, NOW)
        self.before_the_intro()
        self.start()
        self.devops.skip_chapter(INTRO, False)
        self.start()
        self.assertEqual(self.states(), {"open"})

    def test_who_only_moved_on_from_a_level_also_played(self):
        self.devops.move_on(self.devops.open_level("base:m01-n001")["attempt"])
        self.before_the_intro()
        self.start()
        self.assertEqual(self.states(), {"skipped"})

    def test_a_player_who_met_the_intro_keeps_it_whatever_they_play_first(self):
        progress.record_result(self.games["cyber"].state, "m01-n001", 1.0, 2, NOW)
        self.games["cyber"].save()
        self.start()
        self.assertEqual((self.states(), self.cyber.hub()["next"]), ({"open"}, "base:m10-n091"))

    def test_skipping_by_hand_and_coming_back_is_respected(self):
        self.cyber.skip_chapter(INTRO, True)
        progress.record_result(self.games["cyber"].state, "m01-n001", 1.0, 2, NOW)
        self.games["cyber"].save()
        self.cyber.skip_chapter(INTRO, False)
        self.start()
        self.assertEqual(self.states(), {"open"})

    def test_who_is_halfway_through_it_stays_in_it(self):
        self.play(self.cyber, "base:m10-n091")
        self.play(self.cyber, "base:m01-n001")
        self.start()
        self.assertEqual((self.states(), self.cyber.hub()["next"]), ({"open"}, "base:m10-n092"))


class TestBridges(CareerCase):
    """Um capítulo de passagem ajuda quem vai começar o seguinte, e não puxa para trás quem já lá está."""
    knows_the_basics = False

    def before_the_bridges(self):
        self.games["base"].state.pop("bridges_checked")
        self.games["base"].save()

    def state_of(self, key):
        return self.chapter(self.cyber, key)["state"]

    def test_a_new_player_meets_each_one_before_what_it_prepares(self):
        keys = [chapter.key for chapter in self.cyber.chapters]
        for one, other in (("base:11", "base:1"), ("base:12", "base:2")):
            self.assertEqual((keys.index(one) + 1, self.state_of(one)), (keys.index(other), "open"))

    def test_who_already_played_what_comes_after_finds_only_that_one_skipped(self):
        progress.record_result(self.games["base"].state, "m01-n001", 1.0, 2, NOW)
        self.before_the_bridges()
        self.start()
        self.assertEqual((self.state_of("base:11"), self.state_of("base:12")), ("skipped", "open"))

    def test_who_skipped_what_comes_after_does_not_need_it(self):
        self.devops.skip_chapter("base:1", True)
        self.before_the_bridges()
        self.start()
        self.assertEqual(self.state_of("base:11"), "skipped")

    def test_a_chapter_can_prepare_others_in_several_areas(self):
        progress.record_result(self.games["devops"].state, "m01-n004", 1.0, 2, NOW)
        self.games["devops"].save()
        self.before_the_bridges()
        self.start()
        self.assertEqual((self.state_of("base:13"), self.state_of("base:11")), ("skipped", "open"))

    def test_who_goes_back_to_it_is_not_sent_away_again(self):
        progress.record_result(self.games["base"].state, "m01-n001", 1.0, 2, NOW)
        self.before_the_bridges()
        self.start()
        self.cyber.skip_chapter("base:11", False)
        self.start()
        self.assertEqual(self.state_of("base:11"), "open")

    def test_what_comes_later_does_not_close_one_already_met(self):
        progress.record_result(self.games["base"].state, "m01-n001", 1.0, 2, NOW)
        self.games["base"].save()
        self.start()
        self.assertEqual(self.state_of("base:11"), "open")


class TestSheet(CareerCase):
    def test_shared_exercise_names_do_not_clash_with_the_ones_of_an_area(self):
        names = {area: {tag.id for found in tags.values() for tag in found}
                 for area, (_levels, _intros, tags) in LOADED.items()}
        for area in ("cyber", "devops"):
            self.assertEqual(names["base"] & names[area], set())

    def test_the_book_and_the_inventory_join_the_chapters(self):
        self.play(self.devops, "base:m01-n001")
        pages = self.devops.sheet()["book"]
        self.assertEqual([page["chapter"] for page in pages if page["open"]], ["Linux e terminal"])
        self.assertEqual({page["chapter"] for page in pages}, 
                         {chapter.name for chapter in self.devops.chapters if not chapter.skipped})
        self.assertEqual(len(self.cyber.inventory()["cards"]), 1)

    def test_an_area_still_to_come_shows_what_already_counts(self):
        self.finish("base:2")
        shown = [chapter.view() for chapter in chapters_of(AREAS["frontend"], self.games)]
        self.assertEqual([(chapter["name"], chapter["state"]) for chapter in shown],
                         [("Do zero", "skipped"), ("Redes", "done")])


if __name__ == "__main__":
    unittest.main()
