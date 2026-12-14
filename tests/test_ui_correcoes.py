"""Interface da ronda de correções (especificação v4, secções 8, 9.1 a 9.5 e 10).

Tudo o que aqui se verifica vem dos textos marcados com [v4]: terminal de 80x24,
`#target` e `#scroll`, contagem de linhas coladas, relatório com a chamada, f5
num worker, falhas ao gravar, pausa automática, textos do ritmo semanal, aviso
no mapa antes de perder uma sessão a meio, cartão anterior, aviso de retoma,
ligações no inventário e confirmação antes de entregar um boss de mundo.

A última parte do ficheiro cobre a segunda ronda de correções (bloco normativo
v5): segundo salto com F8, caixa `#paste`, `#feedback` vazio, relatório durante
a execução, decomposição do XP do boss de zona, foco em `#grade` e aviso de
nível bloqueado no mapa.

Os níveis são sintéticos, exceto na missão de rede real do nível 14. Só é usada
a superfície de teste da secção 9: atributos, ids de widgets, nomes de teclas e
os pedaços de texto que a especificação fixa.
"""

import re
import threading
from datetime import datetime
from unittest import mock

from textual.widgets import Input, Static, TextArea

from cyberjogo import content, progress
from cyberjogo.model import Card, Exercise, Link
from cyberjogo.ui.app import LessonScreen, MapScreen

from tests import ui_helpers as ui
from tests.ui_helpers import FIXED_NOW, FIXED_STAMP, REAL_CONTENT, SMALL, UICase

LAST_WEEK = datetime(2025, 12, 31, 10, 0, 0)        # quarta-feira da semana de 2025-12-29
TWO_WEEKS_LATER = datetime(2026, 1, 21, 8, 0, 0)    # semana de 2026-01-19
NOT_THIS = "Ainda não é isto"
BLOCK_SECONDS = 5.0       # limite de segurança do falso run_checks, para um teste nunca ficar preso
RAISES_IN_BOTH = "def is_even(n):\n    return 1 // 0\n"


def has_number(text: str, number: int) -> bool:
    """O número aparece inteiro (não como parte de outro número)."""
    return re.search(rf"(?<!\d){number}(?!\d)", text) is not None


class CorrectionCase(UICase):
    """Abre o nível realçado no mapa e deixa-o na primeira pergunta."""

    async def first_question(self, pilot):
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, LessonScreen)
        await ui.skip_cards(pilot, screen)
        self.assertEqual(screen.phase, "question")
        return screen

    def assert_pgdn_rule(self, screen) -> None:
        """9.4 [v4]: na pergunta, o `#hint` contém PgDn se e só se o texto de `#scroll` não cabe."""
        self.assertEqual(screen.phase, "question")
        scroll, hint = ui.scroll_area(screen), ui.hint_text(screen)
        if scroll.max_scroll_y > 0:
            self.assertIn("PgDn", hint)
        else:
            self.assertNotIn("PgDn", hint)

    def assert_target_on_screen(self, screen, text: str) -> None:
        target = screen.query_one("#target", Static)
        self.assertTrue(target.display, "#target não está a ser mostrado")
        self.assertTrue(ui.is_on_screen(screen, target), f"#target fora do ecrã: {target.region}")
        self.assertIn(text, ui.static_text(target))

    async def fail_validation(self, pilot, screen, text: str = ui.WRONG_PASTE) -> None:
        """Cola um texto que não cumpre os padrões, carrega em f5 e dá tempo ao ecrã para se arrumar."""
        await ui.paste_text(pilot, screen, text)
        await pilot.press("f5")
        await ui.wait_until(
            pilot,
            lambda: ui.feedback_text(screen).startswith(NOT_THIS)
            and ui.first_line_is_visible(screen, screen.query_one("#feedback", Static)),
            seconds=3.0,
        )

    def assert_failed_validation_is_visible(self, screen, missed_before: set) -> None:
        feedback = screen.query_one("#feedback", Static)
        self.assertTrue(ui.feedback_text(screen).startswith(NOT_THIS), ui.feedback_text(screen))
        scroll = ui.scroll_area(screen)
        self.assertTrue(
            ui.first_line_is_visible(screen, feedback),
            f"a primeira linha de #feedback não está visível: {feedback.region} em {scroll.region}",
        )
        self.assertEqual(screen.phase, "question")
        self.assertEqual(screen.missed, missed_before)


# =============================================================================
# 1. Terminal de 80x24: missões (9.4 [v4])
# =============================================================================

class TestLessonScreenStructure(CorrectionCase):
    """`#scroll` contém `#title`, `#body` e `#feedback`; `#target` fica de fora."""

    async def test_scroll_holds_title_body_and_feedback_but_not_the_target(self):
        level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            scroll = ui.scroll_area(screen)
            for selector in ("#title", "#body", "#feedback"):
                with self.subTest(widget=selector):
                    self.assertIn(scroll, screen.query_one(selector).ancestors)
            self.assertNotIn(scroll, screen.query_one("#target", Static).ancestors)

    async def test_target_sits_between_where_and_scroll(self):
        level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            where = screen.query_one("#where", Static)
            target = screen.query_one("#target", Static)
            scroll = ui.scroll_area(screen)
            self.assertLessEqual(where.region.bottom, target.region.y)
            self.assertLessEqual(target.region.bottom, scroll.region.y)


class TestTargetOnlyDuringAMission(CorrectionCase):
    """`#target` só está visível durante a pergunta de uma missão."""

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.mission_confirm(), ui.choice(), ui.code()])

    def target(self, screen) -> Static:
        return screen.query_one("#target", Static)

    async def test_target_is_hidden_on_the_cards(self):
        async with self.start([self.level]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertFalse(self.target(screen).display)

    async def test_target_is_shown_on_a_mission_with_patterns(self):
        async with self.start([self.level]) as pilot:
            screen = await self.first_question(pilot)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_target_is_hidden_in_the_feedback_of_the_mission(self):
        async with self.start([self.level]) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.phase, "feedback")
            self.assertFalse(self.target(screen).display)

    async def test_target_is_shown_on_a_mission_with_confirm(self):
        async with self.start([self.level]) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(ui.current_exercise(screen).confirm, True)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_target_is_hidden_on_choice_and_code_questions(self):
        async with self.start([self.level]) as pilot:
            screen = await self.first_question(pilot)
            for expected_type in ("mission", "choice", "code"):
                await ui.answer_current(pilot, screen)
                await pilot.press("enter")
                await ui.settle(pilot)
                if expected_type == "mission":
                    continue
                with self.subTest(type=expected_type):
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(ui.current_exercise(screen).type, expected_type)
                    self.assertFalse(self.target(screen).display)

    async def test_target_is_hidden_on_the_result(self):
        level = ui.lesson(1, [ui.mission_confirm()])
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            self.assertFalse(self.target(screen).display)


class TestLongMission(CorrectionCase):
    """Missão sintética com um enunciado mais comprido do que a vista (40 linhas)."""

    def setUp(self):
        super().setUp()
        self.mission = ui.mission_patterns(prompt=ui.long_prompt("Corre o comando hostname e cola o resultado."))
        self.level = ui.lesson(1, [self.mission, ui.truefalse(1)])
        self.build([self.level])

    async def test_text_does_not_fit_and_the_hint_mentions_pgdn(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertGreater(ui.scroll_area(screen).max_scroll_y, 0)
            self.assertIn("PgDn", ui.hint_text(screen))

    async def test_mis03_target_is_on_screen_although_the_prompt_overflows(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_mis03_target_stays_on_screen_after_scrolling_to_the_end(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            scroll = ui.scroll_area(screen)
            for _ in range(6):
                await pilot.press("pagedown")
            await ui.wait_until(pilot, lambda: scroll.scroll_y == scroll.max_scroll_y, seconds=3.0)
            self.assertGreater(scroll.scroll_y, 0)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_wrong_paste_shows_the_message_with_its_first_line_visible(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assert_failed_validation_is_visible(screen, set())
            self.assertEqual(screen.queue, [0, 1])
        self.assertFalse(self.path.exists())

    async def test_wrong_paste_scrolls_and_the_hint_says_pgup_goes_back(self):
        # O enunciado e a mensagem não cabem os dois: ganha a mensagem.
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assertGreater(ui.scroll_area(screen).scroll_y, 0)
            self.assertIn("PgUp", ui.hint_text(screen))

    async def test_target_is_still_on_screen_after_a_wrong_paste(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_hint_still_mentions_pgdn_or_fits_after_a_wrong_paste_and_a_hint(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assert_pgdn_rule(screen)
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            self.assert_pgdn_rule(screen)

    async def test_pagedown_and_pageup_scroll_with_the_focus_in_the_paste_area(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            paste = screen.query_one("#paste", TextArea)
            self.assertIs(self.app.focused, paste)
            scroll = ui.scroll_area(screen)
            self.assertEqual(scroll.scroll_y, 0)
            await pilot.press("pagedown")
            self.assertTrue(await ui.wait_until(pilot, lambda: scroll.scroll_y > 0, seconds=3.0),
                            "pagedown não deslocou o texto")
            await ui.settle(pilot)
            down = scroll.scroll_y
            self.assertIs(self.app.focused, paste)
            await pilot.press("pageup")
            self.assertTrue(await ui.wait_until(pilot, lambda: scroll.scroll_y < down, seconds=3.0),
                            "pageup não voltou atrás")

    async def test_right_paste_still_passes_after_a_wrong_one(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            await ui.paste_text(pilot, screen, ui.MISSION_PASTE)
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback", seconds=5.0))
            self.assertEqual(screen.missed, set())


class TestLongMissionSmall(TestLongMission):
    """Os mesmos casos num terminal de 80x24."""

    size = SMALL


class TestShortMission(CorrectionCase):
    """Missão sintética curta: a 100x40 o enunciado e a mensagem cabem os dois."""

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    async def test_failed_validation_does_not_scroll_when_everything_fits(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            scroll = ui.scroll_area(screen)
            self.assertEqual(scroll.max_scroll_y, 0, "a missão curta devia caber a 100x40")
            await self.fail_validation(pilot, screen)
            await ui.settle(pilot)
            self.assert_failed_validation_is_visible(screen, set())
            self.assertEqual(scroll.scroll_y, 0)

    async def test_hint_does_not_mention_pgdn_when_everything_fits(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(ui.scroll_area(screen).max_scroll_y, 0, "a missão curta devia caber a 100x40")
            self.assertNotIn("PgDn", ui.hint_text(screen))

    async def test_message_starts_with_the_fixed_words(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertFalse(ui.feedback_text(screen).startswith(NOT_THIS))
            await self.fail_validation(pilot, screen)
            self.assertTrue(ui.feedback_text(screen).startswith(NOT_THIS), ui.feedback_text(screen))


class TestShortMissionSmall(CorrectionCase):
    """A mesma missão curta a 80x24: valem as regras gerais, caiba ou não."""

    size = SMALL

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    async def test_target_is_on_screen(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_hint_follows_the_pgdn_rule(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assert_pgdn_rule(screen)

    async def test_wrong_paste_message_is_visible_and_is_not_a_miss(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assert_failed_validation_is_visible(screen, set())
            self.assert_pgdn_rule(screen)
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)


class TestOverflowElsewhereSmall(CorrectionCase):
    """Cartões e perguntas com `#answer` cujo texto não cabe a 80x24."""

    size = SMALL

    async def test_long_card_hint_mentions_pgdn(self):
        long_card = Card("Cartão comprido", ui.long_prompt("Primeira linha do cartão."))
        level = ui.lesson(1, cards=[long_card])
        async with self.start([level]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertGreater(ui.scroll_area(screen).max_scroll_y, 0)
            self.assertIn("PgDn", ui.hint_text(screen))

    async def test_pagedown_scrolls_with_the_focus_in_the_answer_field(self):
        long_short = Exercise("short", ui.long_prompt("Escreve a resposta."), "Explicação", answers=(ui.SHORT_ANSWER,))
        level = ui.lesson(1, [long_short, ui.truefalse(1)])
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            answer = screen.query_one("#answer", Input)
            answer.focus()
            await ui.settle(pilot)
            self.assertIs(self.app.focused, answer)
            scroll = ui.scroll_area(screen)
            self.assertGreater(scroll.max_scroll_y, 0)
            self.assertIn("PgDn", ui.hint_text(screen))
            await pilot.press("pagedown")
            self.assertTrue(await ui.wait_until(pilot, lambda: scroll.scroll_y > 0, seconds=3.0),
                            "pagedown não deslocou o texto")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(answer.value, "")

    async def test_short_question_that_fits_does_not_mention_pgdn(self):
        level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2)])
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            self.assert_pgdn_rule(screen)


# --- a missão de rede real do nível 14 (secção 10.3) ----------------------------------------

def real_level_14():
    """O nível 14 do Mundo 1 real e os níveis que vêm antes dele, ou (None, [])."""
    levels = content.load_levels(REAL_CONTENT)
    for position, level in enumerate(levels):
        if level.world == 1 and level.number == 14:
            return levels, level, levels[:position]
    return levels, None, []


class TestRealNetworkMission(CorrectionCase):
    """A missão de rede real: a única missão com `patterns` do nível 14 cujo enunciado contém `ipconfig`.

    Estes casos são saltados (não falham) enquanto o nível 14 não existir no
    conteúdo; ativam-se sozinhos quando o conteúdo de 15 níveis chegar.
    """

    WRONG = "127.0.0.1"                                                      # 10.3: tem de dar errado
    RIGHT = "    inet 192.168.1.23/24 brd 192.168.1.255 scope global wlan0"   # 10.3: tem de dar certo

    def setUp(self):
        super().setUp()
        self.levels, self.level, before = real_level_14()
        if self.level is None:
            self.skipTest("o nível 14 do Mundo 1 ainda não existe no conteúdo")
        indexes = [
            index for index, exercise in enumerate(self.level.exercises)
            if exercise.type == "mission" and exercise.patterns and "ipconfig" in exercise.prompt
        ]
        self.assertEqual(len(indexes), 1, "o nível 14 devia ter exatamente uma missão de rede")
        self.index = indexes[0]
        self.mission = self.level.exercises[self.index]
        # Abre-se diretamente na missão: níveis anteriores concluídos e uma sessão a meio
        # do nível 14 cuja fila começa nesse exercício.
        ui.pass_levels(self.state, before)
        others = [index for index in range(len(self.level.exercises)) if index != self.index]
        progress.save_session(self.state, self.level.id, [self.index, *others], [], FIXED_NOW)
        self.build(self.levels)

    async def open_mission(self, pilot):
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, LessonScreen)
        self.assertEqual(screen.level.id, self.level.id)
        self.assertEqual(screen.phase, "question")
        self.assertIs(ui.current_exercise(screen), self.mission)
        return screen

    async def test_mis03_target_is_displayed_on_screen_with_the_target_text(self):
        async with self.start() as pilot:
            screen = await self.open_mission(pilot)
            self.assert_target_on_screen(screen, self.mission.target)

    async def test_hint_mentions_pgdn_exactly_when_the_text_does_not_fit(self):
        async with self.start() as pilot:
            screen = await self.open_mission(pilot)
            self.assert_pgdn_rule(screen)

    async def test_wrong_paste_message_is_visible_and_is_not_a_miss(self):
        async with self.start() as pilot:
            screen = await self.open_mission(pilot)
            await self.fail_validation(pilot, screen, self.WRONG)
            self.assert_failed_validation_is_visible(screen, set())
            self.assertEqual(screen.queue[0], self.index)
            self.assert_target_on_screen(screen, self.mission.target)
            self.assert_pgdn_rule(screen)

    async def test_pagedown_scrolls_with_the_focus_in_the_paste_area_when_the_text_overflows(self):
        async with self.start() as pilot:
            screen = await self.open_mission(pilot)
            paste = screen.query_one("#paste", TextArea)
            self.assertIs(self.app.focused, paste)
            scroll = ui.scroll_area(screen)
            if scroll.max_scroll_y == 0:
                # Tudo cabe: não há nada para deslocar e o #hint não fala de PgDn.
                self.assertNotIn("PgDn", ui.hint_text(screen))
                return
            self.assertEqual(scroll.scroll_y, 0)
            await pilot.press("pagedown")
            self.assertTrue(await ui.wait_until(pilot, lambda: scroll.scroll_y > 0, seconds=3.0),
                            "pagedown não deslocou o texto")

    async def test_right_paste_passes_after_a_wrong_one(self):
        async with self.start() as pilot:
            screen = await self.open_mission(pilot)
            await self.fail_validation(pilot, screen, self.WRONG)
            await ui.paste_text(pilot, screen, self.RIGHT)
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback", seconds=5.0))
            self.assertEqual(screen.missed, set())


class TestRealNetworkMissionSmall(TestRealNetworkMission):
    """A missão de rede real num terminal de 80x24 (o caso do achado principal)."""

    size = SMALL


# =============================================================================
# 2. Contagem de linhas coladas (9.4 [v4])
# =============================================================================

class TestPasteCount(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    async def test_three_pasted_lines_are_counted(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "um\ndois\ntrês")
            await ui.settle(pilot)
            hint = ui.hint_text(screen)
            self.assertIn("3 linhas coladas", hint)
            self.assertNotIn("Cola primeiro", hint)

    async def test_one_pasted_line_is_in_the_singular(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "uma linha só")
            await ui.settle(pilot)
            hint = ui.hint_text(screen)
            self.assertIn("1 linha colada", hint)
            self.assertNotIn("1 linhas", hint)
            self.assertNotIn("Cola primeiro", hint)

    async def test_final_newline_does_not_count_as_a_line(self):
        # N = len(texto.splitlines()): "a\nb\n" são 2 linhas.
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "a\nb\n")
            await ui.settle(pilot)
            self.assertIn("2 linhas coladas", ui.hint_text(screen))

    async def test_count_follows_every_change_of_the_text(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            for text, expected, gone in (("a\nb\nc\nd\ne", "5 linhas coladas", "1 linha colada"),
                                         ("a\nb", "2 linhas coladas", "5 linhas coladas"),
                                         ("a", "1 linha colada", "2 linhas coladas")):
                with self.subTest(text=text):
                    await ui.paste_text(pilot, screen, text)
                    await ui.settle(pilot)
                    self.assertIn(expected, ui.hint_text(screen))
                    self.assertNotIn(gone, ui.hint_text(screen))

    async def test_typed_text_is_counted_too(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertIs(self.app.focused, screen.query_one("#paste", TextArea))
            await pilot.press("h", "o", "s", "t")
            await ui.settle(pilot)
            self.assertIn("1 linha colada", ui.hint_text(screen))

    async def test_count_is_still_shown_after_a_failed_validation(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen, "errado\noutra vez")
            await ui.settle(pilot)
            hint = ui.hint_text(screen)
            self.assertIn("2 linhas coladas", hint)
            self.assertNotIn("Cola primeiro", hint)

    async def test_no_count_before_anything_is_pasted(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertNotIn("colada", ui.hint_text(screen))


# =============================================================================
# 3. Relatório do exercício code (9.4 [v4])
# =============================================================================

class TestCodeReport(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(), ui.choice()])
        self.build([self.level])

    async def failing_run(self, pilot, screen, source: str):
        screen.code_path.write_text(source, encoding="utf-8")
        self.assertTrue(await ui.run_code(pilot, screen), "f5 não produziu nenhum relatório")
        report = screen.last_report
        self.assertEqual(report.status, "failed")
        self.assertEqual(screen.phase, "question")
        return report

    def assert_every_failed_check_is_reported(self, screen, report, expected_calls: list) -> None:
        failed = [result for result in report.results if not result.passed]
        self.assertEqual([result.call for result in failed], expected_calls)
        shown = ui.feedback_text(screen)
        for result in failed:
            with self.subTest(check=result.name):
                self.assertNotEqual(result.detail, "")
                self.assertIn(result.name, shown)
                self.assertIn(result.call, shown)
                self.assertIn(result.detail, shown)

    async def test_failed_check_shows_name_call_and_detail(self):
        # is_even(7) devolve True em vez de False; is_even(4) passa.
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            report = await self.failing_run(pilot, screen, ui.ALWAYS_TRUE)
            self.assert_every_failed_check_is_reported(screen, report, ["is_even(7)"])
            shown = ui.feedback_text(screen)
            self.assertIn("Número ímpar", shown)
            self.assertIn("is_even(7)", shown)

    async def test_every_failed_check_shows_its_own_call(self):
        # A função levanta uma exceção nos dois checks.
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            report = await self.failing_run(pilot, screen, RAISES_IN_BOTH)
            self.assert_every_failed_check_is_reported(screen, report, ["is_even(4)", "is_even(7)"])
            shown = ui.feedback_text(screen)
            self.assertIn("ZeroDivisionError", shown)
            for expected in ("Número par", "Número ímpar", "is_even(4)", "is_even(7)"):
                with self.subTest(expected=expected):
                    self.assertIn(expected, shown)

    async def test_first_line_of_the_report_is_visible(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.failing_run(pilot, screen, ui.ALWAYS_TRUE)
            feedback = screen.query_one("#feedback", Static)
            await ui.wait_until(pilot, lambda: ui.first_line_is_visible(screen, feedback), seconds=3.0)
            self.assertTrue(ui.first_line_is_visible(screen, feedback),
                            f"{feedback.region} em {ui.scroll_area(screen).region}")
            self.assertEqual(screen.missed, set())

    async def test_first_line_of_the_report_is_visible_after_hints_and_a_second_run(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f2", "f2")
            await ui.settle(pilot)
            await self.failing_run(pilot, screen, RAISES_IN_BOTH)
            await self.failing_run(pilot, screen, ui.ALWAYS_TRUE)
            feedback = screen.query_one("#feedback", Static)
            await ui.wait_until(pilot, lambda: ui.first_line_is_visible(screen, feedback), seconds=3.0)
            self.assertTrue(ui.first_line_is_visible(screen, feedback),
                            f"{feedback.region} em {ui.scroll_area(screen).region}")

    async def test_body_says_that_print_output_is_not_shown(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertIn("print()", ui.widget_text(screen, "#body"))

    async def test_question_hint_follows_the_pgdn_rule_before_and_after_the_report(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assert_pgdn_rule(screen)
            await self.failing_run(pilot, screen, RAISES_IN_BOTH)
            await ui.settle(pilot)
            self.assert_pgdn_rule(screen)


class TestCodeReportSmall(TestCodeReport):
    """O mesmo relatório num terminal de 80x24."""

    size = SMALL


class TestLongCodePromptSmall(CorrectionCase):
    """Exercício `code` com um enunciado que não cabe a 80x24: o relatório fica visível na mesma."""

    size = SMALL

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(prompt=ui.long_prompt("Implementa is_even(n).")), ui.choice()])
        self.build([self.level])

    async def test_hint_mentions_pgdn(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertGreater(ui.scroll_area(screen).max_scroll_y, 0)
            self.assertIn("PgDn", ui.hint_text(screen))

    async def test_first_line_of_the_report_is_visible_after_a_failing_f5(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text(ui.ALWAYS_TRUE, encoding="utf-8")
            self.assertTrue(await ui.run_code(pilot, screen), "f5 não produziu nenhum relatório")
            self.assertEqual(screen.last_report.status, "failed")
            feedback = screen.query_one("#feedback", Static)
            await ui.wait_until(pilot, lambda: ui.first_line_is_visible(screen, feedback), seconds=3.0)
            self.assertTrue(ui.first_line_is_visible(screen, feedback),
                            f"{feedback.region} em {ui.scroll_area(screen).region}")
            self.assertIn("is_even(7)", ui.feedback_text(screen))
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())


# =============================================================================
# 4. f5 não bloqueia a interface (9.4 [v4])
# =============================================================================

class BlockingRunner:
    """Substituto de `runner.run_checks` que fica à espera de um sinal do teste.

    Se for chamado na thread do ciclo de eventos (a da interface) não espera: o teste
    corre nessa mesma thread e nunca o conseguiria libertar. Fica registado em
    `on_interface_thread`, e os testes falham por aí.
    """

    def __init__(self, report):
        self.report = report
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls = 0
        self.on_interface_thread = False
        self.cancels = []           # o argumento `cancel` de cada chamada (9.4, bloco v6)

    def __call__(self, path, exercise, python=None, cancel=None):
        self.calls += 1
        self.cancels.append(cancel)
        self.started.set()
        if threading.current_thread() is threading.main_thread():
            self.on_interface_thread = True
        else:
            self.release.wait(BLOCK_SECONDS)
        return self.report


def fake_report(exercise, passed: bool):
    """Relatório com um resultado por check, todos certos ou todos errados."""
    from cyberjogo import runner

    results = tuple(
        runner.CheckResult(check.name, passed, "" if passed else "DETALHE-DO-TESTE") for check in exercise.checks
    )
    return runner.RunReport("passed" if passed else "failed", results, "")


class TestChecksRunInAWorker(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.exercise = ui.code()
        self.level = ui.lesson(1, [self.exercise, ui.choice()])
        self.build([self.level, ui.lesson(2)])

    def block_runner(self, passed: bool) -> BlockingRunner:
        """Troca `runner.run_checks` (o atributo do módulo) por um que espera pelo teste."""
        from cyberjogo import runner

        fake = BlockingRunner(fake_report(self.exercise, passed))
        patcher = mock.patch.object(runner, "run_checks", fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(fake.release.set)
        return fake

    async def press_f5_and_wait_for_the_run(self, pilot, fake) -> None:
        await pilot.press("f5")
        started = await ui.wait_until(pilot, fake.started.is_set, seconds=BLOCK_SECONDS)
        self.assertTrue(started, "f5 não chamou runner.run_checks")
        self.assertFalse(fake.on_interface_thread, "runner.run_checks correu na thread da interface")

    async def let_it_finish(self, pilot, fake) -> None:
        fake.release.set()
        await self.app.workers.wait_for_complete()
        await ui.settle(pilot)
        await ui.settle(pilot)

    async def test_checks_running_is_false_before_any_run(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertIs(screen.checks_running, False)

    async def test_interface_keeps_working_while_the_checks_run(self):
        fake = self.block_runner(passed=False)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            self.assertIs(screen.checks_running, True)
            self.assertIn("A correr", ui.hint_text(screen))
            self.assertIsNone(screen.last_report)
            self.assertEqual(screen.phase, "question")
            # f2 funciona durante a execução.
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            self.assertIs(screen.checks_running, True)
            await self.let_it_finish(pilot, fake)

    async def test_second_f5_during_the_run_does_not_start_another(self):
        fake = self.block_runner(passed=False)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            await pilot.press("f5", "f5")
            await ui.settle(pilot)
            self.assertEqual(fake.calls, 1)
            self.assertIs(screen.checks_running, True)
            await self.let_it_finish(pilot, fake)
            self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
            self.assertEqual(fake.calls, 1)
            self.assertIs(screen.checks_running, False)

    async def test_released_run_that_fails_sets_the_report_and_stays_in_the_question(self):
        fake = self.block_runner(passed=False)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            await self.let_it_finish(pilot, fake)
            self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
            self.assertIs(screen.checks_running, False)
            self.assertEqual(screen.last_report, fake.report)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertNotIn("A correr", ui.hint_text(screen))
            self.assertIn("DETALHE-DO-TESTE", ui.feedback_text(screen))
        self.assertFalse(self.path.exists())

    async def test_released_run_that_passes_goes_to_the_feedback(self):
        fake = self.block_runner(passed=True)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            self.assertEqual(screen.phase, "question")
            await self.let_it_finish(pilot, fake)
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback", seconds=5.0))
            self.assertIs(screen.checks_running, False)
            self.assertEqual(screen.last_report, fake.report)
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1])

    async def test_f5_can_run_again_after_the_first_run_ends(self):
        fake = self.block_runner(passed=False)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            await self.let_it_finish(pilot, fake)
            self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: fake.calls == 2, seconds=5.0),
                            "o segundo f5, depois de a execução acabar, não correu os testes")
            await self.let_it_finish(pilot, fake)

    async def test_escape_during_the_run_returns_to_the_map_and_the_result_is_discarded(self):
        # O relatório atrasado passaria o exercício: se não fosse deitado fora, a sessão era gravada.
        fake = self.block_runner(passed=True)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            self.assertIs(screen.checks_running, True)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertFalse(fake.release.is_set())
            await self.let_it_finish(pilot, fake)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertTrue(self.app.is_running)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
        self.assertIsNone(self.state["session"])
        self.assertEqual(self.state["levels"], {})
        self.assertEqual(self.state["xp"], 0)
        self.assertFalse(self.path.exists())

    async def test_level_can_be_opened_again_after_leaving_during_a_run(self):
        fake = self.block_runner(passed=True)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            await pilot.press("escape")
            await ui.settle(pilot)
            await self.let_it_finish(pilot, fake)
            again = await self.first_question(pilot)
            self.assertIsNot(again, screen)
            self.assertEqual(again.queue, [0, 1])
            self.assertIsNone(again.last_report)
            self.assertIs(again.checks_running, False)

    async def test_f8_during_the_run_skips_and_the_late_result_is_discarded(self):
        fake = self.block_runner(passed=True)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_and_wait_for_the_run(pilot, fake)
            await pilot.press("f8")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            self.assertEqual(screen.queue, [1, 0])
            await self.let_it_finish(pilot, fake)
            # O resultado atrasado não desfaz o salto nem mostra a explicação.
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            self.assertEqual(screen.queue, [1, 0])
            self.assertNotIn(ui.CODE_EXPLANATION, ui.screen_text(screen))
            self.assertEqual(
                self.saved()["session"],
                {"level_id": self.level.id, "queue": [1, 0], "missed": [0], "saved_at": FIXED_STAMP},
            )
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(ui.current_exercise(screen).type, "choice")
            self.assertIsNone(screen.last_report)

    async def test_real_run_can_be_awaited_through_the_app_workers(self):
        # Sem substituto: o run_checks verdadeiro corre num worker do Textual.
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f5")
            await pilot.pause()
            await self.app.workers.wait_for_complete()
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.last_report is not None, seconds=10.0))
            self.assertIs(screen.checks_running, False)
            self.assertEqual(screen.last_report.status, "failed")


# =============================================================================
# 5. Uma falha ao gravar não rebenta o jogo (9.1 [v4])
# =============================================================================

SAVE_ERRORS = (OSError("disco cheio"), IsADirectoryError("é uma pasta"), PermissionError("sem permissão"))


def failing_save(error: OSError):
    """Faz `progress.save` (o atributo do módulo) levantar o erro dado."""
    return mock.patch.object(progress, "save", side_effect=error)


class TestSaveState(UICase):
    """`GameApp.save_state` e `save_error`, sem piloto."""

    def setUp(self):
        super().setUp()
        self.build(ui.synthetic_world())

    def test_save_error_starts_as_none(self):
        self.assertIsNone(self.app.save_error)

    def test_save_state_writes_the_file_and_returns_true(self):
        self.assertIs(self.app.save_state(), True)
        self.assertIsNone(self.app.save_error)
        self.assertEqual(self.saved(), self.state)

    def test_save_state_goes_through_progress_save_with_path_and_state(self):
        with mock.patch.object(progress, "save") as fake:
            self.assertIs(self.app.save_state(), True)
        self.assertEqual(fake.call_count, 1)
        given = [*fake.call_args.args, *fake.call_args.kwargs.values()]
        self.assertEqual(given[0], self.path)
        self.assertIs(given[1], self.state)
        self.assertFalse(self.path.exists())

    def test_failed_save_returns_false_and_keeps_a_sentence_with_the_path(self):
        for error in SAVE_ERRORS:
            with self.subTest(error=type(error).__name__):
                self.build(ui.synthetic_world())
                with failing_save(error), mock.patch.object(self.app, "notify") as notify:
                    self.assertIs(self.app.save_state(), False)
                self.assertIsInstance(self.app.save_error, str)
                self.assertIn(str(self.path), self.app.save_error)
                self.assertTrue(notify.called, "a falha não foi mostrada com notify")
                call = notify.call_args
                self.assertEqual(call.kwargs.get("severity"), "error")
                message = call.args[0] if call.args else call.kwargs.get("message")
                self.assertIn(str(self.path), str(message))
        self.assertFalse(self.path.exists())

    def test_next_successful_save_clears_the_error(self):
        with failing_save(OSError("disco cheio")), mock.patch.object(self.app, "notify"):
            self.assertIs(self.app.save_state(), False)
        self.assertIsNotNone(self.app.save_error)
        self.assertIs(self.app.save_state(), True)
        self.assertIsNone(self.app.save_error)
        self.assertEqual(self.saved(), self.state)

    def test_real_failure_when_the_path_became_a_folder(self):
        # Sem substituto: o caminho do estado passou a ser uma pasta (IsADirectoryError).
        self.path.mkdir()
        with mock.patch.object(self.app, "notify"):
            self.assertIs(self.app.save_state(), False)
        self.assertIn(str(self.path), self.app.save_error)
        self.assertTrue(self.path.is_dir())


class TestSaveFailureInALesson(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2), ui.truefalse(3)])
        self.build([self.level, ui.lesson(2)])

    async def test_answer_still_reaches_the_feedback_and_the_next_question(self):
        for error in SAVE_ERRORS:
            with self.subTest(error=type(error).__name__):
                self.fresh([self.level, ui.lesson(2)])
                with failing_save(error):
                    async with self.start() as pilot:
                        screen = await self.first_question(pilot)
                        await ui.answer_current(pilot, screen)
                        self.assertEqual(screen.phase, "feedback")
                        self.assertIn(str(self.path), self.app.save_error)
                        await pilot.press("enter")
                        await ui.settle(pilot)
                        self.assertIs(self.app.screen, screen)
                        self.assertEqual(screen.phase, "question")
                        self.assertEqual(screen.queue, [1, 2])
                        # A resposta conta em memória.
                        self.assertEqual(self.state["session"]["queue"], [1, 2])
                self.assertFalse(self.path.exists())

    async def test_wrong_answer_is_also_kept_in_memory(self):
        with failing_save(OSError("disco cheio")):
            async with self.start() as pilot:
                screen = await self.first_question(pilot)
                await ui.answer_current(pilot, screen, correctly=False)
                self.assertEqual(screen.phase, "feedback")
                self.assertEqual(screen.missed, {0})
                self.assertEqual(self.state["session"]["queue"], [1, 2, 0])
                self.assertEqual(self.state["session"]["missed"], [0])

    async def test_save_state_returns_false_while_saving_fails(self):
        with failing_save(PermissionError("sem permissão")):
            async with self.start() as pilot:
                screen = await self.first_question(pilot)
                await ui.answer_current(pilot, screen)
                self.assertIs(self.app.save_state(), False)
                self.assertIn(str(self.path), self.app.save_error)
                self.assertEqual(screen.phase, "feedback")

    async def test_lesson_can_be_finished_while_saving_fails(self):
        with failing_save(IsADirectoryError("é uma pasta")):
            async with self.start() as pilot:
                screen = await self.first_question(pilot)
                await ui.play(pilot, screen)
                self.assertEqual(screen.phase, "done")
                self.assertEqual(screen.outcome["xp"], 20)
                self.assertTrue(screen.outcome["passed"])
                self.assertIn(str(self.path), self.app.save_error)
                await pilot.press("enter")
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["xp"], 20)
        self.assertTrue(progress.is_passed(self.state, self.level.id))
        self.assertIsNone(self.state["session"])
        self.assertFalse(self.path.exists())

    async def test_later_save_succeeds_and_clears_the_error(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            with failing_save(OSError("disco cheio")):
                await ui.answer_current(pilot, screen)
                await pilot.press("enter")
                await ui.settle(pilot)
            self.assertIsNotNone(self.app.save_error)
            self.assertFalse(self.path.exists())
            # O substituto foi retirado: a gravação seguinte volta a tentar e corre bem.
            await ui.answer_current(pilot, screen)
            self.assertIsNone(self.app.save_error)
            self.assertEqual(self.saved()["session"]["queue"], [2])
            self.assertIs(self.app.save_state(), True)
            self.assertIsNone(self.app.save_error)

    async def test_map_summary_shows_the_error_while_it_is_set(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            with failing_save(OSError("disco cheio")):
                await ui.answer_current(pilot, screen)
                await pilot.press("escape")
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                error = self.app.save_error
                self.assertIsNotNone(error)
                self.assertIn(error, self.app.screen.summary)
                self.assertEqual(ui.widget_text(self.app.screen, "#summary"), self.app.screen.summary)
            # Depois de uma gravação que corre bem, o aviso sai do resumo quando o mapa é redesenhado.
            self.assertIs(self.app.save_state(), True)
            await pilot.press("i")
            await ui.settle(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIsNone(self.app.save_error)
            self.assertNotIn(error, self.app.screen.summary)

    async def test_code_exercise_passes_while_saving_fails(self):
        level = ui.lesson(1, [ui.code(), ui.truefalse(1)])
        with failing_save(OSError("disco cheio")):
            async with self.start([level]) as pilot:
                screen = await self.first_question(pilot)
                await ui.answer_current(pilot, screen)
                self.assertEqual(screen.phase, "feedback")
                self.assertEqual(screen.missed, set())
                self.assertIn(str(self.path), self.app.save_error)


class TestSaveFailureElsewhere(UICase):
    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    async def open_weekly(self, pilot):
        from cyberjogo.ui.app import WeeklyScreen

        await ui.settle(pilot)
        await pilot.press("s")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, WeeklyScreen)
        return self.app.screen

    async def test_weekly_goal_changes_in_memory_while_saving_fails(self):
        for error in SAVE_ERRORS:
            with self.subTest(error=type(error).__name__):
                self.fresh(self.levels)
                with failing_save(error):
                    async with self.start() as pilot:
                        screen = await self.open_weekly(pilot)
                        await pilot.press("plus")
                        await ui.settle(pilot)
                        self.assertIs(self.app.screen, screen)
                        self.assertEqual(self.state["weekly"]["goal"], 7)
                        self.assertIn(str(self.path), self.app.save_error)
                        await pilot.press("minus", "minus")
                        await ui.settle(pilot)
                        self.assertEqual(self.state["weekly"]["goal"], 5)
                        await pilot.press("escape")
                        await ui.settle(pilot)
                        self.assertIsInstance(self.app.screen, MapScreen)
                        self.assertIn("Semana: 0/5", self.app.screen.summary)
                self.assertFalse(self.path.exists())

    async def test_weekly_pause_changes_in_memory_while_saving_fails(self):
        with failing_save(OSError("disco cheio")):
            async with self.start(self.levels) as pilot:
                screen = await self.open_weekly(pilot)
                await pilot.press("p")
                await ui.settle(pilot)
                self.assertIs(self.app.screen, screen)
                self.assertIs(self.state["weekly"]["paused"], True)
                self.assertIn(str(self.path), self.app.save_error)

    async def test_weekly_screen_saves_again_once_saving_works(self):
        async with self.start(self.levels) as pilot:
            await self.open_weekly(pilot)
            with failing_save(OSError("disco cheio")):
                await pilot.press("plus")
                await ui.settle(pilot)
            self.assertIsNotNone(self.app.save_error)
            await pilot.press("plus")
            await ui.settle(pilot)
            self.assertIsNone(self.app.save_error)
            self.assertEqual(self.saved()["weekly"]["goal"], 8)

    async def test_world_boss_delivery_reaches_done_while_saving_fails(self):
        from cyberjogo.ui.app import WorldBossScreen

        boss = ui.world_boss(10)
        for error in SAVE_ERRORS:
            with self.subTest(error=type(error).__name__):
                self.fresh([boss, ui.lesson(1, world=2)])
                with failing_save(error):
                    async with self.start() as pilot:
                        screen = await self.open_highlighted(pilot)
                        self.assertIsInstance(screen, WorldBossScreen)
                        await ui.deliver_world_boss(pilot, screen)
                        self.assertEqual(screen.phase, "done")
                        self.assertEqual(screen.outcome["xp"], 400)
                        self.assertIn(str(self.path), self.app.save_error)
                        await pilot.press("enter")
                        await ui.settle(pilot)
                        self.assertIsInstance(self.app.screen, MapScreen)
                # O estado em memória foi atualizado.
                self.assertEqual(self.state["xp"], 400)
                self.assertIn(boss.id, self.state["world_bosses"])
                self.assertEqual(self.state["active_title"], boss.id)
                self.assertTrue(progress.is_passed(self.state, boss.id))
                self.assertFalse(self.path.exists())

    async def test_start_with_weeks_to_close_opens_the_map_while_saving_fails(self):
        self.state = progress.new_state(datetime(2026, 1, 5, 9, 0, 0))
        with failing_save(OSError("disco cheio")):
            async with self.start(self.levels, now=TWO_WEEKS_LATER) as pilot:
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                self.assertEqual(len(self.state["weekly"]["history"]), 2)
                self.assertIn(str(self.path), self.app.save_error)
                self.assertIn(self.app.save_error, self.app.screen.summary)
        self.assertFalse(self.path.exists())


# =============================================================================
# 6. sync_week e pausa automática (9.1 e 9.2 [v4])
# =============================================================================

def counting_save():
    """Deixa `progress.save` funcionar e conta as chamadas."""
    return mock.patch.object(progress, "save", wraps=progress.save)


class TestSyncWeek(UICase):
    """`GameApp.sync_week`, sem piloto: não precisa de nenhum ecrã."""

    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    def test_fresh_state_with_levels_to_do_changes_nothing(self):
        app = self.build(self.levels)
        with counting_save() as save:
            self.assertIs(app.sync_week(), False)
        self.assertEqual(save.call_count, 0)
        self.assertIs(self.state["weekly"]["idle"], False)
        self.assertEqual(self.state["weekly"]["history"], [])

    def test_everything_done_turns_idle_on_once_and_never_saves(self):
        ui.pass_levels(self.state, self.levels)
        app = self.build(self.levels)
        with counting_save() as save:
            self.assertIs(app.sync_week(), True)
            self.assertIs(self.state["weekly"]["idle"], True)
            self.assertIs(app.sync_week(), False)
        self.assertEqual(save.call_count, 0)
        self.assertFalse(self.path.exists())

    def test_one_level_left_is_not_idle(self):
        ui.pass_levels(self.state, self.levels[:-1])
        app = self.build(self.levels)
        self.assertIs(app.sync_week(), False)
        self.assertIs(self.state["weekly"]["idle"], False)

    def test_new_content_turns_idle_off(self):
        ui.pass_levels(self.state, self.levels)
        self.build(self.levels).sync_week()
        self.assertIs(self.state["weekly"]["idle"], True)
        app = self.build([*self.levels, ui.lesson(1, world=2)])
        self.assertIs(app.sync_week(), True)
        self.assertIs(self.state["weekly"]["idle"], False)

    def test_closing_a_week_returns_true_even_if_idle_does_not_change(self):
        self.state = progress.new_state(datetime(2026, 1, 5, 9, 0, 0))
        app = self.build(self.levels, now=TWO_WEEKS_LATER)
        self.assertIs(app.sync_week(), True)
        self.assertEqual([entry["week"] for entry in self.state["weekly"]["history"]],
                         ["2026-01-05", "2026-01-12"])
        self.assertIs(self.state["weekly"]["idle"], False)
        self.assertIs(app.sync_week(), False)

    def test_no_levels_at_all_is_not_idle(self):
        # progress.all_done de uma lista vazia é False.
        app = self.build([])
        self.assertIs(app.sync_week(), False)
        self.assertIs(self.state["weekly"]["idle"], False)


class TestAutomaticPause(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    async def weekly_text(self, pilot) -> str:
        from cyberjogo.ui.app import WeeklyScreen

        await ui.settle(pilot)
        await pilot.press("s")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, WeeklyScreen)
        return self.app.screen.text

    async def test_start_with_every_level_passed_sets_idle_and_saves_once(self):
        ui.pass_levels(self.state, self.levels)
        self.assertIs(self.state["weekly"]["idle"], False)
        with counting_save() as save:
            async with self.start(self.levels) as pilot:
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                self.assertIs(self.state["weekly"]["idle"], True)
                self.assertEqual(save.call_count, 1)
                self.assertIs(self.saved()["weekly"]["idle"], True)
                self.assertEqual(self.saved(), self.state)

    async def test_start_with_idle_already_on_saves_nothing(self):
        ui.pass_levels(self.state, self.levels)
        self.build(self.levels).sync_week()
        with counting_save() as save:
            async with self.start(self.levels) as pilot:
                await ui.settle(pilot)
                self.assertIs(self.state["weekly"]["idle"], True)
                self.assertEqual(save.call_count, 0)
        self.assertFalse(self.path.exists())

    async def test_start_with_a_fresh_state_saves_nothing(self):
        with counting_save() as save:
            async with self.start(self.levels) as pilot:
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                self.assertIs(self.state["weekly"]["idle"], False)
                self.assertEqual(save.call_count, 0)
        self.assertFalse(self.path.exists())

    async def test_map_summary_says_automatic_pause(self):
        ui.pass_levels(self.state, self.levels)
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            self.assertIn("Pausa automática", self.app.screen.summary)

    async def test_weekly_screen_says_automatic_pause(self):
        ui.pass_levels(self.state, self.levels)
        async with self.start(self.levels) as pilot:
            self.assertIn("Pausa automática", await self.weekly_text(pilot))

    async def test_finishing_the_last_level_sets_idle_before_the_final_save(self):
        level = ui.lesson(1)
        async with self.start([level]) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            self.assertIs(self.state["weekly"]["idle"], True)
            saved = self.saved()
            self.assertIs(saved["weekly"]["idle"], True)
            self.assertEqual(saved, self.state)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIn("Pausa automática", self.app.screen.summary)

    async def test_finishing_a_level_that_is_not_the_last_leaves_idle_off(self):
        async with self.start([ui.lesson(1), ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertIs(self.state["weekly"]["idle"], False)
            self.assertIs(self.saved()["weekly"]["idle"], False)

    async def test_failing_the_last_level_leaves_idle_off(self):
        async with self.start([ui.lesson(1)]) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=1)
            self.assertFalse(screen.outcome["passed"])
            self.assertIs(self.state["weekly"]["idle"], False)

    async def test_delivering_the_last_world_boss_sets_idle_before_saving(self):
        before, boss = ui.lesson(9), ui.world_boss(10)
        ui.pass_lessons(self.state, [before])
        async with self.start([before, boss]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.level.id, boss.id)
            await ui.deliver_world_boss(pilot, screen)
            self.assertIs(self.state["weekly"]["idle"], True)
            self.assertIs(self.saved()["weekly"]["idle"], True)
            self.assertEqual(self.saved(), self.state)

    async def test_idle_weeks_close_as_paused_and_keep_the_streak(self):
        # Tudo concluído na semana de 2025-12-29, com 3 semanas seguidas; o jogo só volta a abrir
        # três semanas depois: as semanas sem nada por concluir fecham como "paused".
        self.state = progress.new_state(LAST_WEEK)
        ui.pass_levels(self.state, self.levels, now=LAST_WEEK)
        self.state["weekly"].update({"goal": 21, "streak": 3})
        async with self.start(self.levels, now=LAST_WEEK) as pilot:
            await ui.settle(pilot)
            self.assertIs(self.state["weekly"]["idle"], True)
        async with self.start(self.levels, now=TWO_WEEKS_LATER) as pilot:
            await ui.settle(pilot)
            history = self.state["weekly"]["history"]
            self.assertEqual([entry["week"] for entry in history], ["2025-12-29", "2026-01-05", "2026-01-12"])
            # A primeira semana teve a entrega do boss de mundo: cumprida, 3 + 1 semanas seguidas.
            self.assertEqual([entry["status"] for entry in history], ["met", "paused", "paused"])
            self.assertEqual(self.state["weekly"]["streak"], 4)
            self.assertEqual(self.state["weekly"]["repair"], False)
            self.assertNotIn("falh", self.app.screen.summary.casefold())


# =============================================================================
# 7. Textos do ritmo semanal (9.2 e 9.3 [v4])
# =============================================================================

class TestWeeklyWording(UICase):
    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    def add_history(self, *statuses: str) -> None:
        """Semanas fechadas antes da semana aberta (2026-01-05), da mais antiga para a mais recente."""
        weeks = ["2025-12-08", "2025-12-15", "2025-12-22", "2025-12-29"][-len(statuses):]
        self.state["weekly"]["history"] = [
            {"week": week, "levels_done": 2, "goal": 6, "status": status} for week, status in zip(weeks, statuses)
        ]

    async def texts(self) -> tuple:
        """(texto do ecrã semanal, resumo do mapa) com o estado atual."""
        from cyberjogo.ui.app import WeeklyScreen

        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            summary = self.app.screen.summary
            await pilot.press("s")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, WeeklyScreen)
            return self.app.screen.text, summary

    async def test_missed_week_in_the_history_is_called_nao_cumprida(self):
        self.add_history("met", "missed")
        text, _ = await self.texts()
        self.assertIn("não cumprida", text)

    async def test_missed_week_is_never_called_falhada(self):
        self.add_history("missed", "missed", "frozen", "missed")
        self.state["weekly"].update({"repair": True, "streak": 3})
        text, summary = await self.texts()
        self.assertIn("não cumprida", text)
        self.assertNotIn("falh", text.casefold())
        self.assertNotIn("falh", summary.casefold())

    async def test_no_falh_in_any_state_of_the_week(self):
        states = {
            "nova": {},
            "reparação com semanas seguidas": {"repair": True, "streak": 4},
            "reparação sem semanas seguidas": {"repair": True, "streak": 0},
            "pausa": {"paused": True, "pause_mark": True},
            "pausa automática": {},                 # tudo concluído: o arranque liga `idle`
            "boss de mundo": {"boss_week": True, "levels": ["s01-n010"]},
            "sem congelamentos": {"freezes": 0, "streak": 7},
        }
        for name, changes in states.items():
            with self.subTest(state=name):
                self.fresh(self.levels)
                if name == "pausa automática":
                    ui.pass_levels(self.state, self.levels)
                self.add_history("repaired", "paused", "frozen", "missed")
                self.state["weekly"].update(changes)
                text, summary = await self.texts()
                self.assertNotIn("falh", text.casefold())
                self.assertNotIn("falh", summary.casefold())

    async def test_repair_line_exists_with_repair_on_and_a_streak(self):
        self.add_history("missed")
        self.state["weekly"].update({"goal": 17, "repair": True, "streak": 3})
        text, _ = await self.texts()
        lines = ui.lines_starting_with(text, "Reparação")
        self.assertEqual(len(lines), 1, text)
        self.assertTrue(has_number(lines[0], 19), lines[0])

    async def test_no_repair_line_with_repair_on_and_no_streak(self):
        # 8 [v4]: com 0 semanas seguidas não há nada a salvar (repair_target é None).
        self.add_history("missed")
        self.state["weekly"].update({"goal": 17, "repair": True, "streak": 0})
        text, _ = await self.texts()
        self.assertEqual(ui.lines_starting_with(text, "Reparação"), [], text)

    async def test_no_repair_line_with_repair_off(self):
        self.add_history("met")
        self.state["weekly"].update({"goal": 17, "repair": False, "streak": 3})
        text, _ = await self.texts()
        self.assertEqual(ui.lines_starting_with(text, "Reparação"), [], text)

    async def test_boss_week_says_goal_met_because_of_the_world_boss(self):
        # Só a entrega do boss conta nesta semana: 1 de 6, mas o objetivo está cumprido.
        self.state["weekly"].update({"boss_week": True, "levels": ["s01-n010"], "active_weeks": 1})
        text, summary = await self.texts()
        self.assertIn("objetivo cumprido", text)
        self.assertIn("boss de mundo", text)
        self.assertIn("objetivo cumprido", summary)
        self.assertIn("Semana: 1/6", summary)

    async def test_goal_met_by_the_number_of_levels_says_goal_met(self):
        ui.pass_lessons(self.state, self.levels[:2])
        self.state["weekly"]["goal"] = 2
        text, summary = await self.texts()
        self.assertIn("objetivo cumprido", text)
        self.assertIn("objetivo cumprido", summary)
        self.assertIn("Semana: 2/2", summary)

    async def test_goal_met_appears_when_the_goal_is_lowered_to_what_is_done(self):
        # Com 2 de 3 o ecrã ainda não o diz na linha do resumo; baixar o objetivo para 2 cumpre-o.
        from cyberjogo.ui.app import WeeklyScreen

        ui.pass_lessons(self.state, self.levels[:2])
        self.state["weekly"]["goal"] = 3
        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            await pilot.press("s")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, WeeklyScreen)
            before = self.app.screen.text
            await pilot.press("minus")
            await ui.settle(pilot)
            after = self.app.screen.text
            self.assertEqual(self.state["weekly"]["goal"], 2)
            self.assertIn("objetivo cumprido", after)
            self.assertNotEqual(before, after)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIn("objetivo cumprido", self.app.screen.summary)


# =============================================================================
# 8. O boss de mundo e a semana (9.5 [v4])
# =============================================================================

class TestWorldBossAndTheWeek(UICase):
    def setUp(self):
        super().setUp()
        self.boss = ui.world_boss(10)
        self.build([self.boss, ui.lesson(1, world=2)])

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def test_first_delivery_result_shows_the_week_and_goal_met(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertNotIn("Semana: 1/6", ui.screen_text(screen))
            await ui.deliver_world_boss(pilot, screen)
            shown = ui.screen_text(screen)
            self.assertIn("Semana: 1/6", shown)
            self.assertIn("objetivo cumprido", shown)

    async def test_first_delivery_sets_boss_week(self):
        self.assertIs(self.state["weekly"]["boss_week"], False)
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertIs(self.state["weekly"]["boss_week"], False)
            await ui.deliver_world_boss(pilot, screen)
            self.assertIs(self.state["weekly"]["boss_week"], True)
            self.assertTrue(screen.outcome["week_counted"])
            self.assertEqual(self.state["weekly"]["levels"], [self.boss.id])
            self.assertIs(self.saved()["weekly"]["boss_week"], True)

    async def test_map_summary_says_goal_met_after_the_delivery(self):
        async with self.start() as pilot:
            await ui.settle(pilot)
            self.assertIn("Semana: 0/6", self.app.screen.summary)
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIn("Semana: 1/6", self.app.screen.summary)
            self.assertIn("objetivo cumprido", self.app.screen.summary)

    async def test_result_week_follows_the_goal_and_the_levels_already_done(self):
        before = ui.lesson(9)
        ui.pass_lessons(self.state, [before])
        self.state["weekly"]["goal"] = 9
        async with self.start([before, self.boss, ui.lesson(1, world=2)]) as pilot:
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
            shown = ui.screen_text(screen)
            self.assertIn("Semana: 2/9", shown)
            self.assertIn("objetivo cumprido", shown)


# =============================================================================
# 9. Aviso no mapa antes de perder uma sessão a meio (9.2 [v4])
# =============================================================================

class TestMapSessionWarning(UICase):
    """A = lição 1 (concluída, com uma sessão a meio); B = lição 3; entre elas a lição 2."""

    def setUp(self):
        super().setUp()
        self.a = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2), ui.truefalse(3)])
        self.other, self.b = ui.lesson(2), ui.lesson(3)
        self.levels = [self.a, self.other, self.b]
        ui.pass_lessons(self.state, [self.a, self.other])
        progress.save_session(self.state, self.a.id, [1, 2], [0], FIXED_NOW)
        self.session = dict(self.state["session"])
        self.build(self.levels)

    async def map_with_b_highlighted(self, pilot):
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, MapScreen)
        self.assertEqual(ui.highlighted_id(screen), self.b.id)
        return screen

    async def test_pending_level_starts_as_none_without_a_warning(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            self.assertIsNone(screen.pending_level)
            self.assertNotIn("Enter outra vez", screen.summary)

    async def test_first_enter_on_another_lesson_opens_nothing_and_warns(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.pending_level, self.b.id)
            self.assertIn(self.a.title, screen.summary)
            self.assertIn("Enter outra vez", screen.summary)
            self.assertEqual(ui.widget_text(screen, "#summary"), screen.summary)
            self.assertEqual(self.state["session"], self.session)
        self.assertFalse(self.path.exists())

    async def test_second_enter_opens_the_lesson_and_clears_pending_level(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.pending_level, self.b.id)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.b.id)
            self.assertEqual(self.app.screen.phase, "card")
            self.assertIsNone(screen.pending_level)
            # Abrir B não apaga a sessão de A; só responder a uma pergunta de B o faz.
            self.assertEqual(self.state["session"], self.session)

    async def test_warning_is_gone_when_coming_back_from_the_lesson(self):
        async with self.start() as pilot:
            await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIsNone(self.app.screen.pending_level)
            self.assertNotIn("Enter outra vez", self.app.screen.summary)

    async def test_moving_the_highlight_clears_the_warning(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.pending_level, self.b.id)
            await pilot.press("up")
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.other.id)
            self.assertIs(self.app.screen, screen)
            self.assertIsNone(screen.pending_level)
            self.assertNotIn("Enter outra vez", screen.summary)

    async def test_enter_after_moving_the_highlight_warns_again_for_the_new_level(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter", "up")
            await ui.settle(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.pending_level, self.other.id)
            self.assertIn("Enter outra vez", screen.summary)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.other.id)

    async def test_coming_back_to_the_same_level_needs_two_enters_again(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter", "up", "down")
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(screen), self.b.id)
            self.assertIsNone(screen.pending_level)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.pending_level, self.b.id)

    async def test_enter_on_the_level_of_the_session_opens_it_at_once(self):
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await ui.open_level(pilot, self.app, self.a.id)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.a.id)
            self.assertEqual(self.app.screen.phase, "question")
            self.assertEqual(self.app.screen.queue, [1, 2])
            self.assertIsNone(screen.pending_level)

    async def test_enter_on_a_world_boss_opens_it_at_once(self):
        from cyberjogo.ui.app import WorldBossScreen

        boss = ui.world_boss(10)
        async with self.start([self.a, self.other, boss]) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(ui.highlighted_id(screen), boss.id)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, WorldBossScreen)
            self.assertIsNone(screen.pending_level)
            self.assertEqual(self.state["session"], self.session)

    async def test_enter_on_a_zone_boss_warns_first(self):
        boss = ui.zone_boss(5, size=4)
        async with self.start([self.a, self.other, boss]) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(ui.highlighted_id(screen), boss.id)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.pending_level, boss.id)
            self.assertIn(self.a.title, screen.summary)
            self.assertIn("Enter outra vez", screen.summary)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, boss.id)

    async def test_without_a_session_enter_opens_at_once(self):
        progress.clear_session(self.state)
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.b.id)
            self.assertIsNone(screen.pending_level)

    async def test_with_an_unusable_session_enter_opens_at_once(self):
        # Índice fora dos exercícios de A: progress.get_session não a aceita.
        self.state["session"] = {"level_id": self.a.id, "queue": [7], "missed": [], "saved_at": FIXED_STAMP}
        async with self.start() as pilot:
            screen = await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.b.id)
            self.assertIsNone(screen.pending_level)

    async def test_answering_in_the_other_lesson_replaces_the_session(self):
        async with self.start() as pilot:
            await self.map_with_b_highlighted(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            screen = self.app.screen
            await ui.skip_cards(pilot, screen)
            await ui.answer_current(pilot, screen)
            self.assertEqual(self.state["session"]["level_id"], self.b.id)


# =============================================================================
# 10. Cartões, retoma e ordem sem espaços (9.4 [v4])
# =============================================================================

CARDS = (Card("Cartão um", "TEXTO-DO-CARTAO-UM"), Card("Cartão dois", "TEXTO-DO-CARTAO-DOIS"),
         Card("Cartão três", "TEXTO-DO-CARTAO-TRES"))


class TestPreviousCard(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, cards=CARDS)
        self.build([self.level])

    async def press(self, pilot, *keys) -> None:
        await pilot.press(*keys)
        await ui.settle(pilot)

    async def test_card_index_starts_at_zero_and_enter_advances(self):
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual((screen.phase, screen.card_index), ("card", 0))
            self.assertIn("TEXTO-DO-CARTAO-UM", ui.screen_text(screen))
            await self.press(pilot, "enter")
            self.assertEqual((screen.phase, screen.card_index), ("card", 1))
            self.assertIn("TEXTO-DO-CARTAO-DOIS", ui.screen_text(screen))
            await self.press(pilot, "enter")
            self.assertEqual((screen.phase, screen.card_index), ("card", 2))

    async def test_left_goes_back_one_card(self):
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            await self.press(pilot, "enter", "enter")
            self.assertEqual(screen.card_index, 2)
            await self.press(pilot, "left")
            self.assertEqual((screen.phase, screen.card_index), ("card", 1))
            shown = ui.screen_text(screen)
            self.assertIn("TEXTO-DO-CARTAO-DOIS", shown)
            self.assertNotIn("TEXTO-DO-CARTAO-TRES", shown)
            await self.press(pilot, "left")
            self.assertEqual((screen.phase, screen.card_index), ("card", 0))
            self.assertIn("TEXTO-DO-CARTAO-UM", ui.screen_text(screen))

    async def test_left_on_the_first_card_does_nothing(self):
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            await self.press(pilot, "left", "left")
            self.assertIs(self.app.screen, screen)
            self.assertEqual((screen.phase, screen.card_index), ("card", 0))
            self.assertIn("TEXTO-DO-CARTAO-UM", ui.screen_text(screen))
        self.assertFalse(self.path.exists())

    async def test_enter_still_reaches_the_questions_after_going_back(self):
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            await self.press(pilot, "enter", "left", "enter", "enter")
            self.assertEqual((screen.phase, screen.card_index), ("card", 2))
            await self.press(pilot, "enter")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            await ui.play(pilot, screen)
            self.assertEqual(screen.outcome["stars"], 2)


class TestResumeNotice(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2), ui.truefalse(3)])
        self.build([self.level, ui.lesson(2)])

    def where(self, screen) -> str:
        return ui.widget_text(screen, "#where")

    async def test_resumed_lesson_says_so_on_its_first_question(self):
        progress.save_session(self.state, self.level.id, [1, 2], [], FIXED_NOW)
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 2])
            self.assertIn("A retomar", self.where(screen))

    async def test_lesson_resumed_after_escape_says_so(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("escape")
            await ui.settle(pilot)
            resumed = await self.open_highlighted(pilot)
            self.assertIsNot(resumed, screen)
            self.assertEqual(resumed.phase, "question")
            self.assertIn("A retomar", self.where(resumed))

    async def test_lesson_started_from_the_cards_does_not_say_it_is_resuming(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertNotIn("A retomar", self.where(screen))

    async def test_resumed_zone_boss_says_so(self):
        before, boss = ui.lesson(4), ui.zone_boss(5, size=4)
        ui.pass_lessons(self.state, [before])
        progress.save_session(self.state, boss.id, [2, 3, 1], [1], FIXED_NOW)
        async with self.start([before, boss]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.level.id, boss.id)
            self.assertEqual(screen.phase, "question")
            self.assertIn("A retomar", self.where(screen))


class TestOrderWithoutSeparators(CorrectionCase):
    ITEMS = ("ITEM-A", "ITEM-B", "ITEM-C", "ITEM-D")

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.order(self.ITEMS), ui.truefalse(1)])
        self.build([self.level])

    def digits(self, screen, items) -> str:
        """As posições dos itens no ecrã, escritas sem espaços (por exemplo `2431`)."""
        return "".join(str(screen.shown_items.index(item) + 1) for item in items)

    async def type_answer(self, pilot, screen, text: str) -> None:
        screen.query_one("#answer", Input).value = text
        await pilot.press("enter")
        await ui.settle(pilot)

    async def test_right_order_typed_without_spaces_is_accepted(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            text = self.digits(screen, self.ITEMS)
            self.assertEqual(len(text), 4)
            await self.type_answer(pilot, screen, text)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1])

    async def test_wrong_order_typed_without_spaces_is_a_miss(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.type_answer(pilot, screen, self.digits(screen, tuple(reversed(self.ITEMS))))
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})

    async def test_order_with_spaces_is_still_accepted(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.type_answer(pilot, screen, " ".join(self.digits(screen, self.ITEMS)))
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())


# =============================================================================
# 11. Inventário com as ligações de cada cartão (9.3 [v4], LIC-06)
# =============================================================================

class TestInventoryLinks(UICase):
    def setUp(self):
        super().setUp()
        self.levels = [
            ui.lesson(1, links=[Link("ROTULO-1A", "https://example.org/1a"), Link("ROTULO-1B", "https://example.org/1b")]),
            ui.lesson(2, links=[Link("ROTULO-2A", "https://example.org/2a")]),
            ui.lesson(3, links=[Link("ROTULO-3A", "https://example.org/3a")]),
            ui.lesson(4, links=[]),
        ]

    async def inventory_text(self) -> str:
        from cyberjogo.ui.app import InventoryScreen

        async with self.start(self.levels) as pilot:
            await ui.settle(pilot)
            await pilot.press("i")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, InventoryScreen)
            return self.app.screen.text

    async def test_each_owned_card_has_the_labels_and_urls_of_its_level(self):
        ui.pass_lessons(self.state, self.levels[:2])
        text = await self.inventory_text()
        for expected in ("ROTULO-1A", "https://example.org/1a", "ROTULO-1B", "https://example.org/1b",
                         "ROTULO-2A", "https://example.org/2a"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    async def test_links_come_below_their_own_card(self):
        ui.pass_lessons(self.state, self.levels[:2])
        text = await self.inventory_text()
        order = [text.index(piece) for piece in ("CONSULTA-1", "ROTULO-1A", "ROTULO-1B", "CONSULTA-2", "ROTULO-2A")]
        self.assertEqual(order, sorted(order), text)
        self.assertLess(text.index("CONSULTA-1"), text.index("https://example.org/1a"))
        self.assertLess(text.index("https://example.org/1b"), text.index("CONSULTA-2"))
        self.assertLess(text.index("CONSULTA-2"), text.index("https://example.org/2a"))

    async def test_links_of_levels_not_passed_are_not_shown(self):
        ui.pass_lessons(self.state, self.levels[:2])
        text = await self.inventory_text()
        self.assertNotIn("ROTULO-3A", text)
        self.assertNotIn("https://example.org/3a", text)

    async def test_links_follow_the_order_in_which_the_cards_were_earned(self):
        # O inventário guarda os ids pela ordem em que foram ganhos: aqui o nível 2 antes do 1.
        ui.pass_lessons(self.state, [self.levels[1], self.levels[0]])
        text = await self.inventory_text()
        order = [text.index(piece) for piece in ("CONSULTA-2", "ROTULO-2A", "CONSULTA-1", "ROTULO-1A")]
        self.assertEqual(order, sorted(order), text)

    async def test_card_of_a_level_without_links_is_still_shown(self):
        ui.pass_lessons(self.state, self.levels)
        text = await self.inventory_text()
        self.assertIn("CONSULTA-4", text)
        self.assertIn("ROTULO-3A", text)
        self.assertLess(text.index("ROTULO-3A"), text.index("CONSULTA-4"))

    async def test_no_links_when_nothing_was_earned(self):
        text = await self.inventory_text()
        self.assertNotIn("ROTULO-1A", text)
        self.assertNotIn("https://example.org/", text)


# =============================================================================
# 12. Confirmação antes de entregar um boss de mundo sem resposta (9.5 [v4])
# =============================================================================

class TestWorldBossConfirmation(UICase):
    def setUp(self):
        super().setUp()
        self.before, self.boss = ui.lesson(9), ui.world_boss(10)
        ui.pass_lessons(self.state, [self.before])          # 20 XP
        self.build([self.before, self.boss, ui.lesson(1, world=2)])
        self.delivery = self.path.parent / "entregas" / f"{self.boss.id}.md"

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        await ui.settle(pilot)
        await ui.open_level(pilot, self.app, self.boss.id)
        screen = self.app.screen
        self.assertIsInstance(screen, WorldBossScreen)
        self.assertEqual(screen.phase, "open")
        return screen

    async def press_f5(self, pilot) -> None:
        await pilot.press("f5")
        await ui.settle(pilot)

    def assert_nothing_recorded(self) -> None:
        self.assertEqual(self.state["world_bosses"], {})
        self.assertNotIn(self.boss.id, self.state["levels"])
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["inventory"]["titles"], [])
        self.assertIsNone(self.state["active_title"])
        self.assertFalse(self.path.exists())

    def assert_delivered(self, screen) -> None:
        self.assertEqual(screen.phase, "done")
        self.assertEqual(screen.outcome["xp"], 400)
        self.assertEqual(self.state["xp"], 420)
        self.assertEqual(
            self.state["world_bosses"],
            {self.boss.id: {"delivered_at": FIXED_STAMP, "path": str(self.delivery), "grade": "", "note": ""}},
        )
        self.assertEqual(self.saved(), self.state)

    async def test_confirm_pending_starts_as_false(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertIs(screen.confirm_pending, False)
            self.assertNotIn("F5 outra vez", ui.feedback_text(screen))

    async def test_first_f5_with_an_untouched_file_only_asks_for_confirmation(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await self.press_f5(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "open")
            self.assertIs(screen.confirm_pending, True)
            self.assertIn("F5 outra vez", ui.feedback_text(screen))
            self.assertIsNone(screen.outcome)
            self.assert_nothing_recorded()

    async def test_second_f5_with_an_untouched_file_delivers(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await self.press_f5(pilot)
            self.assertEqual(screen.phase, "open")
            await self.press_f5(pilot)
            self.assert_delivered(screen)

    async def test_escape_after_the_first_f5_records_nothing(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await self.press_f5(pilot)
            self.assertIs(screen.confirm_pending, True)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assert_nothing_recorded()

    async def test_reopening_after_escape_asks_for_confirmation_again(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await self.press_f5(pilot)
            await pilot.press("escape")
            again = await self.open_boss(pilot)
            self.assertIsNot(again, screen)
            self.assertIs(again.confirm_pending, False)
            await self.press_f5(pilot)
            self.assertEqual(again.phase, "open")
            self.assertIs(again.confirm_pending, True)
            self.assert_nothing_recorded()

    async def test_changed_file_is_delivered_by_the_first_f5(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            template = self.delivery.read_text(encoding="utf-8")
            self.delivery.write_text(template + "\nO meu computador tem 16 GiB de RAM.\n", encoding="utf-8")
            await self.press_f5(pilot)
            self.assertIs(screen.confirm_pending, False)
            self.assert_delivered(screen)

    async def test_file_written_before_opening_is_delivered_by_the_first_f5(self):
        self.delivery.parent.mkdir(parents=True)
        self.delivery.write_text("O MEU TRABALHO\n", encoding="utf-8")
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await self.press_f5(pilot)
            self.assert_delivered(screen)
        self.assertEqual(self.delivery.read_text(encoding="utf-8"), "O MEU TRABALHO\n")

    async def test_file_that_differs_only_in_outer_blank_space_counts_as_untouched(self):
        # A comparação com delivery.delivery_text(level) é feita com .strip() dos dois lados.
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            template = self.delivery.read_text(encoding="utf-8")
            self.delivery.write_text("\n\n" + template.strip() + "\n\n   \n", encoding="utf-8")
            await self.press_f5(pilot)
            self.assertEqual(screen.phase, "open")
            self.assertIs(screen.confirm_pending, True)
            self.assert_nothing_recorded()

    async def test_missing_file_behaves_like_an_untouched_one(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.delivery.unlink()
            await self.press_f5(pilot)
            self.assertEqual(screen.phase, "open")
            self.assertIs(screen.confirm_pending, True)
            self.assertIn("F5 outra vez", ui.feedback_text(screen))
            self.assert_nothing_recorded()
            await self.press_f5(pilot)
            self.assert_delivered(screen)

    async def test_grade_and_note_are_hidden_before_the_delivery(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertFalse(screen.query_one("#grade", Input).display)
            self.assertFalse(screen.query_one("#note", Input).display)
            await self.press_f5(pilot)                       # só pede confirmação
            self.assertFalse(screen.query_one("#grade", Input).display)
            self.assertFalse(screen.query_one("#note", Input).display)

    async def test_grade_and_note_are_shown_when_reopened_after_the_delivery(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
            await pilot.press("enter")
            again = await self.open_boss(pilot)
            self.assertTrue(again.query_one("#grade", Input).display)
            self.assertTrue(again.query_one("#note", Input).display)

    async def test_first_delivery_records_an_empty_grade_and_note(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("", ""))

    async def test_saving_the_grade_of_a_delivered_boss_needs_no_confirmation(self):
        # A confirmação é só para um boss ainda não entregue, mesmo com o ficheiro por alterar.
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
            await pilot.press("enter")
            again = await self.open_boss(pilot)
            await ui.save_grade(pilot, again, grade="17", note="Bom inventário.")
            self.assertEqual(again.phase, "done")
            self.assertEqual(again.outcome["xp"], 0)
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("17", "Bom inventário."))
        self.assertEqual(self.state["xp"], 420)


class TestWorldBossConfirmationSmall(TestWorldBossConfirmation):
    """A mesma confirmação num terminal de 80x24."""

    size = SMALL


# =============================================================================
# Segunda ronda de correções (especificação v5, bloco normativo do início)
# =============================================================================

GOES_BACK = "volta"
GONE_FOR_GOOD = "não volta"
IS_EVEN_BODY = "n % 2 == 0"       # o miolo da solução sintética de is_even: nunca pode aparecer


async def press(pilot, *keys) -> None:
    await pilot.press(*keys)
    await ui.settle(pilot)


# --- 9.4 [v5]: saltar pela segunda vez --------------------------------------------------

class SecondSkipTests:
    """Os mesmos casos para cada exercício prático (`code`, missão com `patterns`, missão com `confirm`).

    As subclasses dizem qual é o exercício (`practical`) e que textos nunca podem
    aparecer num salto (`hidden`: a explicação e, onde existe, a solução).
    """

    hidden = ()

    def practical(self) -> Exercise:
        raise NotImplementedError

    def two(self):
        """Lição de 2: o exercício prático e uma escolha múltipla."""
        return ui.lesson(1, [self.practical(), ui.choice()])

    async def skip_once_and_come_back(self, pilot):
        """Salta o exercício prático, acerta a escolha múltipla e fica outra vez no prático."""
        screen = await self.first_question(pilot)
        await press(pilot, "f8")
        self.assertEqual(screen.phase, "feedback")
        await press(pilot, "enter")
        await ui.answer_current(pilot, screen)
        await press(pilot, "enter")
        self.assertEqual(screen.phase, "question")
        self.assertEqual(screen.queue, [0])
        self.assertEqual(screen.missed, {0})
        return screen

    async def to_the_result(self, pilot, screen) -> None:
        await press(pilot, "enter")
        self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "done", seconds=5.0),
                        f"a fila ficou vazia e o nível não terminou: fase {screen.phase}, fila {screen.queue}")

    async def test_first_skip_marks_as_missed_goes_to_the_end_and_says_it_comes_back(self):
        level = self.two()
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.queue, [1, 0])
            self.assertEqual(screen.missed, {0})
            self.assertIn(GOES_BACK, ui.feedback_text(screen))
            self.assertEqual(
                self.saved()["session"],
                {"level_id": level.id, "queue": [1, 0], "missed": [0], "saved_at": FIXED_STAMP},
            )

    async def test_second_skip_takes_the_exercise_out_of_the_queue_for_good(self):
        async with self.start([self.two(), ui.lesson(2)]) as pilot:
            screen = await self.skip_once_and_come_back(pilot)
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertNotIn(0, screen.queue)
            self.assertEqual(screen.queue, [])
            self.assertEqual(screen.missed, {0})
            self.assertIn(GONE_FOR_GOOD, ui.feedback_text(screen))

    async def test_second_skip_does_not_repeat_the_text_of_the_first(self):
        async with self.start([self.two(), ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8")
            first = ui.feedback_text(screen)
            await press(pilot, "enter")
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter", "f8")
            second = ui.feedback_text(screen)
            self.assertIn(GOES_BACK, first)
            self.assertIn(GONE_FOR_GOOD, second)
            self.assertNotEqual(first, second)

    async def test_second_skip_saves_the_session_without_the_exercise(self):
        # Fila de 3: prático, escolha (errada uma vez), verdadeiro/falso.
        level = ui.lesson(1, [self.practical(), ui.choice(), ui.truefalse(1)])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8", "enter")                              # fila 1, 2, 0
            await ui.answer_current(pilot, screen, correctly=False)        # fila 2, 0, 1
            await press(pilot, "enter")
            await ui.answer_current(pilot, screen)                         # fila 0, 1
            await press(pilot, "enter")
            self.assertEqual(screen.queue, [0, 1])
            await press(pilot, "f8")                                       # segundo salto
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.queue, [1])
            self.assertEqual(screen.missed, {0, 1})
            self.assertEqual(
                self.saved()["session"],
                {"level_id": level.id, "queue": [1], "missed": [0, 1], "saved_at": FIXED_STAMP},
            )
            # O nível continua com o que resta da fila.
            await press(pilot, "enter")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(ui.current_exercise(screen).type, "choice")

    async def test_cod05_neither_skip_shows_the_explanation_or_the_solution(self):
        async with self.start([self.two(), ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8")
            first = ui.screen_text(screen)
            await press(pilot, "enter")
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter", "f8")
            self.assertEqual(screen.phase, "feedback")
            second = ui.screen_text(screen)
            for text in self.hidden:
                with self.subTest(text=text):
                    self.assertNotIn(text, first)
                    self.assertNotIn(text, second)

    async def test_empty_queue_ends_the_level_and_one_of_two_does_not_pass(self):
        # 1 de 2 à primeira: 50 %, abaixo dos 70 %.
        level = self.two()
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.skip_once_and_come_back(pilot)
            await press(pilot, "f8")
            self.assertIsNone(screen.outcome)
            await self.to_the_result(pilot, screen)
            self.assertFalse(screen.outcome["passed"])
            self.assertEqual(screen.outcome["stars"], 0)
            self.assertEqual(screen.outcome["xp"], 0)
            self.assertIn("70%", ui.screen_text(screen))
            await press(pilot, "enter")
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["levels"][level.id]["best_score"], 0.5)
        self.assertEqual(self.state["levels"][level.id]["attempts"], 1)
        self.assertFalse(progress.is_passed(self.state, level.id))
        self.assertIsNone(self.state["session"])
        self.assertEqual(self.saved(), self.state)

    async def test_lesson_of_seven_with_only_the_skipped_exercise_missed_passes(self):
        # 6 de 7 à primeira: 85,7 %. Passa com 1 estrela (menos de 90 %).
        level = ui.lesson(1, [self.practical()] + [ui.truefalse(n) for n in range(1, 7)])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8", "enter")
            for _ in range(6):
                await ui.answer_current(pilot, screen)
                await press(pilot, "enter")
            self.assertEqual(screen.queue, [0])
            self.assertEqual(screen.phase, "question")
            await press(pilot, "f8")
            self.assertEqual(screen.queue, [])
            await self.to_the_result(pilot, screen)
            self.assertEqual(screen.missed, {0})
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["stars"], 1)
            self.assertEqual(screen.outcome["xp"], 10)
        self.assertEqual(self.state["levels"][level.id]["best_score"], 0.8571)
        self.assertTrue(progress.is_passed(self.state, level.id))
        self.assertIsNone(self.state["session"])

    async def test_skipped_exercise_can_still_be_solved_when_it_comes_back(self):
        # LIC-04: o exercício saltado volta a aparecer uma vez, e pode ser resolvido.
        level = self.two()
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.skip_once_and_come_back(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.queue, [])
            self.assertEqual(screen.missed, {0})
            self.assertNotIn(GONE_FOR_GOOD, ui.feedback_text(screen))

    async def test_resumed_session_with_the_exercise_already_missed_removes_it_at_the_first_f8(self):
        level = ui.lesson(1, [self.practical(), ui.choice(), ui.truefalse(1)])
        progress.save_session(self.state, level.id, [0, 2], [0], FIXED_NOW)
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 2])
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.queue, [2])
            self.assertEqual(screen.missed, {0})
            self.assertIn(GONE_FOR_GOOD, ui.feedback_text(screen))
            self.assertEqual(self.saved()["session"]["queue"], [2])
            self.assertEqual(self.saved()["session"]["missed"], [0])

    async def test_resumed_session_with_only_another_exercise_missed_treats_f8_as_a_first_skip(self):
        level = ui.lesson(1, [self.practical(), ui.choice(), ui.truefalse(1)])
        progress.save_session(self.state, level.id, [0, 1], [1], FIXED_NOW)
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.queue, [0, 1])
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.queue, [1, 0])
            self.assertEqual(screen.missed, {0, 1})
            self.assertIn(GOES_BACK, ui.feedback_text(screen))

    async def test_resumed_session_whose_only_exercise_is_skipped_again_ends_the_level(self):
        level = self.two()
        progress.save_session(self.state, level.id, [0], [0], FIXED_NOW)
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.queue, [0])
            await press(pilot, "f8")
            self.assertEqual(screen.queue, [])
            await self.to_the_result(pilot, screen)
            self.assertFalse(screen.outcome["passed"])
        self.assertEqual(self.state["levels"][level.id]["best_score"], 0.5)


class TestSecondSkipCode(SecondSkipTests, CorrectionCase):
    hidden = (ui.CODE_EXPLANATION, IS_EVEN_BODY)

    def practical(self) -> Exercise:
        return ui.code()


class TestSecondSkipCodeSmall(TestSecondSkipCode):
    size = SMALL


class TestSecondSkipMissionWithPatterns(SecondSkipTests, CorrectionCase):
    hidden = (ui.MISSION_EXPLANATION, ui.MISSION_PASTE)

    def practical(self) -> Exercise:
        return ui.mission_patterns()


class TestSecondSkipMissionWithConfirm(SecondSkipTests, CorrectionCase):
    hidden = (ui.MISSION_EXPLANATION,)

    def practical(self) -> Exercise:
        return ui.mission_confirm()


class TestSecondSkipSeveralExercises(CorrectionCase):
    """Dois exercícios práticos saltados na mesma lição, e a regra dos 70% no limite."""

    async def test_two_skipped_code_exercises_leave_the_queue_one_at_a_time(self):
        level = ui.lesson(1, [ui.code(), ui.second_code(), ui.choice()])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f8", "enter")                  # fila 1, 2, 0
            await press(pilot, "f8", "enter")                  # fila 2, 0, 1
            self.assertEqual(screen.queue, [2, 0, 1])
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter")
            self.assertEqual(screen.queue, [0, 1])
            await press(pilot, "f8")                           # segundo salto do primeiro
            self.assertEqual(screen.queue, [1])
            self.assertIn(GONE_FOR_GOOD, ui.feedback_text(screen))
            await press(pilot, "enter")
            # O outro exercício saltado ainda volta, com o seu próprio ficheiro.
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.code_path, self.path.parent / "trabalho" / level.id / "ex02_is_odd.py")
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)
            await press(pilot, "f8")                           # segundo salto do segundo
            self.assertEqual(screen.queue, [])
            self.assertEqual(screen.missed, {0, 1})
            await press(pilot, "enter")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "done", seconds=5.0))
            self.assertFalse(screen.outcome["passed"])         # 1 de 3
        self.assertEqual(self.state["levels"][level.id]["best_score"], 0.3333)

    async def test_lesson_of_ten_with_three_given_up_is_exactly_70_percent_and_passes(self):
        practical = [ui.code(), ui.mission_patterns(), ui.mission_confirm()]
        level = ui.lesson(1, practical + [ui.truefalse(n) for n in range(1, 8)])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            for _ in range(3):
                await press(pilot, "f8", "enter")
            for _ in range(7):
                await ui.answer_current(pilot, screen)
                await press(pilot, "enter")
            self.assertEqual(screen.queue, [0, 1, 2])
            for expected in ([1, 2], [2], []):
                await press(pilot, "f8")
                self.assertEqual(screen.queue, expected)
                await press(pilot, "enter")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "done", seconds=5.0))
            self.assertEqual(screen.missed, {0, 1, 2})
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["stars"], 1)
        self.assertEqual(self.state["levels"][level.id]["best_score"], 0.7)

    async def test_wrong_choice_answer_keeps_coming_back_until_it_is_right(self):
        # v5: os tipos da fase 1 não mudam; só `code` e `mission` podem ser dados por falhados.
        level = ui.lesson(1, [ui.choice(), ui.truefalse(1)])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await press(pilot, "enter")
            self.assertEqual(screen.queue, [1, 0])
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter")
            for attempt in (2, 3, 4):
                with self.subTest(attempt=attempt):
                    self.assertEqual(screen.queue, [0])
                    await ui.answer_current(pilot, screen, correctly=False)
                    self.assertEqual(screen.queue, [0])
                    self.assertNotIn(GONE_FOR_GOOD, ui.feedback_text(screen))
                    await press(pilot, "enter")
                    self.assertEqual(screen.phase, "question")
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter")
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.missed, {0})

    async def test_f8_on_a_choice_question_that_came_back_still_does_nothing(self):
        level = ui.lesson(1, [ui.choice(), ui.truefalse(1)])
        async with self.start([level, ui.lesson(2)]) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await press(pilot, "enter")
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter")
            self.assertEqual(screen.queue, [0])
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0])


class TestSecondSkipOnAZoneBoss(CorrectionCase):
    """v5: a regra do segundo salto vale também para os bosses de zona."""

    def boss_after_lesson(self, exercises):
        before, boss = ui.lesson(4), ui.zone_boss(5, exercises=exercises)
        ui.pass_lessons(self.state, [before])                  # 20 XP
        self.build([before, boss, ui.lesson(6)])
        return boss

    async def give_up(self, pilot, screen, practical: int, others: int) -> None:
        """Salta os `practical` primeiros exercícios, acerta os outros e salta-os outra vez."""
        for _ in range(practical):
            await press(pilot, "f8", "enter")
        for _ in range(others):
            await ui.answer_current(pilot, screen)
            await press(pilot, "enter")
        self.assertEqual(screen.queue, list(range(practical)))
        for left in range(practical - 1, -1, -1):
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(len(screen.queue), left)
            self.assertIn(GONE_FOR_GOOD, ui.feedback_text(screen))
            await press(pilot, "enter")
        self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "done", seconds=5.0),
                        f"o boss não terminou: fase {screen.phase}, fila {screen.queue}")

    async def test_boss_of_ten_with_one_exercise_given_up_passes_at_the_first_attempt(self):
        boss = self.boss_after_lesson([ui.code()] + [ui.truefalse(n) for n in range(1, 10)])
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(screen.level.id, boss.id)
            await self.give_up(pilot, screen, practical=1, others=9)
            self.assertEqual(screen.missed, {0})
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 80)
            self.assertIn("FLAG{sintetica_5}", ui.screen_text(screen))
        self.assertEqual(self.state["levels"][boss.id]["best_score"], 0.9)
        self.assertTrue(progress.is_passed(self.state, boss.id))
        self.assertEqual(self.state["xp"], 100)

    async def test_boss_with_three_of_ten_given_up_is_exactly_70_percent_and_passes(self):
        practical = [ui.code(), ui.mission_patterns(), ui.mission_confirm()]
        boss = self.boss_after_lesson(practical + [ui.truefalse(n) for n in range(1, 8)])
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.give_up(pilot, screen, practical=3, others=7)
            self.assertEqual(screen.missed, {0, 1, 2})
            self.assertTrue(screen.outcome["passed"])
        self.assertEqual(self.state["levels"][boss.id]["best_score"], 0.7)
        self.assertEqual(self.state["inventory"]["flags"], [boss.id])

    async def test_boss_with_two_of_four_given_up_does_not_pass(self):
        boss = self.boss_after_lesson([ui.code(), ui.mission_confirm(), ui.truefalse(1), ui.truefalse(2)])
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.give_up(pilot, screen, practical=2, others=2)
            self.assertFalse(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 0)
            self.assertIn("70%", ui.screen_text(screen))
            self.assertNotIn("FLAG{sintetica_5}", ui.screen_text(screen))
        entry = self.state["levels"][boss.id]
        self.assertEqual((entry["best_score"], entry["attempts"], entry["first_passed_at"]), (0.5, 1, None))
        self.assertEqual(self.state["inventory"]["flags"], [])
        self.assertIsNone(self.state["session"])
        self.assertEqual(self.state["xp"], 20)

    async def test_resumed_boss_with_the_exercise_already_missed_removes_it_at_the_first_f8(self):
        boss = self.boss_after_lesson([ui.code(), ui.truefalse(1), ui.truefalse(2)])
        progress.save_session(self.state, boss.id, [0, 2], [0], FIXED_NOW)
        async with self.start() as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.level.id, boss.id)
            self.assertEqual(screen.queue, [0, 2])
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.queue, [2])
            self.assertIn(GONE_FOR_GOOD, ui.feedback_text(screen))
            self.assertNotIn(ui.CODE_EXPLANATION, ui.screen_text(screen))


# --- 9.4 [v5]: a caixa #paste -----------------------------------------------------------

class TestPasteBox(CorrectionCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    def paste(self, screen) -> TextArea:
        return screen.query_one("#paste", TextArea)

    async def test_paste_wraps_long_lines(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertIs(self.paste(screen).soft_wrap, True)

    async def test_very_long_pasted_line_shows_no_horizontal_scrollbar(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "inet 192.168.1.23/24 " * 20)
            await ui.settle(pilot)
            self.assertIs(self.paste(screen).show_horizontal_scrollbar, False)

    async def test_failed_validation_points_to_f2_while_there_are_hints_left(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(screen.hints_shown, 0)
            self.assertNotIn("F2", ui.feedback_text(screen))
            await self.fail_validation(pilot, screen)
            feedback = ui.feedback_text(screen)
            self.assertTrue(feedback.startswith(NOT_THIS), feedback)
            self.assertIn("F2", feedback)
            self.assertEqual(screen.missed, set())

    async def test_failed_validation_still_points_to_f2_after_one_of_two_hints(self):
        mission = Exercise("mission", "Corre o comando hostname e cola o resultado.", ui.MISSION_EXPLANATION,
                           hints=("PISTA-A", "PISTA-B"), target=ui.MISSION_TARGET, patterns=(r"^host-\d+$",))
        async with self.start([ui.lesson(1, [mission, ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            await press(pilot, "f2")
            self.assertEqual(screen.hints_shown, 1)
            await self.fail_validation(pilot, screen)
            self.assertTrue(ui.feedback_text(screen).startswith(NOT_THIS), ui.feedback_text(screen))
            self.assertIn("F2", ui.feedback_text(screen))


class TestPasteBoxSmall(TestPasteBox):
    """A 80x24, onde a barra horizontal tapava a única linha de texto da caixa."""

    size = SMALL

    async def test_84_column_line_shows_no_horizontal_scrollbar(self):
        self.assertEqual(len(ui.WIDE_PASTE_LINE), 84)
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, ui.WIDE_PASTE_LINE)
            await ui.settle(pilot)
            self.assertIs(self.paste(screen).show_horizontal_scrollbar, False)
            self.assertEqual(self.paste(screen).text, ui.WIDE_PASTE_LINE)

    async def test_84_column_line_still_has_no_scrollbar_after_a_failed_validation(self):
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen, ui.WIDE_PASTE_LINE)
            await ui.settle(pilot)
            self.assertIs(self.paste(screen).show_horizontal_scrollbar, False)

    async def test_short_statement_leaves_two_lines_of_text_in_the_box(self):
        mission = ui.mission_patterns(prompt=ui.THREE_LINE_PROMPT)
        async with self.start([ui.lesson(1, [mission, ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            await ui.settle(pilot)
            self.assertGreaterEqual(self.paste(screen).size.height, 2)
            self.assertEqual(ui.scroll_area(screen).max_scroll_y, 0)
            self.assertNotIn("PgDn", ui.hint_text(screen))
            self.assert_target_on_screen(screen, ui.MISSION_TARGET)

    async def test_two_lines_of_text_remain_with_the_wide_line_pasted(self):
        mission = ui.mission_patterns(prompt=ui.THREE_LINE_PROMPT)
        async with self.start([ui.lesson(1, [mission, ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, ui.WIDE_PASTE_LINE)
            await ui.settle(pilot)
            self.assertGreaterEqual(self.paste(screen).size.height, 2)
            self.assertIs(self.paste(screen).show_horizontal_scrollbar, False)


# --- 9.4 [v5]: #feedback vazio não ocupa espaço -----------------------------------------

class TestEmptyFeedbackTakesNoSpace(CorrectionCase):
    def feedback(self, screen) -> Static:
        return screen.query_one("#feedback", Static)

    def assert_hidden_and_empty(self, screen) -> None:
        self.assertEqual(ui.feedback_text(screen).strip(), "")
        self.assertIs(self.feedback(screen).display, False)

    def assert_shown_with_text(self, screen) -> None:
        self.assertNotEqual(ui.feedback_text(screen).strip(), "")
        self.assertIs(self.feedback(screen).display, True)

    def assert_display_follows_the_text(self, screen) -> None:
        self.assertEqual(self.feedback(screen).display, ui.feedback_text(screen).strip() != "")

    async def test_feedback_is_not_displayed_on_any_card(self):
        cards = [Card("Cartão um", "Texto um"), Card("Cartão dois", "Texto dois")]
        async with self.start([ui.lesson(1, [ui.choice()], cards=cards)]) as pilot:
            screen = await self.open_highlighted(pilot)
            for index in range(2):
                with self.subTest(card=index):
                    self.assertEqual(screen.phase, "card")
                    self.assert_hidden_and_empty(screen)
                    await press(pilot, "enter")

    async def test_feedback_is_not_displayed_on_a_fresh_choice_question(self):
        async with self.start([ui.lesson(1, [ui.choice(), ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            self.assert_hidden_and_empty(screen)

    async def test_feedback_is_not_displayed_on_a_fresh_mission(self):
        async with self.start([ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            self.assert_hidden_and_empty(screen)

    async def test_feedback_is_displayed_after_a_wrong_paste(self):
        async with self.start([ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            await self.fail_validation(pilot, screen)
            self.assert_shown_with_text(screen)
            self.assertTrue(ui.is_on_screen(screen, self.feedback(screen)))

    async def test_feedback_is_displayed_with_the_report_of_a_failing_run(self):
        async with self.start([ui.lesson(1, [ui.code(), ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            self.assert_display_follows_the_text(screen)
            screen.code_path.write_text(ui.ALWAYS_TRUE, encoding="utf-8")
            self.assertTrue(await ui.run_code(pilot, screen), "f5 não produziu nenhum relatório")
            self.assertEqual(screen.phase, "question")
            self.assert_shown_with_text(screen)

    async def test_feedback_is_displayed_in_every_feedback_phase_and_hidden_again_on_the_next_choice(self):
        exercises = [ui.choice(), ui.short(), ui.order(), ui.code(), ui.mission_patterns(),
                     ui.mission_confirm(), ui.truefalse(1), ui.choice()]
        async with self.start([ui.lesson(1, exercises)]) as pilot:
            screen = await self.first_question(pilot)
            for index, exercise in enumerate(exercises):
                with self.subTest(index=index, type=exercise.type):
                    self.assertEqual(screen.phase, "question")
                    if exercise.type in ("choice", "truefalse"):
                        self.assert_hidden_and_empty(screen)
                    else:
                        self.assert_display_follows_the_text(screen)
                    await ui.answer_current(pilot, screen)
                    self.assert_shown_with_text(screen)
                    await press(pilot, "enter")
            self.assertEqual(screen.phase, "done")

    async def test_feedback_is_displayed_after_a_wrong_answer_and_after_a_skip(self):
        async with self.start([ui.lesson(1, [ui.choice(), ui.code(), ui.truefalse(1)])]) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assert_shown_with_text(screen)
            await press(pilot, "enter")
            await press(pilot, "f8")
            self.assertEqual(screen.phase, "feedback")
            self.assert_shown_with_text(screen)
            await press(pilot, "enter")
            self.assertEqual(ui.current_exercise(screen).type, "truefalse")
            self.assert_hidden_and_empty(screen)


class TestEmptyFeedbackTakesNoSpaceSmall(TestEmptyFeedbackTakesNoSpace):
    size = SMALL


# --- 9.4 [v5]: o relatório antigo sai enquanto os testes correm -------------------------

OLD_DETAIL = "DETALHE-DA-EXECUCAO-ANTERIOR"
NEW_DETAIL = "DETALHE-DA-EXECUCAO-NOVA"


def failed_report(exercise, detail: str):
    from cyberjogo import runner

    results = tuple(runner.CheckResult(check.name, False, detail) for check in exercise.checks)
    return runner.RunReport("failed", results, "")


class SecondRunBlocks:
    """Substituto de `runner.run_checks`: a primeira chamada responde logo, as seguintes esperam pelo teste."""

    def __init__(self, first, later):
        self.first, self.later = first, later
        self.started = threading.Event()
        self.release = threading.Event()
        self.calls = 0
        self.on_interface_thread = False
        self.cancels = []           # o argumento `cancel` de cada chamada (9.4, bloco v6)

    def __call__(self, path, exercise, python=None, cancel=None):
        self.calls += 1
        self.cancels.append(cancel)
        if self.calls == 1:
            return self.first
        self.started.set()
        if threading.current_thread() is threading.main_thread():
            self.on_interface_thread = True
        else:
            self.release.wait(BLOCK_SECONDS)
        return self.later


class TestFeedbackWhileChecksRun(CorrectionCase):
    def setUp(self):
        super().setUp()
        from cyberjogo import runner

        self.exercise = ui.code()
        self.build([ui.lesson(1, [self.exercise, ui.choice()])])
        self.fake = SecondRunBlocks(failed_report(self.exercise, OLD_DETAIL), failed_report(self.exercise, NEW_DETAIL))
        patcher = mock.patch.object(runner, "run_checks", self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.fake.release.set)

    async def first_run_then_block_the_second(self, pilot):
        screen = await self.first_question(pilot)
        self.assertTrue(await ui.run_code(pilot, screen), "o primeiro f5 não produziu nenhum relatório")
        self.assertIn(OLD_DETAIL, ui.feedback_text(screen))
        self.assertNotIn("A correr", ui.feedback_text(screen))
        await pilot.press("f5")
        self.assertTrue(await ui.wait_until(pilot, self.fake.started.is_set, seconds=BLOCK_SECONDS),
                        "o segundo f5 não chamou runner.run_checks")
        self.assertFalse(self.fake.on_interface_thread, "runner.run_checks correu na thread da interface")
        await ui.settle(pilot)
        self.assertIs(screen.checks_running, True)
        return screen

    async def finish(self, pilot) -> None:
        self.fake.release.set()
        await self.app.workers.wait_for_complete()
        await ui.settle(pilot)

    async def test_feedback_says_running_and_drops_the_previous_report(self):
        async with self.start() as pilot:
            screen = await self.first_run_then_block_the_second(pilot)
            feedback = ui.feedback_text(screen)
            self.assertIn("A correr", feedback)
            self.assertNotIn(OLD_DETAIL, feedback)
            self.assertIs(screen.query_one("#feedback", Static).display, True)
            await self.finish(pilot)

    async def test_hint_still_says_running(self):
        async with self.start() as pilot:
            screen = await self.first_run_then_block_the_second(pilot)
            self.assertIn("A correr", ui.hint_text(screen))
            await self.finish(pilot)

    async def test_new_report_replaces_the_running_notice_when_the_run_ends(self):
        async with self.start() as pilot:
            screen = await self.first_run_then_block_the_second(pilot)
            await self.finish(pilot)
            self.assertTrue(await ui.wait_until(pilot, lambda: not screen.checks_running, seconds=5.0))
            feedback = ui.feedback_text(screen)
            self.assertIn(NEW_DETAIL, feedback)
            self.assertNotIn(OLD_DETAIL, feedback)
            self.assertEqual(screen.last_report, self.fake.later)
            self.assertEqual(screen.phase, "question")

    async def test_first_run_of_an_exercise_also_says_running_in_the_feedback(self):
        # Sem relatório anterior: o #feedback passa de vazio a "A correr".
        self.fake.calls = 1                     # a próxima chamada já espera pelo teste
        async with self.start() as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, self.fake.started.is_set, seconds=BLOCK_SECONDS))
            await ui.settle(pilot)
            self.assertIs(screen.checks_running, True)
            self.assertIn("A correr", ui.feedback_text(screen))
            self.assertIn("A correr", ui.hint_text(screen))
            await self.finish(pilot)


class TestFeedbackWhileChecksRunSmall(TestFeedbackWhileChecksRun):
    size = SMALL


# --- 9.4 [v5]: decomposição do XP de um boss de zona passado à primeira ---------------------

class TestZoneBossXpBreakdown(CorrectionCase):
    BREAKDOWN = "60 + 20"

    def setUp(self):
        super().setUp()
        self.before, self.boss = ui.lesson(4), ui.zone_boss(5, size=4)
        ui.pass_lessons(self.state, [self.before])
        self.build([self.before, self.boss, ui.lesson(6)])

    async def attempt(self, pilot, wrong_first: int):
        screen = await self.open_highlighted(pilot)
        self.assertEqual(screen.level.id, self.boss.id)
        await ui.play(pilot, screen, wrong_first=wrong_first)
        self.assertEqual(screen.phase, "done")
        return screen

    async def test_boss_passed_at_the_first_attempt_shows_60_plus_20(self):
        async with self.start() as pilot:
            screen = await self.attempt(pilot, wrong_first=0)
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 80)
            lines = [line for line in ui.screen_text(screen).splitlines() if self.BREAKDOWN in line]
            self.assertNotEqual(lines, [], ui.screen_text(screen))
            self.assertTrue(any("XP" in line for line in lines), lines)

    async def test_boss_passed_at_the_first_attempt_with_one_miss_shows_60_plus_20(self):
        async with self.start() as pilot:
            screen = await self.attempt(pilot, wrong_first=1)     # 3 de 4: 75 %
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 80)
            self.assertIn(self.BREAKDOWN, ui.screen_text(screen))

    async def test_failed_boss_shows_no_breakdown(self):
        # Interpretação: um boss falhado dá 0 XP, por isso não há decomposição de 80 XP para mostrar.
        async with self.start() as pilot:
            screen = await self.attempt(pilot, wrong_first=2)     # 2 de 4: 50 %
            self.assertFalse(screen.outcome["passed"])
            self.assertNotIn(self.BREAKDOWN, ui.screen_text(screen))


class TestZoneBossXpBreakdownSmall(TestZoneBossXpBreakdown):
    size = SMALL


# --- 9.5 [v5]: foco em #grade num boss de mundo já entregue ---------------------------------

class TestWorldBossGradeFocus(UICase):
    def setUp(self):
        super().setUp()
        self.before, self.boss = ui.lesson(9), ui.world_boss(10)
        ui.pass_lessons(self.state, [self.before])
        self.build([self.before, self.boss, ui.lesson(1, world=2)])

    def deliver_beforehand(self) -> None:
        from cyberjogo import rewards

        rewards.record_world_boss(self.state, self.boss.id, FIXED_NOW)

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        await ui.settle(pilot)
        await ui.open_level(pilot, self.app, self.boss.id)
        screen = self.app.screen
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def test_delivered_boss_opens_with_the_focus_on_grade(self):
        self.deliver_beforehand()
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertIs(self.app.focused, screen.query_one("#grade", Input))

    async def test_typing_grade_tab_note_and_f5_stores_both(self):
        self.deliver_beforehand()
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("1", "7", "tab", "b", "o", "m")
            await ui.settle(pilot)
            self.assertEqual(screen.query_one("#grade", Input).value, "17")
            self.assertEqual(screen.query_one("#note", Input).value, "bom")
            await press(pilot, "f5")
            self.assertEqual(screen.phase, "done")
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("17", "bom"))
        self.assertEqual(self.saved()["world_bosses"][self.boss.id]["grade"], "17")

    async def test_boss_delivered_in_this_session_opens_again_with_the_focus_on_grade(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await ui.deliver_world_boss(pilot, screen)
            await press(pilot, "enter")
            again = await self.open_boss(pilot)
            self.assertIsNot(again, screen)
            self.assertIs(self.app.focused, again.query_one("#grade", Input))

    async def test_boss_not_yet_delivered_does_not_focus_grade(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            self.assertEqual(screen.phase, "open")
            self.assertIsNot(self.app.focused, screen.query_one("#grade", Input))
            self.assertIsNot(self.app.focused, screen.query_one("#note", Input))

    async def test_typing_on_a_boss_not_yet_delivered_records_no_grade(self):
        async with self.start() as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("1", "7")
            await ui.settle(pilot)
            await ui.deliver_world_boss(pilot, screen)
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("", ""))


class TestWorldBossGradeFocusSmall(TestWorldBossGradeFocus):
    size = SMALL


# --- 9.2 [v5]: enter num nível bloqueado ------------------------------------------------

class TestMapLockedLevel(UICase):
    """Mundo sintético de 10 níveis; o aviso diz qual é o primeiro nível ainda não passado."""

    LOCKED = "Bloqueado"

    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    async def map_with(self, pilot, passed: int):
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, MapScreen)
        self.assertEqual(ui.highlighted_id(screen), self.levels[passed].id)
        return screen

    async def enter_on(self, pilot, level) -> None:
        self.assertFalse(progress.is_unlocked(self.levels, self.state, level.id))
        await ui.open_level(pilot, self.app, level.id)

    async def highlight(self, pilot, screen, level) -> None:
        options = ui.level_options(screen)
        options.highlighted = options.get_option_index(level.id)
        await ui.settle(pilot)

    async def test_no_locked_notice_before_any_enter(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            self.assertNotIn(self.LOCKED, screen.summary)

    async def test_enter_on_a_locked_lesson_opens_nothing_and_says_which_level_comes_first(self):
        # Níveis 1 a 6 concluídos: o primeiro por passar é o 7; tenta-se abrir o 9.
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            self.assertFalse(has_number(screen.summary, 7), f"o teste precisa de um resumo sem o número 7: {screen.summary}")
            await self.enter_on(pilot, self.levels[8])
            self.assertIs(self.app.screen, screen)
            self.assertIn(self.LOCKED, screen.summary)
            self.assertTrue(has_number(screen.summary, 7), screen.summary)
            self.assertEqual(ui.widget_text(screen, "#summary"), screen.summary)
        self.assertNotIn(self.levels[8].id, self.state["levels"])
        self.assertFalse(self.path.exists())

    async def test_notice_names_the_first_level_not_passed_whatever_it_is(self):
        # Níveis 1 a 3 concluídos: o primeiro por passar é o 4; tenta-se abrir o boss 5.
        ui.pass_levels(self.state, self.levels[:3])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=3)
            self.assertFalse(has_number(screen.summary, 4), f"o teste precisa de um resumo sem o número 4: {screen.summary}")
            await self.enter_on(pilot, self.levels[4])
            self.assertIs(self.app.screen, screen)
            self.assertIn(self.LOCKED, screen.summary)
            self.assertTrue(has_number(screen.summary, 4), screen.summary)

    async def test_enter_on_a_locked_world_boss_opens_nothing_and_warns(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            await self.enter_on(pilot, self.levels[9])
            self.assertIs(self.app.screen, screen)
            self.assertIn(self.LOCKED, screen.summary)
            self.assertTrue(has_number(screen.summary, 7), screen.summary)
        self.assertEqual(self.state["world_bosses"], {})
        self.assertFalse((self.path.parent / "entregas").exists())

    async def test_moving_the_highlight_removes_the_notice(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            before = screen.summary
            await self.enter_on(pilot, self.levels[8])
            self.assertIn(self.LOCKED, screen.summary)
            await self.highlight(pilot, screen, self.levels[6])
            self.assertNotIn(self.LOCKED, screen.summary)
            self.assertEqual(screen.summary, before)
            self.assertEqual(ui.widget_text(screen, "#summary"), screen.summary)

    async def test_available_level_still_opens_after_the_notice(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            await self.enter_on(pilot, self.levels[8])
            await ui.open_level(pilot, self.app, self.levels[6].id)
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertEqual(self.app.screen.level.id, self.levels[6].id)
            await press(pilot, "escape")
            self.assertIs(self.app.screen, screen)
            self.assertNotIn(self.LOCKED, screen.summary)

    async def test_enter_on_an_available_level_shows_no_locked_notice(self):
        ui.pass_levels(self.state, self.levels[:6])
        async with self.build(self.levels).run_test(size=self.size) as pilot:
            screen = await self.map_with(pilot, passed=6)
            await press(pilot, "enter")
            self.assertIsInstance(self.app.screen, LessonScreen)
            self.assertNotIn(self.LOCKED, screen.summary)


class TestMapLockedLevelSmall(TestMapLockedLevel):
    size = SMALL
