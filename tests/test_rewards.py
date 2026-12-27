"""Recompensas (especificação da fase 2, versão 4, secção 7; requisitos REC-01, REC-02, REC-04).

O estado é montado à mão a partir do formato da secção 6.1, para estes testes
não dependerem de `progress`. Os valores de XP vêm da tabela da especificação.
"""

import copy
import unittest
from datetime import date, datetime, timedelta

from cyberjogo import rewards, weekly

NOW = datetime(2026, 1, 5, 10, 0, 0)          # segunda-feira
STAMP = "2026-01-05T10:00:00"
LATER = datetime(2026, 1, 6, 18, 30, 15)      # mesma semana
LATER_STAMP = "2026-01-06T18:30:15"
NEXT_WEEK = datetime(2026, 1, 13, 9, 0, 0)
NEXT_WEEK_STAMP = "2026-01-13T09:00:00"

INVENTORY_KEYS = ("cards", "tools", "flags", "lab_nodes", "titles")
OUTCOME_KEYS = {"xp", "passed", "stars", "first_time", "loot", "rank_before", "rank_after", "week_counted"}


def make_state(xp: int = 0) -> dict:
    """Estado vazio da versão 3; com `xp`, o ledger fica coerente com o saldo."""
    ledger = [{"ts": STAMP, "event": "level", "ref": "antigo", "xp_delta": xp}] if xp else []
    return {
        "schema_version": 3,
        "created_at": STAMP,
        "xp": xp,
        "levels": {},
        "world_bosses": {},
        "inventory": {key: [] for key in INVENTORY_KEYS},
        "active_title": None,
        "weekly": weekly.new_weekly(date(2026, 1, 5)),
        "session": None,
        "ledger": ledger,
    }


def outcome(**changes) -> dict:
    """Resultado de uma tentativa sem efeito, com as alterações indicadas."""
    base = {"xp": 0, "passed": False, "stars": 0, "first_time": False, "loot": [],
            "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": False}
    base.update(changes)
    return base


class TestConstants(unittest.TestCase):
    def test_reward_constants(self):
        self.assertEqual(rewards.LESSON_STAR_XP, 10)
        self.assertEqual(rewards.ZONE_BOSS_XP, 60)
        self.assertEqual(rewards.ZONE_BOSS_FIRST_TRY_BONUS, 20)
        self.assertEqual(rewards.WORLD_BOSS_XP, 400)

    def test_rank_table(self):
        self.assertEqual(
            tuple(tuple(row) for row in rewards.RANKS),
            ((0, "Estagiário"), (300, "Analista L1"), (700, "Analista L2"),
             (1200, "Analista L3"), (1800, "Incident Responder"), (2500, "Arquiteto")),
        )


class TestRank(unittest.TestCase):
    CASES = [
        (0, "Estagiário"), (1, "Estagiário"), (299, "Estagiário"),
        (300, "Analista L1"), (699, "Analista L1"),
        (700, "Analista L2"), (1199, "Analista L2"),
        (1200, "Analista L3"), (1799, "Analista L3"),
        (1800, "Incident Responder"), (2499, "Incident Responder"),
        (2500, "Arquiteto"), (2501, "Arquiteto"), (1_000_000, "Arquiteto"),
    ]

    def test_rank_at_each_threshold_and_one_below(self):
        for xp, name in self.CASES:
            with self.subTest(xp=xp):
                self.assertEqual(rewards.rank(xp), name)

    def test_rank_rejects_negative_xp(self):
        for xp in (-1, -300):
            with self.subTest(xp=xp):
                with self.assertRaises(ValueError):
                    rewards.rank(xp)


class TestNextRank(unittest.TestCase):
    CASES = [
        (0, ("Analista L1", 300)), (299, ("Analista L1", 300)),
        (300, ("Analista L2", 700)), (699, ("Analista L2", 700)),
        (700, ("Analista L3", 1200)), (1199, ("Analista L3", 1200)),
        (1200, ("Incident Responder", 1800)), (1799, ("Incident Responder", 1800)),
        (1800, ("Arquiteto", 2500)), (2499, ("Arquiteto", 2500)),
    ]

    def test_next_rank_at_each_threshold_and_one_below(self):
        for xp, expected in self.CASES:
            with self.subTest(xp=xp):
                self.assertEqual(tuple(rewards.next_rank(xp)), expected)

    def test_no_next_rank_at_the_last_one(self):
        for xp in (2500, 2501, 50000):
            with self.subTest(xp=xp):
                self.assertIsNone(rewards.next_rank(xp))


class TestXpTables(unittest.TestCase):
    def test_lesson_xp_pays_only_the_improvement(self):
        cases = {(0, 0): 0, (0, 1): 10, (0, 2): 20, (1, 0): 0, (1, 1): 0,
                 (1, 2): 10, (2, 0): 0, (2, 1): 0, (2, 2): 0}
        for (best, earned), expected in cases.items():
            with self.subTest(best=best, earned=earned):
                self.assertEqual(rewards.lesson_xp(best, earned), expected)

    def test_zone_boss_xp_table(self):
        cases = {(False, True): 80, (False, False): 60, (True, True): 0, (True, False): 0}
        for (already_passed, first_attempt), expected in cases.items():
            with self.subTest(already_passed=already_passed, first_attempt=first_attempt):
                self.assertEqual(rewards.zone_boss_xp(already_passed, first_attempt), expected)

    def test_balance_of_an_empty_ledger_is_zero(self):
        self.assertEqual(rewards.balance([]), 0)

    def test_balance_sums_the_deltas(self):
        ledger = [{"ts": STAMP, "event": "level", "ref": "a", "xp_delta": 20},
                  {"ts": STAMP, "event": "zone_boss", "ref": "b", "xp_delta": 80},
                  {"ts": STAMP, "event": "world_boss", "ref": "c", "xp_delta": 400}]
        self.assertEqual(rewards.balance(ledger), 500)


class TestRecordLesson(unittest.TestCase):
    def setUp(self):
        self.state = make_state()

    def test_outcome_has_exactly_the_specified_keys(self):
        self.assertEqual(set(rewards.record_lesson(self.state, "n1", 0.5, 0, NOW)), OUTCOME_KEYS)

    def test_first_pass_with_two_stars(self):
        result = rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        self.assertEqual(result, outcome(xp=20, passed=True, stars=2, first_time=True,
                                         loot=[{"kind": "card", "ref": "n1"}], week_counted=True))
        self.assertEqual(
            self.state["levels"]["n1"],
            {"best_stars": 2, "best_score": 1.0, "attempts": 1,
             "first_passed_at": STAMP, "last_played_at": STAMP},
        )
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["inventory"]["cards"], ["n1"])

    def test_first_pass_with_one_star_pays_ten(self):
        result = rewards.record_lesson(self.state, "n1", 0.8, 1, NOW)
        self.assertEqual(result, outcome(xp=10, passed=True, stars=1, first_time=True,
                                         loot=[{"kind": "card", "ref": "n1"}], week_counted=True))
        self.assertEqual(self.state["xp"], 10)

    def test_ledger_entry_shape_and_event_name(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        self.assertEqual(self.state["ledger"], [{"ts": STAMP, "event": "level", "ref": "n1", "xp_delta": 20}])

    def test_failing_creates_the_entry_without_passing(self):
        result = rewards.record_lesson(self.state, "n1", 0.5, 0, NOW)
        self.assertEqual(result, outcome())
        self.assertEqual(
            self.state["levels"]["n1"],
            {"best_stars": 0, "best_score": 0.5, "attempts": 1,
             "first_passed_at": None, "last_played_at": STAMP},
        )

    def test_failing_gives_no_xp_no_loot_no_ledger_and_no_weekly_count(self):
        rewards.record_lesson(self.state, "n1", 0.5, 0, NOW)
        self.assertEqual(self.state["xp"], 0)
        self.assertEqual(self.state["ledger"], [])
        self.assertEqual(self.state["inventory"], {key: [] for key in INVENTORY_KEYS})
        self.assertEqual(self.state["weekly"]["levels"], [])
        self.assertEqual(self.state["weekly"]["active_weeks"], 0)

    def test_replay_pays_only_the_improvement(self):
        rewards.record_lesson(self.state, "n1", 0.8, 1, NOW)
        result = rewards.record_lesson(self.state, "n1", 1.0, 2, LATER)
        self.assertEqual(result, outcome(xp=10, passed=True, stars=2))
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(
            self.state["ledger"],
            [{"ts": STAMP, "event": "level", "ref": "n1", "xp_delta": 10},
             {"ts": LATER_STAMP, "event": "level", "ref": "n1", "xp_delta": 10}],
        )

    def test_replay_keeps_the_first_pass_date_and_gives_the_card_only_once(self):
        rewards.record_lesson(self.state, "n1", 0.8, 1, NOW)
        rewards.record_lesson(self.state, "n1", 1.0, 2, LATER)
        entry = self.state["levels"]["n1"]
        self.assertEqual(entry["first_passed_at"], STAMP)
        self.assertEqual(entry["last_played_at"], LATER_STAMP)
        self.assertEqual(self.state["inventory"]["cards"], ["n1"])

    def test_replay_without_improvement_pays_nothing(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        result = rewards.record_lesson(self.state, "n1", 1.0, 2, LATER)
        self.assertEqual(result, outcome(passed=True, stars=2))
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(len(self.state["ledger"]), 1)

    def test_worse_replay_changes_only_attempts_and_last_played(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        before = copy.deepcopy(self.state)
        result = rewards.record_lesson(self.state, "n1", 0.5, 0, LATER)
        self.assertEqual(result, outcome())
        before["levels"]["n1"]["attempts"] = 2
        before["levels"]["n1"]["last_played_at"] = LATER_STAMP
        self.assertEqual(self.state, before)

    def test_passing_after_failing_is_the_first_time(self):
        rewards.record_lesson(self.state, "n1", 0.5, 0, NOW)
        result = rewards.record_lesson(self.state, "n1", 0.8, 1, LATER)
        self.assertEqual(result, outcome(xp=10, passed=True, stars=1, first_time=True,
                                         loot=[{"kind": "card", "ref": "n1"}], week_counted=True))
        entry = self.state["levels"]["n1"]
        self.assertEqual((entry["attempts"], entry["first_passed_at"]), (2, LATER_STAMP))

    def test_best_score_is_rounded_to_four_places_and_never_drops(self):
        rewards.record_lesson(self.state, "n1", 5 / 6, 1, NOW)
        self.assertEqual(self.state["levels"]["n1"]["best_score"], 0.8333)
        rewards.record_lesson(self.state, "n1", 2 / 3, 0, LATER)
        self.assertEqual(self.state["levels"]["n1"]["best_score"], 0.8333)
        rewards.record_lesson(self.state, "n1", 0.95, 2, LATER)
        self.assertEqual(self.state["levels"]["n1"]["best_score"], 0.95)

    def test_stars_outside_zero_to_two_raise(self):
        for stars in (-1, 3, 10):
            with self.subTest(stars=stars):
                with self.assertRaises(ValueError):
                    rewards.record_lesson(self.state, "n1", 1.0, stars, NOW)

    def test_cards_are_kept_in_the_order_they_were_earned(self):
        for level_id in ("n3", "n1", "n2"):
            rewards.record_lesson(self.state, level_id, 1.0, 2, NOW)
        rewards.record_lesson(self.state, "n1", 1.0, 2, LATER)
        self.assertEqual(self.state["inventory"]["cards"], ["n3", "n1", "n2"])

    def test_week_counted_once_per_level_per_week(self):
        first = rewards.record_lesson(self.state, "n1", 0.8, 1, NOW)
        second = rewards.record_lesson(self.state, "n1", 1.0, 2, LATER)
        third = rewards.record_lesson(self.state, "n1", 1.0, 2, NEXT_WEEK)
        self.assertEqual(
            [first["week_counted"], second["week_counted"], third["week_counted"]], [True, False, True]
        )
        self.assertEqual(self.state["weekly"]["levels"], ["n1"])
        self.assertEqual(self.state["weekly"]["current"], "2026-01-12")
        self.assertEqual(self.state["weekly"]["active_weeks"], 2)

    def test_passing_replay_without_xp_still_counts_for_a_new_week(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        result = rewards.record_lesson(self.state, "n1", 0.8, 1, NEXT_WEEK)
        self.assertEqual(result, outcome(passed=True, stars=1, week_counted=True))
        self.assertEqual(self.state["levels"]["n1"]["best_stars"], 2)

    def test_different_levels_each_count_for_the_week(self):
        for level_id in ("n1", "n2", "n3"):
            self.assertIs(rewards.record_lesson(self.state, level_id, 1.0, 2, NOW)["week_counted"], True)
        self.assertEqual(self.state["weekly"]["levels"], ["n1", "n2", "n3"])


class TestRecordZoneBoss(unittest.TestCase):
    def setUp(self):
        self.state = make_state()

    def test_outcome_has_exactly_the_specified_keys(self):
        self.assertEqual(set(rewards.record_zone_boss(self.state, "b5", 0.5, False, NOW)), OUTCOME_KEYS)

    def test_passing_at_the_first_attempt_pays_eighty(self):
        result = rewards.record_zone_boss(self.state, "b5", 0.9, True, NOW)
        self.assertEqual(
            result,
            outcome(xp=80, passed=True, first_time=True, week_counted=True,
                    loot=[{"kind": "tool", "ref": "b5"}, {"kind": "flag", "ref": "b5"}]),
        )
        self.assertEqual(
            self.state["levels"]["b5"],
            {"best_stars": 0, "best_score": 0.9, "attempts": 1,
             "first_passed_at": STAMP, "last_played_at": STAMP},
        )
        self.assertEqual(self.state["xp"], 80)
        self.assertEqual(self.state["inventory"]["tools"], ["b5"])
        self.assertEqual(self.state["inventory"]["flags"], ["b5"])
        self.assertEqual(self.state["ledger"], [{"ts": STAMP, "event": "zone_boss", "ref": "b5", "xp_delta": 80}])

    def test_failing_changes_only_attempts_last_played_and_best_score(self):
        before = copy.deepcopy(self.state)
        result = rewards.record_zone_boss(self.state, "b5", 0.6, False, NOW)
        self.assertEqual(result, outcome())
        before["levels"]["b5"] = {"best_stars": 0, "best_score": 0.6, "attempts": 1,
                                  "first_passed_at": None, "last_played_at": STAMP}
        self.assertEqual(self.state, before)

    def test_passing_after_a_failure_pays_sixty(self):
        rewards.record_zone_boss(self.state, "b5", 0.6, False, NOW)
        result = rewards.record_zone_boss(self.state, "b5", 0.8, True, LATER)
        self.assertEqual(
            result,
            outcome(xp=60, passed=True, first_time=True, week_counted=True,
                    loot=[{"kind": "tool", "ref": "b5"}, {"kind": "flag", "ref": "b5"}]),
        )
        self.assertEqual(
            self.state["levels"]["b5"],
            {"best_stars": 0, "best_score": 0.8, "attempts": 2,
             "first_passed_at": LATER_STAMP, "last_played_at": LATER_STAMP},
        )
        self.assertEqual(
            self.state["ledger"], [{"ts": LATER_STAMP, "event": "zone_boss", "ref": "b5", "xp_delta": 60}]
        )

    def test_passing_after_two_failures_still_pays_sixty(self):
        rewards.record_zone_boss(self.state, "b5", 0.1, False, NOW)
        rewards.record_zone_boss(self.state, "b5", 0.2, False, NOW)
        self.assertEqual(rewards.record_zone_boss(self.state, "b5", 0.7, True, LATER)["xp"], 60)
        self.assertEqual(self.state["xp"], 60)

    def test_replay_after_passing_pays_nothing_and_gives_no_loot(self):
        rewards.record_zone_boss(self.state, "b5", 0.9, True, NOW)
        result = rewards.record_zone_boss(self.state, "b5", 1.0, True, LATER)
        self.assertEqual(result, outcome(passed=True))
        self.assertEqual(self.state["xp"], 80)
        self.assertEqual(len(self.state["ledger"]), 1)
        self.assertEqual(self.state["inventory"]["tools"], ["b5"])
        self.assertEqual(self.state["inventory"]["flags"], ["b5"])
        entry = self.state["levels"]["b5"]
        self.assertEqual(
            (entry["attempts"], entry["first_passed_at"], entry["last_played_at"], entry["best_score"]),
            (2, STAMP, LATER_STAMP, 1.0),
        )

    def test_failing_after_passing_takes_nothing_away(self):
        rewards.record_zone_boss(self.state, "b5", 0.9, True, NOW)
        before = copy.deepcopy(self.state)
        result = rewards.record_zone_boss(self.state, "b5", 0.3, False, LATER)
        self.assertEqual(result, outcome())
        before["levels"]["b5"]["attempts"] = 2
        before["levels"]["b5"]["last_played_at"] = LATER_STAMP
        self.assertEqual(self.state, before)

    def test_best_stars_stays_zero_even_with_a_perfect_score(self):
        rewards.record_zone_boss(self.state, "b5", 1.0, True, NOW)
        self.assertEqual(self.state["levels"]["b5"]["best_stars"], 0)

    def test_week_counted_once_per_week(self):
        first = rewards.record_zone_boss(self.state, "b5", 0.9, True, NOW)
        second = rewards.record_zone_boss(self.state, "b5", 0.9, True, LATER)
        third = rewards.record_zone_boss(self.state, "b5", 0.9, True, NEXT_WEEK)
        self.assertEqual(
            [first["week_counted"], second["week_counted"], third["week_counted"]], [True, False, True]
        )


class TestRecordWorldBoss(unittest.TestCase):
    def setUp(self):
        self.state = make_state()

    def test_outcome_has_exactly_the_specified_keys(self):
        self.assertEqual(set(rewards.record_world_boss(self.state, "w10", NOW)), OUTCOME_KEYS)

    def test_first_call_pays_four_hundred_with_lab_node_and_title(self):
        result = rewards.record_world_boss(self.state, "w10", NOW, path="/tmp/entrega.md")
        self.assertEqual(
            result,
            outcome(xp=400, passed=True, first_time=True, week_counted=True, rank_after="Analista L1",
                    loot=[{"kind": "lab_node", "ref": "w10"}, {"kind": "title", "ref": "w10"}]),
        )
        self.assertEqual(self.state["xp"], 400)
        self.assertEqual(
            self.state["ledger"], [{"ts": STAMP, "event": "world_boss", "ref": "w10", "xp_delta": 400}]
        )

    def test_first_call_creates_the_world_boss_entry(self):
        rewards.record_world_boss(self.state, "w10", NOW, grade="17", note="Bom plano.", path="/tmp/e.md")
        self.assertEqual(
            self.state["world_bosses"],
            {"w10": {"delivered_at": STAMP, "path": "/tmp/e.md", "grade": "17", "note": "Bom plano."}},
        )

    def test_grade_note_and_path_default_to_empty_text(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        self.assertEqual(
            self.state["world_bosses"]["w10"], {"delivered_at": STAMP, "path": "", "grade": "", "note": ""}
        )

    def test_first_call_creates_the_level_entry_as_passed(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        self.assertEqual(
            self.state["levels"]["w10"],
            {"best_stars": 0, "best_score": 1.0, "attempts": 1,
             "first_passed_at": STAMP, "last_played_at": STAMP},
        )

    def test_first_call_updates_inventory_and_active_title(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        self.assertEqual(
            self.state["inventory"],
            {"cards": [], "tools": [], "flags": [], "lab_nodes": ["w10"], "titles": ["w10"]},
        )
        self.assertEqual(self.state["active_title"], "w10")

    def test_first_call_counts_for_the_week(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        self.assertEqual(self.state["weekly"]["levels"], ["w10"])

    def test_later_call_updates_grade_note_and_path_only(self):
        rewards.record_world_boss(self.state, "w10", NOW, path="/tmp/a.md")
        result = rewards.record_world_boss(self.state, "w10", LATER, grade="18", note="Muito bom.", path="/tmp/b.md")
        self.assertEqual(result, outcome(passed=True, rank_before="Analista L1", rank_after="Analista L1"))
        self.assertEqual(
            self.state["world_bosses"]["w10"],
            {"delivered_at": STAMP, "path": "/tmp/b.md", "grade": "18", "note": "Muito bom."},
        )
        entry = self.state["levels"]["w10"]
        self.assertEqual((entry["first_passed_at"], entry["last_played_at"]), (STAMP, LATER_STAMP))

    def test_later_call_pays_nothing_and_adds_no_ledger_entry(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        rewards.record_world_boss(self.state, "w10", LATER, grade="18")
        self.assertEqual(self.state["xp"], 400)
        self.assertEqual(len(self.state["ledger"]), 1)
        self.assertEqual(self.state["inventory"]["lab_nodes"], ["w10"])
        self.assertEqual(self.state["inventory"]["titles"], ["w10"])

    def test_later_call_does_not_touch_the_weekly_state(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        before = copy.deepcopy(self.state["weekly"])
        result = rewards.record_world_boss(self.state, "w10", NEXT_WEEK, grade="18")
        self.assertIs(result["week_counted"], False)
        self.assertEqual(self.state["weekly"], before)

    def test_later_call_receives_the_values_it_is_given(self):
        # A chamada seguinte guarda os valores recebidos, incluindo os vazios por omissão.
        rewards.record_world_boss(self.state, "w10", NOW, grade="17", note="Nota", path="/tmp/a.md")
        rewards.record_world_boss(self.state, "w10", LATER)
        self.assertEqual(
            self.state["world_bosses"]["w10"], {"delivered_at": STAMP, "path": "", "grade": "", "note": ""}
        )

    def test_second_world_boss_becomes_the_active_title(self):
        rewards.record_world_boss(self.state, "w10", NOW)
        result = rewards.record_world_boss(self.state, "w20", LATER)
        self.assertEqual(result["xp"], 400)
        self.assertEqual(self.state["inventory"]["titles"], ["w10", "w20"])
        self.assertEqual(self.state["inventory"]["lab_nodes"], ["w10", "w20"])
        self.assertEqual(self.state["active_title"], "w20")
        self.assertEqual(self.state["xp"], 800)


class TestSetActiveTitle(unittest.TestCase):
    def setUp(self):
        self.state = make_state()
        rewards.record_world_boss(self.state, "w10", NOW)
        rewards.record_world_boss(self.state, "w20", LATER)

    def test_chooses_an_earned_title(self):
        rewards.set_active_title(self.state, "w10")
        self.assertEqual(self.state["active_title"], "w10")

    def test_none_removes_the_active_title(self):
        rewards.set_active_title(self.state, None)
        self.assertIsNone(self.state["active_title"])

    def test_title_not_in_the_inventory_raises(self):
        with self.assertRaises(ValueError):
            rewards.set_active_title(self.state, "w30")
        self.assertEqual(self.state["active_title"], "w20")

    def test_with_an_empty_inventory_any_id_raises(self):
        with self.assertRaises(ValueError):
            rewards.set_active_title(make_state(), "w10")


class TestRanksInOutcome(unittest.TestCase):
    def test_lesson_crossing_300_reports_the_rank_up(self):
        state = make_state(xp=290)
        result = rewards.record_lesson(state, "n1", 0.8, 1, NOW)
        self.assertEqual((result["rank_before"], result["rank_after"]), ("Estagiário", "Analista L1"))
        self.assertEqual(state["xp"], 300)

    def test_lesson_stopping_one_below_300_keeps_the_rank(self):
        state = make_state(xp=289)
        result = rewards.record_lesson(state, "n1", 0.8, 1, NOW)
        self.assertEqual((result["rank_before"], result["rank_after"]), ("Estagiário", "Estagiário"))
        self.assertEqual(state["xp"], 299)

    def test_zone_boss_crossing_300_reports_the_rank_up(self):
        state = make_state(xp=220)
        result = rewards.record_zone_boss(state, "b5", 1.0, True, NOW)
        self.assertEqual((result["rank_before"], result["rank_after"]), ("Estagiário", "Analista L1"))

    def test_world_boss_crossing_700_reports_the_rank_up(self):
        state = make_state(xp=300)
        result = rewards.record_world_boss(state, "w10", NOW)
        self.assertEqual((result["rank_before"], result["rank_after"]), ("Analista L1", "Analista L2"))

    def test_attempt_without_xp_reports_the_same_rank_twice(self):
        state = make_state(xp=300)
        result = rewards.record_lesson(state, "n1", 0.2, 0, NOW)
        self.assertEqual((result["rank_before"], result["rank_after"]), ("Analista L1", "Analista L1"))


class TestInvariants(unittest.TestCase):
    """REC-03: nada retira XP, loot ou conclusão; o XP é sempre o saldo do ledger."""

    def steps(self):
        day = timedelta(days=1)
        return [
            lambda s: rewards.record_lesson(s, "n1", 0.8, 1, NOW),
            lambda s: rewards.record_lesson(s, "n2", 0.4, 0, NOW),
            lambda s: rewards.record_lesson(s, "n1", 1.0, 2, NOW + day),
            lambda s: rewards.record_lesson(s, "n1", 0.0, 0, NOW + 2 * day),
            lambda s: rewards.record_lesson(s, "n2", 0.9, 2, NOW + 2 * day),
            lambda s: rewards.record_zone_boss(s, "b5", 0.5, False, NOW + 3 * day),
            lambda s: rewards.record_zone_boss(s, "b5", 0.7, True, NOW + 3 * day),
            lambda s: rewards.record_zone_boss(s, "b5", 0.2, False, NOW + 9 * day),
            lambda s: rewards.record_world_boss(s, "w10", NOW + 10 * day),
            lambda s: rewards.record_world_boss(s, "w10", NOW + 20 * day, grade="16"),
            lambda s: rewards.record_lesson(s, "n2", 0.1, 0, NOW + 30 * day),
        ]

    def test_xp_always_equals_the_ledger_balance(self):
        state = make_state()
        for number, step in enumerate(self.steps()):
            step(state)
            with self.subTest(step=number):
                self.assertEqual(state["xp"], rewards.balance(state["ledger"]))
                self.assertEqual(state["xp"], sum(entry["xp_delta"] for entry in state["ledger"]))

    def test_mixed_sequence_ends_with_the_expected_total(self):
        # 10 + 0 + 10 + 0 + 20 + 0 + 60 + 0 + 400 + 0 + 0
        state = make_state()
        gained = [step(state)["xp"] for step in self.steps()]
        self.assertEqual(gained, [10, 0, 10, 0, 20, 0, 60, 0, 400, 0, 0])
        self.assertEqual(state["xp"], 500)
        self.assertEqual(
            [(entry["event"], entry["ref"], entry["xp_delta"]) for entry in state["ledger"]],
            [("level", "n1", 10), ("level", "n1", 10), ("level", "n2", 20),
             ("zone_boss", "b5", 60), ("world_boss", "w10", 400)],
        )

    def test_xp_inventory_and_completion_never_decrease(self):
        state = make_state()
        for number, step in enumerate(self.steps()):
            before = copy.deepcopy(state)
            step(state)
            with self.subTest(step=number):
                self.assertGreaterEqual(state["xp"], before["xp"])
                self.assertEqual(state["ledger"][:len(before["ledger"])], before["ledger"])
                for key in INVENTORY_KEYS:
                    kept = state["inventory"][key][:len(before["inventory"][key])]
                    self.assertEqual(kept, before["inventory"][key])
                for level_id, entry in before["levels"].items():
                    now_entry = state["levels"][level_id]
                    self.assertGreaterEqual(now_entry["best_stars"], entry["best_stars"])
                    self.assertGreaterEqual(now_entry["best_score"], entry["best_score"])
                    if entry["first_passed_at"] is not None:
                        self.assertEqual(now_entry["first_passed_at"], entry["first_passed_at"])

    def test_final_inventory_of_the_mixed_sequence(self):
        state = make_state()
        for step in self.steps():
            step(state)
        self.assertEqual(
            state["inventory"],
            {"cards": ["n1", "n2"], "tools": ["b5"], "flags": ["b5"], "lab_nodes": ["w10"], "titles": ["w10"]},
        )
        self.assertEqual(state["active_title"], "w10")


# ---------------------------------------------------------------------------
# [v4] Ronda de correções
# ---------------------------------------------------------------------------


class TestRecordLessonStarsV4(unittest.TestCase):
    """`earned_stars` tem de ser um int (não bool) igual a 0, 1 ou 2."""

    NOT_INTEGERS = (1.0, 2.0, 0.0, True, False, "1", "2", None, [1])

    def assert_rejected_without_changes(self, state: dict, stars) -> None:
        before = copy.deepcopy(state)
        with self.assertRaises(ValueError):
            rewards.record_lesson(state, "n1", 1.0, stars, NOW)
        self.assertEqual(state, before)

    def test_rec01_stars_that_are_not_integers_raise_value_error(self):
        for stars in (1.0, 2.0, True, "1"):
            with self.subTest(stars=stars):
                with self.assertRaises(ValueError):
                    rewards.record_lesson(make_state(), "n1", 1.0, stars, NOW)

    def test_rec01_rejected_stars_leave_a_fresh_state_exactly_as_it_was(self):
        for stars in self.NOT_INTEGERS:
            with self.subTest(stars=stars):
                self.assert_rejected_without_changes(make_state(), stars)

    def test_rec01_rejected_stars_leave_a_played_state_exactly_as_it_was(self):
        for stars in self.NOT_INTEGERS:
            with self.subTest(stars=stars):
                state = make_state(xp=30)
                rewards.record_lesson(state, "n1", 0.8, 1, NOW)
                self.assert_rejected_without_changes(state, stars)

    def test_rec01_stars_out_of_range_leave_the_state_exactly_as_it_was(self):
        for stars in (-1, 3, 10):
            with self.subTest(stars=stars):
                self.assert_rejected_without_changes(make_state(), stars)

    def test_rec01_rejected_stars_in_a_later_week_do_not_close_the_week(self):
        state = make_state()
        rewards.record_lesson(state, "n1", 0.8, 1, NOW)
        before = copy.deepcopy(state)
        with self.assertRaises(ValueError):
            rewards.record_lesson(state, "n2", 1.0, 2.0, NEXT_WEEK)
        self.assertEqual(state, before)

    def test_rec01_integer_stars_are_still_accepted(self):
        for stars, xp in ((0, 0), (1, 10), (2, 20)):
            with self.subTest(stars=stars):
                self.assertEqual(rewards.record_lesson(make_state(), "n1", 1.0, stars, NOW)["xp"], xp)


class TestWorldBossWeekV4(unittest.TestCase):
    """A entrega de um boss de mundo cumpre o objetivo da semana."""

    def setUp(self):
        self.state = make_state()

    def test_rec03_first_call_sets_boss_week_and_counts_for_the_week(self):
        self.assertIs(self.state["weekly"].get("boss_week"), False)
        result = rewards.record_world_boss(self.state, "w15", NOW)
        self.assertIs(result["week_counted"], True)
        self.assertIs(self.state["weekly"].get("boss_week"), True)
        self.assertEqual(self.state["weekly"]["levels"], ["w15"])
        self.assertEqual(self.state["weekly"]["active_weeks"], 1)

    def test_rec03_week_with_only_the_world_boss_closes_as_met(self):
        rewards.record_world_boss(self.state, "w15", NOW)
        added = weekly.roll(self.state["weekly"], NEXT_WEEK.date())
        self.assertEqual(added, [{"week": "2026-01-05", "levels_done": 1, "goal": 6, "status": "met"}])
        self.assertEqual(self.state["weekly"]["streak"], 1)

    def test_rec03_first_call_in_a_later_week_rolls_before_setting_boss_week(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        result = rewards.record_world_boss(self.state, "w15", NEXT_WEEK)
        self.assertIs(result["week_counted"], True)
        week = self.state["weekly"]
        self.assertEqual(week["history"], [{"week": "2026-01-05", "levels_done": 1, "goal": 6, "status": "missed"}])
        self.assertEqual(week["current"], "2026-01-12")
        self.assertEqual(week["levels"], ["w15"])
        self.assertIs(week.get("boss_week"), True)

    def test_rec03_later_call_in_the_same_week_does_not_touch_weekly(self):
        rewards.record_world_boss(self.state, "w15", NOW)
        before = copy.deepcopy(self.state["weekly"])
        result = rewards.record_world_boss(self.state, "w15", LATER, grade="17")
        self.assertIs(result["week_counted"], False)
        self.assertEqual(self.state["weekly"], before)

    def test_rec03_later_call_in_another_week_does_not_touch_weekly(self):
        rewards.record_world_boss(self.state, "w15", NOW)
        before = copy.deepcopy(self.state["weekly"])
        result = rewards.record_world_boss(self.state, "w15", NEXT_WEEK, grade="17", note="Bom.")
        self.assertIs(result["week_counted"], False)
        # Nem `roll` nem `boss_week`: a nota do tutor não é uma entrega.
        self.assertEqual(self.state["weekly"], before)

    def test_rec03_later_call_does_not_turn_boss_week_on_again(self):
        rewards.record_world_boss(self.state, "w15", NOW)
        weekly.roll(self.state["weekly"], NEXT_WEEK.date())
        rewards.record_world_boss(self.state, "w15", NEXT_WEEK, grade="17")
        self.assertIs(self.state["weekly"].get("boss_week"), False)
        self.assertEqual(self.state["weekly"]["levels"], [])

    def test_rec03_lessons_and_zone_bosses_do_not_set_boss_week(self):
        rewards.record_lesson(self.state, "n1", 1.0, 2, NOW)
        rewards.record_zone_boss(self.state, "z5", 1.0, True, NOW)
        self.assertIs(self.state["weekly"].get("boss_week"), False)
        self.assertEqual(self.state["weekly"]["levels"], ["n1", "z5"])


class TestWorldOneTotalV4(unittest.TestCase):
    """Mundo 1 de 15 níveis: 12 x 20 + 2 x 80 + 400 = 800 XP."""

    LESSONS = (1, 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14)
    ZONE_BOSSES = (5, 10)
    WORLD_BOSS = 15

    def play_world_one(self) -> tuple:
        state = make_state()
        earned = []
        for number in range(1, 16):
            level_id = f"m01-n{number:03d}"
            if number in self.LESSONS:
                result = rewards.record_lesson(state, level_id, 1.0, 2, NOW)
            elif number in self.ZONE_BOSSES:
                result = rewards.record_zone_boss(state, level_id, 1.0, True, NOW)
            else:
                result = rewards.record_world_boss(state, level_id, NOW)
            earned.append(result["xp"])
        return state, earned

    def test_rec01_full_world_one_gives_800_xp(self):
        state, earned = self.play_world_one()
        self.assertEqual(state["xp"], 800)
        self.assertEqual(sum(earned), 800)
        self.assertEqual(rewards.balance(state["ledger"]), 800)

    def test_rec01_each_kind_of_level_pays_its_share(self):
        _state, earned = self.play_world_one()
        self.assertEqual([earned[n - 1] for n in self.LESSONS], [20] * 12)
        self.assertEqual([earned[n - 1] for n in self.ZONE_BOSSES], [80, 80])
        self.assertEqual(earned[self.WORLD_BOSS - 1], 400)

    def test_rec01_full_world_one_inventory(self):
        state, _earned = self.play_world_one()
        self.assertEqual(state["inventory"], {
            "cards": [f"m01-n{n:03d}" for n in self.LESSONS],
            "tools": ["m01-n005", "m01-n010"],
            "flags": ["m01-n005", "m01-n010"],
            "lab_nodes": ["m01-n015"],
            "titles": ["m01-n015"],
        })

    def test_rec02_the_first_world_already_moves_the_rank(self):
        state, _earned = self.play_world_one()
        self.assertEqual(rewards.rank(state["xp"]), "Analista L2")
        self.assertEqual(rewards.next_rank(state["xp"]), ("Analista L3", 1200))

    def test_rec01_replaying_everything_adds_nothing(self):
        state, _earned = self.play_world_one()
        for number in self.LESSONS:
            rewards.record_lesson(state, f"m01-n{number:03d}", 1.0, 2, LATER)
        for number in self.ZONE_BOSSES:
            rewards.record_zone_boss(state, f"m01-n{number:03d}", 1.0, True, LATER)
        rewards.record_world_boss(state, "m01-n015", LATER, grade="18")
        self.assertEqual(state["xp"], 800)
        self.assertEqual(rewards.balance(state["ledger"]), 800)


if __name__ == "__main__":
    unittest.main()
