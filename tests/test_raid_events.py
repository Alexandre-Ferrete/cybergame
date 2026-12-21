"""Testes dos eventos e do resumo do raid em cyberjogo.events (especificação da fase 2, V8.7).

`summarise_raids` e `format_raid_summary` são testadas com listas de eventos escritas
à mão e instantes explícitos. O módulo é importado dentro dos testes.
"""

import re
import unittest
from datetime import datetime, timedelta

BASE = datetime(2026, 12, 20, 10, 0, 0)
EM_DASH = "—"
RAID = "exemplo"

OLD_KINDS = ("app_start", "level_start", "screen", "decision", "level_end", "level_leave", "survey")
OLD_FIELDS = ("format", "resumed", "name", "index", "type", "correct", "scored", "skipped",
              "option", "passed", "score", "first_try", "total", "question", "value")
RAID_KINDS = ("raid_start", "raid_draft", "raid_action", "raid_turn", "raid_end", "raid_leave")
RAID_FIELDS = ("profile", "control", "action", "turn", "ap", "attacker", "outcome", "damage", "debt")
MOVES = ("advanced", "delayed", "blocked")      # V8.2: os valores de `attacker` em `raid_turn`
ROW_KEYS = {"raid", "profile", "controls", "turns", "actions", "total_seconds", "actions_per_minute",
            "outcome", "damage", "debt", "seconds_to_replay", "replay_within_30s", "survey"}


def events():
    from cyberjogo import events as module

    return module


# --- construtores de eventos -------------------------------------------------------

def ts(seconds: float) -> str:
    return (BASE + timedelta(seconds=seconds)).isoformat(timespec="milliseconds")


def ev(seconds: float, kind: str, level=None, **fields) -> dict:
    return {"ts": ts(seconds), "kind": kind, "level": level, **fields}


def app_start(seconds):
    return ev(seconds, "app_start")


def level_start(seconds, level="t1"):
    return ev(seconds, "level_start", level, format="case", resumed=False)


def r_start(seconds, profile="a", raid=RAID):
    return ev(seconds, "raid_start", raid, profile=profile)


def r_draft(seconds, control, index, raid=RAID):
    return ev(seconds, "raid_draft", raid, control=control, index=index)


def r_action(seconds, turn=1, action="ver_wifi", kind="investigate", ap=1, raid=RAID):
    return ev(seconds, "raid_action", raid, turn=turn, action=action, type=kind, ap=ap)


def r_turn(seconds, turn=1, attacker="advanced", ap=0, raid=RAID):
    return ev(seconds, "raid_turn", raid, turn=turn, attacker=attacker, ap=ap)


def r_end(seconds, profile="a", outcome="contido", damage=0, debt=0, raid=RAID):
    return ev(seconds, "raid_end", raid, profile=profile, outcome=outcome, damage=damage, debt=debt)


def r_leave(seconds, raid=RAID):
    return ev(seconds, "raid_leave", raid)


def survey(seconds, question, value, level=RAID):
    return ev(seconds, "survey", level, question=question, value=value)


def summarise_raids(log):
    return events().summarise_raids(log)


def only_row(log) -> dict:
    rows = summarise_raids(log)
    assert len(rows) == 1, rows
    return rows[0]


# =============================================================================
# Constantes e make_event
# =============================================================================

class TestRaidConstantsV87(unittest.TestCase):
    def test_v8_kinds_are_unchanged(self):
        self.assertEqual(events().KINDS, OLD_KINDS)

    def test_v8_fields_are_unchanged(self):
        self.assertEqual(events().FIELDS, OLD_FIELDS)

    def test_v8_raid_kinds(self):
        self.assertEqual(events().RAID_KINDS, RAID_KINDS)

    def test_v8_raid_fields(self):
        self.assertEqual(events().RAID_FIELDS, RAID_FIELDS)


class TestMakeRaidEventV87(unittest.TestCase):
    def test_v8_every_raid_kind_is_accepted(self):
        for kind in RAID_KINDS:
            with self.subTest(kind=kind):
                event = events().make_event(BASE, kind, RAID)
                self.assertEqual(event, {"ts": "2026-12-20T10:00:00.000", "kind": kind, "level": RAID})

    def test_v8_every_raid_field_is_accepted(self):
        for name in RAID_FIELDS:
            with self.subTest(field=name):
                event = events().make_event(BASE, "raid_action", RAID, **{name: "valor_1"})
                self.assertEqual(event[name], "valor_1")

    def test_v8_raid_action_event_has_exactly_the_given_fields(self):
        event = events().make_event(BASE, "raid_action", RAID, turn=2, action="ver_wifi", type="investigate", ap=1)
        self.assertEqual(event, {"ts": "2026-12-20T10:00:00.000", "kind": "raid_action", "level": RAID,
                                 "turn": 2, "action": "ver_wifi", "type": "investigate", "ap": 1})

    def test_v8_raid_end_event_with_numbers(self):
        event = events().make_event(BASE, "raid_end", RAID, profile="a", outcome="contido_com_perdas",
                                    damage=3, debt=2)
        self.assertEqual(event["outcome"], "contido_com_perdas")
        self.assertEqual((event["damage"], event["debt"]), (3, 2))

    def test_v8_old_kinds_and_fields_are_still_accepted(self):
        event = events().make_event(BASE, "survey", RAID, question="continuar", value=4)
        self.assertEqual(event["kind"], "survey")
        self.assertEqual(event["value"], 4)

    def test_v8_unknown_kind_is_rejected(self):
        for kind in ("raid_pause", "raid", "RAID_START", ""):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, kind, RAID)

    def test_v8_unknown_field_is_rejected(self):
        for name in ("player", "label", "evidence", "controls"):
            with self.subTest(field=name):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, "raid_action", RAID, **{name: 1})

    def test_v8_free_text_values_are_rejected(self):
        bad_values = ("Ver clientes WiFi", "ver wifi", "VerWifi", "a" * 21, "", "ver-wifi", "ação")
        for value in bad_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, "raid_action", RAID, action=value)

    def test_v8_raid_turn_accepts_every_move_as_attacker(self):
        for move in MOVES:
            with self.subTest(move=move):
                event = events().make_event(BASE, "raid_turn", RAID, turn=3, attacker=move, ap=1)
                self.assertEqual(event, {"ts": "2026-12-20T10:00:00.000", "kind": "raid_turn", "level": RAID,
                                         "turn": 3, "attacker": move, "ap": 1})

    def test_v8_twenty_character_id_is_accepted(self):
        value = "a" * 20
        self.assertEqual(events().make_event(BASE, "raid_draft", RAID, control=value)["control"], value)


# =============================================================================
# summarise_raids: tentativas, troço jogado e contagens
# =============================================================================

def full_attempt(offset: float = 0.0) -> list:
    """Uma tentativa completa: start, draft, 3 ações, 2 turnos, fim e duas respostas."""
    o = offset
    return [
        r_start(o + 1, profile="a"),
        r_draft(o + 5, "c_log", 0),
        r_draft(o + 5, "c_inv", 1),
        r_action(o + 10, turn=1, action="ver_wifi", ap=1),
        r_action(o + 20, turn=1, action="ver_pc", ap=0),
        r_turn(o + 25, turn=1, attacker="advanced", ap=0),
        r_action(o + 40, turn=2, action="mudar_wifi", kind="contain", ap=0),
        r_turn(o + 50, turn=2, attacker="blocked", ap=0),
        r_end(o + 61, profile="a", outcome="contido_com_perdas", damage=2, debt=1),
        survey(o + 70, "continuar", 4),
        survey(o + 75, "esforco", 2),
    ]


class TestSummariseRaidsRowV87(unittest.TestCase):
    def setUp(self):
        self.row = only_row([app_start(0)] + full_attempt())

    def test_v8_row_has_the_specified_keys(self):
        self.assertTrue(ROW_KEYS <= set(self.row), set(self.row))

    def test_v8_raid_and_profile(self):
        self.assertEqual((self.row["raid"], self.row["profile"]), (RAID, "a"))

    def test_v8_controls_in_draft_order(self):
        self.assertEqual(list(self.row["controls"]), ["c_log", "c_inv"])

    def test_v8_early_finish_counts_only_the_played_turns(self):
        # V8.3: o raid pode acabar antes do último turno; contam-se os raid_turn que houve.
        log = [
            r_start(0, profile="b"),
            r_draft(1, "c_log", 0),
            r_draft(1, "c_inv", 1),
            r_action(5, turn=1, action="desligar_pc", kind="contain", ap=1),
            r_turn(9, turn=1, attacker="blocked", ap=1),
            r_end(10, profile="b", outcome="contido", damage=1, debt=0),
        ]
        row = only_row(log)
        self.assertEqual((row["turns"], row["actions"]), (1, 1))
        self.assertEqual((row["outcome"], row["damage"], row["debt"]), ("contido", 1, 0))

    def test_v8_turns_and_actions_are_counted(self):
        self.assertEqual((self.row["turns"], self.row["actions"]), (2, 3))

    def test_v8_total_seconds_is_the_played_span(self):
        self.assertEqual(self.row["total_seconds"], 60.0)

    def test_v8_actions_per_minute(self):
        self.assertEqual(self.row["actions_per_minute"], 3.0)

    def test_v8_outcome_damage_and_debt_come_from_raid_end(self):
        self.assertEqual((self.row["outcome"], self.row["damage"], self.row["debt"]),
                         ("contido_com_perdas", 2, 1))

    def test_v8_survey_answers(self):
        self.assertEqual(self.row["survey"], {"continuar": 4, "esforco": 2})

    def test_v8_no_later_start_means_no_replay(self):
        self.assertIsNone(self.row["seconds_to_replay"])
        self.assertIs(self.row["replay_within_30s"], False)


class TestSummariseRaidsAttemptsV87(unittest.TestCase):
    def test_v8_empty_log_gives_no_rows(self):
        self.assertEqual(summarise_raids([]), [])

    def test_v8_log_without_raid_events_gives_no_rows(self):
        log = [app_start(0), level_start(1), ev(5, "level_leave", "t1")]
        self.assertEqual(summarise_raids(log), [])

    def test_v8_raid_events_without_raid_start_give_no_rows(self):
        self.assertEqual(summarise_raids([r_action(1), r_turn(2), r_end(3)]), [])

    def test_v8_lone_raid_start_is_one_attempt_with_zero_time(self):
        row = only_row([r_start(0, profile="b")])
        self.assertEqual(row["profile"], "b")
        self.assertEqual(list(row["controls"]), [])
        self.assertEqual((row["turns"], row["actions"]), (0, 0))
        self.assertEqual(row["total_seconds"], 0.0)
        self.assertIsNone(row["actions_per_minute"])
        self.assertIsNone(row["outcome"])
        self.assertIsNone(row["damage"])
        self.assertIsNone(row["debt"])
        self.assertIsNone(row["seconds_to_replay"])
        self.assertIsNone(row["replay_within_30s"])
        self.assertEqual(row["survey"], {})

    def test_v8_next_raid_start_begins_a_new_attempt(self):
        log = [r_start(0, profile="a"), r_action(10), r_start(20, profile="b"), r_action(25), r_action(30)]
        rows = summarise_raids(log)
        self.assertEqual([row["profile"] for row in rows], ["a", "b"])
        self.assertEqual([row["actions"] for row in rows], [1, 2])

    def test_v8_rows_follow_log_order(self):
        log = [r_start(0, profile="b"), r_leave(5), r_start(10, profile="a", raid="outro"), r_leave(12, raid="outro"),
               r_start(20, profile="a")]
        rows = summarise_raids(log)
        self.assertEqual([(row["raid"], row["profile"]) for row in rows], [(RAID, "b"), ("outro", "a"), (RAID, "a")])

    def test_v8_level_start_ends_the_attempt(self):
        log = [r_start(0), r_action(10), level_start(20), r_action(30), r_turn(40)]
        row = only_row(log)
        self.assertEqual((row["actions"], row["turns"]), (1, 0))
        self.assertEqual(row["total_seconds"], 10.0)

    def test_v8_app_start_ends_the_attempt(self):
        log = [r_start(0), r_action(10), app_start(20), r_action(30), r_end(40)]
        row = only_row(log)
        self.assertEqual(row["actions"], 1)
        self.assertIsNone(row["outcome"])
        self.assertEqual(row["total_seconds"], 10.0)

    def test_v8_events_of_another_level_are_not_joined(self):
        # Só ver_wifi (400 s depois) é desta tentativa: um intervalo, limitado a 300.
        log = [r_start(0), r_action(100, raid="outro"), r_action(400)]
        row = only_row(log)
        self.assertEqual(row["actions"], 1)
        self.assertEqual(row["total_seconds"], 300.0)

    def test_v8_level_events_inside_an_attempt_are_not_joined_and_do_not_end_it(self):
        log = [r_start(0), ev(100, "decision", RAID, index=0, type="choice", scored=True, correct=True,
                                skipped=False), ev(150, "screen", None, name="card", index=0), r_action(400)]
        row = only_row(log)
        self.assertEqual(row["actions"], 1)
        self.assertEqual(row["total_seconds"], 300.0)

    def test_v8_played_span_ends_at_raid_end(self):
        log = [r_start(0), r_action(10), r_end(20), survey(200, "continuar", 3)]
        row = only_row(log)
        self.assertEqual(row["total_seconds"], 20.0)
        self.assertEqual(row["survey"], {"continuar": 3})

    def test_v8_played_span_ends_at_raid_leave(self):
        log = [r_start(0), r_action(10), r_turn(15), r_leave(30), r_action(50), r_turn(60)]
        row = only_row(log)
        self.assertEqual((row["actions"], row["turns"]), (1, 1))
        self.assertEqual(row["total_seconds"], 30.0)
        self.assertIsNone(row["outcome"])

    def test_v8_played_span_without_end_goes_to_the_last_event_of_the_attempt(self):
        log = [r_start(0), r_action(10), r_action(25), level_start(40)]
        row = only_row(log)
        self.assertEqual(row["total_seconds"], 25.0)
        self.assertEqual(row["actions"], 2)

    def test_v8_only_the_first_raid_end_closes_the_played_span(self):
        log = [r_start(0), r_end(10, outcome="contido"), r_action(20), r_end(30, outcome="comprometido")]
        row = only_row(log)
        self.assertEqual(row["actions"], 0)
        self.assertEqual(row["total_seconds"], 10.0)

    def test_v8_gaps_are_capped_at_idle_cap_seconds(self):
        log = [r_start(0), r_action(400), r_end(410)]
        self.assertEqual(only_row(log)["total_seconds"], 310.0)

    def test_v8_gap_of_exactly_idle_cap_counts_whole(self):
        log = [r_start(0), r_action(300), r_end(301)]
        self.assertEqual(only_row(log)["total_seconds"], 301.0)

    def test_v8_negative_gaps_count_zero(self):
        log = [r_start(100), r_action(50), r_end(70)]
        self.assertEqual(only_row(log)["total_seconds"], 20.0)

    def test_v8_actions_per_minute_is_none_with_zero_time(self):
        row = only_row([r_start(0), r_action(0), r_leave(0)])
        self.assertEqual(row["actions"], 1)
        self.assertEqual(row["total_seconds"], 0.0)
        self.assertIsNone(row["actions_per_minute"])

    def test_v8_actions_per_minute_is_rounded_to_two_places(self):
        log = [r_start(0), r_action(10), r_action(20), r_action(30), r_end(70)]
        self.assertEqual(only_row(log)["actions_per_minute"], 2.57)

    def test_v8_zero_actions_with_time_give_zero_per_minute(self):
        self.assertEqual(only_row([r_start(0), r_leave(30)])["actions_per_minute"], 0.0)

    def test_v8_seconds_are_rounded_to_one_place(self):
        log = [r_start(0), r_action(10.01), r_action(20), r_end(30.02)]
        row = only_row(log)
        self.assertEqual(row["total_seconds"], 30.0)
        self.assertEqual(row["actions_per_minute"], 4.0)

    def test_v8_outcome_without_raid_end_is_none(self):
        row = only_row([r_start(0), r_action(5), r_leave(10)])
        self.assertEqual((row["outcome"], row["damage"], row["debt"]), (None, None, None))

    def test_v8_survey_keeps_the_last_answer_to_each_question(self):
        log = [r_start(0), r_end(10), survey(11, "continuar", 2), survey(12, "aprendi", 1),
               survey(13, "continuar", 5)]
        self.assertEqual(only_row(log)["survey"], {"continuar": 5, "aprendi": 1})

    def test_v8_survey_of_another_level_is_not_joined(self):
        log = [r_start(0), r_end(10), survey(11, "continuar", 2, level="t1")]
        self.assertEqual(only_row(log)["survey"], {})


# =============================================================================
# summarise_raids: repetir logo a seguir
# =============================================================================

class TestSummariseRaidsReplayV87(unittest.TestCase):
    def first_row(self, log) -> dict:
        rows = summarise_raids(log)
        self.assertGreaterEqual(len(rows), 1)
        return rows[0]

    def test_v8_no_raid_end_gives_none_even_with_a_quick_restart(self):
        row = self.first_row([r_start(0), r_leave(5), r_start(6)])
        self.assertIsNone(row["seconds_to_replay"])
        self.assertIsNone(row["replay_within_30s"])

    def test_v8_replay_at_exactly_thirty_seconds_counts(self):
        row = self.first_row([r_start(0), r_end(100), r_start(130)])
        self.assertEqual(row["seconds_to_replay"], 30.0)
        self.assertIs(row["replay_within_30s"], True)

    def test_v8_replay_after_thirty_point_one_seconds_does_not_count(self):
        row = self.first_row([r_start(0), r_end(100), r_start(130.1)])
        self.assertEqual(row["seconds_to_replay"], 30.1)
        self.assertIs(row["replay_within_30s"], False)

    def test_v8_replay_seconds_are_rounded(self):
        row = self.first_row([r_start(0), r_end(100), r_start(112.34)])
        self.assertEqual(row["seconds_to_replay"], 12.3)

    def test_v8_level_start_first_means_no_replay(self):
        row = self.first_row([r_start(0), r_end(100), level_start(105), r_start(110)])
        self.assertIsNone(row["seconds_to_replay"])
        self.assertIs(row["replay_within_30s"], False)

    def test_v8_app_start_first_means_no_replay(self):
        row = self.first_row([r_start(0), r_end(100), app_start(105), r_start(110)])
        self.assertIsNone(row["seconds_to_replay"])
        self.assertIs(row["replay_within_30s"], False)

    def test_v8_replay_is_measured_from_the_last_survey_answer(self):
        log = [r_start(0), r_end(100), survey(110, "continuar", 4), survey(120, "aprendi", 3), r_start(145)]
        row = self.first_row(log)
        self.assertEqual(row["seconds_to_replay"], 25.0)
        self.assertIs(row["replay_within_30s"], True)

    def test_v8_replay_from_the_last_answer_can_be_too_late(self):
        log = [r_start(0), r_end(100), survey(110, "continuar", 4), r_start(145)]
        row = self.first_row(log)
        self.assertEqual(row["seconds_to_replay"], 35.0)
        self.assertIs(row["replay_within_30s"], False)

    def test_v8_other_events_before_the_next_start_are_skipped(self):
        log = [r_start(0), r_end(100), ev(103, "screen", "t1", name="card", index=0), r_start(110)]
        row = self.first_row(log)
        self.assertEqual(row["seconds_to_replay"], 10.0)
        self.assertIs(row["replay_within_30s"], True)

    def test_v8_replay_of_another_raid_also_counts(self):
        row = self.first_row([r_start(0), r_end(100), r_start(120, raid="outro")])
        self.assertEqual(row["seconds_to_replay"], 20.0)

    def test_v8_the_replay_attempt_has_its_own_row(self):
        rows = summarise_raids([r_start(0, profile="a"), r_end(100), r_start(110, profile="b")])
        self.assertEqual([row["profile"] for row in rows], ["a", "b"])
        self.assertIsNone(rows[1]["replay_within_30s"])


# =============================================================================
# summarise (níveis) não muda com eventos do raid
# =============================================================================

class TestLevelSummaryIgnoresRaidsV87(unittest.TestCase):
    def test_v8_level_summary_is_the_same_with_raid_events_interleaved(self):
        level_log = [
            app_start(0),
            level_start(1, "t1"),
            ev(5, "decision", "t1", index=0, type="choice", scored=True, correct=True, skipped=False),
            ev(30, "level_end", "t1", passed=True, score=1.0, first_try=1, total=1),
            ev(31, "screen", "t1", name="result"),
            level_start(50, "t2"),
            ev(60, "decision", "t2", index=0, type="choice", scored=True, correct=False, skipped=False),
            ev(90, "level_leave", "t2"),
        ]
        mixed = (level_log[:3] + [r_start(10), r_draft(11, "c_log", 0), r_action(12), r_turn(13)]
                 + level_log[3:5] + [r_end(40), survey(41, "continuar", 5)]
                 + level_log[5:7] + [r_leave(70)] + level_log[7:] + full_attempt(200))
        self.assertEqual(events().summarise(mixed), events().summarise(level_log))


# =============================================================================
# format_raid_summary
# =============================================================================

def row(**changes) -> dict:
    base = {
        "raid": RAID, "profile": "a", "controls": ["c_log", "c_inv"], "turns": 4, "actions": 6,
        "total_seconds": 312.5, "actions_per_minute": 1.15, "outcome": "contido_com_perdas", "damage": 2,
        "debt": 1, "seconds_to_replay": 12.0, "replay_within_30s": True,
        "survey": {"continuar": 4, "aprendi": 2},
    }
    base.update(changes)
    return base


def tokens(line: str) -> list:
    return re.findall(r"[^\s|]+", line)


class TestFormatRaidSummaryV87(unittest.TestCase):
    def body_lines(self, rows) -> list:
        text = events().format_raid_summary(rows)
        lines = [line for line in text.splitlines() if line.strip()]
        self.assertEqual(len(lines), 1 + len(rows), text)
        return lines[1:]

    def test_v8_no_rows_says_there_are_no_raids_yet(self):
        text = events().format_raid_summary([])
        self.assertIn("Ainda não há raids", text)
        self.assertNotIn(EM_DASH, text)

    def test_v8_header_and_one_line_per_row(self):
        lines = self.body_lines([row(), row(profile="b"), row(raid="outro")])
        self.assertIn("b", tokens(lines[1]))
        self.assertIn("outro", lines[2])

    def test_v8_line_has_raid_and_profile(self):
        line = self.body_lines([row(profile="vizinho")])[0]
        self.assertIn(RAID, line)
        self.assertIn("vizinho", line)

    def test_v8_controls_are_joined_with_plus(self):
        line = self.body_lines([row()])[0]
        self.assertIn("c_log+c_inv", line)

    def test_v8_outcome_is_shown_with_spaces(self):
        line = self.body_lines([row()])[0]
        self.assertIn("contido com perdas", line)
        self.assertNotIn("contido_com_perdas", line)

    def test_v8_turns_actions_and_rate_are_shown(self):
        # O formato do tempo e a vírgula ou o ponto decimal não estão fixados (V8.7).
        line = self.body_lines([row(turns=7, actions=13, damage=0, debt=0, actions_per_minute=1.19)])[0]
        self.assertIn("7", tokens(line))
        self.assertIn("13", tokens(line))
        self.assertTrue(re.search(r"(?<![\d.,])1[.,]19(?!\d)", line), line)

    def test_v8_damage_and_debt_are_shown(self):
        line = self.body_lines([row(turns=4, actions=6, damage=3, debt=5, survey={})])[0]
        self.assertIn("3", tokens(line))
        self.assertIn("5", tokens(line))

    def test_v8_replay_true_is_sim(self):
        line = self.body_lines([row(replay_within_30s=True)])[0]
        self.assertIn("sim", tokens(line))
        self.assertNotIn("não", tokens(line))

    def test_v8_replay_false_is_nao(self):
        line = self.body_lines([row(replay_within_30s=False, seconds_to_replay=None)])[0]
        self.assertIn("não", tokens(line))
        self.assertNotIn("sim", tokens(line))

    def test_v8_replay_none_is_a_dash(self):
        line = self.body_lines([row(replay_within_30s=None, seconds_to_replay=None, survey={"continuar": 4,
                                                                                            "esforco": 3,
                                                                                            "aprendi": 2})])[0]
        self.assertNotIn("sim", tokens(line))
        self.assertNotIn("não", tokens(line))
        self.assertIn("-", tokens(line))

    def test_v8_survey_answers_in_question_order_with_dash_for_missing(self):
        line = self.body_lines([row(survey={"aprendi": 2, "continuar": 4})])[0]
        self.assertEqual(tokens(line)[-3:], ["4", "-", "2"])

    def test_v8_none_values_are_dashes(self):
        line = self.body_lines([row(outcome=None, damage=None, debt=None, actions_per_minute=None,
                                    seconds_to_replay=None, replay_within_30s=None, survey={})])[0]
        self.assertNotIn("None", line)
        self.assertGreaterEqual(tokens(line).count("-"), 7, line)

    def test_v8_empty_controls_do_not_show_none(self):
        line = self.body_lines([row(controls=[])])[0]
        self.assertNotIn("None", line)

    def test_v8_no_em_dash(self):
        text = events().format_raid_summary([row(), row(outcome=None, replay_within_30s=None, survey={})])
        self.assertNotIn(EM_DASH, text)

    def test_v8_format_accepts_rows_from_summarise_raids(self):
        rows = summarise_raids([app_start(0)] + full_attempt())
        text = events().format_raid_summary(rows)
        self.assertIn("c_log+c_inv", text)
        self.assertIn("contido com perdas", text)


if __name__ == "__main__":
    unittest.main()
