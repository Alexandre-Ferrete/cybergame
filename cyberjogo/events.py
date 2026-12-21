"""Registo local de eventos, só de acrescentar (especificação da fase 2, V7.6).

Uma linha JSON por evento, num ficheiro ao lado do ficheiro de estado. Nada sai
da máquina e o registo não guarda texto livre: respostas escritas, texto colado,
caminhos e nomes nunca entram. O jogo nunca lê o registo para decidir nada; só o
comando de resumo o lê. Este módulo não importa nada do jogo e não lê o relógio:
quem chama passa o instante.
"""

import json
import re
from datetime import datetime
from pathlib import Path

KINDS = ("app_start", "level_start", "screen", "decision", "level_end", "level_leave", "survey")
FIELDS = ("format", "resumed", "name", "index", "type", "correct", "scored", "skipped",
          "option", "passed", "score", "first_try", "total", "question", "value")
SURVEY_QUESTIONS = (("continuar", "Queria continuar?"), ("esforco", "Esforço?"), ("aprendi", "Aprendi algo?"))
IDLE_CAP_SECONDS = 300
CONTINUE_SECONDS = 30

# Único texto aceite num campo: um identificador curto, sem espaços nem acentos.
_TOKEN = re.compile(r"[a-z0-9_]{1,20}")


def _allowed_value(value) -> bool:
    if value is None or isinstance(value, (bool, int, float)):
        return True
    return isinstance(value, str) and _TOKEN.fullmatch(value) is not None


def make_event(now: datetime, kind: str, level_id: str | None = None, **fields) -> dict:
    """Constrói um evento; ValueError se o tipo, um campo ou um valor não forem aceites."""
    if kind not in KINDS:
        raise ValueError(f"tipo de evento desconhecido: {kind!r}")
    for name, value in fields.items():
        if name not in FIELDS:
            raise ValueError(f"campo de evento desconhecido: {name!r}")
        if not _allowed_value(value):
            raise ValueError(f"valor não aceite no campo {name!r}")
    return {"ts": now.isoformat(timespec="milliseconds"), "kind": kind, "level": level_id, **fields}


def append(path: Path, event: dict) -> None:
    """Acrescenta uma linha ao registo. Cria o ficheiro, mas não a pasta; OSError sai."""
    line = json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n"
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(line)


def _valid_event(data) -> bool:
    if not isinstance(data, dict):
        return False
    stamp, kind = data.get("ts"), data.get("kind")
    if not isinstance(stamp, str) or not isinstance(kind, str):
        return False
    level = data.get("level")
    if level is not None and not isinstance(level, str):
        return False
    try:
        moment = datetime.fromisoformat(stamp)
    except ValueError:
        return False
    # O jogo só escreve horas locais sem fuso; misturar com horas com fuso rebentaria as contas.
    return moment.tzinfo is None


def read(path: Path) -> list[dict]:
    """Eventos pela ordem do ficheiro; ignora linhas inválidas e nunca levanta exceção
    por causa do conteúdo. Sem ficheiro: []."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []
    found = []
    for line in text.splitlines():
        try:
            data = json.loads(line)
        except (ValueError, RecursionError):
            continue
        if _valid_event(data):
            found.append(data)
    return found


# --------------------------------------------------------------------------
# Resumo
# --------------------------------------------------------------------------


def _time(event: dict) -> datetime:
    return datetime.fromisoformat(event["ts"])


def _seconds(start: dict, end: dict) -> float:
    return (_time(end) - _time(start)).total_seconds()


def _attempts(events: list[dict]) -> list[list[dict]]:
    """Tentativas: cada uma começa num level_start e junta os eventos seguintes desse
    nível até ao próximo level_start, ao próximo app_start ou ao fim do registo."""
    attempts = []
    current = None
    for event in events:
        kind = event["kind"]
        if kind == "level_start":
            current = [event]
            attempts.append(current)
        elif kind == "app_start":
            current = None
        elif current is not None and event.get("level") == current[0].get("level"):
            current.append(event)
    return attempts


def _played_span(attempt: list[dict]) -> list[dict]:
    """Do level_start ao primeiro level_end ou level_leave (inclusive), ou até ao fim."""
    for position, event in enumerate(attempt):
        if event["kind"] in ("level_end", "level_leave"):
            return attempt[: position + 1]
    return attempt


def _span_seconds(span: list[dict]) -> float:
    total = 0.0
    for before, after in zip(span, span[1:]):
        total += min(max(_seconds(before, after), 0.0), IDLE_CAP_SECONDS)
    return total


def _first_decision_seconds(attempts: list[list[dict]]) -> float | None:
    for attempt in attempts:
        if attempt[0].get("resumed"):
            continue
        for event in attempt:
            if event["kind"] == "decision":
                return round(_seconds(attempt[0], event), 1)
    return None


def _result_event(attempts: list[list[dict]]) -> dict | None:
    """Primeiro ecrã de resultado que vem depois de um level_end passado na mesma tentativa."""
    for attempt in attempts:
        passed_end = False
        for event in attempt:
            if event["kind"] == "level_end" and event.get("passed"):
                passed_end = True
            elif passed_end and event["kind"] == "screen" and event.get("name") == "result":
                return event
    return None


def _next_within(events: list[dict], result: dict | None, level_id) -> bool | None:
    if result is None:
        return None
    position = next(i for i, event in enumerate(events) if event is result)
    for event in events[position + 1:]:
        if event["kind"] == "app_start":
            return False
        if event["kind"] == "level_start":
            return event.get("level") != level_id and _seconds(result, event) <= CONTINUE_SECONDS
    return False


def _survey(attempts: list[list[dict]]) -> dict:
    answers = {}
    for attempt in attempts:
        for event in attempt:
            if event["kind"] == "survey" and "question" in event:
                answers[event["question"]] = event.get("value")
    return answers


def _summarise_level(events: list[dict], level_id, attempts: list[list[dict]]) -> dict:
    spans = [_played_span(attempt) for attempt in attempts]
    decisions = sum(1 for span in spans for event in span if event["kind"] == "decision")
    seconds = sum(_span_seconds(span) for span in spans)
    per_minute = round(decisions / (seconds / 60), 2) if seconds > 0 else None
    passed = any(
        event["kind"] == "level_end" and bool(event.get("passed"))
        for attempt in attempts for event in attempt
    )
    return {
        "level": level_id,
        "format": attempts[-1][0].get("format"),
        "attempts": len(attempts),
        "seconds_to_first_decision": _first_decision_seconds(attempts),
        "decisions": decisions,
        "total_seconds": round(seconds, 1),
        "decisions_per_minute": per_minute,
        "passed": passed,
        "next_within_30s": _next_within(events, _result_event(attempts), level_id),
        "survey": _survey(attempts),
    }


def summarise(events: list[dict]) -> list[dict]:
    """Uma linha por nível com pelo menos um level_start, pela ordem do primeiro."""
    by_level: dict = {}
    for attempt in _attempts(events):
        by_level.setdefault(attempt[0].get("level"), []).append(attempt)
    return [_summarise_level(events, level_id, attempts) for level_id, attempts in by_level.items()]


# --------------------------------------------------------------------------
# Texto para o terminal
# --------------------------------------------------------------------------

HEADER = ("Nível", "Formato", "Tentativas", "1.ª decisão (s)", "Decisões/min",
          "Tempo (s)", "Seguinte em 30 s", "Continuar", "Esforço", "Aprendi")


def _number(value, places: int) -> str:
    return "-" if value is None else f"{value:.{places}f}"


def _yes_no(value) -> str:
    if value is None:
        return "-"
    return "sim" if value else "não"


def _cells(row: dict, titles: dict) -> list[str]:
    level_id = row["level"]
    name = f"{level_id} {titles[level_id]}" if level_id in titles else str(level_id)
    survey = row.get("survey") or {}
    answers = [
        "-" if survey.get(question) is None else str(survey[question])
        for question, _text in SURVEY_QUESTIONS
    ]
    return [
        name,
        str(row.get("format") or "-"),
        str(row["attempts"]),
        _number(row["seconds_to_first_decision"], 1),
        _number(row["decisions_per_minute"], 2),
        _number(row["total_seconds"], 1),
        _yes_no(row["next_within_30s"]),
        *answers,
    ]


def format_summary(rows: list[dict], titles: dict | None = None) -> str:
    """Tabela com um cabeçalho e uma linha por nível; None aparece como '-'."""
    if not rows:
        return "Ainda não há eventos no registo. Joga um nível e volta a pedir o resumo."
    table = [list(HEADER)] + [_cells(row, titles or {}) for row in rows]
    widths = [max(len(line[column]) for line in table) for column in range(len(HEADER))]
    lines = ["  ".join(cell.ljust(width) for cell, width in zip(line, widths)).rstrip() for line in table]
    return "\n".join(lines)
