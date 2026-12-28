"""Revisão de turno no browser: uma ronda de relatórios de cada vez, só em memória.

Não mexe no progresso nem dá XP. O que está errado num relatório só é enviado depois da
decisão, e o manual também: a ideia é decidir de memória e só então confirmar.
"""

import secrets

from .. import events, progress, review
from .errors import GameError

SURVEY_REF = "revisao"            # identifica a revisão no inquérito e no registo
STAMPS = {"caught": "BEM VISTO", "approved": "APROVADO", "missed": "DEIXASTE PASSAR",
          "unfair": "ESTAVA CERTO", "wrong_line": "LINHA ERRADA"}


class ReviewDesk:
    def __init__(self, game, reports) -> None:
        self.game = game          # WebGame: estado, falas, registo e trinco
        self.reports = list(reports)
        self.last_results: dict[str, bool] = {}
        self._reset()

    def _reset(self) -> None:
        self.round_id = ""
        self.queue: list[review.Report] = []
        self.decisions: list[review.Decision] = []
        self.phase = "closed"     # closed, report, feedback ou done

    def _available(self) -> list[review.Report]:
        passed = {level.id for level in self.game.all_levels
                  if progress.is_passed(self.game.state, level.id) or self.game.stands_in(level.id)}
        return review.available(self.reports, passed)

    def card(self) -> dict | None:
        """O que o hub mostra; None se o conteúdo não tiver relatórios."""
        if not self.reports:
            return None
        ready = len(self._available())
        return {"available": ready, "total": len(self.reports), "needed": review.ROUND_SIZE,
                "unlocked": ready >= review.ROUND_SIZE}

    def open(self) -> dict:
        with self.game.lock:
            ready = self._available()
            if len(ready) < review.ROUND_SIZE:
                raise GameError("Ainda não há relatórios suficientes: passa mais níveis primeiro.", 403)
            self._reset()
            self.round_id = secrets.token_hex(8)
            self.queue = review.deal(ready, self.last_results, self.game.rng)
            self.phase = "report"
            self.game.record_event("review_start", SURVEY_REF, total=len(self.queue))
            return self.view()

    def _current(self, round_id: str, *phases: str) -> None:
        if self.phase == "closed" or round_id != self.round_id:
            raise GameError("Esta revisão já não está aberta. Volta ao início e começa outra.")
        if phases and self.phase not in phases:
            raise GameError("Esse passo já foi dado.")

    def decide(self, round_id: str, line: int, sure: bool) -> dict:
        with self.game.lock:
            self._current(round_id, "report")
            report = self.queue[len(self.decisions)]
            try:
                decision = review.decide(report, line, sure)
            except ValueError:
                raise GameError("Essa linha não existe no relatório.", 400) from None
            self.decisions.append(decision)
            self.last_results[report.id] = decision.correct
            self.phase = "feedback"
            self.game.record_event("review_decision", report.level, report=report.id, correct=decision.correct,
                                   sure=sure, outcome=decision.outcome)
            return self.view()

    def advance(self, round_id: str) -> dict:
        with self.game.lock:
            self._current(round_id, "feedback")
            if len(self.decisions) < len(self.queue):
                self.phase = "report"
            else:
                self.phase = "done"
                totals = review.tally(self.decisions)
                self.game.record_event("review_end", SURVEY_REF, total=totals["total"],
                                       first_try=totals["correct"], score=totals["points"])
            return self.view()

    def leave(self, round_id: str) -> dict:
        with self.game.lock:
            self._current(round_id)
            if self.phase != "done":
                self.game.record_event("review_leave", SURVEY_REF)
            self._reset()
            return self.game.hub()

    # --- o que o browser vê -----------------------------------------------------------

    def view(self) -> dict:
        narrative = self.game.narrative
        view = {"view": "review", "header": self.game.header(), "round": self.round_id, "phase": self.phase,
                "total": len(self.queue), "decided": len(self.decisions)}
        if self.phase == "done":
            view["speaker"] = narrative.review_line("fim", 0)
            view["result"] = self._result()
            return view
        feedback = self.phase == "feedback"
        position = len(self.decisions) - feedback
        report = self.queue[position]
        view["report"] = {"title": report.title, "evidence": report.evidence, "lines": list(report.lines),
                          "from": narrative.say(self.game.area.reviewer, "")}
        if feedback:
            decision = self.decisions[-1]
            view["feedback"] = {
                "outcome": decision.outcome, "correct": decision.correct, "stamp": STAMPS[decision.outcome],
                "points": decision.points, "sure": decision.sure, "line": decision.line, "wrong": report.wrong,
                "correction": report.correction, "why": report.why, "consequence": report.consequence,
                "rule": report.rule, "last": position + 1 == len(self.queue),
            }
            view["speaker"] = narrative.review_line(decision.outcome, position)
            view["wiki"] = self.game.wiki(self.game.level(report.level))
        else:
            view["speaker"] = narrative.review_line("inicio", position)
        return view

    def _result(self) -> dict:
        def item(decision) -> dict:
            level = self.game.level(decision.report.level)
            return {"title": decision.report.title, "rule": decision.report.rule,
                    "level": f"Nível {level.number} · {level.title}"}

        wrong = [decision for decision in self.decisions if not decision.correct]
        return {
            **review.tally(self.decisions),
            "overconfident": [item(d) for d in wrong if d.sure],
            "unsure": [item(d) for d in wrong if not d.sure],
            "survey": [{"id": name, "text": text} for name, text in events.SURVEY_QUESTIONS],
        }
