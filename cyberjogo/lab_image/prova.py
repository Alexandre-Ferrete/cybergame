"""Verifica a API do jogador numa cópia, para nada do que se pede aqui mexer na dele.

Lê Python da entrada: `m` é o app.py acabado de importar, `c` um cliente e `J` o corpo de uma resposta em JSON.
Sem app.py na pasta, `m` e `c` são None. `serve` finge um serviço de fora.
"""

import os
import pwd
import shutil
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer



def serve(answer):
    """Um serviço de fora. `answer(caminho, corpo)` dá (código, texto). Devolve o endereço e a lista dos pedidos (verbo, caminho, corpo, cabeçalhos)."""
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()
            requests.append((self.command, self.path, body, dict(self.headers)))
            status, text = answer(self.path, body)
            data = text.encode()
            try:
                self.send_response(status)
                self.send_header("Content-Type", "application/json" if text[:1] in "[{" else "text/xml; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except OSError:
                pass

        do_POST = do_DELETE = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{server.server_port}", requests


code = sys.stdin.read()
player = pwd.getpwnam("ops")
with tempfile.TemporaryDirectory() as folder:
    copy = shutil.copytree("/home/ops/api", folder + "/api")
    os.chmod(folder, 0o755)
    child = os.fork()
    if not child:
        os.setgid(player.pw_gid)
        os.setuid(player.pw_uid)
        status = 1
        try:
            os.chdir(copy)
            sys.dont_write_bytecode = True
            sys.path.insert(0, copy)
            m = __import__("app") if os.path.exists("app.py") else None
            exec(code, {"m": m, "c": m and m.app.test_client(), "J": lambda answer: answer.get_json(silent=True), "serve": serve})
            status = 0
        except BaseException as problem:
            print(type(problem).__name__, problem, file=sys.stderr)
        sys.stdout.flush()
        os._exit(status)
    sys.exit(os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) and 1)
