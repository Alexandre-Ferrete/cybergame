"""A página do jogador ao vivo, ao lado do VS Code, nos exercícios de Front end.

O que o jogador escreve corre no browser dele, por isso nunca é servido pela porta do jogo: tem outra
porta, também só em 127.0.0.1. Para o browser são dois sítios diferentes, e a página não chega ao token
nem aos pedidos do jogo. A CSP não a deixa pedir nada a mais ninguém, e não há service workers, que
lhe davam páginas sem CSP. Cada pedido vai buscar o que o servidor de dentro da máquina responder; a
máquina continua sem rede.
"""

import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from ..lab import LabError

HOST = "127.0.0.1"
MAX_BODY = 100_000
SANDBOX = "allow-scripts allow-same-origin allow-forms allow-modals"
CSP = ("default-src 'self' 'unsafe-inline' data: blob:; connect-src 'self'; form-action 'self'; base-uri 'self'; object-src 'none'; worker-src 'none'; "
       f"frame-ancestors http://127.0.0.1:* http://localhost:*; sandbox {SANDBOX}")
VIEWPORT = re.compile(rb"<meta[^>]*\bname\s*=\s*[\"']?viewport\b", re.I)
HEAD = re.compile(rb"<head[^>]*>|<!doctype[^>]*>", re.I)
# Conta ao jogo o que a página escreve na consola e os erros que dá: quem começa não sabe abrir a do browser.
# O Chrome não avisa a página dos erros que nascem dentro do fetch e do json: lançados outra vez daqui (own), já avisa, e com a linha.
# Vai numa linha só, para os números das linhas de index.html não mudarem, e apaga-se a si próprio.
SPY = r"""<script>(() => {
let logs = 100, errors = 20;
const send = (kind, text, where = "") => parent.postMessage({ consola: kind, texto: String(text).slice(0, 500), onde: where }, "*");
const say = (kind, ...rest) => { if (kind === "log" ? logs-- > 0 : errors-- > 0) send(kind, ...rest); else if (logs === -1) send("log", "… e mais linhas"); };
const inside = (error) => { const [, file, line] = /([^\/(\s]+\.js):(\d+)/.exec(error?.stack || "") || []; return file ? file + ":" + line : ""; };
const failed = (error) => say("erro", error, inside(error));
const show = (value) => {
  if (typeof value !== "object" || value === null) return typeof value === "function" ? "função " + value.name : String(value);
  if (value instanceof Element) return "<" + value.localName + ">";
  const kind = value.constructor?.name || "Object", size = value instanceof NodeList || value instanceof HTMLCollection ? value.length : value.size;
  if (!Array.isArray(value) && !["Object", "String", "Number", "Date"].includes(kind)) return kind + (typeof size === "number" ? "(" + size + ")" : "");
  try { return JSON.stringify(value); } catch { return kind; }
};
send("inicio", "");
addEventListener("error", (event) => {
  const { target, filename, lineno, message, error } = event;
  if (event instanceof ErrorEvent) say("erro", message, inside(error) || (lineno && !/JSON/.test(message) ? ((filename || "").split(/[?#]/)[0].split("/").pop() || "index.html") + ":" + lineno : ""));
  else if (target.localName) { const url = new URL(target.src || target.href || "", location.href); say(url.origin === location.origin || url.protocol === "file:" ? "falta" : "fora", url.pathname.split("/").pop() || url.host); }
}, true);
addEventListener("unhandledrejection", ({ reason }) => failed(reason));
const own = (at, name) => { const real = at[name]; at[name] = async function (...all) { try { return await real.apply(this, all); } catch (error) { throw error instanceof DOMException ? error : new error.constructor(error.message); } }; };
for (const name of ["log", "info", "warn", "error"]) { const real = console[name]; console[name] = (...all) => { if (all.length === 1 && all[0] instanceof Error) failed(all[0]); else say("log", all.map(show).join(" ")); real.apply(console, all); }; }
own(window, "fetch");
own(Response.prototype, "json");
document.currentScript.remove();
})()</script>""".replace("\n", " ").encode()
CLOSED = "<!DOCTYPE html><meta charset=utf-8><title>Página fechada</title><p>Esta página já não está aberta."


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address) -> None:
        """O browser desiste de pedidos a meio, e isso não é notícia para o terminal do jogador."""


class Preview:
    def __init__(self) -> None:
        self.machine = None
        self.path, self.viewport = "/", True      # a página que o jogador tem à frente, e se ela se adapta a um telemóvel
        self._server: ThreadingHTTPServer | None = None
        self._lock = threading.Lock()

    def show(self, machine) -> str:
        """Passa a mostrar a página desta máquina e devolve o endereço."""
        with self._lock:
            if self.machine is not machine:
                self.machine, self.path, self.viewport = machine, "/", True
            if self._server is None:
                self._server = QuietServer((HOST, 0), _handler(self))
                threading.Thread(target=self._server.serve_forever, daemon=True).start()
            return f"http://{HOST}:{self._server.server_port}/"

    def seen(self, path: str, kind: str, body: bytes) -> None:
        """O painel abriu esta página: é a ela que volta quando o jogador grava."""
        if kind.startswith("text/html"):
            self.path, self.viewport = path, bool(VIEWPORT.search(body))

    def hide(self, machine) -> None:
        """Se for esta a que se mostra, fecha a porta."""
        with self._lock:
            if self.machine is not machine:
                return
            self.machine, server, self._server = None, self._server, None
        if server is not None:
            server.shutdown()
            server.server_close()


def with_spy(page: bytes) -> bytes:
    """A página com o recado da consola logo no princípio, antes de qualquer script do jogador."""
    found = HEAD.search(page)
    # O <head> vem quase sempre a seguir ao DOCTYPE: é lá dentro que ele fica, se houver.
    if found and not found.group().lower().startswith(b"<head"):
        found = re.search(rb"<head[^>]*>", page, re.I) or found
    at = found.end() if found else 0
    return page[:at] + SPY + page[at:]


def _handler(preview: Preview) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def _answer(self, status: int, kind: str, body: bytes, location: str = "") -> None:
            self.send_response(status)
            for name, value in (("Content-Type", kind), ("Content-Length", str(len(body))), ("Content-Security-Policy", CSP),
                                ("X-Content-Type-Options", "nosniff"), ("Cache-Control", "no-store"), ("Referrer-Policy", "same-origin"),
                                *((("Location", location),) if location else ())):
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def do_GET(self) -> None:
            own = self.headers.get("Host")       # a página fica sempre no nome que o jogo não usa (lab.js)
            origin = self.headers.get("Origin")
            if own not in (f"{HOST}:{self.server.server_port}", f"localhost:{self.server.server_port}") or origin not in (None, f"http://{own}"):
                return self._answer(403, "text/plain; charset=utf-8", "Origem não aceite.".encode())
            if self.headers.get("Service-Worker"):
                return self._answer(403, "text/plain; charset=utf-8", "Aqui não há service workers.".encode())
            size = self.headers.get("Content-Length") or "0"
            if not (size.isascii() and size.isdigit()) or int(size) > MAX_BODY:
                return self._answer(413, "text/plain; charset=utf-8", "Pedido demasiado grande.".encode())
            body = self.rfile.read(int(size))
            machine = preview.machine
            if machine is None or not self.path.startswith("/"):
                return self._answer(404, "text/html; charset=utf-8", CLOSED.encode())
            try:
                found = machine.fetch(self.command, self.path, body, self.headers.get("Content-Type", ""))
            except LabError as exc:
                return self._answer(502, "text/plain; charset=utf-8", str(exc).encode())
            if self.command == "GET" and found[0] == 200 and self.headers.get("Sec-Fetch-Dest") == "iframe":
                preview.seen(self.path, found[1], found[2])
                if found[1].startswith("text/html"):
                    found = (*found[:2], with_spy(found[2]), *found[3:])
            self._answer(*found)

        do_HEAD = do_POST = do_PUT = do_DELETE = do_PATCH = do_GET

        def log_message(self, *args) -> None:
            pass

    return Handler


# Há um só ecrã, por isso há uma só página à vista.
PREVIEW = Preview()
