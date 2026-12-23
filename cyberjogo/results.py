"""Resultado de cada exercício, em `exercicios.json`, ao lado do ficheiro de estado.

Só conta a primeira resposta a um exercício em cada tentativa: a seguir a um erro o jogo mostra
a solução. Fica num ficheiro à parte para não mexer no progresso: se se perder, perde-se só o
detalhe da ficha. Não guarda respostas, só se acertaste e quando.
"""

import json
import os
from datetime import datetime
from pathlib import Path

VERSION = 1
_DATES = ("first_at", "first_ok", "last_ok")


def results_file(state_path: Path) -> Path:
    return state_path.parent / "exercicios.json"


def _valid_entry(entry) -> bool:
    if not isinstance(entry, dict) or not isinstance(entry.get("first"), bool):
        return False
    if type(entry.get("hints")) is not int or not isinstance(entry.get("first_at"), str):
        return False
    if (entry.get("first_ok") is None) != (entry.get("last_ok") is None):
        return False
    for key in _DATES:
        value = entry.get(key)
        if value is None:
            continue
        try:
            if datetime.fromisoformat(value).tzinfo is not None:
                return False
        except (TypeError, ValueError):
            return False
    return True


def read(path: Path) -> dict | None:
    """Resultados por id de exercício. {} se não houver ficheiro, None se estiver ilegível."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, RecursionError):
        return None
    if not isinstance(data, dict) or data.get("version") != VERSION:
        return None
    entries = data.get("exercises")
    if not isinstance(entries, dict) or not all(_valid_entry(entry) for entry in entries.values()):
        return None
    return entries


def open_results(path: Path, now: datetime) -> dict:
    """Como read, mas põe de lado um ficheiro ilegível, para a gravação seguinte não o apagar."""
    entries = read(path)
    if entries is None:
        try:
            os.replace(path, path.with_name(f"{path.name}.corrompido-{now.strftime('%Y%m%d-%H%M%S')}"))
        except OSError:
            pass
        return {}
    return entries


def record(entries: dict, exercise_id: str, correct: bool, now: datetime, hints: int = 0) -> None:
    """Regista a primeira resposta de uma tentativa."""
    stamp = now.isoformat(timespec="seconds")
    entry = entries.setdefault(exercise_id, {"first": correct, "hints": hints, "first_at": stamp,
                                             "first_ok": None, "last_ok": None})
    if correct:
        entry["first_ok"] = entry["first_ok"] or stamp
        entry["last_ok"] = stamp


def save(path: Path, entries: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps({"version": VERSION, "exercises": entries}, ensure_ascii=False, indent=1),
                         encoding="utf-8")
    os.replace(temporary, path)


class Recorder:
    """O que as duas interfaces usam. Um erro a gravar nunca estraga o jogo."""

    def __init__(self, state_path: Path, tags: dict, now: datetime) -> None:
        self.path = results_file(state_path)
        self.tags = tags
        self.entries = open_results(self.path, now) if tags else {}

    def add(self, level_id: str, index: int, correct: bool, now: datetime, hints: int = 0) -> None:
        tags = self.tags.get(level_id)
        if not tags:
            return
        record(self.entries, tags[index].id, correct, now, hints)
        try:
            save(self.path, self.entries)
        except OSError:
            pass
