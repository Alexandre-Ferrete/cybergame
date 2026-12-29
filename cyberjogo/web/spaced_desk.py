"""Revisão espaçada no browser: uma sessão curta com as lições vencidas do percurso (docs/revisao-espacada.md).

Junta perguntas da área e dos capítulos comuns. As datas e a estrela ficam no jogo a que cada lição
pertence, por isso uma lição comum revista numa área está revista em todas. A sessão vive só em
memória; cada resposta é gravada logo, e sair a meio não perde nada.
"""

import secrets
import threading
from dataclasses import dataclass

from .. import grading, progress, review, rewards, spaced
from ..model import Exercise, Level
from .errors import GameError
from .game import PRACTICAL_TYPES, question_fields, read_answer, shuffled

WEEK_REF = "revisao-espacada"      # na semana conta como um nível: só entra uma vez
GUESS = "guess"
CHANNEL = "Revisão"


@dataclass(frozen=True)
class Lesson:
    chapter: object                # career.Chapter
    level: Level

    @property
    def game(self):
        return self.chapter.game

    @property
    def state(self) -> dict:
        return self.chapter.game.state

    @property
    def id(self) -> str:
        return self.chapter.public_id(self.level.id)

    @property
    def machines(self) -> list[int]:
        return [index for index, exercise in enumerate(self.level.exercises) if exercise.type == "lab"]

    def name(self) -> dict:
        return {"id": self.id, "number": self.level.number, "title": self.level.title, "chapter": self.chapter.name}


def _guess_question(level: Level) -> Exercise:
    """O palpite de abertura, feito pergunta: serve às lições que só têm máquinas."""
    guess = level.guess
    return Exercise("choice", guess.prompt, guess.consequences[guess.best], options=guess.options, answer=guess.best,
                    teach=guess.teach, diagram=guess.diagram)


def questions(game, level: Level) -> dict:
    """As perguntas de uma lição, por referência: exercícios (menos os práticos), relatórios, as de revisão e o palpite."""
    found = {f"ex{index + 1}": exercise for index, exercise in enumerate(level.exercises)
             if exercise.type not in PRACTICAL_TYPES}
    found |= {f"report:{report.id}": report for report in game.review.reports if report.level == level.id}
    found |= {f"rev{index + 1}": question for index, question in enumerate(level.review)}
    if level.guess is not None and level.guess.best is not None:
        found[GUESS] = _guess_question(level)
    return found


class SpacedDesk:
    def __init__(self, career) -> None:
        self.career = career
        self.lock = threading.RLock()     # nunca se pede com o trinco de um jogo na mão
        self._reset()

    def _reset(self) -> None:
        self.id = ""
        self.phase = "closed"             # closed, question, feedback, ticket (a máquina) ou done
        self.queue: list[tuple[Lesson, str]] = []
        self.position = 0
        self.options: tuple[int, ...] = ()
        self.items: tuple[str, ...] = ()
        self.feedback: dict | None = None
        self.answers: list[dict] = []
        self.counted: list[Lesson] = []
        self.week_counted = False
        self.machine: tuple[Lesson, int] | None = None
        self.won: dict | None = None      # a estrela ganha na máquina

    # --- o que há para rever --------------------------------------------------------------

    def _lessons(self) -> list[Lesson]:
        """As lições passadas dos capítulos que o jogador não saltou. Os bosses não entram."""
        return [Lesson(chapter, level) for chapter in self.career.chapters if not chapter.skipped
                for level in chapter.levels
                if level.kind == "lesson" and progress.is_passed(chapter.game.state, level.id)
                and questions(chapter.game, level)]

    def _today(self):
        return self.career.own.clock().date()

    def _card(self, lesson: Lesson):
        return spaced.card(lesson.state, lesson.level.id, self._today())

    @staticmethod
    def _star_waits(lesson: Lesson) -> bool:
        """A pergunta ainda pode render a terceira estrela? Se só falta a máquina, já rendeu."""
        return not (progress.has_review_star(lesson.state, lesson.level.id)
                    or spaced.owes_machine(lesson.state, lesson.level.id))

    def _due(self, lessons) -> list[Lesson]:
        return spaced.due([(lesson, self._card(lesson)) for lesson in lessons], self._today(),
                          lambda lesson: not self._star_waits(lesson),
                          lambda lesson: lesson.chapter.key)

    def _owed(self) -> list[dict]:
        return [lesson.name() for lesson in self._lessons() if spaced.owes_machine(lesson.state, lesson.level.id)]

    def card(self) -> dict | None:
        """O que o hub mostra; None enquanto não houver lições passadas."""
        lessons = self._lessons()
        if not lessons:
            return None
        waiting = len(self._due(lessons))
        next_day = spaced.following([(lesson, self._card(lesson)) for lesson in lessons])
        return {"due": waiting, "size": min(waiting, spaced.SESSION_SIZE), "days": spaced.STAR_INTERVAL, "machines": self._owed(),
                "next": None if waiting else next_day.isoformat()}

    # --- sessão ---------------------------------------------------------------------------

    def open(self) -> dict:
        with self.lock:
            chosen = self._due(self._lessons())[:spaced.SESSION_SIZE]
            if not chosen:
                raise GameError("Não há nada para rever hoje.", 403)
            self._leave_machine()
            self._reset()
            rng = self.career.own.rng
            for lesson in chosen:
                seen = self._card(lesson).seen
                self.queue.append((lesson, spaced.pick(list(questions(lesson.game, lesson.level)), seen, rng)))
            self.id = secrets.token_hex(8)
            self._event("spaced_start", total=len(self.queue))
            self._ask()
            return self.view()

    def _event(self, kind: str, level_id: str | None = None, **fields) -> None:
        self.career.own.record_event(kind, level_id, **fields)

    def _question(self):
        lesson, ref = self.queue[self.position]
        return lesson, ref, questions(lesson.game, lesson.level)[ref]

    def _ask(self) -> None:
        self.phase, self.feedback = "question", None
        _lesson, _ref, question = self._question()
        self.options, self.items = ((), ()) if isinstance(question, review.Report) else shuffled(question, self.career.own.rng)

    def _current(self, attempt_id: str, *phases: str) -> None:
        if self.phase == "closed" or attempt_id != self.id:
            raise GameError("Esta revisão já não está aberta. Volta ao início e começa outra.")
        if phases and self.phase not in phases:
            raise GameError("Esse passo já foi dado.")

    def answer(self, attempt: str, sure: bool, line: int | None = None, choice: int | None = None,
               value: bool | None = None, text: str | None = None, order: list[int] | None = None) -> dict:
        with self.lock:
            self._current(attempt, "question")
            lesson, ref, question = self._question()
            if isinstance(question, review.Report):
                correct, shown = self._judge_report(question, line, sure)
            else:
                given, text_shown = read_answer(question, self.options, self.items, choice, value, text, order)
                correct = grading.grade(question, given)
                shown = self._judge_question(lesson.level, ref, question, given, text_shown, correct)
            interval, star = self._record(lesson, ref, correct, sure)
            self._event("spaced_answer", lesson.id, correct=correct, sure=sure, value=interval,
                        type="report" if isinstance(question, review.Report) else question.type)
            following = self._card(lesson)
            self.feedback = {**shown, "correct": correct, "sure": sure, "counted": interval is not None,
                             "next": following.due.isoformat(), "worth": following.interval >= spaced.STAR_INTERVAL
                             and self._star_waits(lesson), **star, "last": self.position + 1 == len(self.queue)}
            self.answers.append({"lesson": lesson.name(), "correct": correct, "sure": sure,
                                 "next": following.due.isoformat(), "star": star["star"]})
            self.phase = "feedback"
            if self.feedback["last"]:     # já aqui: quem fechar a página nesta resposta não perde a semana
                self._count_week()
            return self.view()

    @staticmethod
    def _judge_report(report: review.Report, line: int | None, sure: bool) -> tuple[bool, dict]:
        try:
            decision = review.decide(report, -1 if line is None else line, sure)
        except ValueError:
            raise GameError("Essa linha não existe no relatório.", 400) from None
        return decision.correct, {"line": line, "wrong": report.wrong, "correction": report.correction, "why": report.why,
                                  "consequence": report.consequence, "rule": report.rule, "given": "",
                                  "correct_text": "", "diagram": None, "shell_result": ""}

    def _judge_question(self, level: Level, ref: str, question: Exercise, given, shown: str, correct: bool) -> dict:
        why = level.guess.consequences[given] if ref == GUESS else question.explanation.strip()
        return {"given": shown, "correct_text": "" if correct else grading.correct_answer_text(question), "why": why,
                "rule": question.teach.strip(), "diagram": self.career.own._diagram(question.diagram),
                "shell_result": question.result.strip("\n")}

    def _record(self, lesson: Lesson, ref: str, correct: bool, sure: bool) -> tuple[int | None, dict]:
        """Grava a resposta no jogo da lição e vê se deu a terceira estrela, ou a máquina que falta para ela."""
        game, level_id, xp, machine = lesson.game, lesson.level.id, 0, False
        with game.lock:
            interval = spaced.answer(game.state, level_id, ref, correct, sure, self._today())
            if spaced.earns_star(interval, correct) and not progress.has_review_star(game.state, level_id):
                machine = bool(lesson.machines)
                if machine:
                    spaced.set_machine(game.state, level_id, True)
                else:
                    xp = rewards.record_review_star(game.state, level_id, game.clock())
            if interval is not None:
                game.save()
                self.counted.append(lesson)
        return interval, {"star": bool(xp), "xp": xp, "machine": machine, "rank_up": self._rank_up(xp)}

    def _rank_up(self, earned: int) -> str | None:
        xp = self.career.tally()[0]
        after = rewards.rank(xp)
        return self.career.area.say(after) if after != rewards.rank(xp - earned) else None

    def advance(self, attempt_id: str) -> dict:
        with self.lock:
            self._current(attempt_id, "feedback")
            if self.position + 1 < len(self.queue):
                self.position += 1
                self._ask()
            else:
                self.phase = "done"
                right = sum(answer["correct"] for answer in self.answers)
                self._event("spaced_end", total=len(self.answers), first_try=right)
            return self.view()

    def _count_week(self) -> None:
        """Uma sessão concluída conta uma vez por semana, e nas outras áreas se tiver uma lição comum."""
        if not self.counted:
            return
        self.week_counted = self.career.count_week(WEEK_REF)
        for lesson in self.counted:
            if lesson.chapter.shared:
                for tell in lesson.game.listeners:
                    tell(lesson.game, lesson.level, WEEK_REF)

    def leave(self, attempt_id: str) -> None:
        """Um separador antigo também pode voltar ao hub: não mexe na revisão que está aberta noutro."""
        with self.lock:
            if self.phase == "closed" or attempt_id != self.id:
                return
            if self.phase in ("question", "feedback"):
                self._event("spaced_leave")
            self._leave_machine()
            self._reset()

    # --- a máquina da terceira estrela ------------------------------------------------------

    def open_machine(self, public_id: str) -> dict:
        """Uma máquina da lição, à sorte e por estrear. Só para quem já acertou a pergunta."""
        with self.lock:
            lesson = next((one for one in self._lessons() if one.id == public_id), None)
            if lesson is None or not spaced.owes_machine(lesson.state, lesson.level.id):
                raise GameError("Esta lição não tem nenhuma máquina à tua espera.", 403)
            self._leave_machine()
            self._reset()
            self.id = secrets.token_hex(8)
            self.machine = (lesson, self.career.own.rng.choice(lesson.machines))
            self.phase = "ticket"
            self._event("spaced_machine", lesson.id, index=self.machine[1])
            return self.view()

    def has_machine(self, attempt_id: str) -> bool:
        return self.machine is not None and attempt_id == self.id

    def _lab(self, attempt_id: str) -> tuple:
        with self.lock:
            self._current(attempt_id, "ticket")
            lesson, index = self.machine
            return lesson, lesson.game.lab, ("spaced", self.id, index), lesson.level.exercises[index]

    def lab_open(self, attempt_id: str, columns: int, rows: int, fresh: bool = False) -> dict:
        _lesson, lab, ticket, exercise = self._lab(attempt_id)
        return lab.open(ticket, exercise, columns, rows, fresh)

    def lab_prepare(self, attempt_id: str) -> dict:
        return self._lab(attempt_id)[1].prepare()

    def lab_read(self, attempt_id: str, position: int) -> dict:
        _lesson, lab, ticket, _exercise = self._lab(attempt_id)
        return lab.read(ticket, position)

    def lab_write(self, attempt_id: str, text: str) -> dict:
        _lesson, lab, ticket, _exercise = self._lab(attempt_id)
        return lab.write(ticket, text)

    def lab_resize(self, attempt_id: str, columns: int, rows: int) -> dict:
        _lesson, lab, ticket, _exercise = self._lab(attempt_id)
        return lab.resize(ticket, columns, rows)

    def lab_page(self, attempt_id: str) -> dict:
        _lesson, lab, ticket, exercise = self._lab(attempt_id)
        return lab.page(ticket, exercise)

    def lab_check(self, attempt_id: str) -> dict:
        lesson, lab, ticket, exercise = self._lab(attempt_id)
        found = lab.check(ticket, exercise)
        with self.lock:
            self._current(attempt_id, "ticket")
            if all(goal.passed for goal in found):
                self._leave_machine()
                with lesson.game.lock:
                    xp = rewards.record_review_star(lesson.state, lesson.level.id, lesson.game.clock())
                    spaced.set_machine(lesson.state, lesson.level.id, False)
                    lesson.game.save()
                self.won = {"lesson": lesson.name(), "xp": xp, "rank_up": self._rank_up(xp)}
                self.phase = "done"
            return {**self.view(), "goals": [goal.passed for goal in found],
                    "note": next((goal.note for goal in found if goal.note), "")}

    def _leave_machine(self) -> None:
        """Arruma a máquina, se ainda for a nossa: entretanto pode estar lá a de um nível."""
        if self.phase == "ticket":
            lesson, index = self.machine
            if lesson.game.lab.wanted == ("spaced", self.id, index):
                lesson.game.lab.leave()

    # --- o que o browser vê -----------------------------------------------------------------

    def view(self) -> dict:
        narrative = self.career.own.narrative
        view = {"view": "spaced", "header": self.career.header(), "attempt": self.id, "phase": self.phase,
                "total": len(self.queue), "decided": len(self.answers),
                "texts": self.career.area.texts, "area": self.career.area.name}
        if self.phase == "ticket":
            lesson, index = self.machine
            exercise = lesson.level.exercises[index]
            return {**view, "lesson": lesson.name(), "speaker": narrative.spaced_line("maquina", index),
                    "ticket": {**self._sender(lesson, index), "type": "lab", "prompt": exercise.prompt.strip(),
                               "evidence": exercise.evidence.strip("\n"), "goals": [goal.name for goal in exercise.goals],
                               "page": exercise.page, "channel": "Máquina avariada"}}
        if self.phase == "done":
            return {**view, "speaker": narrative.spaced_line("fim", len(self.answers)),
                    "result": {"answers": self.answers, "won": self.won, "machines": self._owed(),
                               "week_counted": self.week_counted, "next": self.card()}}
        lesson, ref, question = self._question()
        if isinstance(question, review.Report):
            view["report"] = {"title": question.title, "evidence": question.evidence, "lines": list(question.lines),
                              "from": narrative.say(lesson.game.area.reviewer, "")}
        else:
            index = int(ref[2:]) - 1 if ref.startswith("ex") else 0
            view["ticket"] = {**self._sender(lesson, index), "type": question.type, "prompt": question.prompt.strip(),
                              "evidence": question.evidence.strip("\n"), "channel": CHANNEL,
                              **question_fields(question, self.options, self.items)}
        if self.phase == "question":
            return {**view, "speaker": narrative.spaced_line("inicio", self.position)}
        moment = "certo" if self.feedback["correct"] else "errado"
        return {**view, "speaker": narrative.spaced_line(moment, self.position), "feedback": self.feedback,
                "lesson": lesson.name(), "wiki": lesson.game.wiki(lesson.level)}

    @staticmethod
    def _sender(lesson: Lesson, index: int) -> dict:
        story = lesson.game.narrative
        who = story.sender(lesson.level.id, index)
        return {"from": {"id": who, "name": story.characters[who]["nome"], "role": story.characters[who]["papel"]}}
