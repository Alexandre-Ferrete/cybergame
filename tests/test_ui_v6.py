"""Interface da terceira ronda de correções (especificação, bloco normativo v6).

Primeira parte, secção 9.2 (PRG-01): as setas do mapa param em todas as linhas de
nível, bloqueadas ou não, saltam os cabeçalhos e não dão a volta; o aviso de nível
bloqueado alcança-se só com o teclado.

Segunda parte, secção 9.4: cada `f5` num exercício `code` passa um
`threading.Event` novo a `runner.run_checks(..., cancel=evento)`; o evento é posto
quando o ecrã deixa de esperar pela execução (`escape`, `f8`, sair do jogo) e
nunca enquanto o jogador espera. No fim, com o runner verdadeiro, mede-se que sair
não deixa o worker preso até ao tempo limite.

Só é usada a superfície de teste da secção 9 e as teclas reais do piloto.
"""

import asyncio
import copy
import re
import threading
import time
from unittest import mock

from cyberjogo import progress
from cyberjogo.ui.app import LessonScreen, MapScreen

from tests import ui_helpers as ui
from tests.ui_helpers import FIXED_NOW, SMALL, UICase

LOCKED = "Bloqueado"
PENDING = "Enter outra vez"
BLOCK_SECONDS = 5.0      # limite de segurança do falso run_checks, para um teste nunca ficar preso
QUIT_LIMIT = 3.0         # bloco v6: o worker acaba em menos de 3 segundos depois de sair
REAL_TIMEOUT = 30.0      # bloco v6: exercício com `timeout` de 30 segundos ou mais
CANCELLED_MESSAGE = "MENSAGEM-DA-EXECUCAO-CANCELADA"
OLD_DETAIL = "DETALHE-DA-EXECUCAO-ANTERIOR"


def number_count(text: str, number: int) -> int:
    """Quantas vezes o número aparece inteiro (não como parte de outro número)."""
    return len(re.findall(rf"(?<!\d){number}(?!\d)", text))


def is_header(option_id) -> bool:
    return option_id is None or option_id.startswith(("world-", "zone-"))


# =============================================================================
# 1. Mapa: as setas param nos níveis bloqueados (9.2, bloco v6)
# =============================================================================

class TestMapArrows(UICase):
    """Mundo sintético de 10 níveis: zona 1 = níveis 1 a 5, zona 2 = níveis 6 a 10."""

    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()
        self.ids = [level.id for level in self.levels]

    async def open_map(self, pilot, highlighted: int):
        """Espera pelo mapa e confere o realce inicial (índice base 0 em `self.levels`)."""
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, MapScreen)
        self.assertEqual(ui.highlighted_id(screen), self.ids[highlighted])
        return screen

    async def press(self, pilot, *keys) -> None:
        for key in keys:
            await pilot.press(key)
            await ui.settle(pilot)

    # --- movimento ----------------------------------------------------------------

    async def test_prg01_down_from_level_1_highlights_locked_level_2(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            self.assertFalse(progress.is_unlocked(self.levels, self.state, self.ids[1]))
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[1])
            self.assertIs(self.app.screen, screen)

    async def test_prg01_spec_example_down_crosses_the_zone_header_from_5_to_6(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            await self.press(pilot, "down", "down", "down", "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[4])
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[5])
            await self.press(pilot, "up")
            self.assertEqual(ui.highlighted_id(screen), self.ids[4])

    async def test_prg01_down_visits_every_level_in_order_and_never_a_header(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            visited = [ui.highlighted_id(screen)]
            for _ in range(len(self.levels) - 1):
                await self.press(pilot, "down")
                visited.append(ui.highlighted_id(screen))
            self.assertEqual(visited, self.ids)
            self.assertFalse(any(is_header(option_id) for option_id in visited), visited)

    async def test_prg01_up_goes_back_through_every_level_in_reverse_order(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            await self.press(pilot, *["down"] * (len(self.levels) - 1))
            self.assertEqual(ui.highlighted_id(screen), self.ids[-1])
            visited = [ui.highlighted_id(screen)]
            for _ in range(len(self.levels) - 1):
                await self.press(pilot, "up")
                visited.append(ui.highlighted_id(screen))
            self.assertEqual(visited, list(reversed(self.ids)))

    async def test_prg01_down_on_the_last_level_does_not_wrap(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            await self.press(pilot, *["down"] * (len(self.levels) - 1))
            self.assertEqual(ui.highlighted_id(screen), self.ids[-1])
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[-1])
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[-1])

    async def test_prg01_up_on_the_first_level_does_not_wrap(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            await self.press(pilot, "up")
            self.assertEqual(ui.highlighted_id(screen), self.ids[0])
            await self.press(pilot, "up")
            self.assertEqual(ui.highlighted_id(screen), self.ids[0])

    async def test_prg01_up_and_down_with_some_levels_passed_stop_on_every_kind_of_level(self):
        # Níveis 1 a 6 concluídos: 7 disponível (realce inicial), 8 a 10 bloqueados.
        ui.pass_levels(self.state, self.levels[:6])
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=6)
            up_path = []
            for _ in range(6):
                await self.press(pilot, "up")
                up_path.append(ui.highlighted_id(screen))
            self.assertEqual(up_path, list(reversed(self.ids[:6])))
            down_path = []
            for _ in range(9):
                await self.press(pilot, "down")
                down_path.append(ui.highlighted_id(screen))
            self.assertEqual(down_path, self.ids[1:])

    # --- enter depois das setas -------------------------------------------------------

    async def test_prg01_enter_on_a_locked_level_reached_with_arrows_opens_nothing_and_warns(self):
        # Níveis 1 e 2 concluídos: o primeiro por passar é o 3; a seta leva ao 4, bloqueado.
        ui.pass_levels(self.state, self.levels[:2])
        levels_before = copy.deepcopy(self.state["levels"])
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=2)
            before = screen.summary
            self.assertNotIn(LOCKED, before)
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[3])
            await self.press(pilot, "enter")
            self.assertIs(self.app.screen, screen)
            self.assertIn(LOCKED, screen.summary)
            self.assertGreater(number_count(screen.summary, 3), number_count(before, 3), screen.summary)
            self.assertEqual(ui.widget_text(screen, "#summary"), screen.summary)
            self.assertEqual(ui.highlighted_id(screen), self.ids[3])
        self.assertEqual(self.state["levels"], levels_before)
        self.assertIsNone(self.state["session"])

    async def test_prg01_new_state_down_then_enter_on_level_2_warns_about_level_1(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            before = screen.summary
            await self.press(pilot, "down", "enter")
            self.assertIs(self.app.screen, screen)
            self.assertIn(LOCKED, screen.summary)
            self.assertGreater(number_count(screen.summary, 1), number_count(before, 1), screen.summary)
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())

    async def test_prg01_enter_on_a_locked_world_boss_reached_with_arrows_opens_nothing(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            await self.press(pilot, *["down"] * (len(self.levels) - 1), "enter")
            self.assertIs(self.app.screen, screen)
            self.assertIn(LOCKED, screen.summary)
        self.assertEqual(self.state["world_bosses"], {})
        self.assertEqual(self.state["levels"], {})

    async def test_prg01_moving_down_removes_the_locked_notice(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            before = screen.summary
            await self.press(pilot, "down", "enter")
            self.assertIn(LOCKED, screen.summary)
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[2])
            self.assertNotIn(LOCKED, screen.summary)
            self.assertEqual(screen.summary, before)
            self.assertEqual(ui.widget_text(screen, "#summary"), screen.summary)

    async def test_prg01_moving_up_removes_the_locked_notice(self):
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=0)
            before = screen.summary
            await self.press(pilot, "down", "enter", "up")
            self.assertEqual(ui.highlighted_id(screen), self.ids[0])
            self.assertNotIn(LOCKED, screen.summary)
            self.assertEqual(screen.summary, before)

    async def test_prg01_enter_on_an_available_level_reached_with_arrows_opens_it(self):
        # Níveis 1 a 6 concluídos; seta para o 8 (bloqueado), aviso, e seta de volta ao 7.
        ui.pass_levels(self.state, self.levels[:6])
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=6)
            await self.press(pilot, "down", "enter")
            self.assertIn(LOCKED, screen.summary)
            await self.press(pilot, "up", "enter")
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.ids[6])
            await self.press(pilot, "escape")
            self.assertIs(self.app.screen, screen)
            self.assertNotIn(LOCKED, screen.summary)

    async def test_prg01_enter_on_a_passed_level_reached_with_arrows_opens_it(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.start(self.levels) as pilot:
            await self.open_map(pilot, highlighted=6)
            await self.press(pilot, "up", "up", "enter")      # nível 5, boss de zona concluído
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.ids[4])

    # --- superfície que não muda ----------------------------------------------------

    async def test_prg01_locked_options_stay_disabled_and_unlocked_ones_do_not(self):
        ui.pass_levels(self.state, self.levels[:3])
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=3)
            await self.press(pilot, "down", "down")              # realce no nível 6, bloqueado
            options = ui.level_options(screen)
            for level in self.levels:
                with self.subTest(level=level.id):
                    unlocked = progress.is_unlocked(self.levels, self.state, level.id)
                    option = options.get_option(level.id)
                    self.assertIs(option.disabled, not unlocked)
            for header in ("world-1", "zone-1", "zone-2"):
                self.assertIs(options.get_option(header).disabled, True)
            self.assertIs(options.get_option(self.ids[3]).disabled, False)
            self.assertIs(options.get_option(self.ids[4]).disabled, True)

    async def test_prg01_initial_highlight_is_the_first_available_level_not_passed(self):
        for passed in (0, 2, 6):
            with self.subTest(passed=passed):
                self.fresh(self.levels)
                ui.pass_levels(self.state, self.levels[:passed])
                async with self.app.run_test(size=self.size) as pilot:
                    await self.open_map(pilot, highlighted=passed)

    # --- aviso de sessão a meio (9.2 [v4]) ----------------------------------------------

    async def test_prg01_arrow_to_a_locked_level_clears_pending_level(self):
        # A = lição 1 (concluída, com sessão a meio); B = lição 2, disponível; a 3 está bloqueada.
        a, b, locked = self.levels[0], self.levels[1], self.levels[2]
        ui.pass_levels(self.state, [a])
        progress.save_session(self.state, a.id, [1], [0], FIXED_NOW)
        session = dict(self.state["session"])
        async with self.start(self.levels) as pilot:
            screen = await self.open_map(pilot, highlighted=1)
            await self.press(pilot, "enter")
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.pending_level, b.id)
            self.assertIn(PENDING, screen.summary)
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), locked.id)
            self.assertIsNone(screen.pending_level)
            self.assertNotIn(PENDING, screen.summary)
            await self.press(pilot, "enter")
            self.assertIs(self.app.screen, screen)
            self.assertIsNone(screen.pending_level)
            self.assertIn(LOCKED, screen.summary)
            self.assertNotIn(PENDING, screen.summary)
        self.assertEqual(self.state["session"], session)


class TestMapArrowsSmall(TestMapArrows):
    size = SMALL


class TestRealMapArrows(UICase):
    """O exemplo do bloco v6 com o Mundo 1 real (15 níveis, cabeçalhos zone-2 e zone-3)."""

    async def test_prg01_arrows_walk_the_real_world_without_headers_or_wrapping(self):
        levels = ui.real_world(1)
        ids = [level.id for level in levels]
        async with self.start(levels) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(ui.highlighted_id(screen), ids[0])
            visited = [ui.highlighted_id(screen)]
            for _ in range(len(ids)):                    # uma vez a mais: no último não dá a volta
                await pilot.press("down")
                await ui.settle(pilot)
                visited.append(ui.highlighted_id(screen))
            self.assertEqual(visited, ids + [ids[-1]])
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertIn(LOCKED, screen.summary)
        self.assertEqual(self.state["levels"], {})
        self.assertEqual(self.state["world_bosses"], {})


class TestRealMapArrowsSmall(TestRealMapArrows):
    size = SMALL


# =============================================================================
# 2. f5 que se pode cancelar (9.4, bloco v6)
# =============================================================================

class CancellableRunner:
    """Substituto de `runner.run_checks` que espera pelo teste ou pelo cancelamento.

    `cancel` só é aceite por nome, como manda o bloco v6. Cada chamada guarda o seu
    evento em `cancels`. A espera acaba quando o teste liberta (`release`), quando o
    evento da chamada é posto (devolve então `cancelled`, se existir) ou, por
    segurança, ao fim de BLOCK_SECONDS. As chamadas a partir de `block_from` esperam;
    as anteriores devolvem `first` logo.
    """

    def __init__(self, report, cancelled=None, first=None, block_from: int = 1):
        self.report, self.cancelled, self.first = report, cancelled, first
        self.block_from = block_from
        self.started = threading.Event()
        self.release = threading.Event()
        self.returned = threading.Event()
        self.cancels = []
        self.on_interface_thread = False

    @property
    def calls(self) -> int:
        return len(self.cancels)

    def __call__(self, path, exercise, python=None, *, cancel=None):
        self.cancels.append(cancel)
        try:
            if self.calls < self.block_from:
                return self.first
            self.started.set()
            if threading.current_thread() is threading.main_thread():
                self.on_interface_thread = True
                return self.report
            deadline = time.monotonic() + BLOCK_SECONDS
            while time.monotonic() < deadline and not self.release.is_set():
                if cancel is not None and cancel.is_set():
                    return self.cancelled if self.cancelled is not None else self.report
                self.release.wait(0.02)
            return self.report
        finally:
            self.returned.set()


def failed_report(exercise, detail: str):
    from cyberjogo import runner

    results = tuple(runner.CheckResult(check.name, False, detail) for check in exercise.checks)
    return runner.RunReport("failed", results, "")


def passed_report(exercise):
    from cyberjogo import runner

    results = tuple(runner.CheckResult(check.name, True, "") for check in exercise.checks)
    return runner.RunReport("passed", results, "")


def cancelled_report():
    from cyberjogo import runner

    return runner.RunReport("cancelled", (), CANCELLED_MESSAGE)


class CancelCase(UICase):
    """Lição sintética: um `code` (is_even) seguido de uma escolha."""

    def setUp(self):
        super().setUp()
        self.exercise = ui.code()
        self.level = ui.lesson(1, [self.exercise, ui.choice()])
        self.build([self.level, ui.lesson(2)])

    def patch_runner(self, fake) -> None:
        from cyberjogo import runner

        patcher = mock.patch.object(runner, "run_checks", fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(fake.release.set)

    def blocking(self, report=None, **options) -> CancellableRunner:
        fake = CancellableRunner(report or failed_report(self.exercise, "DETALHE"), **options)
        self.patch_runner(fake)
        return fake

    async def first_question(self, pilot):
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, LessonScreen)
        await ui.skip_cards(pilot, screen)
        self.assertEqual(screen.phase, "question")
        self.assertEqual(ui.current_exercise(screen).type, "code")
        return screen

    async def start_blocked_run(self, pilot, fake):
        """Primeira pergunta, f5, e espera até o falso run_checks estar a correr."""
        screen = await self.first_question(pilot)
        await pilot.press("f5")
        started = await ui.wait_until(pilot, fake.started.is_set, seconds=BLOCK_SECONDS)
        self.assertTrue(started, "f5 não chamou runner.run_checks")
        self.assertFalse(fake.on_interface_thread, "runner.run_checks correu na thread da interface")
        await ui.settle(pilot)
        self.assertIs(screen.checks_running, True)
        return screen

    def last_event(self, fake) -> threading.Event:
        event = fake.cancels[-1]
        self.assertIsInstance(event, threading.Event, f"cancel não é um threading.Event: {event!r}")
        return event


class TestCancelEvent(CancelCase):
    async def test_f5_passes_a_new_event_by_name_that_is_not_set(self):
        fake = self.blocking()
        async with self.start() as pilot:
            await self.start_blocked_run(pilot, fake)
            self.assertEqual(fake.calls, 1)
            event = self.last_event(fake)
            self.assertFalse(event.is_set())
            fake.release.set()
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)

    async def test_waiting_on_the_exercise_never_sets_the_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            screen = await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            await pilot.press("f2")                           # f2 funciona e não é sair
            await ui.settle(pilot)
            await pilot.pause(0.3)
            self.assertFalse(event.is_set())
            self.assertIs(screen.checks_running, True)
            fake.release.set()
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)

    async def test_second_f5_while_running_makes_no_second_call(self):
        fake = self.blocking()
        async with self.start() as pilot:
            screen = await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            await pilot.press("f5", "f5")
            await ui.settle(pilot)
            self.assertEqual(fake.calls, 1)
            self.assertFalse(event.is_set())
            self.assertIs(screen.checks_running, True)
            fake.release.set()
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)

    async def test_run_that_ends_by_itself_is_never_cancelled_and_next_f5_gets_a_new_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            screen = await self.start_blocked_run(pilot, fake)
            first = self.last_event(fake)
            fake.release.set()
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)
            self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
            self.assertEqual(screen.last_report, fake.report)
            self.assertEqual(screen.phase, "question")
            self.assertFalse(first.is_set())
            fake.started.clear()
            fake.release.clear()
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: fake.calls == 2, seconds=5.0),
                            "o segundo f5 não correu os testes")
            second = self.last_event(fake)
            self.assertIsNot(second, first)
            self.assertFalse(second.is_set())
            self.assertFalse(first.is_set())
            fake.release.set()
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)

    async def test_escape_during_the_run_sets_the_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertTrue(event.is_set(), "escape não cancelou a execução")
            self.assertFalse(fake.release.is_set())
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)
            self.assertTrue(self.app.is_running)

    async def test_f8_during_the_run_sets_the_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            screen = await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            await pilot.press("f8")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertTrue(event.is_set(), "f8 não cancelou a execução")
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)

    async def test_ctrl_q_during_the_run_sets_the_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            await pilot.press("ctrl+q")
            await pilot.pause()
        self.assertTrue(event.is_set(), "sair do jogo com ctrl+q não cancelou a execução")
        self.assertTrue(await asyncio.to_thread(fake.returned.wait, QUIT_LIMIT),
                        "o falso run_checks não acabou depois de sair")

    async def test_app_exit_during_the_run_sets_the_event(self):
        fake = self.blocking()
        async with self.start() as pilot:
            await self.start_blocked_run(pilot, fake)
            event = self.last_event(fake)
            self.app.exit()
            await pilot.pause()
        self.assertTrue(event.is_set(), "app.exit() não cancelou a execução")
        self.assertTrue(await asyncio.to_thread(fake.returned.wait, QUIT_LIMIT),
                        "o falso run_checks não acabou depois de sair")


class TestCancelEventSmall(TestCancelEvent):
    size = SMALL


class TestCancelledResultIsDiscarded(CancelCase):
    """O falso run_checks devolve `cancelled` quando o evento é posto (como o verdadeiro)."""

    def cancelling(self) -> CancellableRunner:
        # A primeira chamada responde logo com um relatório falhado; a segunda espera.
        first = failed_report(self.exercise, OLD_DETAIL)
        return self.blocking(passed_report(self.exercise), cancelled=cancelled_report(), first=first, block_from=2)

    async def first_run_then_block(self, pilot, fake):
        screen = await self.first_question(pilot)
        self.assertTrue(await ui.run_code(pilot, screen), "o primeiro f5 não produziu relatório")
        self.assertEqual(screen.last_report, fake.first)
        await pilot.press("f5")
        self.assertTrue(await ui.wait_until(pilot, fake.started.is_set, seconds=BLOCK_SECONDS))
        await ui.settle(pilot)
        self.assertIs(screen.checks_running, True)
        return screen

    async def test_cancelled_report_after_escape_records_nothing_and_keeps_last_report(self):
        fake = self.cancelling()
        async with self.start() as pilot:
            screen = await self.first_run_then_block(pilot, fake)
            await pilot.press("escape")
            await ui.settle(pilot)
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)
            await ui.settle(pilot)
            self.assertTrue(self.app.is_running)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertEqual(screen.last_report, fake.first)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertNotIn(CANCELLED_MESSAGE, ui.screen_text(self.app.screen))
        self.assertEqual(self.state["levels"], {})
        self.assertIsNone(self.state["session"])
        self.assertEqual(self.state["xp"], 0)
        self.assertFalse(self.path.exists())

    async def test_cancelled_report_after_f8_is_never_shown(self):
        fake = self.cancelling()
        async with self.start() as pilot:
            screen = await self.first_run_then_block(pilot, fake)
            await pilot.press("f8")
            await ui.settle(pilot)
            await asyncio.wait_for(self.app.workers.wait_for_complete(), BLOCK_SECONDS)
            await ui.settle(pilot)
            self.assertTrue(self.app.is_running)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            self.assertEqual(screen.queue, [1, 0])
            self.assertNotEqual(getattr(screen.last_report, "status", None), "cancelled")
            self.assertNotIn(CANCELLED_MESSAGE, ui.screen_text(screen))
            self.assertNotIn(ui.CODE_EXPLANATION, ui.screen_text(screen))
            self.assertEqual(self.saved()["session"]["queue"], [1, 0])
            self.assertEqual(self.saved()["session"]["missed"], [0])


# =============================================================================
# 3. Com o runner verdadeiro: sair não espera pelo tempo limite (9.4, bloco v6)
# =============================================================================

class TestRealRunnerIsCancelled(UICase):
    """Ficheiro do jogador com um ciclo infinito e `timeout` de 30 segundos.

    O run_checks verdadeiro é embrulhado (sem o substituir) para se saber quando
    regressa, isto é, quando a thread do worker deixa de o correr.
    """

    def setUp(self):
        super().setUp()
        from cyberjogo import runner

        self.level = ui.lesson(1, [ui.code(timeout=REAL_TIMEOUT), ui.choice()])
        self.build([self.level, ui.lesson(2)])
        self.returned = threading.Event()
        self.cancels = []
        real = runner.run_checks

        def spy(*args, **kwargs):
            self.cancels.append(kwargs.get("cancel"))
            try:
                return real(*args, **kwargs)
            finally:
                self.returned.set()

        patcher = mock.patch.object(runner, "run_checks", spy)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def start_endless_run(self, pilot):
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, LessonScreen)
        await ui.skip_cards(pilot, screen)
        self.assertEqual(screen.phase, "question")
        screen.code_path.write_text(ui.INFINITE_LOOP, encoding="utf-8")
        await pilot.press("f5")
        self.assertTrue(await ui.wait_until(pilot, lambda: screen.checks_running, seconds=5.0),
                        "f5 não pôs checks_running")
        # A execução tem de estar mesmo a correr (não acabou logo com um erro).
        await pilot.pause(0.5)
        self.assertIs(screen.checks_running, True)
        self.assertFalse(self.returned.is_set(), "run_checks regressou antes de o jogador sair")
        return screen

    async def test_escape_ends_the_worker_in_less_than_3_seconds(self):
        async with self.start() as pilot:
            await self.start_endless_run(pilot)
            begin = time.monotonic()
            await pilot.press("escape")
            await asyncio.wait_for(self.app.workers.wait_for_complete(), QUIT_LIMIT)
            self.assertTrue(await asyncio.to_thread(self.returned.wait, QUIT_LIMIT))
            self.assertLess(time.monotonic() - begin, QUIT_LIMIT)
            await ui.settle(pilot)
            self.assertTrue(self.app.is_running)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())

    async def test_f8_ends_the_worker_in_less_than_3_seconds(self):
        async with self.start() as pilot:
            screen = await self.start_endless_run(pilot)
            begin = time.monotonic()
            await pilot.press("f8")
            await asyncio.wait_for(self.app.workers.wait_for_complete(), QUIT_LIMIT)
            self.assertTrue(await asyncio.to_thread(self.returned.wait, QUIT_LIMIT))
            self.assertLess(time.monotonic() - begin, QUIT_LIMIT)
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})

    async def quit_during_the_run(self, quit_action) -> float:
        """Sai do jogo com os testes a correr; devolve os segundos até o worker acabar."""

        async def session():
            async with self.start() as pilot:
                await self.start_endless_run(pilot)
                started = time.monotonic()
                await quit_action(pilot)
                return started

        started = await asyncio.wait_for(session(), REAL_TIMEOUT)
        remaining = max(0.0, QUIT_LIMIT - (time.monotonic() - started))
        ended = await asyncio.to_thread(self.returned.wait, remaining)
        elapsed = time.monotonic() - started
        self.assertTrue(ended, f"o worker ainda corria {QUIT_LIMIT} s depois de sair")
        return elapsed

    async def test_ctrl_q_ends_the_app_and_the_worker_in_less_than_3_seconds(self):
        async def press_ctrl_q(pilot):
            await pilot.press("ctrl+q")

        self.assertLess(await self.quit_during_the_run(press_ctrl_q), QUIT_LIMIT)

    async def test_app_exit_ends_the_app_and_the_worker_in_less_than_3_seconds(self):
        async def exit_app(pilot):
            self.app.exit()
            await pilot.pause()

        self.assertLess(await self.quit_during_the_run(exit_app), QUIT_LIMIT)

    async def test_real_runner_receives_an_event_by_name(self):
        async with self.start() as pilot:
            await self.start_endless_run(pilot)
            self.assertEqual(len(self.cancels), 1)
            self.assertIsInstance(self.cancels[0], threading.Event)
            self.assertFalse(self.cancels[0].is_set())
            await pilot.press("escape")
            await asyncio.wait_for(self.app.workers.wait_for_complete(), QUIT_LIMIT)


# =============================================================================
# 4. Mapa: o realce num nível bloqueado vê-se no ecrã (9.2, [v6r])
# =============================================================================

def option_row(levels, index: int) -> int:
    """Linha do OptionList onde a opção está desenhada (cada opção ocupa uma linha)."""
    return index - int(levels.scroll_offset.y)


def option_on_screen(levels, index: int) -> bool:
    return 0 <= option_row(levels, index) < levels.scrollable_content_region.height


def line_background(levels, index: int) -> frozenset:
    """Cor de fundo da linha desenhada: o conjunto dos bgcolor dos segmentos com estilo ([v6r])."""
    strip = levels.render_line(option_row(levels, index))
    return frozenset(segment.style.bgcolor for segment in strip if segment.style is not None)


def line_text(levels, index: int) -> str:
    strip = levels.render_line(option_row(levels, index))
    return "".join(segment.text for segment in strip)


class LockedHighlightCase(UICase):
    """Base: estado novo (só o nível 1 disponível) num mundo dado por `world()`."""

    def world(self) -> list:
        return ui.synthetic_world()

    def setUp(self):
        super().setUp()
        self.levels = self.world()
        self.ids = [level.id for level in self.levels]

    async def open_map(self, pilot):
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, MapScreen)
        return screen, ui.level_options(screen)

    async def press(self, pilot, *keys) -> None:
        for key in keys:
            await pilot.press(key)
            await ui.settle(pilot)

    def index(self, levels, position: int) -> int:
        """Índice no OptionList do nível na posição dada (base 0) de `self.levels`."""
        index = levels.get_option_index(self.ids[position])
        self.assertTrue(option_on_screen(levels, index), f"o nível {position + 1} não está no ecrã")
        return index

    def header_indices(self, levels) -> list:
        indices = [i for i in range(levels.option_count) if is_header(levels.get_option_at_index(i).id)]
        visible = [i for i in indices if option_on_screen(levels, i)]
        self.assertTrue(visible, "nenhum cabeçalho no ecrã")
        return visible


class TestLockedHighlightVisible(LockedHighlightCase):
    # (a)
    async def test_v6r_highlighted_locked_level_2_is_drawn_differently_from_locked_level_3(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[1])
            self.assertNotEqual(line_background(levels, self.index(levels, 1)),
                                line_background(levels, self.index(levels, 2)))

    # (b)
    async def test_v6r_when_the_highlight_moves_on_level_2_looks_like_the_other_locked_levels(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            await self.press(pilot, "down", "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[2])
            two, three, four = (line_background(levels, self.index(levels, p)) for p in (1, 2, 3))
            self.assertEqual(two, four)
            self.assertNotEqual(three, four)

    # (b), ao voltar para cima, para um nível disponível
    async def test_v6r_when_the_highlight_goes_back_up_level_2_looks_like_level_3_again(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            await self.press(pilot, "down", "up")
            self.assertEqual(ui.highlighted_id(screen), self.ids[0])
            self.assertEqual(line_background(levels, self.index(levels, 1)),
                             line_background(levels, self.index(levels, 2)))

    # (c)
    async def test_v6r_highlight_does_not_change_the_text_of_the_locked_line_nor_disable_state(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            before = line_text(levels, self.index(levels, 1))
            self.assertIn("–", before)
            await self.press(pilot, "down")
            self.assertEqual(ui.highlighted_id(screen), self.ids[1])
            self.assertEqual(line_text(levels, self.index(levels, 1)), before)
            self.assertIs(levels.get_option(self.ids[1]).disabled, True)
            await self.press(pilot, "down")
            self.assertEqual(line_text(levels, self.index(levels, 1)), before)
            self.assertIs(levels.get_option(self.ids[1]).disabled, True)

    # (d)
    async def test_v6r_headers_keep_their_background_and_text_while_the_highlight_moves(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            headers = self.header_indices(levels)
            before = {i: (line_background(levels, i), line_text(levels, i)) for i in headers}
            for key in ("down", "down", "up", "up"):
                await self.press(pilot, key)
                for i in headers:
                    with self.subTest(key=key, header=levels.get_option_at_index(i).id):
                        self.assertTrue(option_on_screen(levels, i))
                        self.assertEqual((line_background(levels, i), line_text(levels, i)), before[i])

    # (e)
    async def test_v6r_highlighted_locked_line_stays_distinct_while_the_locked_notice_shows(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            await self.press(pilot, "down", "enter")
            self.assertTrue(await ui.wait_until(pilot, lambda: LOCKED in screen.summary, seconds=5.0))
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(ui.highlighted_id(screen), self.ids[1])
            highlighted = levels.get_option_index(self.ids[1])
            self.assertTrue(option_on_screen(levels, highlighted), "a linha realçada saiu do ecrã")
            others = [levels.get_option_index(level_id) for level_id in self.ids[2:]]
            others = [i for i in others if option_on_screen(levels, i) and levels.get_option_at_index(i).disabled]
            self.assertTrue(others, "nenhum outro nível bloqueado no ecrã")
            mark = line_background(levels, highlighted)
            self.assertNotIn(mark, [line_background(levels, i) for i in others])

    # (f)
    async def test_v6r_sanity_highlighted_available_line_differs_from_a_passed_line(self):
        ui.pass_levels(self.state, self.levels[:1])
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.ids[1])
            self.assertIs(levels.get_option(self.ids[1]).disabled, False)
            self.assertNotEqual(line_background(levels, self.index(levels, 1)),
                                line_background(levels, self.index(levels, 0)))

    async def test_v6r_sanity_highlighted_available_line_differs_from_the_locked_lines(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.ids[0])
            self.assertNotEqual(line_background(levels, self.index(levels, 0)),
                                line_background(levels, self.index(levels, 1)))


class TestLockedHighlightVisibleSmall(TestLockedHighlightVisible):
    size = SMALL


class TestRealLockedHighlightVisible(TestLockedHighlightVisible):
    """As mesmas regras com o Mundo 1 real (15 níveis, cabeçalhos zone-2 e zone-3)."""

    def world(self) -> list:
        return ui.real_world(1)


class TestRealLockedHighlightVisibleSmall(TestRealLockedHighlightVisible):
    size = SMALL


# =============================================================================
# 5. Mapa: clique do rato num nível bloqueado (9.2, [v6r])
# =============================================================================

class TestMapMouse(LockedHighlightCase):
    def click_offset(self, levels, position: int) -> tuple:
        """Deslocamento, relativo a `#levels`, de um ponto da linha do nível (algumas colunas para dentro)."""
        index = self.index(levels, position)
        top = levels.scrollable_content_region.y - levels.region.y
        left = levels.scrollable_content_region.x - levels.region.x
        return (left + 4, top + option_row(levels, index))

    def file_content(self):
        return self.path.read_text(encoding="utf-8") if self.path.exists() else None

    async def test_v6r_click_on_locked_level_2_opens_nothing_and_records_nothing(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            levels_before = copy.deepcopy(self.state["levels"])
            file_before = self.file_content()
            await pilot.click("#levels", offset=self.click_offset(levels, 1))
            await ui.settle(pilot)
            await pilot.pause(0.2)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(self.state["levels"], levels_before)
            self.assertIsNone(self.state["session"])
            self.assertEqual(self.file_content(), file_before)

    async def test_v6r_click_on_the_locked_last_level_opens_nothing(self):
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            last = len(self.levels) - 1
            if not option_on_screen(levels, levels.get_option_index(self.ids[last])):
                self.skipTest("o último nível não cabe no ecrã neste tamanho")
            await pilot.click("#levels", offset=self.click_offset(levels, last))
            await ui.settle(pilot)
            await pilot.pause(0.2)
            self.assertIs(self.app.screen, screen)
        self.assertEqual(self.state["levels"], {})
        self.assertEqual(self.state["world_bosses"], {})

    async def test_v6r_click_on_available_level_1_opens_it(self):
        # Prova de que o deslocamento acerta mesmo nas linhas dos níveis (estado novo, sem sessão).
        async with self.start(self.levels) as pilot:
            screen, levels = await self.open_map(pilot)
            await pilot.click("#levels", offset=self.click_offset(levels, 0))
            opened = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, LessonScreen), seconds=5.0)
            self.assertTrue(opened, "o clique no nível 1 não o abriu")
            self.assertEqual(self.app.screen.level.id, self.ids[0])


class TestMapMouseSmall(TestMapMouse):
    size = SMALL


class TestRealMapMouse(TestMapMouse):
    def world(self) -> list:
        return ui.real_world(1)


class TestRealMapMouseSmall(TestRealMapMouse):
    size = SMALL
