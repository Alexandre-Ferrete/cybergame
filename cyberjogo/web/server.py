"""Servidor web local (FastAPI).

Este servidor corre código Python do jogador, por isso só pode ser usado a partir da
própria máquina e pela própria página:
- escuta só em 127.0.0.1 (não há opção para mudar);
- recusa pedidos com um Host que não seja o seu (DNS rebinding);
- a API exige um token novo em cada arranque, que só a página inicial conhece;
- os POST têm de trazer o Origin da própria página (CSRF);
- não há cabeçalhos CORS: nenhum outro site pode ler as respostas.
"""

import errno
import secrets
import socket
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .game import MAX_TEXT, GameError, WebGame

HOST = "127.0.0.1"
DEFAULT_PORT = 8765                # igual a cli.DEFAULT_WEB_PORT
MAX_BODY = 1_000_000
TOKEN_HEADER = "x-cyberjogo-token"
HERE = Path(__file__).resolve().parent
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cache-Control": "no-store",
}

Text = Annotated[str, Field(max_length=MAX_TEXT)]
Short = Annotated[str, Field(max_length=2000)]


class Body(BaseModel):
    # strict: "1" não passa por 1, nem 1 por True. forbid: um campo desconhecido é um erro.
    model_config = ConfigDict(strict=True, extra="forbid")


class LevelBody(Body):
    level: Short


class AttemptBody(Body):
    attempt: Short


class GuessBody(AttemptBody):
    option: int


class AnswerBody(AttemptBody):
    choice: int | None = None
    value: bool | None = None
    text: Short | None = None
    order: Annotated[list[int], Field(max_length=50)] | None = None


class MissionBody(AttemptBody):
    text: Text | None = None


class CodeBody(AttemptBody):
    text: Text
    force: bool = False


class SurveyBody(Body):
    ref: Short
    question: Short
    value: int


class WeekBody(Body):
    goal: int | None = None
    paused: bool | None = None


class DeliverySaveBody(LevelBody):
    text: Text
    known: Text
    force: bool = False


class DeliverBody(LevelBody):
    grade: Short = ""
    note: Short = ""
    confirm: bool = False


class DraftBody(Body):
    controls: Annotated[list[Short], Field(max_length=10)]


class ActionBody(Body):
    action: Short


class RoundBody(Body):
    round: Short


class DecideBody(RoundBody):
    line: int
    sure: bool


def refusal(request: Request, hosts: set[str], token: str) -> tuple[int, str] | None:
    """Porque é que o pedido é recusado, ou None se puder passar."""
    host = request.headers.get("host", "")
    if host not in hosts:
        return 421, "Host não aceite."
    if not request.url.path.startswith("/api/"):
        return None if request.method in ("GET", "HEAD") else (405, "Método não aceite.")
    given = request.headers.get(TOKEN_HEADER, "")
    if not secrets.compare_digest(given.encode(), token.encode()):
        return 403, "Sessão inválida: o jogo foi reiniciado. Recarrega a página."
    origin = request.headers.get("origin")
    # O Origin tem de ser o da página que fez o pedido, e não só um dos aceites.
    if origin != f"http://{host}" and (origin is not None or request.method not in ("GET", "HEAD")):
        return 403, "Origem não aceite."
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isascii() or not length.isdigit():
            return 411, "Falta o tamanho do pedido."
        if int(length) > MAX_BODY:
            return 413, "Pedido demasiado grande."
    return None


def create_app(game: WebGame, port: int, token: str | None = None) -> FastAPI:
    token = token or secrets.token_urlsafe(32)
    hosts = {f"{HOST}:{port}", f"localhost:{port}"}
    page = (HERE / "templates" / "index.html").read_text(encoding="utf-8").replace("{{token}}", token)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        game.close()

    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    @app.middleware("http")
    async def guard(request: Request, call_next):
        refused = refusal(request, hosts, token)
        if refused is not None:
            response = JSONResponse({"error": refused[1]}, status_code=refused[0])
        else:
            response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.exception_handler(GameError)
    def game_error(_request: Request, exc: GameError) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    def bad_request(_request: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse({"error": "Pedido inválido."}, status_code=400)

    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    @app.get("/", response_class=HTMLResponse)
    def index() -> str:
        return page

    # As rotas são funções normais (não async): correm em threads e a execução dos
    # testes do jogador não prende o servidor.
    @app.get("/api/hub")
    def hub() -> dict:
        return game.hub()

    @app.get("/api/inventory")
    def inventory() -> dict:
        return game.inventory()

    @app.post("/api/week")
    def week(body: WeekBody) -> dict:
        return game.set_week(body.goal, body.paused)

    @app.post("/api/survey")
    def survey(body: SurveyBody) -> dict:
        return game.survey(body.ref, body.question, body.value)

    @app.post("/api/level/open")
    def level_open(body: LevelBody) -> dict:
        return game.open_level(body.level)

    @app.post("/api/level/next")
    def level_next(body: AttemptBody) -> dict:
        return game.advance(body.attempt)

    @app.post("/api/level/guess")
    def level_guess(body: GuessBody) -> dict:
        return game.guess(body.attempt, body.option)

    @app.post("/api/level/answer")
    def level_answer(body: AnswerBody) -> dict:
        return game.answer(body.attempt, body.choice, body.value, body.text, body.order)

    @app.post("/api/level/mission")
    def level_mission(body: MissionBody) -> dict:
        return game.mission(body.attempt, body.text)

    @app.post("/api/level/hint")
    def level_hint(body: AttemptBody) -> dict:
        return game.hint(body.attempt)

    @app.post("/api/level/skip")
    def level_skip(body: AttemptBody) -> dict:
        return game.skip(body.attempt)

    @app.post("/api/level/leave")
    def level_leave(body: AttemptBody) -> dict:
        return game.leave(body.attempt)

    @app.post("/api/code/reload")
    def code_reload(body: AttemptBody) -> dict:
        return game.reload_code(body.attempt)

    @app.post("/api/code/save")
    def code_save(body: CodeBody) -> dict:
        return game.save_code(body.attempt, body.text, body.force)

    @app.post("/api/code/check")
    def code_check(body: AttemptBody) -> dict:
        return game.check_code(body.attempt)

    @app.post("/api/delivery/save")
    def delivery_save(body: DeliverySaveBody) -> dict:
        return game.save_delivery(body.level, body.text, body.known, body.force)

    @app.post("/api/delivery/deliver")
    def delivery_deliver(body: DeliverBody) -> dict:
        return game.deliver(body.level, body.grade, body.note, body.confirm)

    @app.post("/api/raid/draft")
    def raid_draft() -> dict:
        return game.raid_draft()

    @app.post("/api/raid/begin")
    def raid_begin(body: DraftBody) -> dict:
        return game.raid_begin(body.controls)

    @app.post("/api/raid/act")
    def raid_act(body: ActionBody) -> dict:
        return game.raid_act(body.action)

    @app.post("/api/raid/turn")
    def raid_turn() -> dict:
        return game.raid_end_turn()

    @app.post("/api/raid/leave")
    def raid_leave() -> dict:
        return game.raid_leave()

    @app.post("/api/review/open")
    def review_open() -> dict:
        return game.review.open()

    @app.post("/api/review/decide")
    def review_decide(body: DecideBody) -> dict:
        return game.review.decide(body.round, body.line, body.sure)

    @app.post("/api/review/next")
    def review_next(body: RoundBody) -> dict:
        return game.review.advance(body.round)

    @app.post("/api/review/leave")
    def review_leave(body: RoundBody) -> dict:
        return game.review.leave(body.round)

    return app


def bind(port: int) -> socket.socket:
    """Reserva a porta em 127.0.0.1; OSError se já estiver ocupada."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((HOST, port))
    except BaseException:
        sock.close()
        raise
    return sock


def serve(game: WebGame, port: int = DEFAULT_PORT) -> str | None:
    """Corre o servidor até Ctrl+C. Devolve uma mensagem de erro se não puder arrancar."""
    try:
        sock = bind(port)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return f"a porta {port} já está ocupada. O jogo já está aberto? Se não, usa outra: --web {port + 1}."
        return f"não foi possível usar a porta {port} ({exc.strerror})."
    port = sock.getsockname()[1]
    print(f"Cyberjogo em http://localhost:{port}  (Ctrl+C para sair)", flush=True)
    config = uvicorn.Config(create_app(game, port), log_level="warning", access_log=False,
                            server_header=False, timeout_graceful_shutdown=2)
    try:
        uvicorn.Server(config).run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    finally:
        game.close()
        sock.close()
    return None
