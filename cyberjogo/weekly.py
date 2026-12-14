"""Ritmo semanal: objetivo de níveis por semana, congelamentos, pausa e reparação.

A semana vai de segunda-feira a domingo e identifica-se pela data da
segunda-feira. Este módulo não importa nada do jogo e nunca lê o relógio.
"""

from datetime import date, timedelta

DEFAULT_GOAL = 6
MIN_GOAL = 1
MAX_GOAL = 21
MAX_FREEZES = 2
WEEKS_PER_FREEZE = 4
REPAIR_EXTRA = 2


def week_start(day: date) -> date:
    """A segunda-feira da semana a que o dia pertence."""
    return day - timedelta(days=day.weekday())


def new_weekly(today: date) -> dict:
    return {
        "goal": DEFAULT_GOAL,
        "paused": False,
        "freezes": 0,
        "streak": 0,
        "since_freeze": 0,
        "active_weeks": 0,
        "current": week_start(today).isoformat(),
        "levels": [],
        "pause_mark": False,
        "repair": False,
        "history": [],
    }


def _repair_last_missed(history: list[dict]) -> None:
    """A semana falhada mais recente passa a reparada."""
    for entry in reversed(history):
        if entry["status"] == "missed":
            entry["status"] = "repaired"
            return


def _close_met(weekly: dict, done: int, goal: int) -> str:
    if weekly["repair"]:
        if done >= goal + REPAIR_EXTRA:
            _repair_last_missed(weekly["history"])
        else:
            weekly["streak"] = 0
        weekly["repair"] = False
    weekly["streak"] += 1
    weekly["since_freeze"] += 1
    if weekly["since_freeze"] == WEEKS_PER_FREEZE:
        weekly["since_freeze"] = 0
        weekly["freezes"] = min(MAX_FREEZES, weekly["freezes"] + 1)
    return "met"


def _close_not_met(weekly: dict) -> str:
    if weekly["repair"]:
        weekly["streak"] = 0
        weekly["repair"] = False
    if weekly["freezes"] > 0:
        weekly["freezes"] -= 1
        return "frozen"
    weekly["repair"] = True
    return "missed"


def _close_week(weekly: dict) -> dict:
    """Fecha a semana aberta e abre a seguinte. Devolve a entrada do histórico."""
    done = len(weekly["levels"])
    goal = weekly["goal"]
    if done >= goal:
        status_name = _close_met(weekly, done, goal)
    elif weekly["pause_mark"]:
        status_name = "paused"
    else:
        status_name = _close_not_met(weekly)

    entry = {"week": weekly["current"], "levels_done": done, "goal": goal, "status": status_name}
    weekly["history"].append(entry)
    following = date.fromisoformat(weekly["current"]) + timedelta(days=7)
    weekly["current"] = following.isoformat()
    weekly["levels"] = []
    weekly["pause_mark"] = weekly["paused"]
    return entry


def roll(weekly: dict, today: date) -> list[dict]:
    """Fecha todas as semanas anteriores à de `today`. Devolve as entradas novas.

    Se o relógio recuou (a semana de `today` é anterior à aberta) não faz nada.
    """
    target = week_start(today)
    closed = []
    while date.fromisoformat(weekly["current"]) < target:
        closed.append(_close_week(weekly))
    return closed


def add_level(weekly: dict, level_id: str, today: date) -> bool:
    """Conta um nível para a semana aberta. Devolve True se passou a contar."""
    roll(weekly, today)
    if level_id in weekly["levels"]:
        return False
    if not weekly["levels"]:
        weekly["active_weeks"] += 1
    weekly["levels"].append(level_id)
    return True


def set_goal(weekly: dict, goal: int) -> None:
    if isinstance(goal, bool) or not isinstance(goal, int) or not MIN_GOAL <= goal <= MAX_GOAL:
        raise ValueError(f"O objetivo semanal tem de ser um inteiro entre {MIN_GOAL} e {MAX_GOAL}.")
    weekly["goal"] = goal


def set_paused(weekly: dict, paused: bool, today: date) -> None:
    roll(weekly, today)
    weekly["paused"] = bool(paused)
    if paused:
        weekly["pause_mark"] = True


def status(weekly: dict) -> dict:
    """Resumo da semana aberta. Não altera nada (quem chama faz roll antes)."""
    done = len(weekly["levels"])
    goal = weekly["goal"]
    return {
        "week": weekly["current"],
        "done": done,
        "goal": goal,
        "met": done >= goal,
        "repair_target": goal + REPAIR_EXTRA if weekly["repair"] else None,
        "paused": weekly["paused"],
        "freezes": weekly["freezes"],
        "streak": weekly["streak"],
        "active_weeks": weekly["active_weeks"],
    }
