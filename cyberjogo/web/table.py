"""A mesa: vários jogadores no mesmo servidor, um de cada vez.

Cada pessoa tem a sua aplicação, com os jogos dela e um token próprio. Um separador que ficou
aberto com outro jogador deixa de ser aceite, por isso nunca escreve no progresso errado.
"""

import json
import threading
from collections.abc import Callable
from pathlib import Path

from ..players import MAIN, MAX_PLAYERS, NAME_MAX, PlayerError, Roster
from . import look
from .errors import GameError


class Table:
    def __init__(self, roster: Roster, path_of: Callable[[str, str], Path], load: Callable[[str], dict]) -> None:
        """`path_of(jogador, área)` é o ficheiro de progresso; `load(jogador)` abre os jogos dele, ou lança
        PlayerError se a pasta não puder ser usada."""
        self.roster = roster
        self.path_of = path_of
        self.load = load
        self.lock = threading.RLock()
        self.notice = ""
        try:
            first = load(roster.active)
        except PlayerError as exc:            # a pasta de uma pessoa não impede as outras de jogar
            if roster.active == MAIN:
                raise
            self.notice = f"{self.name} não pode jogar: {exc}"
            roster.active = MAIN
            first = load(MAIN)
        self.opened = {roster.active: first}  # quem volta encontra os mesmos jogos e a mesma aplicação
        self.apps: dict = {}
        self.make: Callable | None = None     # faz a aplicação; o servidor põe-na aqui
        self.app = None

    @property
    def games(self) -> dict:
        return self.opened[self.roster.active]

    @property
    def name(self) -> str:
        return self.roster.get(self.roster.active)["name"]

    async def __call__(self, scope, receive, send) -> None:
        await self.app(scope, receive, send)

    def start(self, make: Callable) -> None:
        self.make = make
        self._show()

    def _show(self) -> None:
        active = self.roster.active
        if active not in self.apps:
            self.apps[active] = self.make()
        self.app = self.apps[active]

    def every(self) -> list:
        return [game for games in list(self.opened.values()) for game in games.values()]

    def close(self) -> None:
        for game in self.every():
            game.close()

    @staticmethod
    def _close_later(games: dict) -> None:
        """Larga as máquinas dos laboratórios sem fazer esperar quem pediu."""
        for game in games.values():
            threading.Thread(target=game.close, daemon=True).start()

    def _guarded(self, action, *args):
        try:
            return action(*args)
        except PlayerError as exc:
            raise GameError(str(exc), 409) from None

    def _open(self, player_id: str) -> dict:
        if player_id not in self.opened:
            self.opened[player_id] = self._guarded(self.load, player_id)
        return self.opened[player_id]

    def view(self) -> dict:
        with self.lock:
            return {"players": [self._card(player) for player in self.roster.players],
                    "max": MAX_PLAYERS, "name_max": NAME_MAX}

    def _card(self, player: dict) -> dict:
        """Lê os ficheiros sem abrir os jogos: ver a lista não conta como jogar."""
        levels, shown = 0, {}
        for area_id, game in self.games.items():
            state = _read(self.path_of(player["id"], area_id))
            kept = state.get("levels")
            kept = kept if isinstance(kept, dict) else {}
            levels += sum(isinstance(kept.get(level.id), dict) and bool(kept[level.id].get("first_passed_at"))
                          for level in game.levels)
            if game.area.common:
                shown = state
        return {**player, "active": player["id"] == self.roster.active, "main": player["id"] == MAIN,
                "levels": levels, "look": look.read(shown)}

    def choose(self, player_id: str) -> dict:
        with self.lock:
            before = self.roster.active
            if player_id != before:
                self._guarded(self.roster.get, player_id)
                self._open(player_id)
                self._guarded(self.roster.choose, player_id)
                self._show()
                self._close_later(self.opened[before])
            return {"ok": True}

    def add(self, name: str, sex: str) -> dict:
        """Cria a personagem e passa a jogar com ela."""
        if sex not in look.PARTS["sexo"]:
            raise GameError("Essa opção não existe.", 404)
        with self.lock:
            player_id = self._guarded(self.roster.add, name)
            try:
                look.Look(self._open(player_id)).change({"sexo": sex})
            except GameError:                     # não fica uma personagem que não se consegue abrir
                self.opened.pop(player_id, None)
                self._guarded(self.roster.remove, player_id)
                raise
            return self.choose(player_id)

    def rename(self, player_id: str, name: str) -> dict:
        with self.lock:
            self._guarded(self.roster.rename, player_id, name)
            return self.view()

    def remove(self, player_id: str) -> dict:
        with self.lock:
            self._guarded(self.roster.remove, player_id)
            self.apps.pop(player_id, None)
            self._close_later(self.opened.pop(player_id, {}))
            return self.view()


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}
