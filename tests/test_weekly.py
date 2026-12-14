"""Objetivo semanal (especificação da fase 2, versão 4, secção 8; requisito REC-03).

Todos os valores esperados foram calculados à mão a partir do algoritmo da
especificação. 2026-01-05 é uma segunda-feira.
"""

import copy
import unittest
from datetime import date, timedelta

from cyberjogo import weekly

W0 = date(2026, 1, 5)


def monday(n: int) -> date:
    """A segunda-feira da semana n, a contar de W0."""
    return W0 + timedelta(weeks=n)


def fill(state: dict, week: int, count: int) -> None:
    """Conclui `count` níveis diferentes na semana indicada."""
    for index in range(count):
        weekly.add_level(state, f"w{week}-n{index}", monday(week))


def play_weeks(counts: list[int], goal: int | None = None) -> dict:
    """Joga uma semana por elemento e fecha-as todas."""
    state = weekly.new_weekly(W0)
    if goal is not None:
        weekly.set_goal(state, goal)
    for week, count in enumerate(counts):
        fill(state, week, count)
    weekly.roll(state, monday(len(counts)))
    return state


def statuses(state: dict) -> list[str]:
    return [entry["status"] for entry in state["history"]]


class TestConstants(unittest.TestCase):
    def test_constants_match_the_specification(self):
        self.assertEqual((weekly.DEFAULT_GOAL, weekly.MIN_GOAL, weekly.MAX_GOAL), (6, 1, 21))
        self.assertEqual((weekly.MAX_FREEZES, weekly.WEEKS_PER_FREEZE, weekly.REPAIR_EXTRA), (2, 4, 2))


class TestWeekStart(unittest.TestCase):
    def test_every_weekday_maps_to_its_monday(self):
        for offset in range(7):
            day = W0 + timedelta(days=offset)
            with self.subTest(day=day.isoformat()):
                self.assertEqual(weekly.week_start(day), W0)

    def test_monday_is_its_own_week_start(self):
        self.assertEqual(weekly.week_start(date(2026, 1, 12)), date(2026, 1, 12))

    def test_sunday_belongs_to_the_week_that_is_ending(self):
        self.assertEqual(weekly.week_start(date(2026, 1, 4)), date(2025, 12, 29))

    def test_week_crossing_new_year_starts_in_the_previous_year(self):
        self.assertEqual(weekly.week_start(date(2026, 1, 1)), date(2025, 12, 29))
        self.assertEqual(weekly.week_start(date(2027, 1, 3)), date(2026, 12, 28))

    def test_week_start_across_a_leap_day(self):
        # 2028-03-01 é quarta-feira; a segunda-feira é 28 de fevereiro.
        self.assertEqual(weekly.week_start(date(2028, 3, 1)), date(2028, 2, 28))


class TestNewWeekly(unittest.TestCase):
    EXPECTED = {
        "goal": 6, "paused": False, "freezes": 0, "streak": 0, "since_freeze": 0,
        "active_weeks": 0, "current": "2026-01-05", "levels": [], "pause_mark": False,
        "repair": False, "history": [],
        "boss_week": False, "idle": False,        # [v4]
    }

    def test_layout_on_a_monday(self):
        self.assertEqual(weekly.new_weekly(W0), self.EXPECTED)

    def test_current_is_the_monday_when_created_mid_week(self):
        self.assertEqual(weekly.new_weekly(date(2026, 1, 8)), self.EXPECTED)

    def test_current_is_the_monday_when_created_on_sunday(self):
        self.assertEqual(weekly.new_weekly(date(2026, 1, 11))["current"], "2026-01-05")

    def test_each_call_returns_independent_lists(self):
        first, second = weekly.new_weekly(W0), weekly.new_weekly(W0)
        first["levels"].append("x")
        first["history"].append({})
        self.assertEqual(second["levels"], [])
        self.assertEqual(second["history"], [])


class TestAddLevel(unittest.TestCase):
    def setUp(self):
        self.state = weekly.new_weekly(W0)

    def test_first_level_counts(self):
        self.assertIs(weekly.add_level(self.state, "a", W0), True)
        self.assertEqual(self.state["levels"], ["a"])

    def test_same_level_counts_once_per_week(self):
        weekly.add_level(self.state, "a", W0)
        self.assertIs(weekly.add_level(self.state, "a", W0 + timedelta(days=6)), False)
        self.assertEqual(self.state["levels"], ["a"])

    def test_levels_keep_the_order_in_which_they_counted(self):
        for level_id in ("c", "a", "b", "a"):
            weekly.add_level(self.state, level_id, W0)
        self.assertEqual(self.state["levels"], ["c", "a", "b"])

    def test_same_level_counts_again_in_another_week(self):
        weekly.add_level(self.state, "a", W0)
        self.assertIs(weekly.add_level(self.state, "a", monday(1)), True)
        self.assertEqual(self.state["levels"], ["a"])

    def test_active_weeks_grows_only_with_the_first_level_of_a_week(self):
        weekly.add_level(self.state, "a", W0)
        self.assertEqual(self.state["active_weeks"], 1)
        weekly.add_level(self.state, "b", W0)
        weekly.add_level(self.state, "a", W0)
        self.assertEqual(self.state["active_weeks"], 1)

    def test_active_weeks_counts_each_week_with_a_level(self):
        weekly.add_level(self.state, "a", W0)
        weekly.add_level(self.state, "a", monday(1))
        weekly.add_level(self.state, "b", monday(3))   # a semana 2 fica vazia
        self.assertEqual(self.state["active_weeks"], 3)

    def test_active_weeks_never_decreases_when_weeks_close(self):
        weekly.add_level(self.state, "a", W0)
        seen = [self.state["active_weeks"]]
        for week in range(1, 6):
            weekly.roll(self.state, monday(week))
            seen.append(self.state["active_weeks"])
        self.assertEqual(seen, [1] * 6)

    def test_level_counts_while_paused(self):
        weekly.set_paused(self.state, True, W0)
        self.assertIs(weekly.add_level(self.state, "a", W0), True)
        self.assertEqual(self.state["levels"], ["a"])
        self.assertEqual(self.state["active_weeks"], 1)

    def test_rolls_before_adding(self):
        weekly.add_level(self.state, "a", W0)
        weekly.add_level(self.state, "b", monday(1))
        self.assertEqual(self.state["current"], "2026-01-12")
        self.assertEqual(self.state["levels"], ["b"])
        self.assertEqual(
            self.state["history"],
            [{"week": "2026-01-05", "levels_done": 1, "goal": 6, "status": "missed"}],
        )


class TestSetGoal(unittest.TestCase):
    def setUp(self):
        self.state = weekly.new_weekly(W0)

    def test_accepts_the_bounds(self):
        for goal in (1, 2, 20, 21):
            with self.subTest(goal=goal):
                weekly.set_goal(self.state, goal)
                self.assertEqual(self.state["goal"], goal)

    def test_rejects_values_outside_the_bounds(self):
        for goal in (0, 22, -1, 100):
            with self.subTest(goal=goal):
                with self.assertRaises(ValueError):
                    weekly.set_goal(self.state, goal)

    def test_rejects_bool(self):
        with self.assertRaises(ValueError):
            weekly.set_goal(self.state, True)

    def test_rejects_non_integers(self):
        for goal in (6.0, 2.5, "6", None):
            with self.subTest(goal=goal):
                with self.assertRaises(ValueError):
                    weekly.set_goal(self.state, goal)

    def test_new_goal_applies_to_the_open_week(self):
        fill(self.state, 0, 3)
        weekly.set_goal(self.state, 3)
        self.assertIs(weekly.status(self.state)["met"], True)
        closed = weekly.roll(self.state, monday(1))
        self.assertEqual(closed, [{"week": "2026-01-05", "levels_done": 3, "goal": 3, "status": "met"}])

    def test_history_keeps_the_goal_each_week_was_closed_with(self):
        fill(self.state, 0, 6)
        weekly.roll(self.state, monday(1))
        weekly.set_goal(self.state, 2)
        fill(self.state, 1, 2)
        weekly.roll(self.state, monday(2))
        self.assertEqual([entry["goal"] for entry in self.state["history"]], [6, 2])
        self.assertEqual(statuses(self.state), ["met", "met"])


class TestSetPaused(unittest.TestCase):
    def setUp(self):
        self.state = weekly.new_weekly(W0)

    def test_turning_on_sets_paused_and_pause_mark(self):
        weekly.set_paused(self.state, True, W0)
        self.assertIs(self.state["paused"], True)
        self.assertIs(self.state["pause_mark"], True)

    def test_turning_off_keeps_the_mark_of_the_open_week(self):
        weekly.set_paused(self.state, True, W0)
        weekly.set_paused(self.state, False, W0 + timedelta(days=2))
        self.assertIs(self.state["paused"], False)
        self.assertIs(self.state["pause_mark"], True)

    def test_turning_off_when_never_paused_leaves_no_mark(self):
        weekly.set_paused(self.state, False, W0)
        self.assertIs(self.state["paused"], False)
        self.assertIs(self.state["pause_mark"], False)

    def test_rolls_before_changing_the_pause(self):
        # A semana 0 fecha antes de a pausa ser ligada: é falhada, não pausada.
        weekly.set_paused(self.state, True, monday(1))
        self.assertEqual(statuses(self.state), ["missed"])
        self.assertEqual(self.state["current"], "2026-01-12")
        self.assertIs(self.state["pause_mark"], True)

    def test_mark_follows_the_pause_into_the_next_week(self):
        weekly.set_paused(self.state, True, W0)
        weekly.roll(self.state, monday(1))
        self.assertIs(self.state["pause_mark"], True)

    def test_mark_is_cleared_in_the_week_after_the_pause_ended(self):
        weekly.set_paused(self.state, True, W0)
        weekly.set_paused(self.state, False, W0)
        weekly.roll(self.state, monday(1))
        self.assertIs(self.state["pause_mark"], False)


class TestStatus(unittest.TestCase):
    def test_fields_of_a_new_week(self):
        self.assertEqual(
            weekly.status(weekly.new_weekly(W0)),
            {"week": "2026-01-05", "done": 0, "goal": 6, "met": False, "repair_target": None,
             "paused": False, "freezes": 0, "streak": 0, "active_weeks": 0,
             "boss_week": False, "idle": False},
        )

    def test_done_and_met_below_and_at_the_goal(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 5)
        self.assertEqual(weekly.status(state)["done"], 5)
        self.assertIs(weekly.status(state)["met"], False)
        weekly.add_level(state, "extra", W0)
        self.assertEqual(weekly.status(state)["done"], 6)
        self.assertIs(weekly.status(state)["met"], True)

    def test_repair_target_is_goal_plus_two_while_repair_is_pending(self):
        # [v4] só há alvo de reparação com semanas seguidas a salvar (streak > 0).
        state = play_weeks([6, 0])
        self.assertEqual(state["streak"], 1)
        self.assertEqual(weekly.status(state)["repair_target"], 8)
        weekly.set_goal(state, 3)
        self.assertEqual(weekly.status(state)["repair_target"], 5)

    def test_reports_pause_freezes_streak_and_active_weeks(self):
        state = play_weeks([6, 6, 6, 6])
        weekly.set_paused(state, True, monday(4))
        self.assertEqual(
            weekly.status(state),
            {"week": "2026-02-02", "done": 0, "goal": 6, "met": False, "repair_target": None,
             "paused": True, "freezes": 1, "streak": 4, "active_weeks": 4,
             "boss_week": False, "idle": False},
        )

    def test_does_not_change_or_roll_the_state(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 2)
        before = copy.deepcopy(state)
        weekly.status(state)
        self.assertEqual(state, before)


class TestRoll(unittest.TestCase):
    def test_same_week_closes_nothing(self):
        state = weekly.new_weekly(W0)
        before = copy.deepcopy(state)
        self.assertEqual(weekly.roll(state, W0 + timedelta(days=6)), [])
        self.assertEqual(state, before)

    def test_returns_the_entry_added_to_history(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 2)
        closed = weekly.roll(state, monday(1))
        self.assertEqual(closed, [{"week": "2026-01-05", "levels_done": 2, "goal": 6, "status": "missed"}])
        self.assertEqual(state["history"], closed)

    def test_closing_opens_the_next_week_empty(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 2)
        weekly.roll(state, monday(1))
        self.assertEqual(state["current"], "2026-01-12")
        self.assertEqual(state["levels"], [])

    def test_closes_on_any_day_of_a_later_week(self):
        state = weekly.new_weekly(W0)
        weekly.roll(state, date(2026, 1, 18))   # domingo da semana seguinte
        self.assertEqual(state["current"], "2026-01-12")
        self.assertEqual(len(state["history"]), 1)

    def test_is_idempotent(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 6)
        weekly.roll(state, monday(2))
        before = copy.deepcopy(state)
        self.assertEqual(weekly.roll(state, monday(2)), [])
        self.assertEqual(state, before)

    def test_closes_several_weeks_at_once(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 6)
        closed = weekly.roll(state, monday(3) + timedelta(days=2))
        self.assertEqual(
            closed,
            [{"week": "2026-01-05", "levels_done": 6, "goal": 6, "status": "met"},
             {"week": "2026-01-12", "levels_done": 0, "goal": 6, "status": "missed"},
             {"week": "2026-01-19", "levels_done": 0, "goal": 6, "status": "missed"}],
        )
        self.assertEqual(state["history"], closed)
        self.assertEqual(state["current"], "2026-01-26")

    def test_returns_only_the_new_entries(self):
        state = weekly.new_weekly(W0)
        weekly.roll(state, monday(1))
        closed = weekly.roll(state, monday(2))
        self.assertEqual([entry["week"] for entry in closed], ["2026-01-12"])
        self.assertEqual(len(state["history"]), 2)

    def test_weeks_across_new_year_are_seven_days_apart(self):
        state = weekly.new_weekly(date(2026, 12, 21))
        closed = weekly.roll(state, date(2027, 1, 5))
        self.assertEqual([entry["week"] for entry in closed], ["2026-12-21", "2026-12-28"])
        self.assertEqual(state["current"], "2027-01-04")

    def test_clock_going_back_does_nothing(self):
        state = weekly.new_weekly(monday(2))
        fill_day = monday(2)
        weekly.add_level(state, "a", fill_day)
        before = copy.deepcopy(state)
        self.assertEqual(weekly.roll(state, monday(1)), [])
        self.assertEqual(weekly.roll(state, monday(0) + timedelta(days=6)), [])
        self.assertEqual(state, before)


class TestCloseMet(unittest.TestCase):
    def test_goal_reached_exactly_is_met(self):
        state = play_weeks([6])
        self.assertEqual(statuses(state), ["met"])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (1, 1, 0))
        self.assertIs(state["repair"], False)

    def test_one_level_short_is_not_met(self):
        state = play_weeks([5])
        self.assertEqual(statuses(state), ["missed"])
        self.assertEqual(state["streak"], 0)

    def test_more_than_the_goal_is_met(self):
        state = play_weeks([9])
        self.assertEqual(state["history"], [{"week": "2026-01-05", "levels_done": 9, "goal": 6, "status": "met"}])

    def test_three_met_weeks_earn_no_freeze_yet(self):
        state = play_weeks([6, 6, 6])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (3, 3, 0))

    def test_fourth_met_week_earns_a_freeze_and_resets_the_counter(self):
        state = play_weeks([6, 6, 6, 6])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (4, 0, 1))

    def test_eighth_met_week_earns_the_second_freeze(self):
        state = play_weeks([6] * 8)
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (8, 0, 2))

    def test_freezes_are_capped_at_two(self):
        state = play_weeks([6] * 12)
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (12, 0, 2))

    def test_counter_restarts_after_the_cap(self):
        state = play_weeks([6] * 13)
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (13, 1, 2))

    def test_met_weeks_need_not_be_consecutive_to_earn_a_freeze(self):
        # since_freeze conta semanas cumpridas e só é reposto ao ganhar um congelamento.
        state = play_weeks([6, 6, 0, 0, 0, 6, 6])
        self.assertEqual(statuses(state), ["met", "met", "missed", "missed", "missed", "met", "met"])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (2, 0, 1))


class TestCloseFrozen(unittest.TestCase):
    def test_frozen_week_spends_a_freeze_and_keeps_the_streak(self):
        state = play_weeks([6, 6, 6, 6, 0])
        self.assertEqual(statuses(state)[-1], "frozen")
        self.assertEqual((state["streak"], state["freezes"]), (4, 0))
        self.assertIs(state["repair"], False)

    def test_frozen_week_records_what_was_done(self):
        state = play_weeks([6, 6, 6, 6, 5])
        self.assertEqual(
            state["history"][-1], {"week": "2026-02-02", "levels_done": 5, "goal": 6, "status": "frozen"}
        )

    def test_frozen_week_does_not_count_towards_the_next_freeze(self):
        state = play_weeks([6, 6, 6, 6, 6, 0])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (5, 1, 0))

    def test_two_freezes_cover_two_weeks_and_the_third_is_missed(self):
        state = play_weeks([6] * 8 + [0, 0, 0])
        self.assertEqual(statuses(state)[-3:], ["frozen", "frozen", "missed"])
        self.assertEqual((state["streak"], state["freezes"]), (8, 0))
        self.assertIs(state["repair"], True)

    def test_streak_continues_after_a_frozen_week(self):
        state = play_weeks([6, 6, 6, 6, 0, 6])
        self.assertEqual(state["streak"], 5)

    def test_pending_repair_is_lost_even_when_a_freeze_covers_the_week(self):
        # Estado montado à mão (formato da secção 8): reparação pendente e um congelamento.
        state = weekly.new_weekly(W0)
        state.update({"repair": True, "freezes": 1, "streak": 3})
        closed = weekly.roll(state, monday(1))
        self.assertEqual(closed[0]["status"], "frozen")
        self.assertEqual((state["streak"], state["freezes"]), (0, 0))
        self.assertIs(state["repair"], False)


class TestCloseMissedAndRepair(unittest.TestCase):
    def test_missed_week_sets_repair_and_suspends_the_streak(self):
        state = play_weeks([6, 6, 0])
        self.assertEqual(statuses(state), ["met", "met", "missed"])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 2)
        self.assertEqual(state["freezes"], 0)

    def test_goal_plus_two_repairs_the_missed_week(self):
        state = play_weeks([6, 6, 0, 8])
        self.assertEqual(statuses(state), ["met", "met", "repaired", "met"])
        self.assertEqual(state["streak"], 3)
        self.assertIs(state["repair"], False)

    def test_repair_rewrites_only_the_status_of_the_entry(self):
        state = play_weeks([6, 6, 2, 8])
        self.assertEqual(
            state["history"][2], {"week": "2026-01-19", "levels_done": 2, "goal": 6, "status": "repaired"}
        )

    def test_more_than_goal_plus_two_also_repairs(self):
        state = play_weeks([6, 6, 0, 11])
        self.assertEqual(statuses(state)[2], "repaired")
        self.assertEqual(state["streak"], 3)

    def test_goal_plus_one_does_not_repair_and_restarts_the_streak(self):
        state = play_weeks([6, 6, 0, 7])
        self.assertEqual(statuses(state), ["met", "met", "missed", "met"])
        self.assertEqual(state["streak"], 1)
        self.assertIs(state["repair"], False)

    def test_exact_goal_does_not_repair_and_restarts_the_streak(self):
        state = play_weeks([6, 6, 0, 6])
        self.assertEqual(statuses(state), ["met", "met", "missed", "met"])
        self.assertEqual(state["streak"], 1)
        self.assertIs(state["repair"], False)

    def test_repair_target_follows_the_goal_of_the_repairing_week(self):
        state = play_weeks([0], goal=3)
        fill(state, 1, 5)
        weekly.roll(state, monday(2))
        self.assertEqual(statuses(state), ["repaired", "met"])
        self.assertEqual(state["streak"], 1)

    def test_repairing_week_counts_towards_the_next_freeze(self):
        state = play_weeks([6, 6, 6, 0, 8])
        self.assertEqual(statuses(state), ["met", "met", "met", "repaired", "met"])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (4, 0, 1))

    def test_the_chance_to_repair_lasts_one_week(self):
        # Semana 3 cumpre sem reparar; a semana 4, com 8, já não repara nada.
        state = play_weeks([6, 6, 0, 6, 8])
        self.assertEqual(statuses(state), ["met", "met", "missed", "met", "met"])
        self.assertEqual(state["streak"], 2)

    def test_missed_twice_resets_the_streak_and_keeps_repair_open(self):
        state = play_weeks([6, 6, 0, 0])
        self.assertEqual(statuses(state), ["met", "met", "missed", "missed"])
        self.assertEqual(state["streak"], 0)
        self.assertIs(state["repair"], True)

    def test_after_two_missed_weeks_only_the_latest_is_repaired(self):
        state = play_weeks([6, 6, 0, 0, 8])
        self.assertEqual(statuses(state), ["met", "met", "missed", "repaired", "met"])
        self.assertEqual(state["streak"], 1)
        self.assertIs(state["repair"], False)

    def test_missed_week_with_no_streak_still_opens_repair(self):
        state = play_weeks([0])
        self.assertEqual(statuses(state), ["missed"])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 0)


class TestClosePaused(unittest.TestCase):
    def test_paused_week_below_the_goal_changes_nothing(self):
        state = play_weeks([6, 6])
        weekly.set_paused(state, True, monday(2))
        fill(state, 2, 1)
        closed = weekly.roll(state, monday(3))
        self.assertEqual(closed, [{"week": "2026-01-19", "levels_done": 1, "goal": 6, "status": "paused"}])
        self.assertEqual((state["streak"], state["since_freeze"], state["freezes"]), (2, 2, 0))
        self.assertIs(state["repair"], False)

    def test_paused_week_does_not_spend_a_freeze(self):
        state = play_weeks([6, 6, 6, 6])
        weekly.set_paused(state, True, monday(4))
        weekly.roll(state, monday(5))
        self.assertEqual(statuses(state)[-1], "paused")
        self.assertEqual((state["streak"], state["freezes"]), (4, 1))

    def test_week_paused_for_only_part_of_it_is_paused(self):
        state = play_weeks([6])
        weekly.set_paused(state, True, monday(1))
        weekly.set_paused(state, False, monday(1) + timedelta(days=3))
        weekly.roll(state, monday(2))
        self.assertEqual(statuses(state), ["met", "paused"])
        self.assertEqual(state["streak"], 1)

    def test_pause_left_on_covers_the_following_weeks(self):
        state = play_weeks([6])
        weekly.set_paused(state, True, monday(1))
        weekly.roll(state, monday(4))
        self.assertEqual(statuses(state), ["met", "paused", "paused", "paused"])
        self.assertEqual(state["streak"], 1)

    def test_week_after_the_pause_ends_is_judged_normally(self):
        state = play_weeks([6])
        weekly.set_paused(state, True, monday(1))
        weekly.set_paused(state, False, monday(1))
        weekly.roll(state, monday(3))
        self.assertEqual(statuses(state), ["met", "paused", "missed"])

    def test_paused_week_that_meets_the_goal_is_met(self):
        state = play_weeks([6])
        weekly.set_paused(state, True, monday(1))
        fill(state, 1, 6)
        weekly.roll(state, monday(2))
        self.assertEqual(statuses(state), ["met", "met"])
        self.assertEqual((state["streak"], state["since_freeze"]), (2, 2))

    def test_paused_week_keeps_a_pending_repair(self):
        state = play_weeks([6, 0])
        weekly.set_paused(state, True, monday(2))
        weekly.roll(state, monday(3))
        self.assertEqual(statuses(state), ["met", "missed", "paused"])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 1)
        self.assertEqual(weekly.status(state)["repair_target"], 8)

    def test_paused_week_between_the_missed_and_the_repairing_week(self):
        state = play_weeks([6, 0])
        weekly.set_paused(state, True, monday(2))
        weekly.set_paused(state, False, monday(2))
        fill(state, 3, 8)
        weekly.roll(state, monday(4))
        self.assertEqual(statuses(state), ["met", "repaired", "paused", "met"])
        self.assertEqual(state["streak"], 2)
        self.assertIs(state["repair"], False)

    def test_paused_week_then_plain_goal_loses_the_streak(self):
        state = play_weeks([6, 0])
        weekly.set_paused(state, True, monday(2))
        weekly.set_paused(state, False, monday(2))
        fill(state, 3, 6)
        weekly.roll(state, monday(4))
        self.assertEqual(statuses(state), ["met", "missed", "paused", "met"])
        self.assertEqual(state["streak"], 1)


class TestWorkedExample(unittest.TestCase):
    """O exemplo da secção 8, passo a passo, com objetivo 6."""

    def setUp(self):
        self.state = weekly.new_weekly(W0)
        for week in range(4):
            fill(self.state, week, 6)
        weekly.roll(self.state, monday(4))

    def close_two_empty_weeks(self) -> None:
        weekly.roll(self.state, monday(6))

    def test_four_weeks_of_six_give_streak_four_and_one_freeze(self):
        self.assertEqual(statuses(self.state), ["met"] * 4)
        self.assertEqual((self.state["streak"], self.state["freezes"]), (4, 1))

    def test_next_empty_week_is_frozen(self):
        closed = weekly.roll(self.state, monday(5))
        self.assertEqual(closed, [{"week": "2026-02-02", "levels_done": 0, "goal": 6, "status": "frozen"}])
        self.assertEqual((self.state["streak"], self.state["freezes"]), (4, 0))

    def test_second_empty_week_is_missed_with_repair_on(self):
        self.close_two_empty_weeks()
        self.assertEqual(statuses(self.state)[-2:], ["frozen", "missed"])
        self.assertIs(self.state["repair"], True)
        self.assertEqual(self.state["streak"], 4)

    def test_eight_levels_repair_and_streak_goes_to_five(self):
        self.close_two_empty_weeks()
        fill(self.state, 6, 8)
        weekly.roll(self.state, monday(7))
        self.assertEqual(
            statuses(self.state), ["met", "met", "met", "met", "frozen", "repaired", "met"]
        )
        self.assertEqual(self.state["streak"], 5)
        self.assertIs(self.state["repair"], False)

    def test_six_or_seven_levels_restart_the_streak_at_one(self):
        for count in (6, 7):
            with self.subTest(count=count):
                state = copy.deepcopy(self.state)
                weekly.roll(state, monday(6))
                fill(state, 6, count)
                weekly.roll(state, monday(7))
                self.assertEqual(statuses(state)[-2:], ["missed", "met"])
                self.assertEqual(state["streak"], 1)

    def test_fewer_than_six_levels_miss_again_with_streak_zero(self):
        for count in (0, 5):
            with self.subTest(count=count):
                state = copy.deepcopy(self.state)
                weekly.roll(state, monday(6))
                fill(state, 6, count)
                weekly.roll(state, monday(7))
                self.assertEqual(statuses(state)[-2:], ["missed", "missed"])
                self.assertEqual(state["streak"], 0)
                self.assertIs(state["repair"], True)


# ---------------------------------------------------------------------------
# [v4] Decisões do utilizador sobre o ritmo semanal
# ---------------------------------------------------------------------------


def closed(week: int, done: int, status: str, goal: int = 6) -> dict:
    """Entrada de `history` de uma semana fechada, escrita à mão."""
    return {"week": monday(week).isoformat(), "levels_done": done, "goal": goal, "status": status}


def add_world_boss(state: dict, level_id: str, today: date):
    function = getattr(weekly, "add_world_boss", None)
    if function is None:
        raise AssertionError("cyberjogo.weekly não tem add_world_boss")
    return function(state, level_id, today)


def set_idle(state: dict, idle, today: date):
    function = getattr(weekly, "set_idle", None)
    if function is None:
        raise AssertionError("cyberjogo.weekly não tem set_idle")
    return function(state, idle, today)


class TestNewWeeklyV4(unittest.TestCase):
    def test_rec03_boss_week_starts_false(self):
        self.assertIs(weekly.new_weekly(W0).get("boss_week"), False)

    def test_rec03_idle_starts_false(self):
        self.assertIs(weekly.new_weekly(W0).get("idle"), False)


class TestAddWorldBossV4(unittest.TestCase):
    def setUp(self):
        self.state = weekly.new_weekly(W0)

    def test_rec03_first_boss_counts_and_sets_boss_week(self):
        self.assertIs(add_world_boss(self.state, "boss", W0), True)
        self.assertEqual(self.state["levels"], ["boss"])
        self.assertIs(self.state["boss_week"], True)

    def test_rec03_first_level_of_the_week_makes_it_an_active_week(self):
        add_world_boss(self.state, "boss", W0)
        self.assertEqual(self.state["active_weeks"], 1)

    def test_rec03_boss_after_another_level_does_not_add_an_active_week(self):
        weekly.add_level(self.state, "n1", W0)
        self.assertIs(add_world_boss(self.state, "boss", W0), True)
        self.assertEqual(self.state["levels"], ["n1", "boss"])
        self.assertEqual(self.state["active_weeks"], 1)

    def test_rec03_same_boss_twice_in_a_week_counts_once(self):
        add_world_boss(self.state, "boss", W0)
        self.assertIs(add_world_boss(self.state, "boss", W0 + timedelta(days=3)), False)
        self.assertEqual(self.state["levels"], ["boss"])
        self.assertEqual(self.state["active_weeks"], 1)
        self.assertIs(self.state["boss_week"], True)

    def test_rec03_id_that_already_counted_returns_false_and_still_sets_boss_week(self):
        weekly.add_level(self.state, "boss", W0)
        self.assertIs(add_world_boss(self.state, "boss", W0), False)
        self.assertEqual(self.state["levels"], ["boss"])
        self.assertIs(self.state["boss_week"], True)

    def test_rec03_rolls_before_adding(self):
        fill(self.state, 0, 5)
        self.assertIs(add_world_boss(self.state, "boss", monday(1)), True)
        # A semana 0 fechou antes de o boss contar: 5 níveis, sem boss, não cumprida.
        self.assertEqual(self.state["history"], [closed(0, 5, "missed")])
        self.assertEqual(self.state["current"], monday(1).isoformat())
        self.assertEqual(self.state["levels"], ["boss"])
        self.assertIs(self.state["boss_week"], True)
        self.assertEqual(self.state["active_weeks"], 2)

    def test_rec03_add_level_does_not_set_boss_week(self):
        fill(self.state, 0, 7)
        self.assertIs(self.state.get("boss_week"), False)

    def test_rec03_boss_counts_while_paused(self):
        weekly.set_paused(self.state, True, W0)
        self.assertIs(add_world_boss(self.state, "boss", W0), True)
        self.assertIs(self.state["boss_week"], True)


class TestCloseBossWeekV4(unittest.TestCase):
    """Entregar um boss de mundo vale o objetivo inteiro da semana e o alvo de reparação."""

    def test_rec03_week_with_only_a_world_boss_is_met(self):
        state = weekly.new_weekly(W0)
        add_world_boss(state, "boss", W0)
        added = weekly.roll(state, monday(1))
        self.assertEqual(added, [closed(0, 1, "met")])
        self.assertEqual(state["history"], [closed(0, 1, "met")])
        self.assertEqual(state["streak"], 1)
        self.assertEqual(state["since_freeze"], 1)

    def test_rec03_levels_done_is_still_the_number_of_levels(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 3)
        add_world_boss(state, "boss", W0)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 4, "met")])

    def test_rec03_boss_week_goes_back_to_false_when_the_week_closes(self):
        state = weekly.new_weekly(W0)
        add_world_boss(state, "boss", W0)
        weekly.roll(state, monday(1))
        self.assertIs(state["boss_week"], False)
        self.assertEqual(state["levels"], [])

    def test_rec03_boss_week_does_not_carry_into_the_next_week(self):
        state = weekly.new_weekly(W0)
        add_world_boss(state, "boss", W0)
        weekly.roll(state, monday(2))
        self.assertEqual(state["history"], [closed(0, 1, "met"), closed(1, 0, "missed")])
        self.assertEqual(state["streak"], 1)
        self.assertIs(state["repair"], True)

    def test_rec03_same_week_without_the_boss_is_missed(self):
        # Controlo: 1 nível normal com objetivo 6 não cumpre a semana.
        state = weekly.new_weekly(W0)
        weekly.add_level(state, "n1", W0)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 1, "missed")])
        self.assertEqual(state["streak"], 0)

    def test_rec03_boss_week_extends_an_existing_streak(self):
        state = play_weeks([6, 6])
        add_world_boss(state, "boss", monday(2))
        weekly.roll(state, monday(3))
        self.assertEqual(statuses(state), ["met", "met", "met"])
        self.assertEqual(state["streak"], 3)

    def test_rec03_boss_week_counts_towards_the_next_freeze(self):
        state = play_weeks([6, 6, 6])
        add_world_boss(state, "boss", monday(3))
        weekly.roll(state, monday(4))
        self.assertEqual(state["freezes"], 1)
        self.assertEqual(state["since_freeze"], 0)
        self.assertEqual(state["streak"], 4)

    def test_rec03_boss_week_does_not_spend_a_freeze(self):
        state = play_weeks([6, 6, 6, 6])
        add_world_boss(state, "boss", monday(4))
        weekly.roll(state, monday(5))
        self.assertEqual(statuses(state)[-1], "met")
        self.assertEqual(state["freezes"], 1)

    def test_rec03_boss_week_repairs_the_most_recent_missed_week(self):
        state = play_weeks([6, 0])
        self.assertIs(state["repair"], True)
        add_world_boss(state, "boss", monday(2))
        weekly.roll(state, monday(3))
        self.assertEqual(state["history"], [closed(0, 6, "met"), closed(1, 0, "repaired"), closed(2, 1, "met")])
        self.assertEqual(state["streak"], 2)
        self.assertIs(state["repair"], False)

    def test_rec03_boss_week_with_the_plain_goal_also_repairs(self):
        # 6 níveis não chegam ao alvo de reparação (8), mas com o boss a semana repara.
        state = play_weeks([6, 0])
        fill(state, 2, 5)
        add_world_boss(state, "boss", monday(2))
        weekly.roll(state, monday(3))
        self.assertEqual(statuses(state), ["met", "repaired", "met"])
        self.assertEqual(state["streak"], 2)

    def test_rec03_boss_week_repairs_only_the_latest_of_two_missed_weeks(self):
        state = play_weeks([0, 0])
        add_world_boss(state, "boss", monday(2))
        weekly.roll(state, monday(3))
        self.assertEqual(statuses(state), ["missed", "repaired", "met"])
        self.assertEqual(state["streak"], 1)

    def test_rec03_paused_boss_week_is_met_not_paused(self):
        state = weekly.new_weekly(W0)
        weekly.set_paused(state, True, W0)
        add_world_boss(state, "boss", W0)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 1, "met")])
        self.assertEqual(state["streak"], 1)


class TestSetIdleV4(unittest.TestCase):
    """`idle`: não há nenhum nível por concluir, por isso a semana fica em pausa sozinha."""

    def test_rec03_turning_on_stores_the_flag_and_marks_the_week(self):
        state = weekly.new_weekly(W0)
        self.assertEqual(set_idle(state, True, W0), [])
        self.assertIs(state["idle"], True)
        self.assertIs(state["pause_mark"], True)

    def test_rec03_turning_on_does_not_turn_on_the_manual_pause(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        self.assertIs(state["paused"], False)

    def test_rec03_turning_off_when_never_idle_leaves_no_mark(self):
        state = weekly.new_weekly(W0)
        self.assertEqual(set_idle(state, False, W0), [])
        self.assertIs(state["idle"], False)
        self.assertIs(state["pause_mark"], False)

    def test_rec03_the_flag_is_stored_as_a_bool(self):
        for value, expected in ((1, True), (0, False), ("sim", True), (None, False)):
            with self.subTest(value=value):
                state = weekly.new_weekly(W0)
                set_idle(state, value, W0)
                self.assertIs(state["idle"], expected)

    def test_rec03_rolls_first_with_the_old_value_and_returns_what_closed(self):
        state = weekly.new_weekly(W0)
        added = set_idle(state, True, monday(1))
        # A semana 0 fechou ainda sem idle: 0 níveis, não cumprida.
        self.assertEqual(added, [closed(0, 0, "missed")])
        self.assertEqual(state["history"], [closed(0, 0, "missed")])
        self.assertEqual(state["current"], monday(1).isoformat())
        self.assertIs(state["idle"], True)
        self.assertIs(state["pause_mark"], True)
        self.assertIs(state["repair"], True)

    def test_rec03_returns_every_week_the_roll_closed(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 6)
        added = set_idle(state, True, monday(3))
        self.assertEqual(added, [closed(0, 6, "met"), closed(1, 0, "missed"), closed(2, 0, "missed")])

    def test_rec03_returns_an_empty_list_when_nothing_closed(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        self.assertEqual(set_idle(state, True, W0 + timedelta(days=6)), [])
        self.assertEqual(state["history"], [])

    def test_rec03_idle_week_under_the_goal_closes_as_paused(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        added = weekly.roll(state, monday(1))
        self.assertEqual(added, [closed(0, 0, "paused")])

    def test_rec03_several_idle_weeks_in_one_roll_are_all_paused(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        added = weekly.roll(state, monday(4))
        self.assertEqual(added, [closed(week, 0, "paused") for week in range(4)])
        self.assertIs(state["pause_mark"], True)
        self.assertIs(state["idle"], True)

    def test_rec03_idle_weeks_leave_streak_freezes_and_repair_untouched(self):
        state = play_weeks([6, 6, 6, 6])
        set_idle(state, True, monday(4))
        weekly.roll(state, monday(7))
        self.assertEqual(statuses(state)[4:], ["paused", "paused", "paused"])
        self.assertEqual(state["streak"], 4)
        self.assertEqual(state["freezes"], 1)
        self.assertEqual(state["since_freeze"], 0)
        self.assertIs(state["repair"], False)

    def test_rec03_idle_weeks_keep_a_pending_repair(self):
        state = play_weeks([6, 0])
        set_idle(state, True, monday(2))
        weekly.roll(state, monday(4))
        self.assertEqual(statuses(state), ["met", "missed", "paused", "paused"])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 1)

    def test_rec03_idle_week_with_some_levels_under_the_goal_is_paused(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 2)
        set_idle(state, True, W0)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 2, "paused")])

    def test_rec03_idle_week_that_meets_the_goal_is_met(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        fill(state, 0, 6)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 6, "met")])
        self.assertEqual(state["streak"], 1)

    def test_rec03_turning_off_keeps_the_mark_of_the_open_week(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        set_idle(state, False, W0 + timedelta(days=2))
        self.assertIs(state["idle"], False)
        self.assertIs(state["pause_mark"], True)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 0, "paused")])

    def test_rec03_week_after_idle_ended_is_judged_normally(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        set_idle(state, False, W0)
        weekly.roll(state, monday(2))
        self.assertEqual(state["history"], [closed(0, 0, "paused"), closed(1, 0, "missed")])
        self.assertIs(state["pause_mark"], False)

    def test_rec03_turning_off_later_closes_the_idle_weeks_as_paused(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        added = set_idle(state, False, monday(2))
        self.assertEqual(added, [closed(0, 0, "paused"), closed(1, 0, "paused")])
        self.assertIs(state["idle"], False)
        # A semana aberta começou ainda com idle ligado: fica marcada.
        self.assertIs(state["pause_mark"], True)

    def test_rec03_mark_of_a_new_week_is_paused_or_idle(self):
        for paused, idle, expected in ((False, False, False), (True, False, True),
                                       (False, True, True), (True, True, True)):
            with self.subTest(paused=paused, idle=idle):
                state = weekly.new_weekly(W0)
                weekly.set_paused(state, paused, W0)
                set_idle(state, idle, W0)
                weekly.roll(state, monday(1))
                self.assertIs(state["pause_mark"], expected)

    def test_rec03_level_counts_while_idle(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        self.assertIs(weekly.add_level(state, "n1", W0), True)
        self.assertEqual(state["active_weeks"], 1)


class TestStatusV4(unittest.TestCase):
    KEYS = {"week", "done", "goal", "met", "repair_target", "paused", "freezes", "streak",
            "active_weeks", "boss_week", "idle"}

    def test_rec03_status_has_exactly_the_specified_keys(self):
        self.assertEqual(set(weekly.status(weekly.new_weekly(W0))), self.KEYS)

    def test_rec03_status_reports_boss_week(self):
        state = weekly.new_weekly(W0)
        self.assertIs(weekly.status(state).get("boss_week"), False)
        add_world_boss(state, "boss", W0)
        self.assertIs(weekly.status(state).get("boss_week"), True)

    def test_rec03_status_reports_idle(self):
        state = weekly.new_weekly(W0)
        self.assertIs(weekly.status(state).get("idle"), False)
        set_idle(state, True, W0)
        self.assertIs(weekly.status(state).get("idle"), True)

    def test_rec03_met_is_true_with_a_world_boss_under_the_goal(self):
        state = weekly.new_weekly(W0)
        add_world_boss(state, "boss", W0)
        status = weekly.status(state)
        self.assertEqual(status["done"], 1)
        self.assertEqual(status["goal"], 6)
        self.assertIs(status["met"], True)

    def test_rec03_met_is_false_under_the_goal_without_a_world_boss(self):
        state = weekly.new_weekly(W0)
        fill(state, 0, 5)
        self.assertIs(weekly.status(state)["met"], False)

    def test_rec03_idle_alone_does_not_make_the_week_met(self):
        state = weekly.new_weekly(W0)
        set_idle(state, True, W0)
        self.assertIs(weekly.status(state)["met"], False)

    def test_rec03_repair_target_with_repair_on_and_a_streak(self):
        state = play_weeks([6, 6, 0])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 2)
        self.assertEqual(weekly.status(state)["repair_target"], 8)

    def test_rec03_repair_target_follows_the_goal(self):
        state = play_weeks([6, 0])
        weekly.set_goal(state, 21)
        self.assertEqual(weekly.status(state)["repair_target"], 23)
        weekly.set_goal(state, 1)
        self.assertEqual(weekly.status(state)["repair_target"], 3)

    def test_rec03_no_repair_target_with_zero_streak(self):
        # Com 0 semanas seguidas não há nada a salvar.
        state = play_weeks([0])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 0)
        self.assertIsNone(weekly.status(state)["repair_target"])

    def test_rec03_no_repair_target_after_two_missed_weeks(self):
        state = play_weeks([6, 0, 0])
        self.assertIs(state["repair"], True)
        self.assertEqual(state["streak"], 0)
        self.assertIsNone(weekly.status(state)["repair_target"])

    def test_rec03_no_repair_target_with_a_streak_and_repair_off(self):
        state = play_weeks([6, 6])
        self.assertIs(state["repair"], False)
        self.assertIsNone(weekly.status(state)["repair_target"])

    def test_rec03_zero_streak_with_repair_on_can_still_be_repaired_by_roll(self):
        # O `roll` não muda por causa da regra do status.
        state = play_weeks([0])
        fill(state, 1, 8)
        weekly.roll(state, monday(2))
        self.assertEqual(statuses(state), ["repaired", "met"])
        self.assertEqual(state["streak"], 1)

    def test_rec03_status_does_not_change_a_state_with_the_new_flags(self):
        state = play_weeks([6, 0])
        add_world_boss(state, "boss", monday(2))
        set_idle(state, True, monday(2))
        before = copy.deepcopy(state)
        weekly.status(state)
        self.assertEqual(state, before)


class TestRollRepairWithoutMissedEntryV4(unittest.TestCase):
    """`repair` ligado sem nenhuma entrada "missed" em `history` (ficheiro editado à mão)."""

    def hand_edited(self, streak: int, history: list | None = None, freezes: int = 0) -> dict:
        state = weekly.new_weekly(W0)
        state.update({"repair": True, "streak": streak, "freezes": freezes, "history": history or []})
        return state

    def test_rec03_goal_plus_two_with_an_empty_history_does_not_raise(self):
        state = self.hand_edited(streak=3)
        fill(state, 0, 8)
        added = weekly.roll(state, monday(1))
        self.assertEqual(added, [closed(0, 8, "met")])
        self.assertEqual(state["history"], [closed(0, 8, "met")])
        self.assertEqual(state["streak"], 4)
        self.assertIs(state["repair"], False)

    def test_rec03_history_without_a_missed_entry_is_left_as_it_is(self):
        earlier = [closed(-3, 6, "met"), closed(-2, 0, "paused"), closed(-1, 0, "frozen")]
        state = self.hand_edited(streak=2, history=copy.deepcopy(earlier))
        fill(state, 0, 9)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], earlier + [closed(0, 9, "met")])
        self.assertEqual(state["streak"], 3)
        self.assertIs(state["repair"], False)

    def test_rec03_world_boss_with_nothing_to_repair_does_not_raise(self):
        state = self.hand_edited(streak=2)
        add_world_boss(state, "boss", W0)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 1, "met")])
        self.assertEqual(state["streak"], 3)
        self.assertIs(state["repair"], False)

    def test_rec03_plain_goal_still_restarts_the_streak(self):
        state = self.hand_edited(streak=3)
        fill(state, 0, 6)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 6, "met")])
        self.assertEqual(state["streak"], 1)
        self.assertIs(state["repair"], False)

    def test_rec03_week_under_the_goal_is_missed_again(self):
        state = self.hand_edited(streak=3)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 0, "missed")])
        self.assertEqual(state["streak"], 0)
        self.assertIs(state["repair"], True)

    def test_rec03_week_under_the_goal_with_a_freeze_is_frozen(self):
        state = self.hand_edited(streak=3, freezes=1)
        weekly.roll(state, monday(1))
        self.assertEqual(state["history"], [closed(0, 0, "frozen")])
        self.assertEqual(state["streak"], 0)
        self.assertEqual(state["freezes"], 0)
        self.assertIs(state["repair"], False)


if __name__ == "__main__":
    unittest.main()
