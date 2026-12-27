"""Os laboratórios: uma máquina Linux descartável, em Docker, por exercício (docs/laboratorio.md).

A máquina não tem rede, não vê ficheiros do jogador, tem memória e processos limitados e apaga-se
no fim. O jogador é `ops`, com sudo lá dentro. Este módulo não conhece o jogo nem HTTP.
"""

import codecs
import hashlib
import os
import secrets
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

IMAGE_DIR = Path(__file__).resolve().parent / "lab_image"
LABEL = "cyberjogo.lab"
USER = "ops"
HOSTNAME = "servidor"
LIFETIME = "4h"                    # se o jogo morrer sem arrumar, a máquina acaba sozinha
START_TIMEOUT = 40
GOAL_TIMEOUT = 10
KEEP = 200_000                     # caracteres de terminal guardados para quem recarrega a página
LIMITS = ("--network", "none", "--memory", "256m", "--cpus", "1", "--pids-limit", "200", "--cap-drop", "ALL",
          *(part for cap in ("AUDIT_WRITE", "CHOWN", "DAC_OVERRIDE", "FOWNER", "FSETID", "KILL", "SETGID", "SETUID")
            for part in ("--cap-add", cap)))


class LabError(Exception):
    """A mensagem é para o jogador."""


def image_name() -> str:
    recipe = (IMAGE_DIR / "Dockerfile").read_bytes()
    return f"cyberjogo-lab:{hashlib.sha256(recipe).hexdigest()[:12]}"


def _docker(*args: str, timeout: float = 20, text: str | None = None) -> subprocess.CompletedProcess:
    # Nunca passa por uma shell: cada argumento chega inteiro ao docker.
    return subprocess.run(["docker", *args], input=text, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False)


def status() -> str:
    """ready, build (falta a imagem), denied (sem permissão), stopped (Docker desligado) ou missing (sem Docker)."""
    if os.name != "posix":
        return "missing"
    try:
        server = _docker("version", "--format", "{{.Server.Version}}")
        if server.returncode:
            return "denied" if "permission denied" in server.stderr.lower() else "stopped"
        return "ready" if _docker("image", "inspect", image_name()).returncode == 0 else "build"
    except FileNotFoundError:
        return "missing"
    except (OSError, subprocess.TimeoutExpired):
        return "stopped"


def build() -> None:
    """Constrói a imagem. É a única altura em que o jogo usa a internet."""
    try:
        done = _docker("build", "-q", "-t", image_name(), str(IMAGE_DIR), timeout=900)
    except (OSError, subprocess.TimeoutExpired):
        raise LabError("A preparação demorou demasiado. Confirma a ligação à internet e tenta outra vez.") from None
    if done.returncode:
        reason = (done.stderr.strip().splitlines() or ["sem detalhes"])[-1]
        raise LabError(f"Não foi possível preparar a máquina: {reason}")


@dataclass(frozen=True)
class GoalResult:
    name: str
    passed: bool


class Machine:
    """Uma máquina a correr, já com a avaria montada."""

    def __init__(self, setup: str) -> None:
        self.name = f"cyberjogo-lab-{secrets.token_hex(6)}"
        self.terminal: Terminal | None = None
        try:
            started = _docker("run", "-d", "--rm", "--init", "--pull", "never", "--name", self.name, "--label", LABEL,
                              "--hostname", HOSTNAME, "--add-host", f"{HOSTNAME}:127.0.1.1", *LIMITS, image_name(), "sleep", LIFETIME, timeout=START_TIMEOUT)
            if started.returncode:
                raise LabError("A máquina não arrancou. Confirma que o Docker está ligado e tenta outra vez.")
            ready = self.run(setup, timeout=START_TIMEOUT)
            if ready.returncode:
                raise LabError("Não foi possível montar o exercício nesta máquina.")
        except (OSError, subprocess.TimeoutExpired):
            self.close()
            raise LabError("A máquina demorou demasiado a arrancar. Tenta outra vez.") from None
        except LabError:
            self.close()
            raise

    def run(self, script: str, user: str = "root", timeout: float = GOAL_TIMEOUT) -> subprocess.CompletedProcess:
        return _docker("exec", "-i", "-u", user, "-w", f"/home/{USER}", self.name, "bash", "-s", timeout=timeout,
                       text="umask 022\n" + script)

    def check(self, goals) -> list[GoalResult]:
        """Um objetivo está cumprido se o seu teste terminar com código 0."""
        found = []
        for goal in goals:
            try:
                found.append(GoalResult(goal.name, self.run(goal.test).returncode == 0))
            except subprocess.TimeoutExpired:
                found.append(GoalResult(goal.name, False))
            except OSError:
                raise LabError("O Docker deixou de responder.") from None
        if not self.alive():
            raise LabError("A máquina desligou-se. Recomeça-a para continuares.")
        return found

    def alive(self) -> bool:
        try:
            return _docker("inspect", "-f", "{{.State.Running}}", self.name).stdout.strip() == "true"
        except (OSError, subprocess.TimeoutExpired):
            return False

    def open_terminal(self, columns: int, rows: int) -> "Terminal":
        if self.terminal is None or self.terminal.closed:
            self.terminal = Terminal(["docker", "exec", "-it", "-u", USER, "-w", f"/home/{USER}", self.name,
                                      "bash", "-l"], columns, rows)
        return self.terminal

    def close(self) -> None:
        if self.terminal is not None:
            self.terminal.close()
        try:
            _docker("rm", "-f", self.name)
        except (OSError, subprocess.TimeoutExpired):
            pass                       # acaba sozinha ao fim de LIFETIME


class Terminal:
    """Um programa interativo ligado a um pseudoterminal. O texto lê-se por posição, com espera."""

    def __init__(self, command: list[str], columns: int, rows: int) -> None:
        import pty                     # só existe em Linux e macOS

        self._master, slave = pty.openpty()
        self.closed = False
        self._text = ""
        self._start = 0                # posição do primeiro carácter ainda guardado
        self._news = threading.Condition()
        self.resize(columns, rows)
        try:
            self._process = subprocess.Popen(command, stdin=slave, stdout=slave, stderr=slave, close_fds=True,
                                             start_new_session=True, preexec_fn=_own_terminal)
        except OSError:
            os.close(self._master)
            self.closed = True
            raise LabError("Não foi possível abrir o terminal.") from None
        finally:
            os.close(slave)
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        decode = codecs.getincrementaldecoder("utf-8")("replace").decode
        while True:
            try:
                data = os.read(self._master, 65536)
            except OSError:            # EIO: o programa acabou
                data = b""
            with self._news:
                self._text += decode(data, final=not data)
                extra = len(self._text) - KEEP
                if extra > 0:
                    self._text, self._start = self._text[extra:], self._start + extra
                if not data:
                    self.closed = True
                    os.close(self._master)
                self._news.notify_all()
            if not data:
                self._process.wait()
                return

    def read(self, position: int, wait: float) -> dict:
        """O texto a partir de `position`; espera até `wait` segundos se ainda não houver mais."""
        with self._news:
            self._news.wait_for(lambda: self.closed or self._start + len(self._text) > position, wait)
            begin = max(0, position - self._start)
            return {"text": self._text[begin:], "position": self._start + len(self._text), "closed": self.closed}

    def write(self, text: str) -> None:
        data = text.encode("utf-8", "replace")
        with self._news:
            if self.closed:
                return
        while data:
            try:
                data = data[os.write(self._master, data):]
            except OSError:
                return

    def resize(self, columns: int, rows: int) -> None:
        import fcntl
        import struct
        import termios

        try:
            fcntl.ioctl(self._master, termios.TIOCSWINSZ, struct.pack("HHHH", rows, columns, 0, 0))
        except OSError:
            pass

    def close(self) -> None:
        if self._process.poll() is None:
            self._process.kill()
        self._reader.join(3)


def _own_terminal() -> None:
    """No processo filho: o pseudoterminal passa a ser o terminal dele (Ctrl+C, tamanho da janela)."""
    import fcntl
    import termios

    fcntl.ioctl(0, termios.TIOCSCTTY, 0)
