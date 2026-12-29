"""O site do jogador, ~/site, em http://127.0.0.1:8000. É daqui que o jogo tira a página que mostra ao lado do terminal."""

import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

SITE = "/home/ops/site"


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                      ".js": "text/javascript; charset=utf-8", ".json": "application/json", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}

    error_message_format = ('<!DOCTYPE html><html lang="pt"><meta charset="utf-8"><title>%(code)d</title>'
                            '<h1>%(code)d</h1><p>%(explain)s</p>')
    responses = {**SimpleHTTPRequestHandler.responses,
                 404: ("Falta", "O servidor não encontrou o que esta página pediu. Confirma o caminho."),
                 501: ("Sem suporte", "O pedido chegou, mas este servidor só mostra ficheiros: não sabe receber formulários enviados com post.")}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def server(port, folder=SITE):
    return ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=folder))


if __name__ == "__main__":
    server(int(sys.argv[1]) if len(sys.argv) > 1 else 8000).serve_forever()
