"""Estado do jogador: desbloqueio de níveis, resultados, guardar e ler."""

import json
import os
from datetime import datetime
from pathlib import Path

from .model import Level

SCHEMA_VERSION = 1
XP_PER_STAR = 10


def new_state(now: datetime) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": now.isoformat(timespec="seconds"),
        "xp": 0,
        "levels": {},
        "ledger": [],
    }


def best_stars(state: dict, level_id: str) -> int:
    return state["levels"].get(level_id, {}).get("best_stars", 0)


def is_passed(state: dict, level_id: str) -> bool:
    return best_stars(state, level_id) >= 1


def is_unlocked(levels: list[Level], state: dict, level_id: str) -> bool:
    """O primeiro nível está sempre aberto; os outros exigem o anterior concluído."""
    for index, level in enumerate(levels):
        if level.id == level_id:
            return index == 0 or is_passed(state, levels[index - 1].id)
    raise KeyError(level_id)


def record_result(state: dict, level_id: str, score: float, earned_stars: int, now: datetime) -> int:
    """Regista uma tentativa e devolve o XP ganho.

    Só paga a diferença para o melhor resultado guardado: repetir um nível
    já dominado dá 0.
    """
    stamp = now.isoformat(timespec="seconds")
    entry = state["levels"].setdefault(
        level_id,
        {"best_stars": 0, "best_score": 0.0, "attempts": 0, "first_passed_at": None, "last_played_at": None},
    )
    gained = max(0, earned_stars - entry["best_stars"]) * XP_PER_STAR
    entry["attempts"] += 1
    entry["last_played_at"] = stamp
    entry["best_score"] = max(entry["best_score"], round(score, 4))
    if earned_stars >= 1 and entry["first_passed_at"] is None:
        entry["first_passed_at"] = stamp
    entry["best_stars"] = max(entry["best_stars"], earned_stars)
    if gained:
        state["xp"] += gained
        state["ledger"].append({"ts": stamp, "event": "level", "ref": level_id, "xp_delta": gained})
    return gained


def _is_valid(state) -> bool:
    return (
        isinstance(state, dict)
        and state.get("schema_version") == SCHEMA_VERSION
        and isinstance(state.get("xp"), int)
        and isinstance(state.get("levels"), dict)
        and isinstance(state.get("ledger"), list)
    )


def load(path: Path, now: datetime) -> tuple[dict, str | None]:
    """Lê o estado. Devolve (estado, aviso).

    Um ficheiro ilegível é posto de lado, com outro nome, e o jogo começa
    de novo; o aviso diz para onde foi.
    """
    if not path.exists():
        return new_state(now), None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        state = None
    if _is_valid(state):
        return state, None

    aside = path.with_name(f"{path.name}.corrompido-{now.strftime('%Y%m%d-%H%M%S')}")
    os.replace(path, aside)
    return new_state(now), f"O ficheiro de progresso estava ilegível e foi guardado em {aside}."


def save(path: Path, state: dict) -> None:
    """Escreve primeiro num ficheiro temporário, para nunca deixar o estado a meio."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)
