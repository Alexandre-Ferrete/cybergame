"""Quem joga neste computador: nomes, quem está a jogar e a pasta de cada um (docs/personagens.md).

O primeiro jogador é o dono do progresso que já existia: fica nas pastas de sempre. Os outros têm
uma pasta cada um, `jogadores/<id>/`. Não há palavras-passe: é só para não misturar o progresso.
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path

VERSION = 1
MAIN = "principal"
MAIN_NAME = "Jogador 1"
MAX_PLAYERS = 8
NAME_MAX = 24
INDEX = "jogadores.json"
REMOVED = "removidos"
_ID = re.compile(r"jogador-([1-9][0-9]{0,5})")


class PlayerError(Exception):
    """Um pedido que não se pode cumprir. A mensagem é para o jogador."""


def clean_name(text: str) -> str:
    name = " ".join(text.split())
    if not name:
        raise PlayerError("Escreve um nome.")
    if not name.isprintable():
        raise PlayerError("O nome tem um símbolo que o jogo não aceita. Usa letras, números e sinais simples.")
    if len(name) > NAME_MAX:
        raise PlayerError(f"O nome pode ter até {NAME_MAX} letras.")
    return name


def _valid(data) -> bool:
    if not isinstance(data, dict) or data.get("version") != VERSION or not isinstance(data.get("players"), list):
        return False
    ids = []
    for player in data["players"]:
        if not isinstance(player, dict) or not isinstance(player.get("id"), str) or not isinstance(player.get("name"), str):
            return False
        if player["id"] != MAIN and not _ID.fullmatch(player["id"]):     # um id é um nome de pasta
            return False
        try:
            clean_name(player["name"])
        except PlayerError:
            return False
        ids.append(player["id"])
    return MAIN in ids and len(set(ids)) == len(ids) and data.get("active") in ids


class Roster:
    def __init__(self, folder: Path, now: datetime) -> None:
        self.folder = folder
        self.players = [{"id": MAIN, "name": MAIN_NAME}]
        self.active = MAIN
        self._load(now)

    def _load(self, now: datetime) -> None:
        path = self.folder / INDEX
        missing, data = False, None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, NotADirectoryError):
            missing = True
        except OSError:            # existe mas não se deixa ler: não se mexe
            raise PlayerError(f"não foi possível ler a lista de personagens em {path}.") from None
        except (ValueError, RecursionError):
            pass
        if _valid(data):
            self.players = [{"id": one["id"], "name": clean_name(one["name"])} for one in data["players"]]
            self.active = data["active"]
            return
        if not missing:            # lista estragada: fica de lado, e os jogadores voltam pelas pastas
            try:
                os.replace(path, path.with_name(f"{INDEX}.corrompido-{now.strftime('%Y%m%d-%H%M%S')}"))
            except OSError:
                pass
        self.players += [{"id": f"jogador-{number}", "name": f"Jogador {number}"} for number in self._numbers(self.folder)]

    @staticmethod
    def _numbers(folder: Path) -> list[int]:
        try:
            found = [_ID.match(item.name) for item in folder.iterdir() if item.is_dir()]
        except OSError:
            return []
        return sorted({int(match[1]) for match in found if match})

    def _save(self, players: list[dict], active: str) -> None:
        """Grava primeiro e só depois muda a lista em memória."""
        path = self.folder / INDEX
        temporary = path.with_name(INDEX + ".tmp")
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps({"version": VERSION, "active": active, "players": players},
                                            ensure_ascii=False, indent=1), encoding="utf-8")
            os.replace(temporary, path)
        except OSError:
            raise PlayerError(f"Não foi possível gravar a lista de personagens em {self.folder}.") from None
        self.players, self.active = players, active

    def get(self, player_id: str) -> dict:
        for player in self.players:
            if player["id"] == player_id:
                return player
        raise PlayerError("Essa personagem não existe.")

    def _free_name(self, text: str, but: str = "") -> str:
        name = clean_name(text)
        if any(one["name"].casefold() == name.casefold() for one in self.players if one["id"] != but):
            raise PlayerError("Já há uma personagem com esse nome.")
        return name

    def add(self, text: str) -> str:
        name = self._free_name(text)
        if len(self.players) >= MAX_PLAYERS:
            raise PlayerError(f"Só cabem {MAX_PLAYERS} personagens.")
        # Um número nunca se repete, nem o de quem já foi removido: ninguém herda uma pasta antiga.
        used = [1, *(int(match[1]) for one in self.players if (match := _ID.fullmatch(one["id"]))),
                *self._numbers(self.folder), *self._numbers(self.folder / REMOVED)]
        player_id = f"jogador-{max(used) + 1}"
        self._save([*self.players, {"id": player_id, "name": name}], self.active)
        return player_id

    def rename(self, player_id: str, text: str) -> None:
        self.get(player_id)
        name = self._free_name(text, player_id)
        self._save([{**one, "name": name} if one["id"] == player_id else one for one in self.players], self.active)

    def choose(self, player_id: str) -> None:
        self.get(player_id)
        self._save(self.players, player_id)

    def remove(self, player_id: str) -> None:
        """Tira da lista e guarda a pasta em `removidos/`. Não apaga nada."""
        self.get(player_id)
        if player_id == MAIN:
            raise PlayerError("A primeira personagem não se remove: é dela o progresso que já existia.")
        if player_id == self.active:
            raise PlayerError("Essa personagem está a jogar. Troca primeiro para outra.")
        before = self.players
        self._save([one for one in self.players if one["id"] != player_id], self.active)
        source = self.folder / player_id
        if not source.exists():
            return
        try:
            (self.folder / REMOVED).mkdir(exist_ok=True)
            os.replace(source, self.folder / REMOVED / player_id)
        except OSError:
            self._save(before, self.active)
            raise PlayerError("Não foi possível arrumar a pasta dessa personagem.") from None

    def state_path(self, player_id: str, area_id: str, main: Path) -> Path:
        """O ficheiro de progresso de uma área; `main` é o do primeiro jogador."""
        self.get(player_id)
        return main if player_id == MAIN else self.folder / player_id / area_id / "progresso.json"
