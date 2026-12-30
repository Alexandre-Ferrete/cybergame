"""Adaptador entre a lógica do jogo e a interface web.

Não conhece HTTP nem FastAPI: recebe valores simples e devolve dicionários prontos para
JSON. As regras (correção, desbloqueio, XP, semana, raid) vêm todas dos módulos de lógica.
As respostas certas nunca saem daqui antes de o jogador responder.
"""

import random
import secrets
import threading
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from .. import art, delivery, events, grading, practice, progress, raid, results, rewards, runner, sheet, spaced, weekly, workspace
from ..areas import Area, load_area
from ..model import Exercise, Level, zone_number
from .errors import GameError
from .lab_desk import LabDesk
from .narrative import Narrative
from .review_desk import SURVEY_REF, ReviewDesk

FORMAT = "web"                    # campo format do registo: distingue esta interface da do terminal
MAX_TEXT = 200_000                # caracteres de um ficheiro do jogador escrito no browser
TRUEFALSE_LABELS = ("Verdadeiro", "Falso")
PRACTICAL_TYPES = ("code", "mission", "lab")
CHANNELS = {
    "choice": "Alerta", "truefalse": "Alegação a verificar", "short": "Pedido de informação",
    "order": "Procedimento", "code": "Pedido de ferramenta", "mission": "Trabalho de campo",
    "shell": "Terminal", "lab": "Máquina avariada",
}
OUTCOME_LABELS = {"contido": "CONTIDO", "contido_com_perdas": "CONTIDO COM PERDAS",
                  "comprometido": "COMPROMETIDO"}
BEST_PLAY_REASONS = {"blocked": "travou o atacante", "delayed": "atrasou o atacante",
                     "resolved": "resolveu o que o atacante deixou"}
CONFLICT = ("O ficheiro mudou fora do browser. Recarrega-o para veres essa versão, "
            "ou guarda por cima se a tua é a certa.")


def misses_allowed(total: int) -> int:
    """Quantas falhas à primeira aguenta a integridade de um boss: até aí há bónus."""
    return max((n for n in range(total + 1) if grading.ratio(total - n, total) >= grading.PASS_RATIO), default=0)


def needed_to_pass(total: int) -> int:
    """Quantos exercícios têm de ficar resolvidos, à primeira ou não."""
    return next(solved for solved in range(total + 1) if solved == total or grading.passed(total - solved, total))


def is_required(level: Level, exercise: Exercise) -> bool:
    """Num boss, o código tem de ficar resolvido: é a parte que não se copia das respostas mostradas."""
    return level.kind == "zone_boss" and exercise.type == "code"


def can_pass(level: Level, dropped: set[int]) -> bool:
    """O nível ainda pode fechar com estes exercícios por resolver?"""
    return (grading.passed(len(dropped), len(level.exercises))
            and not any(is_required(level, level.exercises[index]) for index in dropped))


def shuffled(exercise: Exercise, rng: random.Random) -> tuple[tuple[int, ...], tuple[str, ...]]:
    """A ordem em que se mostram as opções e os passos: (opções, passos)."""
    if exercise.type == "choice":
        return tuple(rng.sample(range(len(exercise.options)), len(exercise.options))), ()
    if exercise.type == "order":
        shown = list(exercise.items)
        while tuple(shown) == exercise.items:
            rng.shuffle(shown)
        return (), tuple(shown)
    return (), ()


def question_fields(exercise: Exercise, options: tuple[int, ...], items: tuple[str, ...]) -> dict:
    """O que o browser precisa para desenhar uma pergunta. Nada aqui diz qual é a resposta certa."""
    if exercise.type == "choice":
        return {"options": [exercise.options[position] for position in options]}
    if exercise.type == "order":
        return {"items": list(items)}
    if exercise.type == "shell":
        return {"shell": {"host": exercise.host, "expect": exercise.expect,
                          "commands": [{"input": c.input, "output": c.output.strip("\n")} for c in exercise.commands]}}
    return {}


def read_answer(exercise: Exercise, options, items, choice=None, value=None, text=None, order=None) -> tuple:
    """A resposta do browser: (como grading.grade a quer, como se mostra ao jogador)."""
    invalid = GameError("Resposta incompleta ou inválida.", 400)
    if exercise.type == "choice":
        if choice is None or not 0 <= choice < len(options):
            raise invalid
        return options[choice], exercise.options[options[choice]]
    if exercise.type == "truefalse":
        if value is None:
            raise invalid
        return value, TRUEFALSE_LABELS[0 if value else 1]
    if exercise.type in ("short", "shell"):
        if text is None or not text.strip():
            raise invalid
        return text, text.strip()
    if exercise.type == "order":
        if order is None or sorted(order) != list(range(len(items))):
            raise invalid
        given = tuple(items[position] for position in order)
        return given, " → ".join(given)
    raise GameError("Esse passo não se aplica a este ticket.")


def read_player_file(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError:
        raise GameError(f"O ficheiro {path} não está em UTF-8. Abre-o no teu editor e grava-o em UTF-8.") from None
    except OSError as exc:
        raise GameError(f"Não foi possível ler {path} ({type(exc).__name__}).") from None


DEFAULT_AREA = load_area(Path(__file__).resolve().parent.parent.parent / "conteudo" / "cyber")


class Attempt:
    """Um nível aberto no browser. Vive só em memória; a sessão guardada está no estado."""

    def __init__(self, level: Level, session: dict | None) -> None:
        self.id = secrets.token_hex(8)
        self.level = level
        self.queue = list(session["queue"]) if session else list(range(len(level.exercises)))
        self.missed: set[int] = set(session["missed"]) if session else set()
        self.dropped: set[int] = set(session.get("dropped", ())) if session else set()   # ficaram por resolver
        self.postponed: set[int] = set()  # máquinas adiadas uma vez: ainda não é falhar
        self.kept: list[int] = []         # máquinas já resolvidas numa tentativa anterior
        if level.guess is not None:       # baralhadas em cada abertura, para não se decorar o sítio
            count = len(level.guess.options)
            self.guess_order = random.sample(range(count), count)
        self.resumed = session is not None
        self.phase = "ticket"             # intro, guess, ticket, feedback ou done
        self.options: tuple[int, ...] = ()
        self.items: tuple[str, ...] = ()
        self.hints = 0
        self.feedback: dict | None = None
        self.outcome: dict | None = None
        self.folder = practice.HOME       # terminal a fingir: onde se está e o que já se escreveu
        self.lines: list[dict] = []
        self.file_text: str | None = None  # último conteúdo do ficheiro que o browser recebeu
        self.cancel: threading.Event | None = None


class WebGame:
    def __init__(self, levels: list[Level], raids, state: dict, state_path: Path, warning: str | None = None,
                 clock: Callable[[], datetime] = datetime.now, rng: random.Random | None = None,
                 narrative: Narrative | None = None, reviews=(), intros=None, tags=None,
                 area: Area = DEFAULT_AREA, lab_desk: LabDesk | None = None) -> None:
        self.area = area
        self.all_levels = levels             # com os que um capítulo comum substitui: contam para a revisão de turno
        self.levels = [level for level in levels if level.id not in area.replaced]
        self.stands_in: Callable[[str], bool] = lambda level_id: False   # o nível comum que o substitui está feito?
        self.raids = list(raids)
        self.state = state
        self.state_path = state_path
        self.warning = warning
        self.clock = clock
        self.rng = rng or random.Random()
        self.narrative = narrative or Narrative(area.story)
        self.save_error: str | None = None
        self.attempt: Attempt | None = None
        self.raid_state: raid.RaidState | None = None
        self.raid_round = 0
        self.raid_notice = ""
        self.lock = threading.RLock()    # o servidor atende pedidos em várias threads
        self.events_path = workspace.events_file(state_path)
        self.review = ReviewDesk(self, reviews)
        self.lab = lab_desk or LabDesk()
        self.intros = intros or {}       # id do nível -> cenas (intro_content)
        self.results = results.Recorder(state_path, tags or {}, clock())
        self.tally = self._tally         # um percurso com capítulos comuns põe aqui as suas contas (career.py)
        self.more_to_play: Callable[[], bool] = lambda: False
        self.listeners: list[Callable] = []     # chamados com (jogo, nível) quando um nível conta para a semana
        self.record_event("app_start")
        if self.sync_week():
            self.save()

    # --- estado, registo e semana -------------------------------------------------

    def save(self) -> None:
        try:
            progress.save(self.state_path, self.state)
            self.save_error = None
        except OSError:
            self.save_error = (f"Não foi possível gravar o progresso em {self.state_path}. "
                               "O jogo continua, mas o que fizeres pode perder-se.")

    def record_event(self, kind: str, level_id: str | None = None, **fields) -> None:
        try:
            events.append(self.events_path, events.make_event(self.clock(), kind, level_id, **fields))
        except OSError:
            pass  # o registo nunca estraga o jogo

    def sync_week(self) -> bool:
        week = self.state["weekly"]
        was_idle = week["idle"]
        closed = weekly.set_idle(week, progress.all_done(self.levels, self.state) and not self.more_to_play(),
                                 self.clock().date())
        return bool(closed) or week["idle"] != was_idle

    def level(self, level_id: str) -> Level:
        for level in self.levels:
            if level.id == level_id:
                return level
        raise GameError("Esse nível não existe.", 404)

    # --- cabeçalho e hub ------------------------------------------------------------

    def is_unlocked(self, level: Level) -> bool:
        """Cada mundo é um capítulo: o primeiro nível está sempre aberto, os outros exigem o anterior,
        concluído ou deixado para trás. O projeto final dá o maior prémio: exige o mundo todo concluído."""
        if level.kind == "world_boss":
            return not progress.missing_before(self.levels, self.state, level)
        before = [other for other in self.levels[:self.levels.index(level)] if other.world == level.world]
        return not before or progress.is_passed(self.state, before[-1].id) or progress.is_left(self.state, before[-1].id)

    @staticmethod
    def _locked(level: Level) -> str:
        return ("O projeto final só abre com todos os outros níveis do capítulo concluídos."
                if level.kind == "world_boss" else
                "Esse ticket ainda está bloqueado: resolve primeiro o anterior, ou segue em frente a partir dele.")

    def _opens_next(self, level: Level) -> bool:
        """Seguir em frente a partir daqui abre outro nível? No fim do capítulo, ou antes do projeto final, não."""
        after = [other for other in self.levels[self.levels.index(level) + 1:] if other.world == level.world]
        return bool(after) and after[0].kind != "world_boss"

    def _tally(self) -> tuple[int, int, int]:
        return (self.state["xp"], sum(progress.is_passed(self.state, level.id) for level in self.levels),
                len(self.levels))

    def header(self) -> dict:
        xp, done, total = self.tally()
        floor = max(threshold for threshold, _ in rewards.RANKS if threshold <= xp)
        following = rewards.next_rank(xp)
        week = weekly.status(self.state["weekly"])
        return {
            "rank": self.area.say(rewards.rank(xp)),
            "xp": xp,
            "xp_floor": floor,
            "xp_next": following[1] if following else None,
            "rank_next": self.area.say(following[0]) if following else None,
            "levels_done": done,
            "levels_total": total,
            "week": week,
            "goal_range": [weekly.MIN_GOAL, weekly.MAX_GOAL],
            "warning": self.warning,
            "save_error": self.save_error,
        }

    def hub(self) -> dict:
        with self.lock:
            if self.sync_week():
                self.save()
            session = self._session_level()
            cards = [self.level_card(level) for level in self.levels]
            following = next((card for status in ("open", "left") for card in cards if card["status"] == status), None)
            done = sum(card["status"] == "done" for card in cards)
            key = "hub_inicio" if done == 0 else "hub_meio" if following else "hub_fim"
            return {
                "view": "hub",
                "header": self.header(),
                "speaker": self.narrative.say(self.narrative.fallback, self.narrative.general[key]),
                "levels": cards,
                "worlds": {str(level.world): self.area.worlds.get(level.world, "") for level in self.levels},
                "next": following["id"] if following else None,
                "session": session.id if session else None,
                "raids": [{"id": item.id, "title": item.title, "briefing": item.briefing} for item in self.raids],
                "review": self.review.card(),
                "texts": self.area.texts, "area": self.area.name,
            }

    def sheet(self) -> dict:
        """A ficha desta área: atributos e livro (docs/ficha.md)."""
        with self.lock:
            view = sheet.build(self.levels, self.state, self.results.entries, self.results.tags, self.intros)
            view["rank"] = self.area.say(view["rank"])
            return view

    def answered(self) -> tuple[dict, dict]:
        """Etiquetas e resultados, para o mapa do roadmap, que junta várias áreas."""
        with self.lock:
            return self.results.tags, {name: dict(entry) for name, entry in self.results.entries.items()}

    def _session_level(self) -> Level | None:
        return next((level for level in self.levels if progress.get_session(self.state, level)), None)

    def level_card(self, level: Level) -> dict:
        passed = progress.is_passed(self.state, level.id)
        unlocked = self.is_unlocked(level)
        return {
            "id": level.id, "number": level.number, "world": level.world, "zone": zone_number(level.number),
            "title": level.title, "kind": level.kind, "minutes": level.minutes,
            "status": "done" if passed else "locked" if not unlocked
            else "left" if progress.is_left(self.state, level.id) else "open",
            "stars": progress.best_stars(self.state, level.id),
        }

    # --- níveis -----------------------------------------------------------------------

    def open_level(self, level_id: str) -> dict:
        with self.lock:
            level = self.level(level_id)
            if not self.is_unlocked(level):
                raise GameError(self._locked(level), 403)
            self._cancel_checks()
            self.lab.leave()
            if level.kind == "world_boss":
                self.attempt = None
                return self._world_boss_view(level)
            session = progress.get_session(self.state, level)
            attempt = self.attempt = Attempt(level, session)
            if session is None and not progress.is_passed(self.state, level.id):
                self._keep_solved(attempt)
            self.record_event("level_start", level.id, format=FORMAT, resumed=session is not None)
            if not attempt.queue:         # sessão guardada depois do último ticket
                self._finish(attempt)
            elif session is not None:
                self._show_ticket(attempt)
            else:
                attempt.phase = "intro"
                self.record_event("screen", level.id, name="intro")
            return self.level_view()

    def _keep_solved(self, attempt: Attempt) -> None:
        """Um nível por passar não pede outra vez as máquinas já resolvidas: repetem-se só as que faltam."""
        tags = self.results.tags.get(attempt.level.id, ())
        kept = [index for index in attempt.queue if attempt.level.exercises[index].type == "lab" and tags
                and self.results.entries.get(tags[index].id, {}).get("last_ok")]
        if len(kept) < len(attempt.queue):
            attempt.kept = kept
            attempt.queue = [index for index in attempt.queue if index not in kept]

    def _current(self, attempt_id: str, *phases: str) -> Attempt:
        attempt = self.attempt
        if attempt is None or attempt.id != attempt_id:
            raise GameError("Este turno já não está aberto. Volta ao início e abre o ticket outra vez.")
        if phases and attempt.phase not in phases:
            raise GameError("Esse passo já foi dado.")
        return attempt

    def _practical(self, attempt_id: str, *types: str) -> tuple[Attempt, int, Exercise]:
        attempt = self._current(attempt_id, "ticket")
        index = attempt.queue[0]
        exercise = attempt.level.exercises[index]
        if exercise.type not in (types or PRACTICAL_TYPES):
            raise GameError("Esse passo não se aplica a este ticket.")
        return attempt, index, exercise

    def _show_ticket(self, attempt: Attempt) -> None:
        index = attempt.queue[0]
        exercise = attempt.level.exercises[index]
        attempt.phase, attempt.feedback, attempt.hints = "ticket", None, 0
        attempt.options, attempt.items = shuffled(exercise, self.rng)
        attempt.file_text = None
        attempt.folder, attempt.lines = practice.HOME, []
        self.record_event("screen", attempt.level.id, name="question", index=index)

    def advance(self, attempt_id: str) -> dict:
        """Passa da introdução, do palpite ou do feedback ao ticket seguinte, ou ao resultado."""
        with self.lock:
            attempt = self._current(attempt_id, "intro", "guess", "feedback")
            if attempt.phase == "intro" and attempt.level.guess is not None:
                attempt.phase = "guess"
                self.record_event("screen", attempt.level.id, name="guess")
            elif attempt.queue:
                self._show_ticket(attempt)
            else:
                self._finish(attempt)
            return self.level_view()

    def guess(self, attempt_id: str, option: int) -> dict:
        with self.lock:
            attempt = self._current(attempt_id, "guess")
            guess = attempt.level.guess
            if attempt.feedback is not None or not 0 <= option < len(guess.options):
                raise GameError("Esse palpite não é válido.", 400)
            real = attempt.guess_order[option]
            self.record_event("decision", attempt.level.id, type="guess", option=real, scored=False)
            attempt.feedback = {"chosen": option, "consequence": guess.consequences[real], "teach": guess.teach,
                                "diagram": self._diagram(guess.diagram)}
            return self.level_view()

    def answer(self, attempt_id: str, choice: int | None = None, value: bool | None = None,
               text: str | None = None, order: list[int] | None = None) -> dict:
        with self.lock:
            attempt = self._current(attempt_id, "ticket")
            exercise = attempt.level.exercises[attempt.queue[0]]
            given, shown = read_answer(exercise, attempt.options, attempt.items, choice, value, text, order)
            if exercise.files and not self._try_line(attempt, exercise, shown):
                return self.level_view()
            self._resolve(attempt, grading.grade(exercise, given), given=shown)
            return self.level_view()

    def _try_line(self, attempt: Attempt, exercise: Exercise, line: str) -> bool:
        """Uma linha no terminal a fingir. Um engano não conta: fica no ecrã, com a resposta e uma dica."""
        reply = practice.run(exercise.files, attempt.folder, line)
        solved = practice.solves(exercise.files, exercise.answers[0], reply)
        if not solved:
            before, attempt.folder = attempt.folder, reply.folder
            tip = practice.tip(exercise.answers[0], reply, len(attempt.lines) + 1)
            attempt.lines.append({"host": practice.prompt(exercise.host, before), "input": line, "output": reply.output, "tip": tip})
        return solved

    def mission(self, attempt_id: str, text: str | None) -> dict:
        """Valida uma missão. O texto colado é verificado aqui e não é guardado em lado nenhum."""
        with self.lock:
            attempt, _index, exercise = self._practical(attempt_id, "mission")
            if grading.grade(exercise, True if exercise.confirm else text or ""):
                self._resolve(attempt, True)
                return self.level_view()
            return {**self.level_view(), "notice": "Ainda não é isto. Confirma o comando e cola o resultado completo."}

    def hint(self, attempt_id: str) -> dict:
        with self.lock:
            attempt, _index, exercise = self._practical(attempt_id)
            attempt.hints = min(attempt.hints + 1, self._help(attempt, exercise)["hints_total"])
            return self._help(attempt, exercise)

    @staticmethod
    def _help(attempt: Attempt, exercise: Exercise) -> dict:
        """As pistas já pedidas. Depois da última vem um caso parecido, resolvido, se o houver."""
        return {"hints": list(exercise.hints[: attempt.hints]),
                "hints_total": len(exercise.hints) + bool(exercise.example), "has_example": bool(exercise.example),
                "example": exercise.example if attempt.hints > len(exercise.hints) else ""}

    def skip(self, attempt_id: str) -> dict:
        with self.lock:
            attempt, _index, _exercise = self._practical(attempt_id)
            self._cancel_checks()
            self._resolve(attempt, False, skipped=True)
            return self.level_view()

    # --- código -------------------------------------------------------------------------

    def _code_path(self, attempt: Attempt, index: int, exercise: Exercise) -> Path:
        path = workspace.code_file(self.state_path, attempt.level, index)
        try:
            runner.ensure_file(path, exercise)
        except OSError as exc:
            raise GameError(f"Não foi possível criar {path} ({type(exc).__name__}).") from None
        return path

    def _write_file(self, path: Path, text: str, known: str | None, force: bool) -> None:
        """Grava o texto do browser, sem apagar o que tiver sido escrito noutro editor."""
        if len(text) > MAX_TEXT:
            raise GameError("O texto é demasiado grande.", 413)
        text = text.replace("\r\n", "\n")
        if path.exists() and not force:
            on_disk = read_player_file(path)
            if on_disk not in (known, text):
                raise GameError(CONFLICT, 412)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text.encode("utf-8"))
        except (OSError, UnicodeEncodeError) as exc:
            raise GameError(f"Não foi possível gravar {path} ({type(exc).__name__}).") from None

    def reload_code(self, attempt_id: str) -> dict:
        with self.lock:
            attempt, index, exercise = self._practical(attempt_id, "code")
            attempt.file_text = read_player_file(self._code_path(attempt, index, exercise))
            return {"text": attempt.file_text}

    def save_code(self, attempt_id: str, text: str, force: bool = False) -> dict:
        with self.lock:
            attempt, index, exercise = self._practical(attempt_id, "code")
            self._write_file(self._code_path(attempt, index, exercise), text, attempt.file_text, force)
            attempt.file_text = text.replace("\r\n", "\n")
            return {"ok": True}

    def check_code(self, attempt_id: str) -> dict:
        """Corre os testes sobre o ficheiro em disco, sem prender os outros pedidos."""
        with self.lock:
            attempt, index, exercise = self._practical(attempt_id, "code")
            if attempt.cancel is not None:
                raise GameError("Já há testes a correr.")
            path = self._code_path(attempt, index, exercise)
            cancel = attempt.cancel = threading.Event()
        try:
            report = runner.run_checks(path, exercise, cancel=cancel)
        finally:
            with self.lock:
                if attempt.cancel is cancel:
                    attempt.cancel = None
        with self.lock:
            if cancel.is_set() or self.attempt is not attempt or attempt.phase != "ticket":
                raise GameError("Este turno já não está aberto. Volta ao início e abre o ticket outra vez.")
            if report.passed:
                self._resolve(attempt, True)
            view = self.level_view()
            view["report"] = {
                "status": report.status, "message": report.message,
                "results": [{"name": r.name, "passed": r.passed, "detail": r.detail, "call": r.call, "note": r.note}
                            for r in report.results],
            }
            return view

    # --- laboratório ------------------------------------------------------------------------

    def _lab_ticket(self, attempt_id: str) -> tuple[Attempt, tuple, Exercise]:
        with self.lock:
            attempt, index, exercise = self._practical(attempt_id, "lab")
            return attempt, (attempt.id, index, len(attempt.queue)), exercise

    def lab_open(self, attempt_id: str, columns: int, rows: int, fresh: bool = False) -> dict:
        _attempt, ticket, exercise = self._lab_ticket(attempt_id)
        return self.lab.open(ticket, exercise, columns, rows, fresh)

    def lab_prepare(self, attempt_id: str) -> dict:
        self._lab_ticket(attempt_id)
        return self.lab.prepare()

    def lab_read(self, attempt_id: str, position: int) -> dict:
        return self.lab.read(self._lab_ticket(attempt_id)[1], position)

    def lab_write(self, attempt_id: str, text: str) -> dict:
        return self.lab.write(self._lab_ticket(attempt_id)[1], text)

    def lab_resize(self, attempt_id: str, columns: int, rows: int) -> dict:
        return self.lab.resize(self._lab_ticket(attempt_id)[1], columns, rows)

    def lab_page(self, attempt_id: str) -> dict:
        return self.lab.page(*self._lab_ticket(attempt_id)[1:])

    def lab_check(self, attempt_id: str) -> dict:
        """Vê, dentro da máquina, que objetivos estão cumpridos. Verificar não custa nada."""
        attempt, ticket, exercise = self._lab_ticket(attempt_id)
        found = self.lab.check(ticket, exercise)
        with self.lock:
            if self._lab_ticket(attempt_id)[:2] != (attempt, ticket):
                raise GameError("Este ticket já não está aberto.")
            if all(goal.passed for goal in found):
                self._resolve(attempt, True)
            return {**self.level_view(), "goals": [goal.passed for goal in found],
                    "note": next((goal.note for goal in found if goal.note), "")}

    def _cancel_checks(self) -> None:
        if self.attempt is not None and self.attempt.cancel is not None:
            self.attempt.cancel.set()

    def close(self) -> None:
        """Fim do servidor: termina uma execução de testes que ainda esteja a correr."""
        with self.lock:
            self._cancel_checks()
        self.lab.close()

    # --- resolução e resultado ------------------------------------------------------------

    def _resolve(self, attempt: Attempt, correct: bool, skipped: bool = False, given: str = "") -> None:
        level = attempt.level
        index = attempt.queue.pop(0)
        exercise = level.exercises[index]
        if exercise.type == "lab":
            self.lab.leave()
            if skipped and index not in attempt.postponed | attempt.missed:
                self._postpone(attempt, index)
                return
        self.record_event("decision", level.id, index=index, type=exercise.type, scored=True,
                          correct=correct, skipped=skipped)
        if index not in attempt.missed:  # numa repetição a solução já foi vista: não conta
            self.results.add(level.id, index, correct, self.clock(), attempt.hints)
        dropped = skipped and index in attempt.postponed | attempt.missed  # segundo salto: sai da fila de vez
        if dropped:
            attempt.missed.add(index)
            attempt.dropped.add(index)
        if not correct and not dropped:
            attempt.missed.add(index)
            self._requeue(attempt, index, exercise)
        is_boss = level.kind == "zone_boss"
        result = "correct" if correct else "dropped" if dropped else "skipped" if skipped else "wrong"
        stamps = {"correct": self.area.say("BLOQUEADO" if is_boss else "MITIGADO"), "wrong": self.area.say("FALHA DE SEGURANÇA"),
                  "skipped": "ADIADO", "dropped": "ARQUIVADO"}
        notes = {"correct": "", "wrong": "O ticket volta à fila.",
                 "skipped": "Conta como falhado à primeira e volta no fim. Se o adiares outra vez, fica por resolver.",
                 "dropped": "Fica por resolver e não volta a aparecer neste turno."}
        attempt.phase = "feedback"
        attempt.feedback = {
            "result": result, "stamp": stamps[result], "note": notes[result], "given": given,
            # Quem salta não vê nem a solução nem a explicação; code e mission nunca mostram a solução.
            "correct_text": grading.correct_answer_text(exercise) if result == "wrong" else "",
            "why": "" if skipped else exercise.explanation.strip(),
            "rule": "" if skipped else exercise.teach.strip(),
            "diagram": None if skipped else self._diagram(exercise.diagram),
            "shell_result": exercise.result.strip("\n") if correct else "",
            "speaker": self.narrative.reaction(level.id, index, correct),
            "index": index,
        }
        self._save_session(attempt)
        self.save()
        self.record_event("screen", level.id, name="feedback", index=index)

    def _save_session(self, attempt: Attempt) -> None:
        """Só há uma sessão guardada: a de outro nível perde-se. Um boss perdido assim já teve a primeira tentativa."""
        old = self._session_level()
        if old is not None and old.id != attempt.level.id:
            self._count_abandoned(old, self.state["session"]["missed"])
        progress.save_session(self.state, attempt.level.id, attempt.queue, sorted(attempt.missed), self.clock(),
                              sorted(attempt.dropped))

    def _count_abandoned(self, level: Level, missed) -> None:
        if level.kind == "zone_boss" and missed:
            rewards.entry_of(self.state, level.id)["attempts"] += 1

    def _postpone(self, attempt: Attempt, index: int) -> None:
        """Adiar uma máquina não é falhar: ela volta no fim, e só conta se for adiada outra vez."""
        attempt.postponed.add(index)
        attempt.queue.append(index)
        attempt.phase = "feedback"
        attempt.feedback = {"result": "skipped", "stamp": "ADIADO", "given": "", "correct_text": "", "why": "", "rule": "",
                            "note": "Volta no fim e ainda não conta como falhado. Se o adiares outra vez, já conta.",
                            "diagram": None, "shell_result": "", "index": index,
                            "speaker": self.narrative.reaction(attempt.level.id, index, False)}
        self._save_session(attempt)
        self.save()

    @staticmethod
    def _requeue(attempt: Attempt, index: int, exercise: Exercise) -> None:
        """Como no terminal: num boss de caso, o erro volta logo antes do código, que fica para o fim."""
        level = attempt.level
        if level.format == "case" and level.kind == "zone_boss" and exercise.type != "code":
            for position, queued in enumerate(attempt.queue):
                if level.exercises[queued].type == "code":
                    attempt.queue.insert(position, index)
                    return
        attempt.queue.append(index)

    def _finish(self, attempt: Attempt) -> None:
        level, state, now = attempt.level, self.state, self.clock()
        total = len(level.exercises)
        first_try = total - len(attempt.missed)
        score = grading.ratio(first_try, total)
        missed, unsolved = len(attempt.missed), len(attempt.dropped)
        if level.kind == "zone_boss":
            outcome = rewards.record_zone_boss(state, level.id, score, can_pass(level, attempt.dropped), now,
                                               clean=missed <= misses_allowed(total))
        else:
            outcome = rewards.record_lesson(state, level.id, score, grading.stars(missed, unsolved, total), now)
        attempt.outcome, attempt.phase = outcome, "done"
        self.sync_week()
        progress.clear_session(state)
        self.save()
        if outcome["week_counted"]:
            for tell in self.listeners:
                tell(self, level)
        self.record_event("level_end", level.id, passed=outcome["passed"], score=score,
                          first_try=first_try, total=total)
        self.record_event("screen", level.id, name="result")

    def leave(self, attempt_id: str) -> dict:
        with self.lock:
            if self.attempt is not None and self.attempt.id == attempt_id:
                self._cancel_checks()
                self.lab.leave()
                if self.attempt.phase != "done":
                    self.record_event("level_leave", self.attempt.level.id)
                self.attempt = None
            return self.hub()

    def move_on(self, attempt_id: str) -> dict:
        """Deixa o nível por concluir e abre o seguinte. Não dá estrelas nem XP."""
        with self.lock:
            attempt = self._current(attempt_id)
            if attempt.outcome is not None and attempt.outcome["passed"]:
                raise GameError("Este turno já está fechado.")
            if progress.is_passed(self.state, attempt.level.id):
                return self.leave(attempt_id)
            progress.leave_behind(self.state, attempt.level.id)
            if attempt.phase != "done":
                progress.clear_session(self.state)
                self._count_abandoned(attempt.level, attempt.missed)
            self.save()
            return self.leave(attempt_id)

    def survey(self, ref: str, question: str, value: int) -> dict:
        with self.lock:
            known = {level.id for level in self.levels} | {item.id for item in self.raids} | {SURVEY_REF}
            if ref not in known or question not in dict(events.SURVEY_QUESTIONS) or not 1 <= value <= 5:
                raise GameError("Resposta inválida.", 400)
            self.record_event("survey", ref, question=question, value=value)
            return {"ok": True}

    # --- o que o browser vê -----------------------------------------------------------------

    @staticmethod
    def _diagram(diagram) -> str | None:
        return None if diagram is None else "\n".join(art.diagram_lines(diagram))

    def wiki(self, level: Level) -> dict:
        """O manual: as cenas da intro, a teoria do nível e, num boss, o resumo e os cartões das lições anteriores do capítulo."""
        entries = [{"title": card.title, "text": card.text.strip()} for card in level.cards]
        if level.reference.strip():
            entries.append({"title": "Resumo", "text": level.reference.strip()})
        if level.kind != "lesson":
            entries += [
                {"title": f"Nível {other.number} · {other.title}", "text": other.reference.strip(),
                 "cards": [{"title": card.title, "text": card.text.strip()} for card in other.cards]}
                for other in self.all_levels
                if other.kind == "lesson" and other.world == level.world and other.reference.strip()
                and other.number < level.number
            ]
        return {"scenes": [asdict(scene) for scene in self.intros.get(level.id, ())], "entries": entries,
                "links": [{"label": link.label, "url": link.url} for link in level.links]}

    def level_view(self) -> dict:
        attempt = self.attempt
        level = attempt.level
        total = len(level.exercises)
        allowed = misses_allowed(total)
        missed = len(attempt.missed)
        view = {
            "can_pass": can_pass(level, attempt.dropped), "needed": needed_to_pass(total),
            "view": "level", "header": self.header(), "attempt": attempt.id, "phase": attempt.phase,
            "level": {"id": level.id, "number": level.number, "title": level.title, "kind": level.kind},
            "total": total, "remaining": len(attempt.queue), "first_try_missed": missed,
            "resumed": attempt.resumed, "wiki": self.wiki(level), "integrity": None,
            "can_move_on": not progress.is_passed(self.state, level.id), "opens_next": self._opens_next(level),
        }
        if level.kind == "zone_boss":
            view["integrity"] = {"percent": round(100 * max(0, allowed + 1 - missed) / (allowed + 1)),
                                 "missed": missed, "allowed": allowed}
        if attempt.phase == "intro":
            view["speaker"] = self.narrative.opening(level.id)
            view["intro"] = {"hook": level.hook, "minutes": level.minutes, "tickets": len(attempt.queue), "allowed": allowed,
                             "kept": len(attempt.kept)}
        elif attempt.phase == "guess":
            view["guess"] = {"prompt": level.guess.prompt, "options": [level.guess.options[i] for i in attempt.guess_order],
                             "feedback": attempt.feedback}
        elif attempt.phase == "ticket":
            view["ticket"] = self._ticket(attempt)
        elif attempt.phase == "feedback":
            view["feedback"] = {**attempt.feedback, "last": not attempt.queue}
            view["prompt"] = level.exercises[attempt.feedback["index"]].prompt.strip()
        else:
            view["result"] = self._result(attempt)
        return view

    def _ticket(self, attempt: Attempt) -> dict:
        """O ticket em curso. Nada aqui diz qual é a resposta certa."""
        level, index = attempt.level, attempt.queue[0]
        exercise = level.exercises[index]
        sender = self.narrative.characters[self.narrative.sender(level.id, index)]
        ticket = {
            "code": f"#{level.number:03d}-{index + 1:02d}", "channel": CHANNELS[exercise.type],
            "type": exercise.type, "prompt": exercise.prompt.strip(), "retry": index in attempt.missed,
            "from": {"id": self.narrative.sender(level.id, index), "name": sender["nome"], "role": sender["papel"]},
            "evidence": exercise.evidence.strip("\n"),
            **self._help(attempt, exercise),
            "skip": "last" if index in attempt.postponed | attempt.missed else "free" if exercise.type == "lab" else "counts",
            "skip_fails": not can_pass(level, attempt.dropped | {index}), "required": is_required(level, exercise),
        }
        ticket |= question_fields(exercise, attempt.options, attempt.items)
        if exercise.files:
            shell = ticket["shell"]
            ticket["shell"] = {**shell, "host": practice.prompt(exercise.host, attempt.folder), "free": True,
                               "commands": [{**c, "host": exercise.host} for c in shell["commands"]] + attempt.lines}
        if exercise.type == "mission":
            ticket["mission"] = {"target": exercise.target, "paste": bool(exercise.patterns)}
        elif exercise.type == "lab":
            ticket["goals"] = [goal.name for goal in exercise.goals]
            ticket["page"] = exercise.page
        elif exercise.type == "code":
            path = self._code_path(attempt, index, exercise)
            if attempt.file_text is None:
                attempt.file_text = read_player_file(path)
            ticket["code_file"] = {"path": str(path), "text": attempt.file_text, "function": exercise.function,
                                   "start": exercise.starter}
        return ticket

    def _result(self, attempt: Attempt) -> dict:
        level, outcome = attempt.level, attempt.outcome
        failed = [level.exercises[index].prompt.strip().splitlines()[0] for index in sorted(attempt.missed)]
        position = self.levels.index(level) + 1
        following = self.levels[position] if position < len(self.levels) else None
        if following is not None and (progress.is_passed(self.state, following.id) or not self.is_unlocked(following)):
            following = progress.next_level(self.levels, self.state)
        return {
            "passed": outcome["passed"], "stars": outcome["stars"], "xp": outcome["xp"],
            "first_try": len(level.exercises) - len(failed), "total": len(level.exercises), "failed": failed,
            "unsolved": len(attempt.dropped),
            "required_left": any(is_required(level, level.exercises[index]) for index in attempt.dropped),
            "loot": self._loot(level, outcome["loot"]),
            "rank_up": self._rank_up(outcome["xp"]),
            "week_counted": outcome["week_counted"],
            "review": {"star": progress.has_review_star(self.state, level.id), "days": spaced.STAR_INTERVAL,
                       "machine": any(exercise.type == "lab" for exercise in level.exercises)},
            "next": None if following is None else
            {"id": following.id, "number": following.number, "title": following.title, "teaser": following.teaser},
            "survey": [{"id": name, "text": text} for name, text in events.SURVEY_QUESTIONS],
        }

    def _rank_up(self, earned: int) -> str | None:
        xp = self.tally()[0]
        after = rewards.rank(xp)
        return self.area.say(after) if after != rewards.rank(xp - earned) else None

    @staticmethod
    def _loot(level: Level, loot: list[dict]) -> list[dict]:
        names = {"card": ("Cartão de consulta", level.title)}
        if level.boss is not None:
            names |= {"tool": ("Ferramenta", level.boss.tool), "flag": ("Flag", level.boss.flag),
                      "lab_node": ("Nó do laboratório", level.boss.lab_node), "title": ("Título", level.boss.title)}
        return [{"kind": names[item["kind"]][0], "name": names[item["kind"]][1]} for item in loot]

    # --- boss de mundo ----------------------------------------------------------------------

    def _world_boss(self, level_id: str) -> tuple[Level, Path]:
        level = self.level(level_id)
        if level.kind != "world_boss":
            raise GameError("Esse nível não é um boss de mundo.", 400)
        if not self.is_unlocked(level):
            raise GameError(self._locked(level), 403)
        path = workspace.delivery_file(self.state_path, level)
        try:
            delivery.write_delivery(path, level)
        except OSError as exc:
            raise GameError(f"Não foi possível criar {path} ({type(exc).__name__}).") from None
        return level, path

    def _world_boss_view(self, level: Level) -> dict:
        _level, path = self._world_boss(level.id)
        text = read_player_file(path)
        stored = self.state["world_bosses"].get(level.id)
        return {
            "view": "world_boss", "header": self.header(),
            "level": {"id": level.id, "number": level.number, "title": level.title, "kind": level.kind},
            "speaker": self.narrative.opening(level.id), "wiki": self.wiki(level),
            "statement": level.boss.statement.strip(), "criteria": list(level.boss.criteria),
            "path": str(path), "text": text, "delivered": stored,
            "answered": text.strip() != delivery.delivery_text(level).strip(),
        }

    def save_delivery(self, level_id: str, text: str, known: str, force: bool = False) -> dict:
        with self.lock:
            level, path = self._world_boss(level_id)
            self._write_file(path, text, known.replace("\r\n", "\n"), force)
            return self._world_boss_view(level)

    def deliver(self, level_id: str, grade: str = "", note: str = "", confirm: bool = False) -> dict:
        """Marca a entrega, ou atualiza a nota do tutor num boss já entregue."""
        with self.lock:
            level, path = self._world_boss(level_id)
            view = self._world_boss_view(level)
            if not view["answered"] and view["delivered"] is None and not confirm:
                raise GameError("O ficheiro de entrega ainda não tem resposta.", 412)
            outcome = rewards.record_world_boss(self.state, level.id, self.clock(), grade=grade.strip(),
                                                note=note.strip(), path=str(path))
            self.sync_week()
            self.save()
            view = self._world_boss_view(level)
            view["outcome"] = {"first_time": outcome["first_time"], "xp": outcome["xp"],
                               "loot": self._loot(level, outcome["loot"])}
            return view

    # --- inventário e semana ------------------------------------------------------------------

    def inventory(self) -> dict:
        with self.lock:
            owned = self.state["inventory"]
            by_id = {level.id: level for level in self.levels}

            def pick(key: str, kind: str) -> list[Level]:
                return [by_id[i] for i in owned[key] if i in by_id and by_id[i].kind == kind]

            return {
                "view": "inventory", "header": self.header(),
                "cards": [{"title": f"Nível {level.number} · {level.title}", "text": level.reference.strip(),
                           "links": self.wiki(level)["links"]} for level in pick("cards", "lesson")],
                "tools": [{"name": level.boss.tool, "path": str(workspace.tool_dir(self.state_path, level))}
                          for level in pick("tools", "zone_boss")],
                "flags": [level.boss.flag for level in pick("flags", "zone_boss")],
                "lab_nodes": [level.boss.lab_node for level in pick("lab_nodes", "world_boss")],
                "titles": [level.boss.title for level in pick("titles", "world_boss")],
            }

    def set_week(self, goal: int | None = None, paused: bool | None = None) -> dict:
        with self.lock:
            week = self.state["weekly"]
            if goal is not None:
                try:
                    weekly.set_goal(week, goal)
                except ValueError as exc:
                    raise GameError(str(exc), 400) from None
            if paused is not None:
                weekly.set_paused(week, paused, self.clock().date())
            self.save()
            return self.header()

    # --- raid ---------------------------------------------------------------------------------

    def raid_draft(self) -> dict:
        with self.lock:
            if not self.raids:
                raise GameError("Não há simulações no conteúdo.", 404)
            scenario = self.raids[0]
            profile = raid.profile_for_round(scenario, self.raid_round)
            self.raid_state, self.raid_notice = None, ""
            self.record_event("raid_start", scenario.id, profile=profile.id)
            return {
                "view": "raid_draft", "header": self.header(), "title": scenario.title,
                "briefing": scenario.briefing, "pick": raid.DRAFT_SIZE,
                "speaker": self.narrative.say(self.narrative.fallback, self.narrative.general["raid"]),
                # O id do perfil não vai para o browser: diria ao jogador que variante está a enfrentar.
                "profile": {"name": profile.name, "tactics": list(profile.tactics)},
                "controls": [{"id": c.id, "name": c.name, "text": c.text} for c in scenario.controls],
            }

    def raid_begin(self, draft: list[str]) -> dict:
        with self.lock:
            if not self.raids:
                raise GameError("Não há simulações no conteúdo.", 404)
            scenario = self.raids[0]
            profile = raid.profile_for_round(scenario, self.raid_round)
            try:
                self.raid_state = raid.new_raid(scenario, profile.id, draft)
            except ValueError as exc:
                raise GameError(f"Escolha inválida: {exc}.", 400) from None
            for index, control_id in enumerate(self.raid_state.draft):
                self.record_event("raid_draft", scenario.id, control=control_id, index=index)
            return self.raid_view()

    def _raid(self) -> raid.RaidState:
        if self.raid_state is None or self.raid_state.finished:
            raise GameError("Não há nenhuma simulação a decorrer.")
        return self.raid_state

    def raid_act(self, action_id: str) -> dict:
        with self.lock:
            state = self._raid()
            actions = {action.id: action for action in raid.raid_actions(state.scenario, state.draft)}
            if action_id not in actions or raid.action_status(state, action_id) != "available":
                raise GameError("Essa ação não está disponível agora.")
            self.raid_state = state = raid.act(state, action_id)
            self.record_event("raid_action", state.scenario.id, turn=state.turn, action=action_id,
                              type=actions[action_id].kind, ap=state.ap)
            return self.raid_view()

    def raid_end_turn(self) -> dict:
        with self.lock:
            before = self._raid()
            self.raid_state = state = raid.end_turn(before)
            self.record_event("raid_turn", state.scenario.id, turn=before.turn,
                              attacker=state.history[-1].move, ap=before.ap)
            if state.finished:
                summary = raid.summary(state)
                self.record_event("raid_end", state.scenario.id, profile=state.profile, outcome=summary.outcome,
                                  damage=summary.damage, debt=len(summary.debt))
                self.raid_round += 1
            return self.raid_view()

    def raid_leave(self) -> dict:
        with self.lock:
            if self.raids and not (self.raid_state is not None and self.raid_state.finished):
                self.record_event("raid_leave", self.raids[0].id)
            self.raid_state = None
            return self.hub()

    def raid_view(self) -> dict:
        state = self.raid_state
        scenario = state.scenario
        profile = next(p for p in scenario.profiles if p.id == state.profile)
        shown = raid.device_states(state) if state.finished else raid.visible_states(state)
        actions = []
        for action in raid.raid_actions(scenario, state.draft):
            status = raid.action_status(state, action.id)
            if status != "locked":
                actions.append({"id": action.id, "label": action.label, "kind": action.kind,
                                "cost": action.cost, "status": status})
        findings = []
        for finding in state.findings:
            label, evidence, intel = raid.finding_text(scenario, finding)
            findings.append({"turn": finding.turn, "label": label, "evidence": evidence.strip("\n"), "intel": intel})
        view = {
            "view": "raid", "header": self.header(), "id": scenario.id, "title": scenario.title,
            "briefing": scenario.briefing, "profile": profile.name, "turn": state.turn, "turns": scenario.turns,
            "ap": state.ap, "ap_max": scenario.action_points,
            "devices": [{"id": d.id, "name": d.name, "state": shown[d.id]} for d in scenario.devices],
            "actions": actions, "findings": findings,
            "log": [{"turn": e.turn, "source": e.source, "text": e.text} for e in state.log],
            "finished": state.finished,
        }
        if state.finished:
            view["summary"] = self._raid_summary(state, scenario, profile)
        return view

    def _raid_summary(self, state, scenario, profile) -> dict:
        summary = raid.summary(state)
        actions = {action.id: action for action in scenario.actions}
        kind, item, reason = summary.best_play
        if kind == "none":
            best = self.area.say("Nenhuma jogada travou, atrasou ou resolveu um passo do atacante.")
        else:
            name = (actions[item].label if kind == "action"
                    else next(c.name for c in scenario.controls if c.id == item))
            best = f"{name}, que {self.area.say(BEST_PLAY_REASONS[reason])}."
        kind, item = summary.weakness
        weakness = {"step": lambda: next(s.weakness for s in profile.steps if s.id == item),
                    "action": lambda: actions[item].loss}.get(
                        kind, lambda: self.area.say("Nenhuma. O atacante não avançou e nada se perdeu."))()
        return {
            "outcome": summary.outcome, "label": self.area.say(OUTCOME_LABELS[summary.outcome]), "damage": summary.damage,
            "losses": list(summary.losses), "debt": list(summary.debt), "best_play": best, "weakness": weakness,
            "exposed": summary.weakness[0] != "none",
            "timeline": [{"turn": r.turn, "move": r.move, "step": r.step_text, "seen": list(r.seen)}
                         for r in summary.timeline],
            "survey": [{"id": name, "text": text} for name, text in events.SURVEY_QUESTIONS],
        }
