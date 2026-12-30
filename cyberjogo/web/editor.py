"""O VS Code dos exercícios de Front end, que corre dentro da máquina do exercício.

Aqui só se passam bytes entre uma porta de 127.0.0.1 e o VS Code, porque a máquina não tem rede. Não o
usa quem não deve: o VS Code só responde a quem traz o token desta máquina, criado ao ligá-lo, e esta
porta só aceita pedidos feitos a ela pelo nome certo e pela sua própria página.
"""

import os
import socket
import threading
from socketserver import BaseRequestHandler, ThreadingTCPServer

HOST = "127.0.0.1"
PORT = 8790                        # sempre a mesma, se estiver livre: o browser guarda o VS Code e não o pede outra vez
MAX_HEAD = 65_536


class _Server(ThreadingTCPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 64

    def handle_error(self, request, client_address) -> None:
        """O browser desiste de ligações a meio, e isso não é notícia para o terminal do jogador."""


class Editor:
    def __init__(self, port: int = PORT) -> None:
        self.machine = None
        self._port = port
        self._server: _Server | None = None
        self._lock = threading.Lock()
        self._open: dict[socket.socket, object] = {}      # cada ligação a passar bytes, e a máquina aonde vai

    def show(self, machine) -> int:
        """Passa a levar ao VS Code desta máquina e devolve a porta."""
        with self._lock:
            self.machine = machine
            # O browser reaproveita ligações: uma da máquina anterior levava o token novo ao VS Code errado, e dava «Forbidden».
            for request, other in list(self._open.items()):
                if other is not machine:
                    _cut(request)
            if self._server is None:
                try:
                    self._server = _Server((HOST, self._port), _handler(self))
                except OSError:
                    self._server = _Server((HOST, 0), _handler(self))
                threading.Thread(target=self._server.serve_forever, daemon=True).start()
            return self._server.server_address[1]

    def hide(self, machine) -> None:
        """Se for este o que se mostra, fecha a porta."""
        with self._lock:
            if self.machine is not machine:
                return
            self.machine, server, self._server = None, self._server, None
        if server is not None:
            server.shutdown()
            server.server_close()


    def join(self, request) -> object:
        """A máquina que está à vista agora, e não a de quando a ligação se abriu: o browser abre-as antes de precisar."""
        with self._lock:
            if self.machine is not None:
                self._open[request] = self.machine
            return self.machine

    def leave(self, request) -> None:
        with self._lock:
            self._open.pop(request, None)


def _cut(request) -> None:
    try:
        request.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass


def allowed(head: bytes, port: int) -> bool:
    """O primeiro pedido de cada ligação tem de ser para esta porta, e não pode vir de outra página."""
    names = {f"{HOST}:{port}", f"localhost:{port}"}
    found: dict[str, list[str]] = {"host": [], "origin": []}
    for line in head.decode("latin-1").split("\r\n")[1:]:
        name, _, value = line.partition(":")
        if name.lower() in found:
            found[name.lower()].append(value.strip())
    hosts, origins = found["host"], found["origin"]
    return len(hosts) == 1 and hosts[0] in names and (not origins or origins == [f"http://{hosts[0]}"])


def _handler(editor: Editor) -> type[BaseRequestHandler]:
    class Handler(BaseRequestHandler):
        def handle(self) -> None:
            head = b""
            self.request.settimeout(10)
            try:
                while b"\r\n\r\n" not in head and len(head) < MAX_HEAD:
                    more = self.request.recv(8192)
                    if not more:
                        return
                    head += more
            except OSError:
                return
            machine = editor.join(self.request) if allowed(head.partition(b"\r\n\r\n")[0], self.server.server_address[1]) else None
            if machine is None:
                self.request.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                return
            try:
                self._carry(machine, head)
            finally:
                editor.leave(self.request)

        def _carry(self, machine, head: bytes) -> None:
            self.request.settimeout(None)
            try:
                pipe = machine.editor_pipe()
            except OSError:
                return
            back = threading.Thread(target=self._back, args=(pipe,), daemon=True)
            back.start()
            try:
                while head:
                    pipe.stdin.write(head)
                    head = self.request.recv(65_536)
            except OSError:
                pass
            finally:
                pipe.kill()
                pipe.stdin.close()
                back.join(5)
                pipe.wait()
                pipe.stdout.close()

        def _back(self, pipe) -> None:
            try:
                while data := os.read(pipe.stdout.fileno(), 65_536):
                    self.request.sendall(data)
                self.request.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    return Handler


# Há um só ecrã, por isso há um só editor à vista.
EDITOR = Editor()
