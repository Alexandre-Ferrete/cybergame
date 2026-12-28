"""Revisão espaçada: quando volta cada lição passada, e com que pergunta (docs/revisao-espacada.md).

Lógica pura: não lê ficheiros nem o relógio, quem chama passa o dia. As datas vivem numa chave opcional
do estado, `reviews`. Um registo que falte ou esteja estragado vale como uma lição nunca revista.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from itertools import zip_longest

from . import progress

KEY = "reviews"
NEXT_DAY = 1                       # tinha a certeza e falhou
STEPS = (3, 10, 30)                # dias; no último, repete-se
INTERVALS = (NEXT_DAY, *STEPS)
STAR_INTERVAL = 10                 # a partir daqui, acertar dá a terceira estrela
SESSION_SIZE = 5
MAX_SEEN = 40


@dataclass(frozen=True)
class Card:
    interval: int                  # dias entre a última revisão (ou a primeira passagem) e a próxima
    due: date
    seen: tuple[str, ...] = ()     # perguntas já feitas, da mais antiga para a mais recente


def _date(value) -> date | None:
    try:
        return date.fromisoformat(value[:10]) if isinstance(value, str) else None
    except ValueError:
        return None


def _record(state: dict, level_id: str) -> dict:
    kept = state.get(KEY)
    record = kept.get(level_id) if isinstance(kept, dict) else None
    return record if isinstance(record, dict) else {}


def card(state: dict, level_id: str, today: date) -> Card | None:
    """Quando volta esta lição. None se ainda não foi passada.

    Uma data mais longe do que o intervalo só existe se o relógio recuou: a lição vence já.
    """
    if not progress.is_passed(state, level_id):
        return None
    record = _record(state, level_id)
    seen = record.get("seen")
    seen = tuple(item for item in seen if isinstance(item, str)) if isinstance(seen, list) else ()
    interval, due = record.get("interval"), _date(record.get("due"))
    if type(interval) is int and interval in INTERVALS and due is not None:
        return Card(interval, due if due <= today + timedelta(days=interval) else today, seen)
    passed = _date(state["levels"][level_id]["first_passed_at"])
    # Sem uma data que se leia, vence já: mais vale perguntar do que esquecer a lição.
    if passed is None or passed > today:
        return Card(STEPS[0], today, seen)
    return Card(STEPS[0], passed + timedelta(days=STEPS[0]), seen)


def due(cards, today: date, starred=lambda ref: False, group=lambda ref: None) -> list:
    """De pares (referência, cartão), as referências dos vencidos, pela ordem em que se perguntam.

    Primeiro as que se erraram com certeza e as que podem dar já a terceira estrela: não esperam pelo
    atraso das outras. Depois uma de cada grupo (capítulo), à vez. Em cada parte, as mais atrasadas primeiro.
    """
    late = sorted(((ref, one) for ref, one in cards if one is not None and one.due <= today), key=lambda pair: pair[1].due)
    first, groups = [], {}
    for ref, one in late:
        if one.interval == NEXT_DAY or (one.interval >= STAR_INTERVAL and not starred(ref)):
            first.append(ref)
        else:
            groups.setdefault(group(ref), []).append(ref)
    turns = zip_longest(*groups.values())
    return first + [ref for turn in turns for ref in turn if ref is not None]


def following(cards) -> date | None:
    """A data da próxima revisão."""
    return min((one.due for _ref, one in cards if one is not None), default=None)


def next_interval(interval: int, correct: bool, sure: bool) -> int:
    if not correct:
        return NEXT_DAY if sure else STEPS[0]
    return next((step for step in INTERVALS if step > interval), STEPS[-1])


def pick(items, seen, rng) -> str:
    """A pergunta desta vez: uma que ainda não saiu ou, na falta dela, a que saiu há mais tempo."""
    fresh = [item for item in items if item not in seen]
    return rng.choice(fresh) if fresh else min(items, key=seen.index)


def answer(state: dict, level_id: str, item: str, correct: bool, sure: bool, today: date) -> int | None:
    """Regista uma resposta e marca a revisão seguinte.

    Devolve o intervalo da revisão que acabou de ser feita, ou None se ainda não era a data: não conta.
    """
    now = card(state, level_id, today)
    if now is None or now.due > today:
        return None
    interval = next_interval(now.interval, correct, sure)
    seen = [old for old in now.seen if old != item] + [item]
    _write(state, level_id, interval=interval, due=(today + timedelta(days=interval)).isoformat(), seen=seen[-MAX_SEEN:])
    return now.interval


def earns_star(interval: int | None, correct: bool) -> bool:
    return correct and interval is not None and interval >= STAR_INTERVAL


def _write(state: dict, level_id: str, **fields) -> None:
    if not isinstance(state.get(KEY), dict):
        state[KEY] = {}
    state[KEY][level_id] = {**_record(state, level_id), **fields}


def owes_machine(state: dict, level_id: str) -> bool:
    """Já acertou a pergunta que dá a terceira estrela, e falta-lhe resolver uma máquina da lição."""
    return (_record(state, level_id).get("machine") is True and progress.is_passed(state, level_id)
            and not progress.has_review_star(state, level_id))


def set_machine(state: dict, level_id: str, owed: bool) -> None:
    _write(state, level_id, machine=owed)
