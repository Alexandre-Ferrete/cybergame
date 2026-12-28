"""Recompensas: estrelas, XP, patentes e loot.

Funções puras sobre o estado do jogador. Nada aqui retira XP, loot ou
conclusão, e repetir um nível nunca volta a pagar. Sem aleatoriedade.
"""

from datetime import datetime

from . import weekly

LESSON_STAR_XP = 10
ZONE_BOSS_XP = 60
ZONE_BOSS_FIRST_TRY_BONUS = 20
WORLD_BOSS_XP = 400
RANKS = (
    (0, "Estagiário"),
    (300, "Analista L1"),
    (700, "Analista L2"),
    (1200, "Analista L3"),
    (1800, "Incident Responder"),
    (2500, "Arquiteto"),
)

# Tipo de loot -> lista do inventário onde o id do nível fica guardado.
_INVENTORY_KEYS = {"card": "cards", "tool": "tools", "flag": "flags", "lab_node": "lab_nodes", "title": "titles"}


def rank(xp: int) -> str:
    """Patente do maior limiar que não ultrapassa o XP."""
    if xp < 0:
        raise ValueError("O XP não pode ser negativo.")
    name = RANKS[0][1]
    for threshold, rank_name in RANKS:
        if xp >= threshold:
            name = rank_name
    return name


def next_rank(xp: int) -> tuple[str, int] | None:
    """(nome, limiar) da patente seguinte, ou None na última."""
    if xp < 0:
        raise ValueError("O XP não pode ser negativo.")
    for threshold, rank_name in RANKS:
        if threshold > xp:
            return rank_name, threshold
    return None


def lesson_xp(best_stars: int, earned_stars: int) -> int:
    """Só paga a diferença para o melhor resultado guardado."""
    return max(0, earned_stars - best_stars) * LESSON_STAR_XP


def zone_boss_xp(already_passed: bool, first_attempt: bool) -> int:
    if already_passed:
        return 0
    if first_attempt:
        return ZONE_BOSS_XP + ZONE_BOSS_FIRST_TRY_BONUS
    return ZONE_BOSS_XP


def balance(ledger: list[dict]) -> int:
    return sum(entry["xp_delta"] for entry in ledger)


def _stamp(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def entry_of(state: dict, level_id: str) -> dict:
    return state["levels"].setdefault(
        level_id,
        {"best_stars": 0, "best_score": 0.0, "attempts": 0, "first_passed_at": None, "last_played_at": None},
    )


def _pay(state: dict, event: str, level_id: str, xp: int, stamp: str) -> None:
    """Lança o XP no ledger. Sem XP não há lançamento."""
    if xp > 0:
        state["xp"] += xp
        state["ledger"].append({"ts": stamp, "event": event, "ref": level_id, "xp_delta": xp})


def _grant(state: dict, kinds: tuple[str, ...], level_id: str) -> list[dict]:
    """Acrescenta o id ao inventário e devolve só o loot que é novo."""
    loot = []
    for kind in kinds:
        owned = state["inventory"][_INVENTORY_KEYS[kind]]
        if level_id not in owned:
            owned.append(level_id)
            loot.append({"kind": kind, "ref": level_id})
    return loot


def _play(entry: dict, score: float, stamp: str) -> None:
    entry["attempts"] += 1
    entry["last_played_at"] = stamp
    entry["best_score"] = max(entry["best_score"], round(score, 4))


def _finish(state, level_id, event, xp, passed, stars, first_time, loot_kinds, now, count=None) -> dict:
    """Parte comum às três funções record_*: paga, dá o loot e conta a semana.

    `count` é a função de weekly que conta o nível (add_level ou add_world_boss).
    """
    rank_before = rank(state["xp"])
    _pay(state, event, level_id, xp, _stamp(now))
    loot = _grant(state, loot_kinds, level_id) if first_time else []
    count = count or weekly.add_level
    week_counted = count(state["weekly"], level_id, now.date()) if passed else False
    return {
        "xp": xp,
        "passed": passed,
        "stars": stars,
        "first_time": first_time,
        "loot": loot,
        "rank_before": rank_before,
        "rank_after": rank(state["xp"]),
        "week_counted": week_counted,
    }


def record_lesson(state: dict, level_id: str, score: float, earned_stars: int, now: datetime) -> dict:
    """Regista uma tentativa de uma lição."""
    # Validar antes de mexer no estado: 1.0, True e "1" não são estrelas válidas.
    if type(earned_stars) is not int or earned_stars not in (0, 1, 2):
        raise ValueError("As estrelas de uma lição têm de ser um inteiro: 0, 1 ou 2.")
    entry = entry_of(state, level_id)
    passed = earned_stars >= 1
    first_time = passed and entry["first_passed_at"] is None
    xp = lesson_xp(entry["best_stars"], earned_stars)
    _play(entry, score, _stamp(now))
    entry["best_stars"] = max(entry["best_stars"], earned_stars)
    if first_time:
        entry["first_passed_at"] = _stamp(now)
    return _finish(state, level_id, "level", xp, passed, earned_stars, first_time, ("card",), now)


def record_review_star(state: dict, level_id: str, now: datetime) -> int:
    """A terceira estrela, ganha na revisão espaçada. Paga uma só vez e devolve o XP.

    Fica à parte de `best_stars`: repetir a lição não a tira, e a segunda estrela continua por ganhar.
    """
    entry = state["levels"].get(level_id, {})
    if entry.get("first_passed_at") is None:
        raise ValueError(f"A lição {level_id} ainda não foi passada.")
    if entry.get("review_star") is True:
        return 0
    entry["review_star"] = True
    _pay(state, "review", level_id, LESSON_STAR_XP, _stamp(now))
    return LESSON_STAR_XP


def record_zone_boss(state: dict, level_id: str, score: float, passed: bool, now: datetime, clean: bool = True) -> dict:
    """Regista uma tentativa de um boss de zona. Sem `clean` (integridade a zero) não há bónus da primeira."""
    entry = entry_of(state, level_id)
    passed = bool(passed)
    already_passed = entry["first_passed_at"] is not None
    first_time = passed and not already_passed
    xp = zone_boss_xp(already_passed, entry["attempts"] == 0 and clean) if passed else 0
    _play(entry, score, _stamp(now))
    if first_time:
        entry["first_passed_at"] = _stamp(now)
    return _finish(state, level_id, "zone_boss", xp, passed, 0, first_time, ("tool", "flag"), now)


def record_world_boss(state: dict, level_id: str, now: datetime, grade: str = "", note: str = "", path: str = "") -> dict:
    """Marca o boss de mundo como entregue, ou atualiza a nota do tutor."""
    stamp = _stamp(now)
    delivery = state["world_bosses"].get(level_id)
    if delivery is not None:
        # A nota chega mais tarde: não volta a pagar nem a contar para a semana.
        delivery.update({"grade": grade, "note": note, "path": path})
        entry_of(state, level_id)["last_played_at"] = stamp
        current = rank(state["xp"])
        return {"xp": 0, "passed": True, "stars": 0, "first_time": False, "loot": [],
                "rank_before": current, "rank_after": current, "week_counted": False}

    state["world_bosses"][level_id] = {"delivered_at": stamp, "path": path, "grade": grade, "note": note}
    entry = entry_of(state, level_id)
    first_time = entry["first_passed_at"] is None
    entry["attempts"] = 1
    entry["best_score"] = 1.0
    entry["last_played_at"] = stamp
    if first_time:
        entry["first_passed_at"] = stamp
    xp = WORLD_BOSS_XP if first_time else 0
    outcome = _finish(state, level_id, "world_boss", xp, True, 0, first_time, ("lab_node", "title"), now,
                      count=weekly.add_world_boss)
    state["active_title"] = level_id
    return outcome


def set_active_title(state: dict, level_id: str | None) -> None:
    if level_id is not None and level_id not in state["inventory"]["titles"]:
        raise ValueError(f"O título de {level_id} ainda não foi ganho.")
    state["active_title"] = level_id
