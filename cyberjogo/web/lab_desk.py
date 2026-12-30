"""O laboratório de um ticket: abre, liga o terminal, verifica e arruma a máquina.

Há no máximo uma máquina por área. Arrancar e verificar demoram, por isso correm fora do trinco
do jogo; o trinco daqui garante que só acontece uma coisa de cada vez à máquina.
"""

import threading

from .. import lab
from .errors import GameError
from .editor import EDITOR
from .preview import PREVIEW

READ_WAIT = 20                     # segundos que um pedido de leitura espera por texto novo
MAX_INPUT = 20_000
WAITING = {
    "missing": "Este ticket faz-se numa máquina Linux verdadeira, e para isso o jogo precisa do Docker, que não está instalado.",
    "stopped": "O Docker está instalado mas desligado. Liga-o e tenta outra vez.",
    "denied": "O Docker está instalado, mas o teu utilizador ainda não o pode usar.",
    "build": "Falta preparar a máquina. É só uma vez, precisa de internet e descarrega cerca de 1,1 GB.",
    "buildx": "Ao Docker falta uma peça para preparar a máquina, o buildx. Num terminal do Ubuntu, corre: "
              "sudo apt install docker-buildx",
}


class LabDesk:
    def __init__(self, engine=lab) -> None:
        self.engine = engine
        self.preview, self.editor = PREVIEW, EDITOR
        self.lock = threading.Lock()
        self.ticket: tuple | None = None       # (tentativa, exercício) a que a máquina pertence
        self.machine = None
        self.wanted: tuple | None = None       # o ticket que está no ecrã; muda sem esperar pelo trinco

    def _guarded(self, action):
        try:
            return action()
        except lab.LabError as exc:
            raise GameError(str(exc), 503) from None

    def open(self, ticket: tuple, exercise, columns: int, rows: int, fresh: bool = False) -> dict:
        """Garante uma máquina para este ticket e o terminal ligado, ou diz o que falta."""
        self.wanted = ticket
        with self.lock:
            if self.wanted != ticket:
                raise GameError("Este ticket já não está aberto.")
            if fresh or self.ticket != ticket or (self.machine and not self.machine.alive()):
                self._drop()
            if self.machine is None:
                state = self.engine.status()
                if state != "ready":
                    return {"status": state, "message": WAITING[state]}
                self.machine = self._guarded(
                    lambda: self.engine.Machine(exercise.setup, exercise.network, exercise.cluster))
                self.ticket = ticket
                if self.wanted != ticket:      # saiu do ticket enquanto a máquina arrancava
                    self._drop()
                    raise GameError("Este ticket já não está aberto.")
            if exercise.page:                  # em Front end trabalha-se no VS Code, que traz o seu terminal
                token = self._guarded(self.machine.open_editor)
                return {"status": "ready", "message": "", "editor": {
                    "port": self.editor.show(self.machine), "token": token, "file": self._guarded(lambda: self.machine.first_file(exercise.site_files))}}
            self._guarded(lambda: self.machine.open_terminal(columns, rows)).resize(columns, rows)
            return {"status": "ready", "message": ""}

    def prepare(self) -> dict:
        with self.lock:
            if self.engine.status() == "build":
                self._guarded(self.engine.build)
            state = self.engine.status()
            return {"status": state, "message": WAITING.get(state, "")}

    def _terminal(self, ticket: tuple):
        machine = self.machine
        if self.ticket != ticket or machine is None or machine.terminal is None:
            raise GameError("Esta máquina já não está aberta.")
        return machine.terminal

    def read(self, ticket: tuple, position: int) -> dict:
        return self._terminal(ticket).read(position, READ_WAIT)

    def write(self, ticket: tuple, text: str) -> dict:
        if len(text) > MAX_INPUT:
            raise GameError("Texto demasiado grande para colar no terminal.", 413)
        self._terminal(ticket).write(text)
        return {"ok": True}

    def resize(self, ticket: tuple, columns: int, rows: int) -> dict:
        self._terminal(ticket).resize(columns, rows)
        return {"ok": True}

    def check(self, ticket: tuple, exercise) -> list:
        with self.lock:
            if self.ticket != ticket or self.machine is None:
                raise GameError("Esta máquina já não está aberta.")
            return self._guarded(lambda: self.machine.check(exercise.goals))

    def page(self, ticket: tuple, exercise) -> dict:
        """Onde está a página do jogador, e uma marca que muda quando ele a muda."""
        machine = self.machine
        if self.ticket != ticket or machine is None:
            raise GameError("Esta máquina já não está aberta.")
        if not exercise.page:
            raise GameError("Este ticket não tem página.", 404)
        stamp = self._guarded(machine.page_stamp)
        return {"address": self.preview.show(machine), "stamp": stamp, "types": machine.type_errors if "liga-ts" in exercise.setup else None,
                "path": self.preview.path, "viewport": self.preview.viewport}

    def _drop(self) -> None:
        if self.machine is not None:
            self.preview.hide(self.machine)
            self.editor.hide(self.machine)
            self.machine.close()
        self.machine = self.ticket = None

    def close(self) -> None:
        self.wanted = None
        if self.machine is None and not self.lock.locked():
            return
        with self.lock:
            if self.wanted is None:
                self._drop()

    def leave(self) -> None:
        """Como close, sem fazer o jogador esperar que a máquina se apague."""
        self.wanted = None
        if self.machine is not None or self.lock.locked():
            threading.Thread(target=self.close, daemon=True).start()
