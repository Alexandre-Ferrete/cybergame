"""Testes de cyberjogo.events (especificação da fase 2, V7.6).

Registo local de eventos, só de acrescentar. `summarise` é testado com listas de
eventos escritas à mão e instantes explícitos.
"""

import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

BASE = datetime(2026, 12, 20, 10, 0, 0)
EM_DASH = "—"


def events():
    from cyberjogo import events as module

    return module


def ts(seconds: float) -> str:
    return (BASE + timedelta(seconds=seconds)).isoformat(timespec="milliseconds")


def ev(seconds: float, kind: str, level=None, **fields) -> dict:
    return {"ts": ts(seconds), "kind": kind, "level": level, **fields}


def start(seconds, level, resumed=False, fmt="case"):
    return ev(seconds, "level_start", level, format=fmt, resumed=resumed)


def decision(seconds, level, index=0, correct=True):
    return ev(seconds, "decision", level, index=index, type="choice", scored=True,
              correct=correct, skipped=False)


def end(seconds, level, passed=True, score=1.0, first_try=1, total=1):
    return ev(seconds, "level_end", level, passed=passed, score=score,
              first_try=first_try, total=total)


def result(seconds, level):
    return ev(seconds, "screen", level, name="result")


def survey(seconds, level, question, value):
    return ev(seconds, "survey", level, question=question, value=value)


def row_for(rows, level_id):
    found = [row for row in rows if row["level"] == level_id]
    assert len(found) == 1, rows
    return found[0]


class TestConstants(unittest.TestCase):
    def test_v7_kinds(self):
        self.assertEqual(
            events().KINDS,
            ("app_start", "level_start", "screen", "decision", "level_end", "level_leave", "survey"),
        )

    def test_v7_fields(self):
        self.assertEqual(
            events().FIELDS,
            ("format", "resumed", "name", "index", "type", "correct", "scored", "skipped",
             "option", "passed", "score", "first_try", "total", "question", "value"),
        )

    def test_v7_survey_questions(self):
        self.assertEqual(
            events().SURVEY_QUESTIONS,
            (("continuar", "Queria continuar?"), ("esforco", "Esforço?"), ("aprendi", "Aprendi algo?")),
        )

    def test_v7_idle_cap_and_continue_seconds(self):
        self.assertEqual(events().IDLE_CAP_SECONDS, 300)
        self.assertEqual(events().CONTINUE_SECONDS, 30)


# --------------------------------------------------------------------------
# make_event
# --------------------------------------------------------------------------


class TestMakeEvent(unittest.TestCase):
    def test_v7_shape_without_fields(self):
        now = datetime(2026, 12, 20, 10, 5, 7, 123456)
        self.assertEqual(
            events().make_event(now, "app_start"),
            {"ts": "2026-12-20T10:05:07.123", "kind": "app_start", "level": None},
        )

    def test_v7_shape_with_level_and_fields(self):
        now = datetime(2026, 12, 20, 10, 5, 7)
        self.assertEqual(
            events().make_event(now, "level_start", "m01-n001", format="case", resumed=False),
            {
                "ts": "2026-12-20T10:05:07.000",
                "kind": "level_start",
                "level": "m01-n001",
                "format": "case",
                "resumed": False,
            },
        )

    def test_v7_every_kind_is_accepted(self):
        for kind in events().KINDS:
            with self.subTest(kind=kind):
                self.assertEqual(events().make_event(BASE, kind)["kind"], kind)

    def test_v7_every_field_is_accepted(self):
        for name in events().FIELDS:
            with self.subTest(field=name):
                event = events().make_event(BASE, "screen", "a", **{name: 1})
                self.assertEqual(event[name], 1)

    def test_v7_accepted_values(self):
        for value in (None, True, False, 0, -1, 7, 0.5, "a", "guess", "esforco", "a1_b2", "x" * 20, "0"):
            with self.subTest(value=value):
                event = events().make_event(BASE, "decision", "m01-n001", option=value)
                self.assertEqual(event["option"], value)

    def test_v7_unknown_kind_is_a_value_error(self):
        for kind in ("start", "", "APP_START", "level-start"):
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, kind)

    def test_v7_unknown_field_is_a_value_error(self):
        for name in ("answer", "text", "path", "ts", "Format"):
            with self.subTest(field=name):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, "decision", "a", **{name: 1})

    def test_v7_free_text_is_a_value_error(self):
        values = (
            "", "Guess", "ação", "a b", "a-b", "a.b", "abc\n", "\nabc", "ip link",
            "/home/x", "Endereço", "ÉS",
        )
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, "decision", "a", type=value)

    def test_v7_text_longer_than_twenty_is_a_value_error(self):
        with self.assertRaises(ValueError):
            events().make_event(BASE, "screen", "a", name="x" * 21)

    def test_v7_other_value_types_are_value_errors(self):
        for value in (["a"], ("a",), {"a": 1}, b"abc", object()):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    events().make_event(BASE, "screen", "a", name=value)


# --------------------------------------------------------------------------
# append e read
# --------------------------------------------------------------------------


class FileCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)
        self.path = self.root / "eventos.jsonl"


class TestAppend(FileCase):
    def test_v7_creates_the_file_with_one_json_line(self):
        event = events().make_event(BASE, "app_start")
        events().append(self.path, event)
        text = self.path.read_text(encoding="utf-8")
        self.assertEqual(text, json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n")

    def test_v7_one_line_per_event_in_order(self):
        first = events().make_event(BASE, "app_start")
        second = events().make_event(BASE, "level_start", "m01-n001", format="case", resumed=True)
        events().append(self.path, first)
        events().append(self.path, second)
        lines = self.path.read_text(encoding="utf-8").splitlines()
        self.assertEqual([json.loads(line) for line in lines], [first, second])

    def test_v7_never_rewrites_what_is_there(self):
        self.path.write_text("linha antiga que não é JSON\n", encoding="utf-8")
        event = events().make_event(BASE, "app_start")
        events().append(self.path, event)
        self.assertEqual(
            self.path.read_text(encoding="utf-8"),
            "linha antiga que não é JSON\n" + json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n",
        )

    def test_v7_writes_utf8_without_escapes(self):
        event = {"ts": ts(0), "kind": "screen", "level": "ação"}
        events().append(self.path, event)
        raw = self.path.read_bytes()
        self.assertIn("ação".encode("utf-8"), raw)
        self.assertNotIn(b"\\u", raw)

    def test_v7_keys_are_sorted(self):
        event = events().make_event(BASE, "decision", "a", type="choice", correct=True)
        events().append(self.path, event)
        line = self.path.read_text(encoding="utf-8").rstrip("\n")
        self.assertEqual(line, json.dumps(event, ensure_ascii=False, sort_keys=True))
        self.assertLess(line.index('"correct"'), line.index('"kind"'))

    def test_v7_missing_folder_raises_os_error_and_is_not_created(self):
        missing = self.root / "nao-existe" / "eventos.jsonl"
        with self.assertRaises(OSError):
            events().append(missing, events().make_event(BASE, "app_start"))
        self.assertFalse(missing.parent.exists())


class TestRead(FileCase):
    def write_lines(self, *lines: str) -> None:
        self.path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")

    def test_v7_missing_file_gives_empty_list(self):
        self.assertEqual(events().read(self.root / "nada.jsonl"), [])

    def test_v7_unreadable_path_gives_empty_list(self):
        folder = self.root / "pasta.jsonl"
        folder.mkdir()
        self.assertEqual(events().read(folder), [])

    def test_v7_reads_what_append_wrote_in_order(self):
        written = [
            events().make_event(BASE, "app_start"),
            events().make_event(BASE + timedelta(seconds=1), "level_start", "a", format="case", resumed=False),
            events().make_event(BASE + timedelta(seconds=2), "level_leave", "a"),
        ]
        for event in written:
            events().append(self.path, event)
        self.assertEqual(events().read(self.path), written)

    def test_v7_bad_lines_are_skipped(self):
        good1 = {"ts": ts(0), "kind": "app_start", "level": None}
        good2 = {"ts": ts(5), "kind": "qualquer", "level": "a"}
        self.write_lines(
            json.dumps(good1),
            "isto não é JSON",
            "",
            "[1, 2, 3]",
            '"texto"',
            json.dumps({"kind": "app_start"}),
            json.dumps({"ts": ts(1)}),
            json.dumps({"ts": "ontem", "kind": "app_start"}),
            json.dumps({"ts": 12, "kind": "app_start"}),
            json.dumps({"ts": ts(2), "kind": 3}),
            json.dumps({"ts": ts(3), "kind": None}),
            '{"ts": "' + ts(4) + '", "kind": ',
            json.dumps(good2),
        )
        self.assertEqual(events().read(self.path), [good1, good2])

    def test_v7_empty_file_gives_empty_list(self):
        self.path.write_text("", encoding="utf-8")
        self.assertEqual(events().read(self.path), [])


class TestReadRobustnessV717(FileCase):
    """V7.17: `read` nunca levanta exceção por causa do conteúdo do ficheiro.

    Cada linha má fica entre duas linhas boas, que têm de continuar a ser lidas, pela
    ordem do ficheiro.
    """

    GOOD_BEFORE = {"ts": ts(0), "kind": "app_start", "level": None}
    GOOD_AFTER = {"ts": ts(9), "kind": "level_leave", "level": "a"}

    def assert_skipped_between_good_lines(self, bad_line: str) -> None:
        self.path.write_text(
            json.dumps(self.GOOD_BEFORE) + "\n" + bad_line + "\n" + json.dumps(self.GOOD_AFTER) + "\n",
            encoding="utf-8",
        )
        self.assertEqual(events().read(self.path), [self.GOOD_BEFORE, self.GOOD_AFTER])

    def test_v7_17_deeply_nested_line_is_skipped(self):
        # 200 000 "[" seguidos fazem json.loads levantar RecursionError.
        self.assert_skipped_between_good_lines("[" * 200_000)

    def test_v7_17_line_that_is_not_json_is_skipped(self):
        self.assert_skipped_between_good_lines("{isto não é JSON")

    def test_v7_17_json_that_is_not_an_object_is_skipped(self):
        for line in ("[1, 2]", '"texto"', "42", "null", "true"):
            with self.subTest(line=line):
                self.assert_skipped_between_good_lines(line)

    def test_v7_17_ts_rejected_by_fromisoformat_is_skipped(self):
        for value in ("2026-13-45T99:99:99", "amanhã", "", "2026/12/20 10:00"):
            with self.subTest(ts=value):
                self.assert_skipped_between_good_lines(json.dumps({"ts": value, "kind": "app_start", "level": None}))

    def test_v7_17_ts_that_is_not_text_is_skipped(self):
        for value in (12, None, ["2026-12-20T10:00:00"], {"d": 1}):
            with self.subTest(ts=value):
                self.assert_skipped_between_good_lines(json.dumps({"ts": value, "kind": "app_start", "level": None}))

    def test_v7_17_ts_with_a_timezone_offset_is_skipped(self):
        for value in ("2026-01-01T10:00:00+00:00", "2026-01-01T10:00:00.000+01:00", "2026-01-01T10:00:00-05:30"):
            with self.subTest(ts=value):
                self.assert_skipped_between_good_lines(json.dumps({"ts": value, "kind": "app_start", "level": None}))

    def test_v7_17_kind_that_is_not_text_is_skipped(self):
        for value in (3, None, True, ["app_start"], {"k": "app_start"}):
            with self.subTest(kind=value):
                self.assert_skipped_between_good_lines(json.dumps({"ts": ts(1), "kind": value, "level": None}))

    def test_v7_17_level_that_is_not_none_or_text_is_skipped(self):
        for value in (["a"], 5, 1.5, {"id": "a"}, True):
            with self.subTest(level=value):
                self.assert_skipped_between_good_lines(json.dumps({"ts": ts(1), "kind": "app_start", "level": value}))

    def test_v7_17_level_that_is_text_or_null_is_kept(self):
        kept = [
            {"ts": ts(1), "kind": "level_start", "level": "m01-n001", "format": "case", "resumed": False},
            {"ts": ts(2), "kind": "app_start", "level": None},
        ]
        self.path.write_text("".join(json.dumps(event) + "\n" for event in kept), encoding="utf-8")
        self.assertEqual(events().read(self.path), kept)

    def test_v7_17_naive_ts_with_and_without_milliseconds_is_kept(self):
        kept = [
            {"ts": "2026-01-01T10:00:00", "kind": "app_start", "level": None},
            {"ts": "2026-01-01T10:00:01.250", "kind": "app_start", "level": None},
        ]
        self.path.write_text("".join(json.dumps(event) + "\n" for event in kept), encoding="utf-8")
        self.assertEqual(events().read(self.path), kept)

    def test_v7_17_line_without_level_is_kept_as_level_none(self):
        line = {"ts": ts(1), "kind": "app_start"}
        self.path.write_text(
            json.dumps(self.GOOD_BEFORE) + "\n" + json.dumps(line) + "\n" + json.dumps(self.GOOD_AFTER) + "\n",
            encoding="utf-8",
        )
        found = events().read(self.path)
        self.assertEqual(len(found), 3, found)
        self.assertEqual(found[0], self.GOOD_BEFORE)
        self.assertEqual(found[2], self.GOOD_AFTER)
        self.assertEqual(found[1]["ts"], line["ts"])
        self.assertEqual(found[1]["kind"], "app_start")
        self.assertIsNone(found[1].get("level"))

    def test_v7_17_line_without_level_ends_an_attempt_like_app_start(self):
        # Sem a chave level vale como level None: um app_start assim fecha a tentativa.
        lines = [
            start(0, "a"),
            {"ts": ts(10), "kind": "app_start"},
            ev(200, "decision", "a", index=0, type="choice", scored=True, correct=True, skipped=False),
        ]
        self.path.write_text("".join(json.dumps(event) + "\n" for event in lines), encoding="utf-8")
        rows = events().summarise(events().read(self.path))
        self.assertEqual(row_for(rows, "a")["decisions"], 0)
        self.assertEqual(row_for(rows, "a")["total_seconds"], 0)


# Linhas boas de um registo realista, usadas para comparar o resumo com e sem lixo.
GOOD_LOG = [
    ev(0, "app_start"),
    start(1, "a"),
    ev(2, "screen", "a", name="card", index=0),
    decision(5, "a"),
    decision(9, "a", index=1, correct=False),
    end(20, "a", passed=True, score=0.5, first_try=1, total=2),
    result(21, "a"),
    start(30, "b", fmt="classic"),
    decision(40, "b"),
    ev(45, "level_leave", "b"),
    survey(50, "a", "continuar", 4),
]

BAD_LINES = [
    "[" * 200_000,
    "isto não é JSON",
    "[1, 2, 3]",
    '"texto"',
    json.dumps({"ts": "ontem", "kind": "app_start", "level": None}),
    json.dumps({"ts": "2026-01-01T10:00:00+00:00", "kind": "app_start", "level": None}),
    json.dumps({"ts": ts(3), "kind": 7, "level": "a"}),
    json.dumps({"ts": ts(4), "kind": "decision", "level": ["a"]}),
    json.dumps({"ts": ts(6), "kind": "decision", "level": 5}),
    json.dumps({"ts": ts(7), "kind": "decision", "level": {"id": "a"}}),
]


class TestSummariseOfADamagedLogV717(FileCase):
    def write_mixed(self) -> None:
        lines = []
        for index, event in enumerate(GOOD_LOG):
            lines.append(json.dumps(event, ensure_ascii=False, sort_keys=True))
            lines.append(BAD_LINES[index % len(BAD_LINES)])
        lines.extend(BAD_LINES)
        self.path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")

    def test_v7_17_read_keeps_only_the_good_lines_in_order(self):
        self.write_mixed()
        self.assertEqual(events().read(self.path), GOOD_LOG)

    def test_v7_17_summary_of_a_damaged_log_equals_the_summary_of_its_good_lines(self):
        self.write_mixed()
        expected = events().summarise(GOOD_LOG)
        self.assertEqual([row["level"] for row in expected], ["a", "b"])
        self.assertEqual(events().summarise(events().read(self.path)), expected)

    def test_v7_17_damaged_log_can_be_formatted(self):
        self.write_mixed()
        text = events().format_summary(events().summarise(events().read(self.path)))
        self.assertIn("a", text)
        self.assertNotIn("Ainda não há", text)


# --------------------------------------------------------------------------
# summarise
# --------------------------------------------------------------------------


REQUIRED_KEYS = {
    "level", "format", "attempts", "seconds_to_first_decision", "decisions", "total_seconds",
    "decisions_per_minute", "passed", "next_within_30s", "survey",
}


class TestSummariseBasics(unittest.TestCase):
    def test_v7_empty_log_gives_no_rows(self):
        self.assertEqual(events().summarise([]), [])

    def test_v7_levels_without_level_start_have_no_row(self):
        log = [ev(0, "app_start"), decision(1, "a"), end(2, "a")]
        self.assertEqual(events().summarise(log), [])

    def test_v7_one_complete_level(self):
        log = [
            ev(0, "app_start"),
            start(1, "a"),
            ev(5, "screen", "a", name="guess"),
            decision(12.34, "a"),
            decision(20, "a"),
            end(60, "a"),
            result(61, "a"),
            survey(70, "a", "continuar", 4),
        ]
        (row,) = events().summarise(log)
        self.assertLessEqual(REQUIRED_KEYS, set(row))
        self.assertEqual(row["level"], "a")
        self.assertEqual(row["format"], "case")
        self.assertEqual(row["attempts"], 1)
        self.assertEqual(row["seconds_to_first_decision"], 11.3)
        self.assertEqual(row["decisions"], 2)
        self.assertEqual(row["total_seconds"], 59.0)
        self.assertEqual(row["decisions_per_minute"], 2.03)
        self.assertIs(row["passed"], True)
        self.assertIs(row["next_within_30s"], False)  # há resultado e nada começou depois
        self.assertEqual(row["survey"], {"continuar": 4})

    def test_v7_rows_follow_the_first_level_start(self):
        log = [start(0, "b"), start(10, "a"), start(20, "b"), start(30, "c")]
        self.assertEqual([row["level"] for row in events().summarise(log)], ["b", "a", "c"])

    def test_v7_format_is_the_one_of_the_last_level_start(self):
        log = [start(0, "a", fmt="classic"), start(10, "a", fmt="case")]
        self.assertEqual(row_for(events().summarise(log), "a")["format"], "case")

    def test_v7_attempts_count_level_starts(self):
        log = [start(0, "a"), ev(1, "level_leave", "a"), start(5, "b"), start(9, "a", resumed=True),
               ev(10, "app_start"), start(11, "a", resumed=True)]
        rows = events().summarise(log)
        self.assertEqual(row_for(rows, "a")["attempts"], 3)
        self.assertEqual(row_for(rows, "b")["attempts"], 1)

    def test_v7_passed_false_without_a_passed_level_end(self):
        log = [start(0, "a"), end(10, "a", passed=False)]
        self.assertIs(row_for(events().summarise(log), "a")["passed"], False)

    def test_v7_passed_true_if_any_level_end_passed(self):
        log = [start(0, "a"), end(10, "a", passed=False), start(20, "a"), end(30, "a", passed=True),
               start(40, "a"), end(50, "a", passed=False)]
        self.assertIs(row_for(events().summarise(log), "a")["passed"], True)


class TestSecondsToFirstDecision(unittest.TestCase):
    def test_v7_is_not_capped(self):
        log = [start(0, "a"), decision(1000, "a"), end(1010, "a")]
        self.assertEqual(row_for(events().summarise(log), "a")["seconds_to_first_decision"], 1000.0)

    def test_v7_none_without_decisions(self):
        log = [start(0, "a"), ev(5, "screen", "a", name="card"), ev(9, "level_leave", "a")]
        self.assertIsNone(row_for(events().summarise(log), "a")["seconds_to_first_decision"])

    def test_v7_resumed_attempts_are_ignored(self):
        log = [
            start(0, "a", resumed=True), decision(3, "a"), ev(4, "level_leave", "a"),
            start(100, "a", resumed=False), decision(107, "a"), end(120, "a"),
        ]
        self.assertEqual(row_for(events().summarise(log), "a")["seconds_to_first_decision"], 7.0)

    def test_v7_none_when_every_attempt_is_resumed(self):
        log = [start(0, "a", resumed=True), decision(3, "a"), end(4, "a")]
        self.assertIsNone(row_for(events().summarise(log), "a")["seconds_to_first_decision"])

    def test_v7_first_fresh_attempt_with_a_decision_is_used(self):
        log = [
            start(0, "a"), ev(2, "level_leave", "a"),
            start(10, "a"), decision(14.5, "a"), ev(15, "level_leave", "a"),
            start(30, "a"), decision(31, "a"),
        ]
        self.assertEqual(row_for(events().summarise(log), "a")["seconds_to_first_decision"], 4.5)

    def test_v7_is_rounded_to_one_decimal(self):
        log = [start(0, "a"), decision(11.36, "a")]
        self.assertEqual(row_for(events().summarise(log), "a")["seconds_to_first_decision"], 11.4)


class TestPlayedTime(unittest.TestCase):
    def test_v7_each_interval_is_capped_at_idle_cap(self):
        log = [start(0, "a"), decision(1000, "a"), end(1010, "a")]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 310.0)
        self.assertEqual(row["decisions_per_minute"], 0.19)

    def test_v7_interval_of_exactly_the_cap_counts_whole(self):
        log = [start(0, "a"), decision(300, "a"), end(301, "a")]
        self.assertEqual(row_for(events().summarise(log), "a")["total_seconds"], 301.0)

    def test_v7_negative_interval_counts_zero(self):
        log = [start(0, "a"), decision(10, "a"), ev(5, "screen", "a", name="feedback"), end(20, "a")]
        self.assertEqual(row_for(events().summarise(log), "a")["total_seconds"], 25.0)

    def test_v7_played_span_ends_at_level_end(self):
        log = [start(0, "a"), decision(10, "a"), end(20, "a"), result(100, "a"),
               survey(150, "a", "continuar", 3)]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 20.0)
        self.assertEqual(row["decisions"], 1)

    def test_v7_played_span_ends_at_level_leave(self):
        log = [start(0, "a"), decision(10, "a"), ev(20, "level_leave", "a"), decision(25, "a"),
               ev(40, "screen", "a", name="question")]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 20.0)
        self.assertEqual(row["decisions"], 1)

    def test_v7_played_span_ends_at_the_first_end_or_leave(self):
        log = [start(0, "a"), ev(10, "level_leave", "a"), end(50, "a")]
        self.assertEqual(row_for(events().summarise(log), "a")["total_seconds"], 10.0)

    def test_v7_without_end_the_span_ends_at_the_last_event_of_the_attempt(self):
        log = [start(0, "a"), decision(10, "a"), ev(30, "screen", "a", name="feedback")]
        self.assertEqual(row_for(events().summarise(log), "a")["total_seconds"], 30.0)

    def test_v7_app_start_ends_the_attempt(self):
        log = [start(0, "a"), decision(10, "a"), ev(30, "screen", "a", name="feedback"),
               ev(50, "app_start"), ev(60, "screen", "a", name="feedback")]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 30.0)
        self.assertEqual(row["attempts"], 1)

    def test_v7_next_level_start_ends_the_attempt(self):
        log = [start(0, "a"), decision(10, "a"), start(40, "b"), decision(45, "a")]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 10.0)
        self.assertEqual(row["decisions"], 1)

    def test_v7_spans_of_several_attempts_are_added(self):
        log = [
            start(0, "a"), decision(10, "a"), ev(40, "level_leave", "a"),
            start(100, "a", resumed=True), decision(130, "a"), end(160, "a"),
        ]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["attempts"], 2)
        self.assertEqual(row["total_seconds"], 100.0)
        self.assertEqual(row["decisions"], 2)
        self.assertEqual(row["decisions_per_minute"], 1.2)
        self.assertEqual(row["seconds_to_first_decision"], 10.0)

    def test_v7_decisions_per_minute_is_none_with_zero_time(self):
        row = row_for(events().summarise([start(0, "a")]), "a")
        self.assertEqual(row["total_seconds"], 0)
        self.assertEqual(row["decisions"], 0)
        self.assertIsNone(row["decisions_per_minute"])

    def test_v7_decisions_per_minute_is_none_with_decisions_at_the_same_instant(self):
        row = row_for(events().summarise([start(0, "a"), decision(0, "a")]), "a")
        self.assertEqual(row["decisions"], 1)
        self.assertIsNone(row["decisions_per_minute"])

    def test_v7_rounding(self):
        # 3 decisões em 70.26 s: 2.5619... por minuto.
        log = [start(0, "a"), decision(1, "a"), decision(2, "a"), decision(3, "a"), end(70.26, "a")]
        row = row_for(events().summarise(log), "a")
        self.assertEqual(row["total_seconds"], 70.3)
        self.assertEqual(row["decisions_per_minute"], 2.56)


class TestNextWithin30s(unittest.TestCase):
    def passed_level(self, level="a"):
        return [start(0, level), decision(5, level), end(60, level), result(61, level)]

    def next_value(self, log, level="a"):
        return row_for(events().summarise(log), level)["next_within_30s"]

    def test_v7_true_when_the_next_level_starts_soon(self):
        log = self.passed_level() + [survey(70, "a", "continuar", 5), start(75, "b")]
        self.assertIs(self.next_value(log), True)

    def test_v7_true_at_exactly_thirty_seconds(self):
        self.assertIs(self.next_value(self.passed_level() + [start(91, "b")]), True)

    def test_v7_false_just_after_thirty_seconds(self):
        self.assertIs(self.next_value(self.passed_level() + [start(91.5, "b")]), False)

    def test_v7_false_with_an_app_start_in_between(self):
        log = self.passed_level() + [ev(65, "app_start"), start(70, "b")]
        self.assertIs(self.next_value(log), False)

    def test_v7_false_when_the_next_start_is_the_same_level(self):
        log = self.passed_level() + [start(70, "a"), start(80, "b")]
        self.assertIs(self.next_value(log), False)

    def test_v7_false_when_nothing_starts_after_the_result(self):
        self.assertIs(self.next_value(self.passed_level()), False)

    def test_v7_none_when_not_passed(self):
        log = [start(0, "a"), end(60, "a", passed=False), result(61, "a"), start(70, "b")]
        self.assertIsNone(self.next_value(log))

    def test_v7_none_without_a_result_screen(self):
        log = [start(0, "a"), end(60, "a"), start(70, "b")]
        self.assertIsNone(self.next_value(log))

    def test_v7_result_before_the_passed_level_end_does_not_count(self):
        log = [start(0, "a"), result(50, "a"), end(60, "a"), start(70, "b")]
        self.assertIsNone(self.next_value(log))

    def test_v7_other_level_gets_its_own_value(self):
        log = self.passed_level() + [start(75, "b")]
        self.assertIsNone(self.next_value(log, "b"))


class TestSurvey(unittest.TestCase):
    def test_v7_empty_without_answers(self):
        self.assertEqual(row_for(events().summarise([start(0, "a")]), "a")["survey"], {})

    def test_v7_last_answer_to_each_question_wins(self):
        log = [
            start(0, "a"), end(10, "a"),
            survey(11, "a", "continuar", 2), survey(12, "a", "esforco", 3),
            start(20, "a"), end(30, "a"), survey(31, "a", "continuar", 5),
        ]
        self.assertEqual(
            row_for(events().summarise(log), "a")["survey"], {"continuar": 5, "esforco": 3}
        )

    def test_v7_answers_belong_to_their_level(self):
        log = [start(0, "a"), end(10, "a"), survey(11, "a", "aprendi", 4),
               start(20, "b"), end(30, "b"), survey(31, "b", "aprendi", 1)]
        rows = events().summarise(log)
        self.assertEqual(row_for(rows, "a")["survey"], {"aprendi": 4})
        self.assertEqual(row_for(rows, "b")["survey"], {"aprendi": 1})


# --------------------------------------------------------------------------
# format_summary
# --------------------------------------------------------------------------


def summary_row(level="abc", **changes):
    row = {
        "level": level, "format": "case", "attempts": 1, "seconds_to_first_decision": 12.5,
        "decisions": 3, "total_seconds": 99.9, "decisions_per_minute": 1.8, "passed": True,
        "next_within_30s": True, "survey": {"continuar": 4, "esforco": 2, "aprendi": 5},
    }
    row.update(changes)
    return row


def content_lines(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip()]


class TestFormatSummary(unittest.TestCase):
    def test_v7_no_rows_says_there_is_nothing_yet(self):
        text = events().format_summary([])
        self.assertIn("Ainda não há", text)

    def test_v7_header_and_one_line_per_level(self):
        rows = [summary_row("abc"), summary_row("xyz", format="classic")]
        lines = content_lines(events().format_summary(rows))
        self.assertEqual(len(lines), 3)
        self.assertIn("abc", lines[1])
        self.assertIn("xyz", lines[2])
        self.assertNotIn("abc", lines[0])

    def test_v7_line_shows_format(self):
        lines = content_lines(events().format_summary([summary_row("abc", format="classic")]))
        self.assertIn("classic", lines[1])

    def test_v7_title_is_shown_when_given(self):
        text = events().format_summary([summary_row("abc")], {"abc": "Hardware básico"})
        self.assertIn("Hardware básico", content_lines(text)[1])

    def test_v7_works_without_titles(self):
        self.assertIn("abc", events().format_summary([summary_row("abc")], None))

    def test_v7_numbers_are_shown(self):
        line = content_lines(events().format_summary([summary_row("abc", attempts=7)]))[1]
        self.assertIn("7", line)
        self.assertTrue("12.5" in line or "12,5" in line, line)
        self.assertTrue("1.8" in line or "1,8" in line, line)

    def test_v7_next_within_30s_true_is_sim(self):
        line = content_lines(events().format_summary([summary_row("abc", next_within_30s=True)]))[1]
        self.assertIn("sim", line)
        self.assertNotIn("não", line)

    def test_v7_next_within_30s_false_is_nao(self):
        line = content_lines(events().format_summary([summary_row("abc", next_within_30s=False, passed=False)]))[1]
        self.assertIn("não", line)
        self.assertNotIn("sim", line)

    def test_v7_none_values_are_shown_as_hyphen(self):
        row = summary_row(
            "abc", seconds_to_first_decision=None, decisions_per_minute=None,
            next_within_30s=None, survey={},
        )
        line = content_lines(events().format_summary([row]))[1]
        self.assertIn("-", line)
        self.assertNotIn("None", line)

    def test_v7_survey_answers_are_the_last_three_columns(self):
        line = content_lines(events().format_summary([summary_row("abc")]))[1]
        self.assertEqual(line.split()[-3:], ["4", "2", "5"])

    def test_v7_missing_survey_answers_are_hyphens(self):
        line = content_lines(events().format_summary([summary_row("abc", survey={"esforco": 3})]))[1]
        self.assertEqual(line.split()[-3:], ["-", "3", "-"])
        line = content_lines(events().format_summary([summary_row("abc", survey={})]))[1]
        self.assertEqual(line.split()[-3:], ["-", "-", "-"])

    def test_v7_no_em_dash(self):
        rows = [summary_row("abc"), summary_row("xyz", seconds_to_first_decision=None, survey={},
                                                next_within_30s=None, decisions_per_minute=None)]
        self.assertNotIn(EM_DASH, events().format_summary(rows, {"abc": "Título"}))
        self.assertNotIn(EM_DASH, events().format_summary([]))

    def test_v7_summary_of_a_real_log_is_formatted(self):
        log = [ev(0, "app_start"), start(1, "m01-n001"), decision(5, "m01-n001"), end(30, "m01-n001")]
        text = events().format_summary(events().summarise(log))
        self.assertIn("m01-n001", text)
        self.assertNotIn("Ainda não há", text)


if __name__ == "__main__":
    unittest.main()
