"""Ajudas partilhadas pelos testes da interface (piloto do Textual).

Só usam a superfície pública descrita na secção 9 da especificação: classes de
ecrã, atributos, ids de widgets e teclas. Os tipos novos de `cyberjogo.model`
são importados dentro das funções, para que a falta de um módulo faça falhar
só o teste que precisa dele.
"""

import asyncio
import json
import os
import random
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from textual.widgets import Input, OptionList, Static, TextArea

from cyberjogo.model import Card, Exercise, Level, Link

REAL_CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
SIZE = (100, 40)
SMALL = (80, 24)                             # o terminal mais pequeno que a secção 9.4 [v4] garante
FIXED_NOW = datetime(2026, 1, 7, 10, 0, 0)   # quarta-feira; a semana começa a 2026-01-05
FIXED_STAMP = "2026-01-07T10:00:00"
EDITOR_VARIABLES = ("CYBERJOGO_EDITOR", "VISUAL", "EDITOR")
SEED = 20260107                              # semente do rng da aplicação nos testes

# Soluções dos exercícios sintéticos, por nome de função.
CODE_SOLUTIONS = {
    "is_even": "def is_even(n):\n    return n % 2 == 0\n",
    "is_odd": "def is_odd(n):\n    return n % 2 == 1\n",
}
IS_EVEN_STARTER = "def is_even(n):\n    # escreve aqui o teu código\n    pass\n"
IS_ODD_STARTER = "def is_odd(n):\n    # escreve aqui o teu código\n    pass\n"
CHOICE_OPTIONS = ("OPCAO-ALFA", "OPCAO-BETA", "OPCAO-GAMA", "OPCAO-DELTA", "OPCAO-EPSILON")
SHORT_ANSWER = "RESPOSTA-CURTA-CERTA"
INFINITE_LOOP = "def is_even(n):\n    while True:\n        pass\n"
MISSION_PASTE = "host-42"
MISSION_TARGET = "ALVO: o teu próprio computador"
CODE_EXPLANATION = "EXPLICACAO-DO-CODIGO"
MISSION_EXPLANATION = "EXPLICACAO-DA-MISSAO"
LINK_LABEL = "ROTULO-DA-LIGACAO"
LINK_URL = "https://example.org/sintetico"
ALWAYS_TRUE = "def is_even(n):\n    return True\n"      # passa um check de is_even e falha o outro
WRONG_PASTE = "isto não é o que foi pedido"
LONG_PROMPT_LINES = 40                       # mais linhas do que cabem num terminal de 80x24
# Linha de 84 colunas de um `ip addr` real (v5: mais larga do que a caixa `#paste` a 80x24).
WIDE_PASTE_LINE = "    inet 192.168.1.23/24 brd 192.168.1.255 scope global dynamic noprefixroute wlp2s0"
THREE_LINE_PROMPT = "Corre o comando hostname.\nCopia a linha do resultado.\nCola-a na caixa de baixo."


# --- ambiente e aplicação ---------------------------------------------------

def remove_editor_variables(test) -> None:
    """Garante que nenhum editor é lançado durante o teste."""
    patcher = mock.patch.dict(os.environ)
    patcher.start()
    test.addCleanup(patcher.stop)
    for name in EDITOR_VARIABLES:
        os.environ.pop(name, None)


def make_app(levels, state, path, now: datetime = FIXED_NOW, warning=None, seed: int = SEED):
    """Aplicação com relógio fixo e um rng com semente (secção 9.1: os testes substituem-nos)."""
    from cyberjogo.ui.app import GameApp

    app = GameApp(levels, state, path, warning)
    app.clock = lambda: now
    app.rng = random.Random(seed)
    return app


def set_clock(app, now: datetime) -> None:
    app.clock = lambda: now


async def settle(pilot) -> None:
    await pilot.pause()
    await pilot.pause()


async def wait_until(pilot, predicate, seconds: float = 20.0) -> bool:
    """Espera até a condição ser verdadeira; devolve False se o tempo acabar."""
    loop = asyncio.get_running_loop()
    deadline = loop.time() + seconds
    while True:
        await pilot.pause()
        if predicate():
            return True
        if loop.time() >= deadline:
            return False
        await pilot.pause(0.05)


# --- leitura do ecrã --------------------------------------------------------

def plain(content) -> str:
    return content.plain if hasattr(content, "plain") else str(content)


def static_text(widget: Static) -> str:
    """Texto simples de um Static, seja qual for a versão do Textual."""
    for name in ("content", "renderable"):
        if hasattr(widget, name):
            return plain(getattr(widget, name))
    return plain(widget.render())


def screen_text(screen) -> str:
    """Todo o texto dos Static visíveis do ecrã."""
    return "\n".join(static_text(widget) for widget in screen.query(Static) if widget.display)


def widget_text(screen, selector: str) -> str:
    """Texto simples do Static com o id dado (`#feedback`, `#hint`, `#where`, `#target`, `#body`)."""
    return static_text(screen.query_one(selector, Static))


def feedback_text(screen) -> str:
    return widget_text(screen, "#feedback")


def hint_text(screen) -> str:
    return widget_text(screen, "#hint")


def lines_starting_with(text: str, prefix: str) -> list:
    """Linhas do texto que começam pelo prefixo (ignorando a indentação)."""
    return [line for line in text.splitlines() if line.lstrip().startswith(prefix)]


# --- geometria (secção 9.4 [v4]) ----------------------------------------------

def scroll_area(screen):
    """A zona de deslocamento `#scroll` do ecrã de lição."""
    from textual.containers import VerticalScroll

    return screen.query_one("#scroll", VerticalScroll)


def is_on_screen(screen, widget) -> bool:
    """O widget está a ser mostrado e ocupa pelo menos uma linha inteira dentro do ecrã."""
    region = widget.region
    return bool(
        widget.display
        and region.height >= 1
        and region.width >= 1
        and region.y >= 0
        and region.bottom <= screen.size.height
    )


def first_line_is_visible(screen, widget) -> bool:
    """Definição de "visível" da secção 9.4: scroll.region.y <= w.region.y < scroll.region.bottom."""
    scroll = scroll_area(screen)
    return bool(widget.display and scroll.region.y <= widget.region.y < scroll.region.bottom)


def level_options(screen) -> OptionList:
    return screen.query_one("#levels", OptionList)


def option_ids(screen) -> list:
    options = level_options(screen)
    return [options.get_option_at_index(index).id for index in range(options.option_count)]


def highlighted_id(screen):
    options = level_options(screen)
    if options.highlighted is None:
        return None
    return options.get_option_at_index(options.highlighted).id


# --- navegação --------------------------------------------------------------

async def open_level(pilot, app, level_id: str) -> None:
    """No mapa, realça o nível pedido e abre-o com enter."""
    options = level_options(app.screen)
    options.highlighted = options.get_option_index(level_id)
    await settle(pilot)
    await pilot.press("enter")
    await settle(pilot)


async def skip_cards(pilot, screen) -> None:
    for _ in range(len(screen.level.cards) + 1):
        if screen.phase != "card":
            break
        await pilot.press("enter")
        await pilot.pause()
    assert screen.phase != "card", "os cartões não acabaram"


# --- respostas --------------------------------------------------------------

def synthetic_solution(level: Level, index: int) -> str:
    exercise = level.exercises[index]
    if exercise.type == "code":
        return CODE_SOLUTIONS[exercise.function]
    return MISSION_PASTE


def real_solution(level: Level, index: int) -> str:
    """Solução de referência do conteúdo real (especificação, secção 2.4)."""
    path = real_solution_path(level, index)
    assert path.is_file(), f"falta a solução de referência {path.name} (secção 2.4)"
    return path.read_text(encoding="utf-8")


def real_solution_path(level: Level, index: int) -> Path:
    """Ficheiro de solução pelo id do nível e pela posição do exercício (base 0 aqui, base 1 no nome)."""
    extension = "py" if level.exercises[index].type == "code" else "txt"
    folder = REAL_CONTENT / f"mundo-{level.world:02d}" / "solucoes"
    return folder / f"{level.id}-ex{index + 1:02d}.{extension}"


def real_world(world: int = 1) -> list:
    """Os níveis de um mundo do conteúdo real, pela ordem do mapa."""
    from cyberjogo import content

    return [level for level in content.load_levels(REAL_CONTENT) if level.world == world]


def code_functions(level: Level) -> list:
    """Nomes das funções dos exercícios `code` do nível, pela ordem do conteúdo."""
    return [exercise.function for exercise in level.exercises if exercise.type == "code"]


async def paste_text(pilot, screen, text: str) -> None:
    screen.query_one("#paste", TextArea).load_text(text)
    await pilot.pause()


async def run_code(pilot, screen, seconds: float = 20.0) -> bool:
    """Carrega em f5 num exercício `code` e espera pelo fim dessa execução.

    Secção 9.4 [v4]: os testes correm num worker em thread, por isso o relatório
    não existe logo a seguir à tecla. Espera-se pelos workers e depois pelo estado
    do ecrã: um relatório novo em `last_report` (ou a passagem a outra fase).
    Devolve False se o tempo acabar sem relatório novo.
    """
    before = screen.last_report
    phase = screen.phase
    await pilot.press("f5")
    await pilot.pause()
    await screen.app.workers.wait_for_complete()
    return await wait_until(
        pilot,
        lambda: not getattr(screen, "checks_running", False)
        and (screen.last_report is not before or screen.phase != phase),
        seconds,
    )


async def deliver_world_boss(pilot, screen) -> None:
    """Marca o boss de mundo como entregue e deixa o ecrã na fase `done`.

    Secção 9.5 [v4]: com o ficheiro de entrega ainda sem resposta, o primeiro f5 só
    pede confirmação e é o segundo que entrega. A confirmação em si é testada à parte
    (tests/test_ui_correcoes.py); aqui só interessa chegar à entrega.
    """
    assert screen.phase == "open", screen.phase
    await pilot.press("f5")
    await settle(pilot)
    if screen.phase == "open":
        await pilot.press("f5")
        await settle(pilot)
    assert screen.phase == "done", f"o boss de mundo não ficou entregue: fase {screen.phase}"


async def save_grade(pilot, screen, grade: str = "", note: str = "") -> None:
    """Num boss de mundo já entregue, preenche a nota e o comentário e guarda com f5."""
    from textual.widgets import Input

    screen.query_one("#grade", Input).value = grade
    screen.query_one("#note", Input).value = note
    await pilot.pause()
    await pilot.press("f5")
    await settle(pilot)


def answer_options(screen) -> OptionList:
    return screen.query_one("#options", OptionList)


def option_texts(screen) -> list:
    """Texto de cada opção de resposta, pela ordem em que está no ecrã."""
    options = answer_options(screen)
    return [plain(options.get_option_at_index(index).prompt) for index in range(options.option_count)]


def current_exercise(screen) -> Exercise:
    return screen.level.exercises[screen.queue[0]]


def option_position(screen, correctly: bool = True) -> int:
    """Posição no ecrã de uma opção certa (ou de uma errada) da pergunta em curso.

    Secção 9.4: nas perguntas `choice` a opção na posição p é
    `exercise.options[shown_options[p]]`; no `truefalse` a ordem é fixa
    (Verdadeiro, Falso).
    """
    exercise = current_exercise(screen)
    if exercise.type == "truefalse":
        wanted_true = exercise.answer if correctly else not exercise.answer
        return 0 if wanted_true else 1
    assert exercise.type == "choice", exercise.type
    shown = tuple(screen.shown_options)
    assert sorted(shown) == list(range(len(exercise.options))), f"shown_options não é uma permutação: {shown}"
    right = shown.index(exercise.answer)
    return right if correctly else (right + 1) % len(shown)


async def choose_option(pilot, screen, position: int) -> None:
    """Realça a opção da posição dada e confirma com enter.

    Nenhuma opção está realçada quando a pergunta aparece (secção 9.4), por
    isso o realce é posto aqui, diretamente no widget (mais rápido do que as setas).
    """
    answer_options(screen).highlighted = position
    await pilot.pause()
    await pilot.press("enter")


async def answer_current(pilot, screen, correctly: bool = True, solution=synthetic_solution) -> None:
    """Responde ao exercício em curso; deixa o ecrã na fase de feedback.

    Nos tipos `code` e `mission` não existe resposta errada que conte como
    falha: para falhar, o exercício é saltado com f8.
    """
    assert screen.phase == "question", screen.phase
    index = screen.queue[0]
    exercise = screen.level.exercises[index]
    if exercise.type in ("choice", "truefalse"):
        await choose_option(pilot, screen, option_position(screen, correctly))
    elif exercise.type == "short":
        screen.query_one("#answer", Input).value = exercise.answers[0] if correctly else "resposta errada"
        await pilot.press("enter")
    elif exercise.type == "order":
        items = exercise.items if correctly else tuple(reversed(exercise.items))
        positions = [str(screen.shown_items.index(item) + 1) for item in items]
        screen.query_one("#answer", Input).value = " ".join(positions)
        await pilot.press("enter")
    elif not correctly:
        await pilot.press("f8")
    elif exercise.type == "code":
        screen.code_path.write_text(solution(screen.level, index), encoding="utf-8")
        await pilot.press("f5")
    elif exercise.type == "mission":
        if exercise.patterns:
            await paste_text(pilot, screen, solution(screen.level, index))
        await pilot.press("f5")
    else:
        raise AssertionError(f"tipo desconhecido: {exercise.type}")
    arrived = await wait_until(pilot, lambda: screen.phase == "feedback")
    assert arrived, f"exercício {index} ({exercise.type}) de {screen.level.id}: fase {screen.phase}"


async def play(pilot, screen, wrong_first: int = 0, solution=synthetic_solution) -> None:
    """Joga o nível até ao resultado, errando (ou saltando) as primeiras respostas."""
    await skip_cards(pilot, screen)
    mistakes_left = wrong_first
    while screen.phase != "done":
        await answer_current(pilot, screen, correctly=mistakes_left == 0, solution=solution)
        mistakes_left = max(0, mistakes_left - 1)
        await pilot.press("enter")
        await pilot.pause()


# --- níveis sintéticos ------------------------------------------------------

def truefalse(number: int = 1) -> Exercise:
    return Exercise("truefalse", f"Afirmação {number}", f"Explicação {number}", answer=number % 2 == 1)


def choice() -> Exercise:
    return Exercise("choice", "Qual é a certa?", "Explicação da escolha", options=("a", "b", "c"), answer=1)


def wide_choice(answer: int = 3, number: int = 1) -> Exercise:
    """Escolha com cinco opções de texto inconfundível (nenhuma é parte de outra)."""
    return Exercise("choice", f"Escolha larga {number}", f"Explicação larga {number}",
                    options=CHOICE_OPTIONS, answer=answer)


def short() -> Exercise:
    return Exercise("short", "Escreve a resposta.", "Explicação da curta", answers=(SHORT_ANSWER,))


def order(items=("ITEM-UM", "ITEM-DOIS", "ITEM-TRES")) -> Exercise:
    return Exercise("order", "Ordena os itens.", "Explicação da ordem", items=tuple(items))


def long_prompt(first_line: str) -> str:
    """Enunciado com mais linhas do que as que cabem num terminal de 80x24."""
    return "\n".join([first_line] + [f"Linha {n} do enunciado comprido." for n in range(2, LONG_PROMPT_LINES + 1)])


def code(timeout: float = 5.0, prompt: str = "Implementa is_even(n).") -> Exercise:
    from cyberjogo.model import Check

    return Exercise(
        "code",
        prompt,
        CODE_EXPLANATION,
        function="is_even",
        starter=IS_EVEN_STARTER,
        checks=(Check("Número par", (4,), True), Check("Número ímpar", (7,), False)),
        hints=("PISTA-UM", "PISTA-DOIS"),
        timeout=timeout,
    )


def second_code() -> Exercise:
    """Outro exercício `code`, com outra função e outras pistas."""
    from cyberjogo.model import Check

    return Exercise(
        "code",
        "Implementa is_odd(n).",
        "EXPLICACAO-DO-SEGUNDO-CODIGO",
        function="is_odd",
        starter=IS_ODD_STARTER,
        checks=(Check("Ímpar", (7,), True), Check("Par", (4,), False)),
        hints=("PISTA-TRES", "PISTA-QUATRO"),
    )


def mission_patterns(prompt: str = "Corre o comando hostname e cola o resultado.") -> Exercise:
    return Exercise(
        "mission",
        prompt,
        MISSION_EXPLANATION,
        hints=("PISTA-DA-MISSAO",),
        target=MISSION_TARGET,
        patterns=(r"^host-\d+$",),
    )


def mission_confirm() -> Exercise:
    return Exercise(
        "mission",
        "Verifica a hora do teu computador.",
        MISSION_EXPLANATION,
        target=MISSION_TARGET,
        confirm=True,
    )


def lesson(number: int, exercises=None, reference: str = "", world: int = 1, cards=None, links=None) -> Level:
    exercises = tuple(exercises) if exercises is not None else (truefalse(1), truefalse(2))
    return Level(
        f"s{world:02d}-n{number:03d}", world, number, f"Lição sintética {number}", "lesson", "tópico",
        cards=tuple(cards) if cards is not None else (Card("Cartão", "Texto do cartão"),),
        exercises=exercises,
        links=tuple(links) if links is not None else (Link(LINK_LABEL, LINK_URL),),
        reference=reference or f"CONSULTA-{number}",
    )


def zone_boss(number: int = 5, size: int = 10, exercises=None) -> Level:
    from cyberjogo.model import Boss

    return Level(
        f"s01-n{number:03d}", 1, number, f"Boss sintético {number}", "zone_boss", "tópico",
        exercises=tuple(exercises) if exercises is not None else tuple(truefalse(n) for n in range(1, size + 1)),
        boss=Boss(tool="FERRAMENTA-SINTETICA", flag="FLAG{sintetica_5}"),
    )


def world_boss(number: int = 10, world: int = 1, title: str = "TITULO-SINTETICO") -> Level:
    from cyberjogo.model import Boss

    return Level(
        f"s{world:02d}-n{number:03d}", world, number, "Boss de mundo sintético", "world_boss", "tópico",
        boss=Boss(
            statement="ENUNCIADO-SINTETICO",
            criteria=("CRITERIO-UM", "CRITERIO-DOIS"),
            lab_node="NO-SINTETICO",
            title=title,
        ),
    )


def synthetic_world() -> list:
    """Um mundo sintético completo: lições 1-4, boss 5, lições 6-9, boss de mundo 10."""
    levels = []
    for n in range(1, 11):
        if n == 5:
            levels.append(zone_boss(5))
        elif n == 10:
            levels.append(world_boss(10))
        else:
            levels.append(lesson(n))
    return levels


def pass_lessons(state: dict, levels, now: datetime = FIXED_NOW) -> None:
    """Dá as lições indicadas como concluídas com 2 estrelas (20 XP cada)."""
    from cyberjogo import rewards

    for item in levels:
        rewards.record_lesson(state, item.id, 1.0, 2, now)


def pass_levels(state: dict, levels, now: datetime = FIXED_NOW) -> None:
    """Dá os níveis indicados como concluídos, cada um pela função de registo do seu tipo."""
    from cyberjogo import rewards

    for item in levels:
        if item.kind == "lesson":
            rewards.record_lesson(state, item.id, 1.0, 2, now)
        elif item.kind == "zone_boss":
            rewards.record_zone_boss(state, item.id, 1.0, True, now)
        else:
            rewards.record_world_boss(state, item.id, now)


# --- base dos testes ----------------------------------------------------------

class UICase(unittest.IsolatedAsyncioTestCase):
    """Pasta temporária para o estado, relógio fixo e nenhum editor configurado.

    `size` é o tamanho do terminal usado por `start`; uma subclasse com
    `size = SMALL` corre os mesmos testes a 80x24 (secção 9.4 [v4]).
    """

    size = SIZE

    def start(self, levels=None, **options):
        """Constrói a aplicação (se forem dados níveis) e arranca-a no tamanho da classe."""
        if levels is not None:
            self.build(levels, **options)
        return self.app.run_test(size=self.size)

    def setUp(self):
        from cyberjogo import progress

        remove_editor_variables(self)
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "progresso.json"
        self.state = progress.new_state(FIXED_NOW)

    async def asyncSetUp(self):
        # O modo de depuração do asyncio torna o piloto muito mais lento e enche a saída de avisos.
        asyncio.get_running_loop().set_debug(False)

    def build(self, levels, now: datetime = FIXED_NOW, warning=None, seed: int = SEED):
        self.levels = levels
        self.app = make_app(levels, self.state, self.path, now, warning, seed)
        return self.app

    def fresh(self, levels, seed: int = SEED):
        """Aplicação nova com um estado novo, para testes que arrancam o jogo várias vezes."""
        from cyberjogo import progress

        self.state = progress.new_state(FIXED_NOW)
        self.path.unlink(missing_ok=True)
        return self.build(levels, seed=seed)

    def saved(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    async def open_highlighted(self, pilot):
        """Abre, com enter, o nível realçado no mapa e devolve o ecrã."""
        await settle(pilot)
        await pilot.press("enter")
        await settle(pilot)
        return self.app.screen
