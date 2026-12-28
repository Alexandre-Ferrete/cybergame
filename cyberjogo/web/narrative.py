"""Personagens e falas da interface web, lidas de narrativa.toml.

A escolha da fala depende só da posição do ticket: sem aleatoriedade.
"""

import tomllib
from pathlib import Path


class Narrative:
    def __init__(self, path: Path) -> None:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        self.characters: dict = data["personagens"]
        self.general: dict = data["geral"]
        self.levels: dict = data["niveis"]
        self.review: dict = data.get("revisao", {})
        self.spaced: dict = data.get("espacada", {})
        self.fallback = next(iter(self.characters))

    def say(self, who: str, line: str) -> dict:
        person = self.characters[who]
        return {"id": who, "name": person["nome"], "role": person["papel"], "line": line}

    def opening(self, level_id: str) -> dict:
        """Quem abre o turno. Um nível sem narrativa própria usa a primeira personagem."""
        entry = self.levels.get(level_id)
        if entry is None:
            return self.say(self.fallback, self.general["hub_meio"])
        return self.say(entry["quem"], entry["fala"])

    def review_line(self, moment: str, index: int) -> dict:
        """Fala da revisão de turno: inicio, fim ou o desfecho de uma decisão."""
        entry = self.review[moment]
        return self.say(entry["quem"], entry["falas"][index % len(entry["falas"])])

    def spaced_line(self, moment: str, index: int) -> dict:
        """Fala da revisão espaçada: inicio, certo, errado, maquina ou fim."""
        entry = self.spaced[moment]
        return self.say(entry["quem"], entry["falas"][index % len(entry["falas"])])

    def sender(self, level_id: str, index: int) -> str:
        cast = self.levels.get(level_id, {}).get("elenco") or [self.fallback]
        return cast[index % len(cast)]

    def reaction(self, level_id: str, index: int, correct: bool) -> dict:
        who = self.sender(level_id, index)
        lines = self.characters[who]["certo" if correct else "errado"]
        return self.say(who, lines[index % len(lines)])
