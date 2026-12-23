"""Arranca e fecha os jogos, e pede a cada um a sua ficha. Não conhece HTTP nem o formato do progresso."""

import json
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
HOST = "127.0.0.1"
SHEET_VERSION = 1
SHEET_TIMEOUT = 60           # segundos; um arranque a partir de /mnt/c no WSL é lento
START_TIMEOUT = 60
STOP_TIMEOUT = 5


class LaunchError(Exception):
    """Mensagem já escrita para o jogador."""


@dataclass(frozen=True)
class Area:
    id: str
    name: str
    package: str = ""
    folders: tuple[str, ...] = ()
    port: int = 0


def load_areas(path: Path = HERE / "areas.toml") -> list[Area]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [Area(raw["id"], raw["name"], raw.get("package", ""), tuple(raw.get("folders", ())), raw.get("port", 0))
            for raw in data["areas"]]


def last_line(text: str) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[-1] if lines else ""


class Launcher:
    def __init__(self, areas: list[Area], port: int, folders: dict[str, Path] | None = None,
                 states: Path | None = None) -> None:
        self.areas = areas
        self.port = port                  # a do programa central, para os jogos saberem voltar
        self.chosen = folders or {}       # pastas indicadas na linha de comandos
        self.states = states              # só para testes: progresso noutra pasta
        self.running: dict[str, subprocess.Popen] = {}
        self.lock = threading.Lock()

    def folder(self, area: Area) -> Path | None:
        options = [self.chosen[area.id]] if area.id in self.chosen else [
            Path(folder).expanduser() if folder.startswith("~") else REPO / folder for folder in area.folders]
        return next((path.resolve() for path in options if (path / area.package / "__main__.py").is_file()), None)

    def _command(self, area: Area, *args: str) -> tuple[list[str], Path]:
        folder = self.folder(area)
        if folder is None:
            raise LaunchError(f"Não encontrei a pasta do {area.package}. "
                              f"Arranca com --pasta {area.id}=CAMINHO para a indicares.")
        command = [sys.executable, "-m", area.package, *args]
        if self.states is not None:
            command += ["--estado", str(self.states / area.id / "progresso.json")]
        return command, folder

    # --- fichas ----------------------------------------------------------------------

    def _sheet(self, area: Area) -> dict:
        command, folder = self._command(area, "--ficha")
        try:
            done = subprocess.run(command, cwd=folder, stdin=subprocess.DEVNULL, capture_output=True,
                                  encoding="utf-8", errors="replace", timeout=SHEET_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise LaunchError(f"O {area.package} demorou demasiado a responder. Tenta outra vez.") from None
        except OSError as exc:
            raise LaunchError(f"Não foi possível correr o {area.package} ({type(exc).__name__}).") from None
        if "unrecognized arguments" in done.stderr:
            raise LaunchError(f"A tua cópia do {area.package} é antiga. Corre git pull em {folder}.")
        try:
            sheet = json.loads(done.stdout) if done.returncode == 0 else None
        except ValueError:
            sheet = None
        if not isinstance(sheet, dict):
            raise LaunchError(last_line(done.stderr) or f"O {area.package} não devolveu a ficha.")
        if sheet.get("version") != SHEET_VERSION:
            raise LaunchError(f"O {area.package} e o menu são de versões diferentes. Corre git pull nas duas pastas.")
        return sheet

    def _area_view(self, area: Area) -> dict:
        view = {"id": area.id, "name": area.name, "status": "soon", "sheet": None, "problem": ""}
        if area.package:
            try:
                view |= {"sheet": self._sheet(area), "status": "ready"}
            except LaunchError as exc:
                view |= {"problem": str(exc), "status": "problem"}
        return view

    def views(self) -> list[dict]:
        with ThreadPoolExecutor(max_workers=4) as pool:
            return list(pool.map(self._area_view, self.areas))

    # --- jogos -----------------------------------------------------------------------

    def _is_open(self, area: Area) -> bool:
        """Se quem responde na porta é mesmo este jogo, e não outro programa."""
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # nunca por um proxy
        try:
            with opener.open(f"http://{HOST}:{area.port}/", timeout=2) as page:
                return f'name="{area.package}-token"'.encode() in page.read(5000)
        except (OSError, ValueError, urllib.error.URLError):
            return False

    def open(self, area_id: str) -> str:
        """Endereço do jogo, já a responder. Só o arranca se ainda não estiver aberto."""
        area = next((area for area in self.areas if area.id == area_id and area.package), None)
        if area is None:
            raise LaunchError("Essa área ainda não existe.")
        with self.lock:
            if not self._is_open(area):
                self._start(area)
        return f"http://localhost:{area.port}/"

    def _start(self, area: Area) -> None:
        command, folder = self._command(area, "--web", str(area.port), "--central", str(self.port))
        with tempfile.TemporaryFile() as log:     # um ficheiro não enche, ao contrário de um pipe
            try:
                process = subprocess.Popen(command, cwd=folder, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            except OSError as exc:
                raise LaunchError(f"Não foi possível abrir o {area.package} ({type(exc).__name__}).") from None
            limit = time.monotonic() + START_TIMEOUT
            while time.monotonic() < limit:
                if process.poll() is not None:
                    log.seek(0)
                    reason = last_line(log.read().decode("utf-8", "replace"))
                    raise LaunchError(f"O {area.package} não abriu. {reason}".strip())
                if self._is_open(area):
                    self.running[area.id] = process
                    return
                time.sleep(0.1)
        self._stop(process)
        raise LaunchError(f"O {area.package} demorou demasiado a abrir. Tenta outra vez.")

    @staticmethod
    def _stop(process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(STOP_TIMEOUT)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()

    def close(self) -> None:
        """Fecha só os jogos que este programa abriu."""
        with self.lock:
            for process in self.running.values():
                self._stop(process)
            self.running.clear()
