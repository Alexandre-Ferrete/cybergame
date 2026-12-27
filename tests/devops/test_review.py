"""Revisão de turno: regras, conteúdo e ecrãs (docs/revisao-turno.md)."""

import dataclasses
import json
import random
import tempfile
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path

from cyberjogo import areas, content, events, progress, review, review_content
from cyberjogo.web import game as web_game
from cyberjogo.web import narrative, review_desk

CONTENT = Path(__file__).resolve().parents[2] / "conteudo" / "devops"
# Aqui prova-se o jogo, com os níveis todos: os que um capítulo comum substitui veem-se em test_career.
AREA = dataclasses.replace(areas.load_area(CONTENT), replaced={})
LEVELS = content.load_levels(CONTENT)
REPORTS = review_content.load_reviews(CONTENT, LEVELS)
NOW = datetime(2026, 3, 4, 10, 0)


def make_report(name="a", wrong=2, level="m01-n001"):
    return review.Report(name, level, "T", "E", ("um", "dois", "três"), wrong, "c", "w", "q", "r")


class TestRules(unittest.TestCase):
    def test_every_outcome_and_its_points(self):
        cases = [(2, 2, "caught", True), (2, 0, "missed", False), (2, 1, "wrong_line", False),
                 (0, 0, "approved", True), (0, 3, "unfair", False)]
        for wrong, line, outcome, correct in cases:
            for sure in (True, False):
                with self.subTest(wrong=wrong, line=line, sure=sure):
                    decision = review.decide(make_report(wrong=wrong), line, sure)
                    self.assertEqual((decision.outcome, decision.correct), (outcome, correct))
                    expected = (2 if sure else 1) if correct else (-2 if sure else 0)
                    self.assertEqual(decision.points, expected)

    def test_lines_that_do_not_exist_are_refused(self):
        for line in (-1, 4):
            with self.assertRaises(ValueError):
                review.decide(make_report(), line, True)

    def test_new_reports_come_first_then_failed_then_known(self):
        reports = [make_report(str(n)) for n in range(9)]
        results = {str(n): n >= 6 for n in range(3, 9)}        # 0-2 novos, 3-5 falhados, 6-8 acertados
        for seed in range(30):
            ids = {r.id for r in review.deal(reports, results, random.Random(seed))}
            self.assertEqual(len(ids), review.ROUND_SIZE)
            self.assertLessEqual({"0", "1", "2"}, ids)
            self.assertFalse(ids & {"6", "7", "8"})

    def test_tally_measures_confidence_apart_from_correctness(self):
        report = make_report(wrong=2)
        totals = review.tally([review.decide(report, line, sure)
                               for line, sure in ((2, True), (2, False), (1, True), (0, False))])
        self.assertEqual(totals, {"points": 1, "max_points": 8, "total": 4, "correct": 2,
                                  "sure": 2, "sure_correct": 1})


class TestContent(unittest.TestCase):
    def test_twelve_reports_over_the_first_four_levels(self):
        self.assertEqual(Counter(report.level for report in REPORTS),
                         {f"m01-n00{n}": 3 for n in range(1, 5)})

    def test_no_fixed_answer_pays_off(self):
        for line in range(5):
            valid = [r for r in REPORTS if line <= len(r.lines)]
            hits = sum(r.wrong == line for r in valid)
            with self.subTest(line=line):
                self.assertLessEqual(hits / len(REPORTS), 0.4)
                self.assertLess(sum(review.POINTS[r.wrong == line, True] for r in valid), 0)

    def test_the_wrong_line_is_not_given_away_by_being_the_longest(self):
        flawed = [r for r in REPORTS if r.wrong]
        longest = sum(max(range(len(r.lines)), key=lambda i: len(r.lines[i])) + 1 == r.wrong for r in flawed)
        self.assertLessEqual(longest / len(flawed), 0.4)

    def test_code_in_the_evidence_does_what_the_report_shows(self):
        checked = 0
        for report in REPORTS:
            if ">>>" not in report.evidence:
                continue
            source, _, session = report.evidence.partition(">>>")
            printed, scope = [], {}
            exec(source, scope)
            shown = []
            for line in (">>>" + session).splitlines():
                if line.startswith(">>>"):
                    try:
                        printed.append(repr(eval(line[4:], scope)))
                    except Exception as exc:
                        printed.append(f"{type(exc).__name__}: {exc}")
                elif line.strip():
                    shown.append(line)
            with self.subTest(report=report.id):
                self.assertEqual(printed, shown)
            checked += 1
        self.assertEqual(checked, 1)


class TestLoader(unittest.TestCase):
    GOOD = {"id": '"a"', "level": '"m01-n001"', "title": '"T"', "evidence": '"E"', "lines": '["a", "b", "c"]',
            "wrong": "1", "correction": '"c"', "why": '"w"', "consequence": '"q"', "rule": '"r"'}

    def load(self, *reports):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "revisoes" / "x.toml"
            path.parent.mkdir()
            path.write_text("\n".join("[[reports]]\n" + "\n".join(f"{k} = {v}" for k, v in r.items() if v)
                                      for r in reports), encoding="utf-8")
            return review_content.load_reviews(Path(folder), LEVELS)

    def test_good_reports_load(self):
        self.assertEqual(self.load(self.GOOD)[0].wrong, 1)
        self.assertEqual(self.load({**self.GOOD, "wrong": "0", "correction": "", "consequence": ""})[0].wrong, 0)

    def test_no_folder_means_no_reports(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(review_content.load_reviews(Path(folder), LEVELS), [])

    def test_bad_reports_are_refused(self):
        bad = [{"wrong": "4"}, {"wrong": "-1"}, {"wrong": "true"}, {"wrong": "0"}, {"correction": ""},
               {"consequence": ""}, {"why": '" "'}, {"level": '"nada"'}, {"level": '"m01-n005"'}, {"id": '"A b"'},
               {"lines": '["a", "b"]'}, {"lines": '["a", "b", "c", "d", "e"]'}, {"extra": "1"},
               {"rule": '"' + "x " * 21 + '"'}, {"evidence": '"' + "x" * 73 + '"'}]
        for change in bad:
            with self.subTest(change=change), self.assertRaises(content.ContentError):
                self.load({**self.GOOD, **change})
        with self.assertRaises(content.ContentError):
            self.load(self.GOOD, self.GOOD)


class TestDesk(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "progresso.json"
        self.state = progress.new_state(NOW)
        self.pass_levels(4)
        self.game = web_game.WebGame(LEVELS, [], self.state, self.path, clock=lambda: NOW, area=AREA,
                                     rng=random.Random(1), reviews=REPORTS)
        self.desk = self.game.review

    def pass_levels(self, count):
        self.state["levels"] = {level.id: {
            "best_stars": 1, "best_score": 0.8, "attempts": 1, "first_passed_at": "2026-03-01T10:00:00",
            "last_played_at": None} for level in LEVELS[:count]}

    def report(self, view):
        return next(r for r in REPORTS if r.title == view["report"]["title"])

    def play(self, right=True, sure=True):
        view = self.desk.open()
        while view["phase"] != "done":
            report = self.report(view)
            line = report.wrong if right else (report.wrong + 1) % (len(report.lines) + 1)
            view = self.desk.decide(view["round"], line, sure)
            self.assertEqual(view["feedback"]["correct"], right)
            view = self.desk.advance(view["round"])
        return view

    def test_opens_after_two_levels_and_only_uses_passed_levels(self):
        for passed, unlocked in ((0, False), (1, False), (2, True)):
            with self.subTest(passed=passed):
                self.pass_levels(passed)
                self.assertEqual(self.game.hub()["review"]["unlocked"], unlocked)
                if unlocked:
                    self.desk.open()
                    self.assertLessEqual({r.level for r in self.desk.queue}, {"m01-n001", "m01-n002"})
                else:
                    with self.assertRaises(web_game.GameError) as caught:
                        self.desk.open()
                    self.assertEqual(caught.exception.status, 403)

    def test_nothing_reveals_the_answer_before_deciding(self):
        for _round in range(4):
            view = self.desk.open()
            while view["phase"] != "done":
                report = self.report(view)
                self.assertEqual(set(view["report"]), {"title", "evidence", "lines", "from"})
                self.assertNotIn("wiki", view)
                self.assertNotIn("feedback", view)
                sent = json.dumps(view, ensure_ascii=False)
                self.assertNotIn(report.id, sent)
                self.assertNotIn(report.why, sent)
                view = self.desk.decide(view["round"], report.wrong, True)
                self.assertIn("wiki", view)
                view = self.desk.advance(view["round"])

    def test_perfect_and_overconfident_rounds(self):
        result = self.play(right=True)["result"]
        self.assertEqual((result["points"], result["max_points"], result["overconfident"]), (10, 10, []))
        result = self.play(right=False)["result"]
        self.assertEqual((result["points"], len(result["overconfident"]), result["unsure"]), (-10, 5, []))
        result = self.play(right=False, sure=False)["result"]
        self.assertEqual((result["points"], result["overconfident"], len(result["unsure"])), (0, [], 5))

    def test_progress_and_xp_never_change(self):
        before = json.dumps(self.state)
        self.play()
        self.assertEqual(json.dumps(self.state), before)

    def test_a_level_left_halfway_survives_a_review(self):
        attempt = self.game.open_level("m01-n001")["attempt"]
        self.play()
        self.assertEqual(self.game.advance(attempt)["view"], "level")

    def test_repeated_or_stale_requests_are_refused(self):
        view = self.desk.open()
        with self.assertRaises(web_game.GameError):
            self.desk.advance(view["round"])
        for line in (-1, 9):
            with self.assertRaises(web_game.GameError) as caught:
                self.desk.decide(view["round"], line, True)
            self.assertEqual(caught.exception.status, 400)
        self.desk.decide(view["round"], 0, True)
        with self.assertRaises(web_game.GameError):
            self.desk.decide(view["round"], 0, True)
        self.assertEqual(len(self.desk.decisions), 1)
        self.desk.open()
        with self.assertRaises(web_game.GameError):
            self.desk.advance(view["round"])
        self.assertEqual(self.desk.leave(self.desk.round_id)["view"], "hub")

    def test_log_keeps_ids_only_and_does_not_change_the_level_summary(self):
        self.game.open_level("m01-n001")
        before = events.summarise(events.read(self.game.events_path))
        self.play()
        self.game.survey(review_desk.SURVEY_REF, "continuar", 5)
        log = events.read(self.game.events_path)
        self.assertEqual(events.summarise(log), before)
        decisions = [event for event in log if event["kind"] == "review_decision"]
        self.assertEqual(len(decisions), review.ROUND_SIZE)
        self.assertLessEqual({event["report"] for event in decisions}, {report.id for report in REPORTS})

    def test_there_is_a_short_line_for_every_moment(self):
        story = narrative.Narrative(AREA.story)
        for moment in ("inicio", "fim", *review_desk.STAMPS):
            for index in range(review.ROUND_SIZE):
                line = story.review_line(moment, index)["line"]
                self.assertTrue(0 < len(line.split()) <= 25)


if __name__ == "__main__":
    unittest.main()
