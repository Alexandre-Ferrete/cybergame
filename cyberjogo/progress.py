"""Estado do jogador: desbloqueio de níveis, resultados, guardar e ler."""

import json
import os
from datetime import date, datetime
from pathlib import Path

from . import rewards, weekly
from .model import Level

SCHEMA_VERSION = 3
# Versão da disposição de 10 níveis: os ids mudaram de sentido, o progresso não se aproveita.
_PREVIOUS_VERSION = 2
XP_PER_STAR = rewards.LESSON_STAR_XP

_INVENTORY_KEYS = ("cards", "tools", "flags", "lab_nodes", "titles")
_WEEKLY_COUNTERS = ("freezes", "streak", "since_freeze", "active_weeks")
_WEEKLY_FLAGS = ("paused", "pause_mark", "repair", "boss_week", "idle")
_WORLD_BOSS_KEYS = ("delivered_at", "path", "grade", "note")
_HISTORY_STATUSES = ("met", "frozen", "paused", "missed", "repaired")


def new_state(now: datetime) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": now.isoformat(timespec="seconds"),
        "xp": 0,
        "levels": {},
        "world_bosses": {},
        "inventory": {key: [] for key in _INVENTORY_KEYS},
        "active_title": None,
        "weekly": weekly.new_weekly(now.date()),
        "session": None,
        "ledger": [],
    }


def best_stars(state: dict, level_id: str) -> int:
    """As estrelas de uma lição: até duas ganhas a jogá-la e uma na revisão espaçada."""
    return min(3, state["levels"].get(level_id, {}).get("best_stars", 0) + has_review_star(state, level_id))


def has_review_star(state: dict, level_id: str) -> bool:
    return state["levels"].get(level_id, {}).get("review_star") is True


def is_passed(state: dict, level_id: str) -> bool:
    """Um nível está concluído quando tem data da primeira passagem."""
    return state["levels"].get(level_id, {}).get("first_passed_at") is not None


def is_left(state: dict, level_id: str) -> bool:
    """O jogador seguiu em frente e deixou este nível por concluir."""
    return not is_passed(state, level_id) and state["levels"].get(level_id, {}).get("left") is True


def leave_behind(state: dict, level_id: str) -> None:
    """Abre o nível seguinte sem concluir este. Não dá nada, e o nível continua aberto."""
    if not is_passed(state, level_id):
        rewards.entry_of(state, level_id)["left"] = True


def next_level(levels: list[Level], state: dict) -> Level | None:
    """O primeiro nível por fazer, sem contar com os que ficaram para trás nem com um projeto final ainda fechado."""
    return next((level for level in levels if not is_passed(state, level.id) and not is_left(state, level.id)
                 and (level.kind != "world_boss" or not missing_before(levels, state, level))), None)


def missing_before(levels: list[Level], state: dict, boss: Level) -> list[Level]:
    """Os níveis do mesmo mundo que faltam concluir. O projeto final só abre sem nenhum."""
    return [level for level in levels if level.world == boss.world and level.id != boss.id
            and not is_passed(state, level.id)]


def is_unlocked(levels: list[Level], state: dict, level_id: str) -> bool:
    """O primeiro nível está sempre aberto; os outros exigem o anterior concluído ou deixado para trás."""
    for index, level in enumerate(levels):
        if level.id == level_id:
            before = levels[index - 1].id
            return index == 0 or is_passed(state, before) or is_left(state, before)
    raise KeyError(level_id)


def record_result(state: dict, level_id: str, score: float, earned_stars: int, now: datetime) -> int:
    """Mantida por compatibilidade com a fase 1: regista uma lição e devolve o XP ganho."""
    return rewards.record_lesson(state, level_id, score, earned_stars, now)["xp"]


def save_session(state: dict, level_id: str, queue: list[int], missed: list[int], now: datetime,
                 dropped: list[int] = ()) -> None:
    """Guarda a lição a meio. Só há uma sessão: substitui a anterior."""
    state["session"] = {
        "level_id": level_id,
        "queue": list(queue),
        "missed": sorted(missed),
        "saved_at": now.isoformat(timespec="seconds"),
    }
    if dropped:      # adiados duas vezes: já não voltam, e ficam por resolver
        state["session"]["dropped"] = sorted(dropped)


def _is_index_list(value, size: int) -> bool:
    """Lista de índices inteiros (não bool), dentro do nível e sem repetições."""
    return (
        isinstance(value, list)
        and all(isinstance(item, int) and not isinstance(item, bool) and 0 <= item < size for item in value)
        and len(set(value)) == len(value)
    )


def get_session(state: dict, level: Level) -> dict | None:
    """Devolve a sessão guardada só se servir para este nível. Não altera o estado."""
    session = state.get("session")
    if not isinstance(session, dict) or session.get("level_id") != level.id:
        return None
    size = len(level.exercises)
    if not _is_index_list(session.get("queue"), size) or not _is_index_list(session.get("missed"), size):
        return None
    if not _is_index_list(session.get("dropped", []), size):
        return None
    return session


def clear_session(state: dict) -> None:
    state["session"] = None


def all_done(levels: list[Level], state: dict) -> bool:
    """Diz se há níveis e estão todos concluídos."""
    return bool(levels) and all(is_passed(state, level.id) for level in levels)


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_text_list(value) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_valid_level_entry(entry) -> bool:
    """Um nível guardado: tudo o que rewards.record_lesson e a interface leem."""
    return (
        isinstance(entry, dict)
        and _is_int(entry.get("best_stars"))
        and 0 <= entry["best_stars"] <= 3
        and _is_int(entry.get("attempts"))
        and entry["attempts"] >= 0
        and _is_number(entry.get("best_score"))
        and 0 <= entry["best_score"] <= 1
        and (entry.get("first_passed_at") is None or isinstance(entry.get("first_passed_at"), str))
        and "last_played_at" in entry
        and (entry["last_played_at"] is None or isinstance(entry["last_played_at"], str))
    )


def _is_valid_world_boss_entry(entry) -> bool:
    return isinstance(entry, dict) and all(isinstance(entry.get(key), str) for key in _WORLD_BOSS_KEYS)


def _is_valid_history_entry(entry) -> bool:
    """Uma semana fechada, como weekly.roll a escreve e o ecrã semanal a lê."""
    return (
        isinstance(entry, dict)
        and _is_iso_date(entry.get("week"))
        and _is_int(entry.get("levels_done"))
        and entry["levels_done"] >= 0
        and _is_int(entry.get("goal"))
        and weekly.MIN_GOAL <= entry["goal"] <= weekly.MAX_GOAL
        and isinstance(entry.get("status"), str)
        and entry["status"] in _HISTORY_STATUSES
    )


def _is_valid_ledger_entry(entry) -> bool:
    return isinstance(entry, dict) and _is_int(entry.get("xp_delta"))


def _is_iso_date(value) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _is_valid_weekly(value) -> bool:
    """Todas as chaves de weekly.new_weekly, com os tipos e limites da especificação."""
    if not isinstance(value, dict):
        return False
    return (
        _is_int(value.get("goal"))
        and weekly.MIN_GOAL <= value["goal"] <= weekly.MAX_GOAL
        and all(_is_int(value.get(key)) and value[key] >= 0 for key in _WEEKLY_COUNTERS)
        and all(isinstance(value.get(key), bool) for key in _WEEKLY_FLAGS)
        and _is_iso_date(value.get("current"))
        and _is_text_list(value.get("levels"))
        and isinstance(value.get("history"), list)
        and all(_is_valid_history_entry(entry) for entry in value["history"])
    )


def _is_valid_common(state, version: int) -> bool:
    """Regras que valem nas duas versões: versão, XP, níveis e ledger."""
    return (
        isinstance(state, dict)
        and _is_int(state.get("schema_version"))
        and state["schema_version"] == version
        and _is_int(state.get("xp"))
        and state["xp"] >= 0
        and isinstance(state.get("levels"), dict)
        and all(_is_valid_level_entry(entry) for entry in state["levels"].values())
        and isinstance(state.get("ledger"), list)
        and all(_is_valid_ledger_entry(entry) for entry in state["ledger"])
    )


def _is_valid_inventory(value) -> bool:
    return isinstance(value, dict) and all(_is_text_list(value.get(key)) for key in _INVENTORY_KEYS)


def _is_valid_v1(state) -> bool:
    return _is_valid_common(state, 1)


def _is_valid_v3(state) -> bool:
    return (
        _is_valid_common(state, SCHEMA_VERSION)
        and isinstance(state.get("world_bosses"), dict)
        and all(_is_valid_world_boss_entry(entry) for entry in state["world_bosses"].values())
        and _is_valid_inventory(state.get("inventory"))
        and (state.get("active_title") is None or isinstance(state.get("active_title"), str))
        and _is_valid_weekly(state.get("weekly"))
        and (state.get("session") is None or isinstance(state.get("session"), dict))
    )


def _passed_ids(levels: dict) -> list[str]:
    """Ids dos níveis concluídos, pela ordem em que foram passados (empates por id)."""
    passed = [(entry["first_passed_at"], level_id) for level_id, entry in levels.items()
              if isinstance(entry, dict) and entry.get("first_passed_at") is not None]
    return [level_id for _, level_id in sorted(passed)]


def _version(state) -> int | None:
    """O schema_version do estado, se for um inteiro (não bool); None caso contrário."""
    version = state.get("schema_version") if isinstance(state, dict) else None
    return version if _is_int(version) else None


def migrate(state: dict, now: datetime) -> dict:
    """Passa um estado da versão 1 para a versão 3. A versão 3 fica como está.

    As semanas anteriores não são reconstruídas: o ritmo semanal começa agora.
    """
    version = _version(state)
    if version == SCHEMA_VERSION:
        return state
    if version != 1:
        raise ValueError(f"não é possível migrar um estado com schema_version {state.get('schema_version')!r}")
    inventory = {key: [] for key in _INVENTORY_KEYS}
    inventory["cards"] = _passed_ids(state["levels"])
    return {
        "schema_version": SCHEMA_VERSION,
        "created_at": state.get("created_at"),
        "xp": state["xp"],
        "levels": state["levels"],
        "world_bosses": {},
        "inventory": inventory,
        "active_title": None,
        "weekly": weekly.new_weekly(now.date()),
        "session": None,
        "ledger": state["ledger"],
    }


def load(path: Path, now: datetime) -> tuple[dict, str | None]:
    """Lê o estado. Devolve (estado, aviso).

    Um estado da versão 1 é migrado em memória (o ficheiro só muda no próximo
    save). Um ficheiro ilegível ou da versão 2 é posto de lado, com outro nome,
    e o jogo começa de novo; o aviso diz para onde foi.
    """
    if not path.exists():
        return new_state(now), None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        state = None
    if _is_valid_v3(state):
        return state, None
    if _is_valid_v1(state):
        return migrate(state, now), None

    aside = path.with_name(f"{path.name}.corrompido-{now.strftime('%Y%m%d-%H%M%S')}")
    os.replace(path, aside)
    if _version(state) == _PREVIOUS_VERSION:
        return new_state(now), (
            "O ficheiro de progresso era de uma versão anterior do jogo, com outra disposição "
            f"de níveis, e foi guardado em {aside}. O jogo começa de novo."
        )
    return new_state(now), f"O ficheiro de progresso estava ilegível e foi guardado em {aside}."


def save(path: Path, state: dict) -> None:
    """Escreve primeiro num ficheiro temporário, para nunca deixar o estado a meio."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)
