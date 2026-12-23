"""Servidor do programa central. Usa as mesmas defesas do servidor do jogo (cyberjogo/web/server.py):
só 127.0.0.1, Host e Origin verificados, token novo em cada arranque e nenhum cabeçalho CORS."""

import errno
import secrets
import signal
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from cyberjogo.web.server import HERE as GAME_WEB
from cyberjogo.web.server import HOST, SECURITY_HEADERS, bind, refusal

from .launcher import Launcher, LaunchError

HERE = Path(__file__).resolve().parent


class OpenBody(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    area: Annotated[str, Field(max_length=40)]


def create_app(launcher: Launcher, port: int, stop: Callable[[], None], token: str | None = None) -> FastAPI:
    token = token or secrets.token_urlsafe(32)
    hosts = {f"{HOST}:{port}", f"localhost:{port}"}
    page = (HERE / "templates" / "index.html").read_text(encoding="utf-8").replace("{{token}}", token)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        refused = refusal(request, hosts, token)
        if refused is not None:
            response = JSONResponse({"error": refused[1]}, status_code=refused[0])
        else:
            response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.exception_handler(LaunchError)
    def launch_error(_request: Request, exc: LaunchError) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=409)

    @app.exception_handler(RequestValidationError)
    def bad_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"error": "Pedido inválido."}, status_code=400)

    # O estilo e os desenhos das cenas são os do jogo; o que é próprio do menu está em /central.
    app.mount("/static", StaticFiles(directory=GAME_WEB / "static"), name="static")
    app.mount("/central", StaticFiles(directory=HERE / "static"), name="central")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return page

    @app.get("/api/areas")
    def areas() -> dict:
        return {"areas": launcher.views()}

    @app.post("/api/open")
    def open_area(body: OpenBody) -> dict:
        return {"url": launcher.open(body.area)}

    @app.post("/api/quit")
    def leave(tasks: BackgroundTasks) -> dict:
        launcher.close()
        tasks.add_task(stop)          # só depois de a resposta seguir
        return {"ok": True}

    return app


def serve(launcher: Launcher, port: int) -> str | None:
    """Corre até Sair ou Ctrl+C. Devolve uma mensagem de erro se não puder arrancar."""
    try:
        sock = bind(port)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return f"a porta {port} já está ocupada. O menu já está aberto? Se não, usa outra: --porta {port + 10}."
        return f"não foi possível usar a porta {port} ({exc.strerror})."
    server: uvicorn.Server

    def stop(*_args) -> None:
        server.should_exit = True

    server = uvicorn.Server(uvicorn.Config(create_app(launcher, port, stop), log_level="warning", access_log=False,
                                           server_header=False, timeout_graceful_shutdown=2))
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, stop)      # fechar a janela do terminal também fecha os jogos
    print(f"Menu em http://localhost:{port}  (Ctrl+C para sair)", flush=True)
    try:
        server.run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    finally:
        launcher.close()
        sock.close()
    return None
