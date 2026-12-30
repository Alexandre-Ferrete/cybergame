"""Os laboratórios: uma máquina Linux descartável, em Docker, por exercício (docs/laboratorio.md).

Alguns exercícios têm mais máquinas, numa rede privada só delas. Nenhuma máquina chega à internet
nem ao computador do jogador, não vê ficheiros do jogador, tem memória e processos limitados e apaga-se
no fim. O jogador é `ops`, com sudo lá dentro. Este módulo não conhece o jogo nem HTTP.
"""

import codecs
import concurrent.futures
import hashlib
import json
import os
import re
import secrets
import shlex
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

IMAGE_DIR = Path(__file__).resolve().parent / "lab_image"
# O que `liga-ts`, antes de `liga-site`, faz numa máquina: app.ts passa a app.js a cada gravação, e os erros de tipos ficam em TYPE_ERRORS.
TYPE_ERRORS = "/tmp/tipos.json"
TYPES = """cat > /usr/local/lib/tipos.js <<'FIMDOSTIPOS'
""" + (Path(__file__).resolve().parent / "lab_tipos.js").read_text(encoding="utf-8") + """
FIMDOSTIPOS
liga-ts() {
  cat > /home/ops/site/tsconfig.json <<'FIM'
{
  "compilerOptions": {
    "strict": true,
    "noEmit": true,
    "target": "es2022",
    "moduleDetection": "force",
    "types": []
  },
  "include": ["app.ts"]
}
FIM
  mkdir -p /tmp/.vscode/data/Machine
  echo '{"files.readonlyInclude": {"app.js": true}, "typescript.disableAutomaticTypeAcquisition": true}' > /tmp/.vscode/data/Machine/settings.json   # app.js nasce de app.ts
  chown -R ops:ops /home/ops/site /tmp/.vscode
  runuser -u ops -- /opt/vscode/node --no-warnings /usr/local/lib/tipos.js faz
  (cd / && setsid runuser -u ops -- /opt/vscode/node --no-warnings /usr/local/lib/tipos.js vigia >/dev/null 2>&1 </dev/null &)
}
"""
CHECKS = (Path(__file__).resolve().parent / "lab_checks.sh").read_text(encoding="utf-8")   # vai com cada teste: mudá-lo não obriga a refazer a imagem
LABEL = "cyberjogo.lab"            # o valor é o processo do jogo que criou a máquina
USER = "ops"
HOSTNAME = "servidor"
LIFETIME = "4h"                    # se o jogo morrer sem arrumar, a máquina acaba sozinha
START_TIMEOUT = 40
GOAL_TIMEOUT = 10
# Só nos exercícios com uma página (lab_image/liga-site): cabem o VS Code e o browser que a julga.
PAGE = ("--memory", "1g", "--cpus", "2", "--pids-limit", "400")
EDITOR = "/tmp/.vscode.sock"       # onde o VS Code escuta, dentro da máquina
EDITOR_START = """cd ~/site && setsid /opt/vscode/bin/openvscode-server --socket-path %s --connection-token %s --telemetry-level off \
  --disable-workspace-trust --server-data-dir /tmp/.vscode >/tmp/.vscode.log 2>&1 </dev/null &
for i in $(seq 150); do curl -s -o /dev/null --unix-socket %s http://localhost/version && exit 0; sleep 0.1; done; exit 1"""
SITE = "http://127.0.0.1:8000"     # dentro da máquina (lab_image/sitio.py)
KEEP = 200_000                     # caracteres de terminal guardados para quem recarrega a página
LIMITS = ("--memory", "384m", "--cpus", "1", "--pids-limit", "200", "--cap-drop", "ALL",
          *(part for cap in ("AUDIT_WRITE", "CHOWN", "DAC_OVERRIDE", "FOWNER", "FSETID", "KILL", "SETGID", "SETUID",
                                          "SYS_PTRACE")   # sem ela, sudo ss -p não mostrava os programas dos outros
            for part in ("--cap-add", cap)))
# Só nos exercícios de Kubernetes: cabem um servidor de API, dois nós simulados e os programas dos pods.
CLUSTER = ("--memory", "1g", "--cpus", "2", "--pids-limit", "400", "--cap-add", "NET_ADMIN")
CLUSTER_TIMEOUT = 90
# Só nos exercícios de rede. Valem apenas para a rede da própria máquina, nunca para a do computador.
NETWORK_CAPS = ("--cap-add", "NET_ADMIN", "--cap-add", "NET_RAW", "--cap-add", "SYS_CHROOT")
# --internal corta a internet; sem inhibit_ipv4 o computador do jogador tinha um endereço nesta rede.
NETWORK_OPTIONS = ("--internal", "-o", "com.docker.network.bridge.inhibit_ipv4=true")
# As redes de um exercício partilham o mesmo cabo: sem isto, um router ensinava as máquinas a contorná-lo.
# E os nomes do Docker escondiam o exercício: cada montagem decide que DNS se usa.
HOST_SETUP = """: > /etc/resolv.conf
iptables -t mangle -A INPUT -p icmp --icmp-type redirect -j DROP
iptables -t mangle -A OUTPUT -p icmp --icmp-type redirect -j DROP
iptables -t nat -F; iptables -t nat -X; true
"""
_swept = threading.Event()


class LabError(Exception):
    """A mensagem é para o jogador."""


def image_name() -> str:
    recipe = hashlib.sha256()
    for file in sorted(path for path in IMAGE_DIR.iterdir() if path.is_file()):
        recipe.update(file.name.encode() + b"\0" + file.read_bytes())
    return f"cyberjogo-lab:{recipe.hexdigest()[:12]}"


def _docker(*args: str, timeout: float = 20, text: str | None = None) -> subprocess.CompletedProcess:
    # Nunca passa por uma shell: cada argumento chega inteiro ao docker.
    return subprocess.run(["docker", *args], input=text, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False)


def status() -> str:
    """ready, build (falta a imagem), buildx (falta com que a construir), denied (sem permissão), stopped (Docker desligado) ou missing (sem Docker)."""
    if os.name != "posix":
        return "missing"
    try:
        server = _docker("version", "--format", "{{.Server.Version}}")
        if server.returncode:
            return "denied" if "permission denied" in server.stderr.lower() else "stopped"
        if _docker("image", "inspect", image_name()).returncode == 0:
            return "ready"
        # O pacote docker.io do Ubuntu não traz o buildx, e sem ele a receita da imagem não se constrói.
        return "build" if _docker("buildx", "version").returncode == 0 else "buildx"
    except FileNotFoundError:
        return "missing"
    except (OSError, subprocess.TimeoutExpired):
        return "stopped"


def build() -> None:
    """Constrói a imagem. É a única altura em que o jogo usa a internet."""
    try:
        done = _docker("build", "-q", "-t", image_name(), str(IMAGE_DIR), timeout=3600)
    except (OSError, subprocess.TimeoutExpired):
        raise LabError("A preparação demorou demasiado. Confirma a ligação à internet e tenta outra vez.") from None
    if done.returncode:
        reason = (done.stderr.strip().splitlines() or ["sem detalhes"])[-1]
        raise LabError(f"Não foi possível preparar a máquina: {reason}")
    try:                               # as de versões anteriores do jogo já não servem, e ocupam mais de 1 GB cada uma
        name = image_name()
        listed = _docker("images", name.partition(":")[0], "--format", "{{.Repository}}:{{.Tag}}").stdout.split()
        if old := [image for image in listed if image != name]:
            _docker("rmi", *old, timeout=120)      # sem -f: a que estiver a ser usada fica
    except (OSError, subprocess.TimeoutExpired):
        pass


@dataclass(frozen=True)
class GoalResult:
    name: str
    passed: bool
    note: str = ""                  # o que falta, quando o teste o sabe dizer


def _note(output: str) -> str:
    """A primeira linha que um teste escreve para o jogador: «nota: …», ou «linha 9: …», do valida."""
    found = re.search(r"^(?:nota: (.+)|(linha \d+: .+))$", output, re.MULTILINE)
    text = (found[1] or found[2]).strip()[:200] if found else ""
    first = text.split(" ", 1)[0]
    return text if re.search(r"[./~]\w|[a-z][A-Z]", first) else text[:1].upper() + text[1:]   # ana.txt não é Ana.txt


def _type_errors(text: str) -> list[dict]:
    """Os erros de tipos que a máquina conta. O ficheiro é do jogador, que lá pode escrever o que quiser."""
    try:
        found = json.loads(text or "[]")
        return [{"line": int(one["line"]), "code": int(one["code"]), "text": str(one["text"])[:400].encode("utf-8", "replace").decode()} for one in found[:20]]
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError):
        return []


def _sweep() -> None:
    """Apaga o que sobrou de um jogo que foi morto à força. Uma rede esquecida impedia o exercício de abrir."""
    if _swept.is_set():
        return
    _swept.set()
    for listing, remove in ((("ps", "-a"), ("rm", "-f")), (("network", "ls"), ("network", "rm"))):
        found = _docker(*listing, "--filter", f"label={LABEL}", "--format", f'{{{{.ID}}}} {{{{.Label "{LABEL}"}}}}')
        dead = [line.split()[0] for line in found.stdout.splitlines()
                if len(line.split()) == 2 and line.split()[1].isdigit() and not _running(int(line.split()[1]))]
        if dead:
            _docker(*remove, *dead)


def _running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass
    return True


class Machine:
    """A máquina do jogador, já com a avaria montada, e as outras da mesma rede, se houver (model.Network)."""

    def __init__(self, setup: str, network=None, cluster: bool = False) -> None:
        self.name = f"cyberjogo-lab-{secrets.token_hex(6)}"
        self.terminal: Terminal | None = None
        self.type_errors: list[dict] = []      # os de app.ts, vistos em page_stamp
        self.editor = ""               # o token do VS Code desta máquina, quando está ligado
        self.network = network
        self.hosts = {host.name: f"{self.name}-{host.name}" for host in network.hosts} if network else {}
        try:
            _sweep()
            if network is None:
                self._start(self.name, HOSTNAME, ("--network", "none", "--add-host", f"{HOSTNAME}:127.0.1.1",
                                                  *(CLUSTER if cluster else PAGE if "liga-site" in setup else ())))
            else:
                self._start_network()
            if self.run((TYPES if "liga-ts" in setup else "") + setup, timeout=CLUSTER_TIMEOUT if cluster else START_TIMEOUT).returncode:
                raise LabError("Não foi possível montar o exercício nesta máquina.")
        except (OSError, subprocess.TimeoutExpired):
            self.close()
            raise LabError("A máquina demorou demasiado a arrancar. Tenta outra vez.") from None
        except LabError:
            self.close()
            raise

    def _start(self, name: str, hostname: str, network: tuple[str, ...]) -> None:
        started = _docker("run", "-d", "--rm", "--init", "--pull", "never", "--name", name, "--label",
                          f"{LABEL}={os.getpid()}", "--hostname", hostname, *LIMITS, *network, image_name(), "sleep",
                          LIFETIME, timeout=START_TIMEOUT)
        if started.returncode:
            raise LabError("A máquina não arrancou. Confirma que o Docker está ligado e tenta outra vez.")

    def _start_network(self) -> None:
        made = _docker("network", "create", *NETWORK_OPTIONS, "--subnet", self.network.subnet, "--label",
                       f"{LABEL}={os.getpid()}", self.name)
        if made.returncode:
            raise LabError(f"Não foi possível criar a rede {self.network.subnet}. Se tiveres outro jogo aberto, fecha-o."
                           if "overlap" in made.stderr else "Não foi possível criar a rede deste exercício.")

        def start(name: str, hostname: str, address: str, router: bool) -> None:
            self._start(name, hostname, ("--network", self.name, "--ip", address, *NETWORK_CAPS, "--sysctl",
                                         f"net.ipv4.ip_forward={int(router)}"))

        def start_host(host) -> None:
            start(self.hosts[host.name], host.name, host.address, host.router)
            if self.run(HOST_SETUP + host.setup, timeout=START_TIMEOUT, host=host.name).returncode:
                raise LabError(f"Não foi possível montar a máquina {host.name}.")

        with concurrent.futures.ThreadPoolExecutor(len(self.network.hosts) + 1) as pool:
            jobs = [pool.submit(start_host, host) for host in self.network.hosts]
            # A máquina do jogador reencaminha sempre: em alguns exercícios, o router é ela.
            jobs.append(pool.submit(start, self.name, HOSTNAME, self.network.address, True))
        for job in jobs:
            job.result()
        self.run(": > /etc/resolv.conf; iptables -t nat -F; iptables -t nat -X")   # as regras são do DNS do Docker

    def run(self, script: str, user: str = "root", timeout: float = GOAL_TIMEOUT,
            host: str = "") -> subprocess.CompletedProcess:
        where = ("-w", f"/home/{USER}", self.hosts[host] if host else self.name)
        return _docker("exec", "-i", "-u", user, *where, "bash", "-s", timeout=timeout, text="umask 022\n" + script)

    def check(self, goals) -> list[GoalResult]:
        """Um objetivo está cumprido se o seu teste terminar com código 0."""
        found = []
        for goal in goals:
            try:
                done = self.run(CHECKS + goal.test, host=goal.host)
                passed = done.returncode == 0
                found.append(GoalResult(goal.name, passed, "" if passed else _note(done.stdout)))
            except subprocess.TimeoutExpired:
                found.append(GoalResult(goal.name, False))
            except OSError:
                raise LabError("O Docker deixou de responder.") from None
        if not self.alive():
            raise LabError("A máquina desligou-se. Recomeça-a para continuares.")
        return found

    def fetch(self, method: str, path: str, body: bytes = b"", kind: str = "") -> tuple[int, str, bytes, str]:
        """O que o servidor de dentro responde na porta do site: código, tipo, corpo e destino, se reencaminhar."""
        head = ("--head",) if method == "HEAD" else ("-X", method, *(("--data-binary", "@-") if body else ()))
        try:
            done = subprocess.run(
                ["docker", "exec", "-i", "-u", USER, self.name, "curl", "-s", "-g", "--path-as-is", "--max-time", "5", "-o", "-", "-H", f"Content-Type: {kind}",
                 *head, "-w", "\n%{http_code} %{content_type}\n%header{location}", "--url", SITE + path],
                input=body, capture_output=True, timeout=GOAL_TIMEOUT, check=False)
        except (OSError, subprocess.TimeoutExpired):
            raise LabError("A máquina não respondeu.") from None
        if done.returncode:
            raise LabError("O servidor da página não respondeu.")
        content, status, location = done.stdout.rsplit(b"\n", 2)
        code, _, found = status.decode("latin-1").partition(" ")
        location = location.decode("latin-1").removeprefix(SITE)
        return int(code), found or "application/octet-stream", b"" if method == "HEAD" else content, location if location.startswith("/") else ""

    def page_stamp(self) -> str:
        """Muda quando algum ficheiro do site muda: é a deixa para mostrar a página outra vez."""
        try:
            done = self.run("find ~/site -type f -not -path '*/node_modules/*' -not -name '*.ts' -printf '%T@ %s %P\\n' 2>/dev/null | sort | md5sum | cut -c1-32; "
                            f"head -c 20000 {TYPE_ERRORS} 2>/dev/null; true", USER)
        except (OSError, subprocess.TimeoutExpired):
            raise LabError("A máquina não respondeu.") from None
        if done.returncode:
            raise LabError("A máquina desligou-se.")
        stamp, _, types = done.stdout.partition("\n")
        self.type_errors = _type_errors(types)
        return stamp.strip()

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

    def open_editor(self) -> str:
        """Liga o VS Code dentro da máquina, uma só vez, e devolve o token sem o qual ele não responde."""
        if not self.editor:
            token = secrets.token_urlsafe(24)
            try:
                started = self.run(EDITOR_START % (EDITOR, token, EDITOR), USER, timeout=START_TIMEOUT).returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                started = False
            if not started:
                raise LabError("O VS Code não arrancou. Recomeça a máquina.")
            self.editor = token
        return self.editor

    def editor_pipe(self) -> subprocess.Popen:
        """Uma ligação nova ao VS Code: o que entra e o que sai são os bytes de um pedido HTTP ou de um WebSocket."""
        return subprocess.Popen(["docker", "exec", "-i", "-u", USER, self.name, "nc", "-U", EDITOR],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0)

    def first_file(self, names: list[str]) -> str:
        """O primeiro destes ficheiros do site que existe mesmo."""
        for name in names:
            if self.run(f"test -f ~/site/{shlex.quote(name)}", USER).returncode == 0:
                return name
        return ""

    def close(self) -> None:
        if self.terminal is not None:
            self.terminal.close()
        try:
            _docker("rm", "-f", self.name, *self.hosts.values())
            if self.network is not None:
                _docker("network", "rm", self.name)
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
