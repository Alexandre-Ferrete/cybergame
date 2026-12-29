"""Servidor web local (FastAPI): a página inicial e as áreas, num só endereço.

Este servidor corre código Python do jogador, por isso só pode ser usado a partir da
própria máquina e pela própria página:
- escuta só em 127.0.0.1 (não há opção para mudar);
- recusa pedidos com um Host que não seja o seu (DNS rebinding);
- tudo o que não seja uma página ou um ficheiro estático exige um token novo em cada arranque,
  que só as próprias páginas conhecem;
- os POST têm de trazer o Origin da própria página (CSRF);
- não há cabeçalhos CORS: nenhum outro site pode ler as respostas.
"""

import errno
import html
import secrets
import signal
import socket
import threading
from collections.abc import Callable
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import APIRouter, BackgroundTasks, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .. import roadmap
from ..areas import Area
from ..players import MAIN_NAME
from .career import Career, chapters_of
from .game import MAX_TEXT, GameError, WebGame
from .look import Look
from .table import Table

HOST = "127.0.0.1"
DEFAULT_PORT = 8765                # igual a cli.DEFAULT_WEB_PORT
MAX_BODY = 1_000_000
TOKEN_HEADER = "x-cyberjogo-token"
HERE = Path(__file__).resolve().parent
SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; "
        "frame-src http://127.0.0.1:* http://localhost:*; "      # a página do jogador e o VS Code, noutras portas (preview.py, editor.py)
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


class SpacedAnswerBody(AnswerBody):
    line: int | None = None
    sure: bool


class MissionBody(AttemptBody):
    text: Text | None = None


class CodeBody(AttemptBody):
    text: Text
    force: bool = False


Columns = Annotated[int, Field(ge=20, le=400)]
Rows = Annotated[int, Field(ge=5, le=200)]


class LabOpenBody(AttemptBody):
    columns: Columns
    rows: Rows
    fresh: bool = False


class LabReadBody(AttemptBody):
    position: Annotated[int, Field(ge=0)]


class LabWriteBody(AttemptBody):
    text: Text


class LabResizeBody(AttemptBody):
    columns: Columns
    rows: Rows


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


class ChapterBody(Body):
    chapter: Short
    skipped: bool


class LookBody(Body):
    look: Annotated[dict[Short, Short], Field(max_length=30)]


class PlayerBody(Body):
    player: Short


class NameBody(PlayerBody):
    name: Short


class NewPlayerBody(Body):
    name: Short
    sex: Short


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
    if request.url.path == "/" or request.url.path.startswith(("/jogo/", "/static/")):
        return None if request.method in ("GET", "HEAD") else (405, "Método não aceite.")
    given = request.headers.get(TOKEN_HEADER, "")
    if not secrets.compare_digest(given.encode(), token.encode()):
        return 403, "Sessão inválida: o jogo foi reiniciado ou mudou de personagem. Recarrega a página."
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


def game_routes(game: Career) -> APIRouter:
    router = APIRouter()

    # As rotas são funções normais (não async): correm em threads e a execução dos
    # testes do jogador não prende o servidor.
    @router.get("/hub")
    def hub() -> dict:
        return game.hub()

    @router.get("/inventory")
    def inventory() -> dict:
        return game.inventory()

    @router.post("/week")
    def week(body: WeekBody) -> dict:
        return game.set_week(body.goal, body.paused)

    @router.post("/chapter/skip")
    def chapter_skip(body: ChapterBody) -> dict:
        return game.skip_chapter(body.chapter, body.skipped)

    @router.post("/survey")
    def survey(body: SurveyBody) -> dict:
        return game.survey(body.ref, body.question, body.value)

    @router.post("/level/open")
    def level_open(body: LevelBody) -> dict:
        return game.open_level(body.level)

    @router.post("/level/next")
    def level_next(body: AttemptBody) -> dict:
        return game.advance(body.attempt)

    @router.post("/level/guess")
    def level_guess(body: GuessBody) -> dict:
        return game.guess(body.attempt, body.option)

    @router.post("/level/answer")
    def level_answer(body: AnswerBody) -> dict:
        return game.answer(body.attempt, body.choice, body.value, body.text, body.order)

    @router.post("/level/mission")
    def level_mission(body: MissionBody) -> dict:
        return game.mission(body.attempt, body.text)

    @router.post("/level/hint")
    def level_hint(body: AttemptBody) -> dict:
        return game.hint(body.attempt)

    @router.post("/level/skip")
    def level_skip(body: AttemptBody) -> dict:
        return game.skip(body.attempt)

    @router.post("/level/leave")
    def level_leave(body: AttemptBody) -> dict:
        return game.leave(body.attempt)

    @router.post("/level/move-on")
    def level_move_on(body: AttemptBody) -> dict:
        return game.move_on(body.attempt)

    @router.post("/code/reload")
    def code_reload(body: AttemptBody) -> dict:
        return game.reload_code(body.attempt)

    @router.post("/code/save")
    def code_save(body: CodeBody) -> dict:
        return game.save_code(body.attempt, body.text, body.force)

    @router.post("/code/check")
    def code_check(body: AttemptBody) -> dict:
        return game.check_code(body.attempt)

    @router.post("/lab/prepare")
    def lab_prepare(body: AttemptBody) -> dict:
        return game.lab_prepare(body.attempt)

    @router.post("/lab/open")
    def lab_open(body: LabOpenBody) -> dict:
        return game.lab_open(body.attempt, body.columns, body.rows, body.fresh)

    @router.post("/lab/read")
    def lab_read(body: LabReadBody) -> dict:
        return game.lab_read(body.attempt, body.position)

    @router.post("/lab/write")
    def lab_write(body: LabWriteBody) -> dict:
        return game.lab_write(body.attempt, body.text)

    @router.post("/lab/resize")
    def lab_resize(body: LabResizeBody) -> dict:
        return game.lab_resize(body.attempt, body.columns, body.rows)

    @router.post("/lab/page")
    def lab_page(body: AttemptBody) -> dict:
        return game.lab_page(body.attempt)

    @router.post("/lab/check")
    def lab_check(body: AttemptBody) -> dict:
        return game.lab_check(body.attempt)

    @router.post("/delivery/save")
    def delivery_save(body: DeliverySaveBody) -> dict:
        return game.save_delivery(body.level, body.text, body.known, body.force)

    @router.post("/delivery/deliver")
    def delivery_deliver(body: DeliverBody) -> dict:
        return game.deliver(body.level, body.grade, body.note, body.confirm)

    @router.post("/raid/draft")
    def raid_draft() -> dict:
        return game.raid_draft()

    @router.post("/raid/begin")
    def raid_begin(body: DraftBody) -> dict:
        return game.raid_begin(body.controls)

    @router.post("/raid/act")
    def raid_act(body: ActionBody) -> dict:
        return game.raid_act(body.action)

    @router.post("/raid/turn")
    def raid_turn() -> dict:
        return game.raid_end_turn()

    @router.post("/raid/leave")
    def raid_leave() -> dict:
        return game.raid_leave()

    @router.post("/review/open")
    def review_open() -> dict:
        return game.review.open()

    @router.post("/review/decide")
    def review_decide(body: DecideBody) -> dict:
        return game.review.decide(body.round, body.line, body.sure)

    @router.post("/review/next")
    def review_next(body: RoundBody) -> dict:
        return game.review.advance(body.round)

    @router.post("/review/leave")
    def review_leave(body: RoundBody) -> dict:
        return game.review_leave(body.round)

    @router.post("/spaced/open")
    def spaced_open() -> dict:
        return game.spaced.open()

    @router.post("/spaced/answer")
    def spaced_answer(body: SpacedAnswerBody) -> dict:
        return game.spaced.answer(**body.model_dump())

    @router.post("/spaced/next")
    def spaced_next(body: AttemptBody) -> dict:
        return game.spaced.advance(body.attempt)

    @router.post("/spaced/machine")
    def spaced_machine(body: LevelBody) -> dict:
        return game.spaced.open_machine(body.level)

    @router.post("/spaced/leave")
    def spaced_leave(body: AttemptBody) -> dict:
        return game.spaced_leave(body.attempt)

    return router


def create_app(areas: list[Area], games: dict[str, WebGame], port: int, token: str | None = None,
               stop: Callable[[], None] = lambda: None, maps: dict | None = None, table: Table | None = None) -> FastAPI:
    """As áreas, pela ordem da ficha, e o jogo de cada uma que já tenha conteúdo, para um só jogador."""
    shown = [area for area in areas if not area.common]
    careers = {area.id: Career(area, games) for area in shown if area.id in games}
    look = Look(games)
    token = token or secrets.token_urlsafe(32)
    hosts = {f"{HOST}:{port}", f"localhost:{port}"}
    menu, desk = ((HERE / "templates" / name).read_text(encoding="utf-8").replace("{{token}}", token)
                  for name in ("menu.html", "game.html"))

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        for game in games.values():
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
        return named(menu.replace("{{personagem}}", " ".join(look.view().values())))    # só opções conhecidas chegam ao HTML

    def named(page: str) -> str:
        return page.replace("{{jogador}}", html.escape(table.name if table else MAIN_NAME))

    @app.get("/api/areas")
    def sheets() -> dict:
        sources = {name: game.answered() for name, game in games.items()}
        return {"areas": [{"id": area.id, "name": area.name, "soon": area.soon,
                           "sheet": careers[area.id].sheet() if area.id in careers else None,
                           "chapters": [chapter.view() for chapter in chapters_of(area, games)],
                           "roadmap": roadmap.build((maps or {}).get(area.id, ()), sources)} for area in shown]}

    @app.post("/api/look")
    def change_look(body: LookBody) -> dict:
        return {"look": look.change(body.look)}

    if table is not None:
        @app.get("/api/players")
        def player_list() -> dict:
            return table.view()

        @app.post("/api/players/add")
        def player_add(body: NewPlayerBody) -> dict:
            return table.add(body.name, body.sex)

        @app.post("/api/players/choose")
        def player_choose(body: PlayerBody) -> dict:
            return table.choose(body.player)

        @app.post("/api/players/rename")
        def player_rename(body: NameBody) -> dict:
            return table.rename(body.player, body.name)

        @app.post("/api/players/remove")
        def player_remove(body: PlayerBody) -> dict:
            return table.remove(body.player)

    @app.post("/api/quit")
    def leave(tasks: BackgroundTasks) -> dict:
        tasks.add_task(stop)          # só depois de a resposta seguir
        return {"ok": True}

    @app.get("/jogo/{area_id}", response_class=HTMLResponse)
    def play(area_id: str) -> str:
        if area_id not in careers:
            raise GameError("Essa área não existe.", 404)
        return named(desk.replace("{{area}}", area_id).replace("{{sexo}}", look.view()["sexo"]))    # só ids conhecidos

    for area_id, career in careers.items():
        app.include_router(game_routes(career), prefix=f"/api/{area_id}")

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


def serve(areas: list[Area], table: Table, port: int = DEFAULT_PORT,
          maps: dict | None = None) -> str | None:
    """Corre o servidor até Sair ou Ctrl+C. Devolve uma mensagem de erro se não puder arrancar."""
    try:
        sock = bind(port)
    except OSError as exc:
        if exc.errno == errno.EADDRINUSE:
            return f"a porta {port} já está ocupada. O jogo já está aberto? Se não, usa outra: --web {port + 1}."
        return f"não foi possível usar a porta {port} ({exc.strerror})."
    port = sock.getsockname()[1]
    server: uvicorn.Server

    def release() -> None:                     # um terminal aberto tem um pedido à espera: acorda-o
        for game in table.every():
            threading.Thread(target=game.close, daemon=True).start()

    def stop(*_args) -> None:
        release()
        server.should_exit = True

    class Server(uvicorn.Server):
        def handle_exit(self, sig, frame) -> None:
            release()
            super().handle_exit(sig, frame)

    table.start(lambda: create_app(areas, table.games, port, stop=stop, maps=maps, table=table))
    server = Server(uvicorn.Config(table, log_level="warning",
                                   access_log=False, server_header=False, timeout_graceful_shutdown=2))
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, stop)      # fechar a janela do terminal também fecha o jogo
    print(f"Jogo em http://localhost:{port}  (Ctrl+C para sair)", flush=True)
    try:
        server.run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    finally:
        table.close()
        sock.close()
    return None
