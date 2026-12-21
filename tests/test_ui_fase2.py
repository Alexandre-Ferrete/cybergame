"""Interface da fase 2 (especificação, secção 9), com o piloto do Textual.

Os níveis são sintéticos (construídos em tests/ui_helpers.py), para os valores
esperados serem dos testes e não do conteúdo. O último teste da primeira parte
joga o Mundo 1 real do nível 1 ao 15 com as soluções de referência (secção 2.4).

Ronda de correções (especificação v4): os testes que a v4 contradizia foram
atualizados aqui (f5 num worker, confirmação e campos da nota do boss de mundo,
teclas do ecrã semanal, ligações no resultado falhado, Mundo 1 com 15 níveis).
Os comportamentos novos da v4 estão em tests/test_ui_correcoes.py.
"""

import contextlib
import json
import os
import random
import re
from datetime import datetime

from textual.widgets import Input, Static, TextArea

from cyberjogo import content, progress
from cyberjogo.ui.app import LessonScreen, MapScreen

from tests import ui_helpers as ui
from tests.ui_helpers import FIXED_NOW, FIXED_STAMP, REAL_CONTENT, SIZE, UICase

LATER = datetime(2026, 1, 9, 21, 15, 0)       # sexta-feira da mesma semana
LATER_STAMP = "2026-01-09T21:15:00"


def feedback_text(screen) -> str:
    return ui.static_text(screen.query_one("#feedback", Static))


class LessonCase(UICase):
    """Abre um nível sintético e deixa-o na primeira pergunta."""

    async def first_question(self, pilot):
        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, LessonScreen)
        await ui.skip_cards(pilot, screen)
        self.assertEqual(screen.phase, "question")
        return screen

    async def run_code(self, pilot, screen) -> None:
        """Carrega em f5 e espera pelo relatório dessa execução (corre num worker, 9.4 [v4])."""
        finished = await ui.run_code(pilot, screen)
        self.assertTrue(finished, "f5 não produziu nenhum relatório")
        self.assertIsNotNone(screen.last_report)


# --- arranque -----------------------------------------------------------------

class TestStart(UICase):
    async def test_start_in_the_same_week_closes_nothing_and_saves_nothing(self):
        self.state = progress.new_state(datetime(2026, 1, 5, 9, 0, 0))
        async with self.build(ui.synthetic_world(), now=datetime(2026, 1, 11, 23, 0, 0)).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(self.state["weekly"]["history"], [])
            self.assertEqual(self.state["weekly"]["current"], "2026-01-05")
        self.assertFalse(self.path.exists())

    async def test_start_rolls_the_weeks_that_have_passed_and_saves(self):
        self.state = progress.new_state(datetime(2026, 1, 5, 9, 0, 0))
        async with self.build(ui.synthetic_world(), now=datetime(2026, 1, 21, 8, 0, 0)).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            weekly_state = self.state["weekly"]
            self.assertEqual(weekly_state["current"], "2026-01-19")
            self.assertEqual(
                weekly_state["history"],
                [{"week": "2026-01-05", "levels_done": 0, "goal": 6, "status": "missed"},
                 {"week": "2026-01-12", "levels_done": 0, "goal": 6, "status": "missed"}],
            )
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIn("Semana: 0/6", self.app.screen.summary)
        self.assertTrue(self.path.exists())
        self.assertEqual(self.saved(), self.state)

    async def test_start_closes_last_week_with_the_levels_done_in_it(self):
        self.state = progress.new_state(datetime(2026, 1, 5, 9, 0, 0))
        levels = ui.synthetic_world()
        ui.pass_lessons(self.state, levels[:2], now=datetime(2026, 1, 6, 9, 0, 0))
        async with self.build(levels, now=datetime(2026, 1, 12, 0, 0, 1)).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(
                self.state["weekly"]["history"],
                [{"week": "2026-01-05", "levels_done": 2, "goal": 6, "status": "missed"}],
            )
            self.assertIn("Semana: 0/6", self.app.screen.summary)

    async def test_clock_is_an_attribute_that_returns_a_datetime(self):
        from cyberjogo.ui.app import GameApp

        app = GameApp(ui.synthetic_world(), self.state, self.path)
        self.assertIsInstance(app.clock(), datetime)
        self.assertIs(app.state, self.state)
        self.assertEqual(app.state_path, self.path)
        self.assertIsNone(app.warning)


# --- exercício code -----------------------------------------------------------

class TestCodeExercise(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(), ui.choice()])
        self.build([self.level, ui.lesson(2)])
        self.expected_path = self.path.parent / "trabalho" / self.level.id / "ex01_is_even.py"

    async def test_question_creates_the_file_with_the_starter(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(screen.code_path, self.expected_path)
            self.assertEqual(self.expected_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)

    async def test_file_is_not_created_while_the_cards_are_shown(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertFalse(self.expected_path.exists())

    async def test_existing_player_file_is_not_overwritten(self):
        self.expected_path.parent.mkdir(parents=True)
        self.expected_path.write_text("# trabalho do jogador\n", encoding="utf-8")
        async with self.app.run_test(size=SIZE) as pilot:
            await self.first_question(pilot)
            self.assertEqual(self.expected_path.read_text(encoding="utf-8"), "# trabalho do jogador\n")

    async def test_question_shows_the_prompt_and_the_file_path(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            shown = ui.screen_text(screen)
            self.assertIn("Implementa is_even(n).", shown)
            self.assertIn(str(self.expected_path), shown)

    async def test_f5_with_the_starter_stays_in_the_question_and_is_not_a_miss(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.run_code(pilot, screen)
            self.assertFalse(screen.last_report.passed)
            self.assertEqual(screen.last_report.status, "failed")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            self.assertEqual(screen.missed, set())
        self.assertFalse(self.path.exists())
        self.assertEqual(self.state["levels"], {})

    async def test_failed_run_lists_every_check_in_the_feedback(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.run_code(pilot, screen)
            shown = feedback_text(screen)
            self.assertIn("Número par", shown)
            self.assertIn("Número ímpar", shown)

    async def test_f5_can_be_repeated_without_penalty(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            previous = None
            for _ in range(3):
                fresh = await ui.run_code(pilot, screen)
                self.assertTrue(fresh, "f5 não voltou a correr os testes")
                self.assertIsNot(screen.last_report, previous)
                previous = screen.last_report
                self.assertFalse(previous.passed)
                self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertEqual(screen.queue, [0, 1])

    async def test_correct_solution_then_f5_goes_to_feedback(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.run_code(pilot, screen)                 # primeiro falha com o esqueleto
            screen.code_path.write_text(ui.CODE_SOLUTIONS["is_even"], encoding="utf-8")
            await pilot.press("f5")
            self.assertTrue(await ui.wait_until(pilot, lambda: screen.phase == "feedback"))
            self.assertTrue(screen.last_report.passed)
            self.assertEqual(screen.missed, set())
            shown = feedback_text(screen)
            self.assertIn("Certo.", shown)
            self.assertIn(ui.CODE_EXPLANATION, shown)

    async def test_solved_code_exercise_leaves_the_queue(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(self.saved()["session"]["queue"], [1])
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1])
            self.assertIsNone(screen.code_path)

    async def test_run_does_not_modify_the_player_file(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.run_code(pilot, screen)
            self.assertEqual(self.expected_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)

    async def test_f2_shows_hints_one_at_a_time_up_to_the_number_of_hints(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            seen = []
            for _ in range(4):
                await pilot.press("f2")
                await ui.settle(pilot)
                seen.append(screen.hints_shown)
            self.assertEqual(seen, [1, 2, 2, 2])
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())

    async def test_hints_stay_visible_and_appear_in_order(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertNotIn("PISTA-UM", ui.screen_text(screen))
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertIn("PISTA-UM", ui.screen_text(screen))
            self.assertNotIn("PISTA-DOIS", ui.screen_text(screen))
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertIn("PISTA-UM", ui.screen_text(screen))
            self.assertIn("PISTA-DOIS", ui.screen_text(screen))

    async def test_hints_do_not_lower_the_result(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f2", "f2")
            await ui.settle(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.outcome["stars"], 2)
            self.assertEqual(screen.outcome["xp"], 20)

    async def test_f8_skips_the_exercise_as_missed(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f8")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            self.assertEqual(
                self.saved()["session"],
                {"level_id": self.level.id, "queue": [1, 0], "missed": [0], "saved_at": FIXED_STAMP},
            )

    async def test_f8_does_not_show_the_explanation(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f8")
            await ui.settle(pilot)
            self.assertNotIn(ui.CODE_EXPLANATION, ui.screen_text(screen))

    async def test_skipped_exercise_comes_back_at_the_end_of_the_queue(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f8")
            await ui.settle(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 0])
            await ui.answer_current(pilot, screen)             # escolha múltipla
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.queue, [0])
            self.assertEqual(screen.code_path, self.expected_path)
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)

    async def test_skipping_counts_as_a_first_try_failure_in_the_result(self):
        # 1 de 2 à primeira: 50 %, abaixo dos 70 %; a lição não fica concluída.
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=1)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.missed, {0})
            self.assertFalse(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 0)
        self.assertEqual(self.state["levels"][self.level.id]["best_score"], 0.5)
        self.assertFalse(progress.is_passed(self.state, self.level.id))

    async def test_escape_in_a_code_question_returns_to_the_map(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await self.first_question(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertFalse(self.path.exists())

    async def test_f4_without_an_editor_does_not_break_or_change_the_exercise(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertIn(str(self.expected_path), ui.screen_text(screen))


class TestCodeTimeout(LessonCase):
    async def test_infinite_loop_is_reported_without_hanging(self):
        level = ui.lesson(1, [ui.code(timeout=1.0), ui.choice()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text(ui.INFINITE_LOOP, encoding="utf-8")
            await pilot.press("f5")
            # A especificação dá timeout + 3 segundos; a espera tem folga.
            finished = await ui.wait_until(pilot, lambda: screen.last_report is not None, seconds=15)
            self.assertTrue(finished, "o jogo ficou preso num ciclo infinito")
            self.assertEqual(screen.last_report.status, "timeout")
            self.assertFalse(screen.last_report.passed)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertNotEqual(feedback_text(screen).strip(), "")

    async def test_syntax_error_is_reported_as_error_and_is_not_a_miss(self):
        level = ui.lesson(1, [ui.code(), ui.choice()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text("def is_even(n:\n    return\n", encoding="utf-8")
            await self.run_code(pilot, screen)
            self.assertEqual(screen.last_report.status, "error")
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())
            self.assertNotEqual(feedback_text(screen).strip(), "")


# --- exercício mission --------------------------------------------------------

class TestMissionWithPatterns(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    async def test_paste_area_is_visible_and_focused(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            paste = screen.query_one("#paste", TextArea)
            self.assertTrue(paste.display)
            self.assertIs(self.app.focused, paste)

    async def test_prompt_and_allowed_target_are_shown(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            shown = ui.screen_text(screen)
            self.assertIn("Corre o comando hostname e cola o resultado.", shown)
            self.assertIn(ui.MISSION_TARGET, shown)

    def assert_target_is_really_visible(self, screen) -> None:
        """MIS-03 e 9.4 [v4]: `#target` está a ser mostrado, dentro do ecrã, com o texto do alvo."""
        target = screen.query_one("#target", Static)
        self.assertTrue(target.display, "#target não está a ser mostrado")
        self.assertGreaterEqual(target.region.height, 1, target.region)
        self.assertTrue(ui.is_on_screen(screen, target), f"#target fora do ecrã: {target.region}")
        self.assertIn(ui.MISSION_TARGET, ui.static_text(target))

    async def test_target_stays_visible_after_a_wrong_paste_and_a_hint(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assert_target_is_really_visible(screen)
            await ui.paste_text(pilot, screen, "nada disto")
            await pilot.press("f5", "f2")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.hints_shown, 1)
            self.assert_target_is_really_visible(screen)

    async def test_empty_paste_does_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            self.assertEqual(screen.missed, set())
        self.assertFalse(self.path.exists())

    async def test_wrong_paste_stays_in_the_question_and_is_not_a_miss(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "isto não é o que foi pedido")
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            self.assertEqual(screen.missed, set())
            self.assertNotEqual(feedback_text(screen).strip(), "")
        self.assertFalse(self.path.exists())

    async def test_wrong_paste_can_be_corrected(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "errado")
            await pilot.press("f5")
            await ui.settle(pilot)
            await ui.paste_text(pilot, screen, ui.MISSION_PASTE)
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())

    async def test_right_paste_passes(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.paste_text(pilot, screen, "Microsoft Windows\nhost-42\n")
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1])
            self.assertEqual(self.saved()["session"]["missed"], [])

    async def test_f2_shows_the_hint_and_stops_at_the_last_one(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(screen.hints_shown, 0)
            self.assertNotIn("PISTA-DA-MISSAO", ui.screen_text(screen))
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            self.assertIn("PISTA-DA-MISSAO", ui.screen_text(screen))
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            self.assertEqual(screen.phase, "question")

    async def test_f8_skips_the_mission_as_missed(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f8")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            self.assertEqual(self.saved()["session"]["queue"], [1, 0])
            self.assertNotIn(ui.MISSION_EXPLANATION, ui.screen_text(screen))

    async def test_mission_has_no_code_file(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertIsNone(screen.code_path)
        self.assertFalse((self.path.parent / "trabalho").exists())

    async def test_lesson_with_a_mission_can_be_finished_with_two_stars(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.outcome["stars"], 2)
            self.assertEqual(screen.outcome["xp"], 20)


class TestMissionWithConfirm(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_confirm(), ui.truefalse(1)])
        self.build([self.level])

    async def test_there_is_no_visible_paste_area(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertFalse(screen.query_one("#paste", TextArea).display)
            self.assertIn(ui.MISSION_TARGET, ui.screen_text(screen))

    async def test_f5_confirms_and_goes_to_feedback(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f5")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1])


# --- teclas de função fora do sítio ----------------------------------------------

class TestFunctionKeysElsewhere(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.choice(), ui.truefalse(1)])
        self.build([self.level])

    def assert_untouched(self, screen, phase: str) -> None:
        self.assertIs(self.app.screen, screen)
        self.assertEqual(screen.phase, phase)
        self.assertEqual(screen.queue, [0, 1])
        self.assertEqual(screen.missed, set())
        self.assertEqual(screen.hints_shown, 0)
        self.assertIsNone(screen.last_report)
        self.assertIsNone(screen.code_path)
        self.assertFalse(self.path.exists())
        self.assertFalse((self.path.parent / "trabalho").exists())

    async def test_function_keys_do_nothing_on_a_choice_question(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            for key in ("f2", "f4", "f5", "f8"):
                with self.subTest(key=key):
                    await pilot.press(key)
                    await ui.settle(pilot)
                    self.assert_untouched(screen, "question")

    async def test_function_keys_do_nothing_on_a_card(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            for key in ("f2", "f4", "f5", "f8"):
                with self.subTest(key=key):
                    await pilot.press(key)
                    await ui.settle(pilot)
                    self.assert_untouched(screen, "card")

    async def test_choice_question_still_works_after_function_keys(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f2", "f5", "f8")
            await ui.settle(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.outcome["stars"], 2)

    async def test_f8_in_the_feedback_of_a_code_exercise_does_not_skip_another(self):
        level = ui.lesson(1, [ui.code(), ui.choice()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("f8", "f5", "f2")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())


# --- guardar a meio (PRG-05) ------------------------------------------------------

class TestSaveMidLesson(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2), ui.truefalse(3)])
        self.build([self.level, ui.lesson(2)])

    async def test_prg05_nothing_is_saved_before_the_first_answer(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await self.first_question(pilot)
            self.assertFalse(self.path.exists())
            self.assertIsNone(self.state["session"])

    async def test_prg05_state_file_holds_the_session_after_one_right_answer(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            saved = self.saved()
            self.assertEqual(
                saved["session"],
                {"level_id": self.level.id, "queue": [1, 2], "missed": [], "saved_at": FIXED_STAMP},
            )
            self.assertEqual(saved["levels"], {})
            self.assertEqual(saved["xp"], 0)

    async def test_prg05_state_file_holds_the_session_after_one_wrong_answer(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertEqual(
                self.saved()["session"],
                {"level_id": self.level.id, "queue": [1, 2, 0], "missed": [0], "saved_at": FIXED_STAMP},
            )

    async def test_prg05_session_is_saved_again_after_each_answer(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("enter")
            await ui.settle(pilot)
            ui.set_clock(self.app, LATER)
            await ui.answer_current(pilot, screen)
            self.assertEqual(
                self.saved()["session"],
                {"level_id": self.level.id, "queue": [2, 0], "missed": [0], "saved_at": LATER_STAMP},
            )

    async def test_prg05_escape_and_reopen_resumes_at_the_question(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertEqual(self.saved()["session"]["queue"], [1, 2, 0])

            resumed = await self.open_highlighted(pilot)
            self.assertIsInstance(resumed, LessonScreen)
            self.assertIsNot(resumed, screen)
            self.assertEqual(resumed.level.id, self.level.id)
            self.assertEqual(resumed.phase, "question")
            self.assertEqual(resumed.queue, [1, 2, 0])
            self.assertEqual(resumed.missed, {0})

    async def test_prg05_session_survives_closing_the_game(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.answer_current(pilot, screen, correctly=False)

        # Segundo arranque, com o estado lido do ficheiro.
        self.state, warning = progress.load(self.path, LATER)
        self.assertIsNone(warning)
        async with self.build(self.levels, now=LATER).run_test(size=SIZE) as pilot:
            resumed = await self.open_highlighted(pilot)
            self.assertEqual(resumed.phase, "question")
            self.assertEqual(resumed.queue, [2, 1])
            self.assertEqual(resumed.missed, {1})

    async def test_prg05_resumed_lesson_counts_the_earlier_mistake(self):
        # 2 de 3 à primeira: 66,7 %, abaixo dos 70 %.
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("escape")
            resumed = await self.open_highlighted(pilot)
            await ui.play(pilot, resumed)
            self.assertEqual(resumed.phase, "done")
            self.assertEqual(resumed.outcome["stars"], 0)
            self.assertFalse(resumed.outcome["passed"])
        self.assertEqual(self.state["levels"][self.level.id]["best_score"], 0.6667)
        self.assertEqual(self.state["levels"][self.level.id]["attempts"], 1)

    async def test_prg05_finishing_clears_the_session(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(screen.phase, "done")
            self.assertIsNone(self.state["session"])
            saved = self.saved()
            self.assertIsNone(saved["session"])
            self.assertEqual(saved, self.state)
            self.assertEqual(saved["levels"][self.level.id]["best_stars"], 2)

    async def test_prg05_finished_level_starts_from_the_cards_again(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.open_level(pilot, self.app, self.level.id)
            again = self.app.screen
            self.assertIsInstance(again, LessonScreen)
            self.assertEqual(again.phase, "card")
            self.assertEqual(again.queue, [0, 1, 2])
            self.assertEqual(again.missed, set())

    async def test_prg05_session_with_an_empty_queue_goes_straight_to_the_result(self):
        progress.save_session(self.state, self.level.id, [], [], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, LessonScreen)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.outcome["stars"], 2)
            self.assertEqual(screen.outcome["xp"], 20)
            self.assertIsNone(self.state["session"])
            self.assertIsNone(self.saved()["session"])
        self.assertTrue(progress.is_passed(self.state, self.level.id))

    async def test_prg05_empty_queue_session_keeps_its_misses_in_the_score(self):
        progress.save_session(self.state, self.level.id, [], [2], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "done")
            self.assertFalse(screen.outcome["passed"])
        self.assertEqual(self.state["levels"][self.level.id]["best_score"], 0.6667)

    async def test_prg05_session_of_another_level_is_ignored(self):
        progress.save_session(self.state, "outro-nivel", [1], [0], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertEqual(screen.queue, [0, 1, 2])
            self.assertEqual(screen.missed, set())

    async def test_prg05_unusable_session_is_ignored(self):
        self.state["session"] = {"level_id": self.level.id, "queue": [7], "missed": [], "saved_at": FIXED_STAMP}
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertEqual(screen.queue, [0, 1, 2])

    async def test_prg05_escape_in_a_resumed_question_keeps_the_session(self):
        progress.save_session(self.state, self.level.id, [2, 0], [0], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "question")
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertEqual(self.state["session"]["queue"], [2, 0])
            self.assertEqual(self.state["session"]["missed"], [0])


class TestLessonResult(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1)
        self.build([self.level, ui.lesson(2)])

    async def test_outcome_is_what_record_lesson_returns(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertIsNone(screen.outcome)
            await ui.play(pilot, screen)
            self.assertEqual(
                screen.outcome,
                {"xp": 20, "passed": True, "stars": 2, "first_time": True,
                 "loot": [{"kind": "card", "ref": self.level.id}],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": True},
            )
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["inventory"]["cards"], [self.level.id])
        self.assertEqual(self.state["weekly"]["levels"], [self.level.id])

    async def test_result_shows_the_reference_card_and_the_links(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            shown = ui.screen_text(screen)
            self.assertIn("CONSULTA-1", shown)
            self.assertTrue(
                ui.LINK_LABEL in shown or ui.LINK_URL in shown, "o resultado não mostra as ligações do nível"
            )

    async def test_enter_on_the_result_returns_to_the_map(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_replay_of_a_perfect_lesson_pays_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.open_level(pilot, self.app, self.level.id)
            again = self.app.screen
            await ui.play(pilot, again)
            self.assertEqual(again.outcome["xp"], 0)
            self.assertEqual(again.outcome["loot"], [])
            self.assertFalse(again.outcome["first_time"])
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["levels"][self.level.id]["attempts"], 2)

    async def test_one_mistake_in_two_fails_the_lesson(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=1)
            self.assertFalse(screen.outcome["passed"])
            self.assertEqual(screen.outcome["loot"], [])
            self.assertFalse(screen.outcome["week_counted"])
        self.assertEqual(self.state["inventory"]["cards"], [])


# --- boss de zona -----------------------------------------------------------------

class TestZoneBoss(LessonCase):
    def setUp(self):
        super().setUp()
        self.before, self.boss, self.after = ui.lesson(4), ui.zone_boss(5, size=4), ui.lesson(6)
        ui.pass_lessons(self.state, [self.before])          # 20 XP
        self.build([self.before, self.boss, self.after])

    def use_boss_with_ten_exercises(self) -> None:
        self.boss = ui.zone_boss(5, size=10)
        self.build([self.before, self.boss, self.after])

    def next_is_locked(self) -> bool:
        return ui.level_options(self.app.screen).get_option(self.after.id).disabled

    async def back_to_map(self, pilot) -> None:
        await pilot.press("enter")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, MapScreen)

    async def test_boss_opens_in_the_lesson_screen(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, LessonScreen)
            self.assertEqual(screen.level.id, self.boss.id)
            self.assertEqual(screen.queue, list(range(4)))

    async def test_passing_at_the_first_attempt_pays_eighty_with_tool_and_flag(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            self.assertEqual(
                screen.outcome,
                {"xp": 80, "passed": True, "stars": 0, "first_time": True,
                 "loot": [{"kind": "tool", "ref": self.boss.id}, {"kind": "flag", "ref": self.boss.id}],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": True},
            )
            self.assertEqual(self.saved(), self.state)
        self.assertEqual(self.state["xp"], 100)
        self.assertEqual(self.state["inventory"]["tools"], [self.boss.id])
        self.assertEqual(self.state["inventory"]["flags"], [self.boss.id])
        entry = self.state["levels"][self.boss.id]
        self.assertEqual(
            entry,
            {"best_stars": 0, "best_score": 1.0, "attempts": 1,
             "first_passed_at": FIXED_STAMP, "last_played_at": FIXED_STAMP},
        )
        self.assertIsNone(self.state["session"])

    async def test_result_shows_the_flag_and_the_tool_name(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            shown = ui.screen_text(screen)
            self.assertIn("FLAG{sintetica_5}", shown)
            self.assertIn("FERRAMENTA-SINTETICA", shown)

    async def test_passing_unlocks_the_next_level(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertTrue(self.next_is_locked())
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            await self.back_to_map(pilot)
            self.assertFalse(self.next_is_locked())
            self.assertEqual(ui.highlighted_id(self.app.screen), self.after.id)

    async def test_seventy_percent_at_first_try_is_enough(self):
        # 7 de 10 à primeira: exatamente o limiar de 70 %.
        self.use_boss_with_ten_exercises()
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=3)
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["xp"], 80)
        self.assertEqual(self.state["levels"][self.boss.id]["best_score"], 0.7)

    async def test_failing_records_an_attempt_and_keeps_the_next_level_locked(self):
        # 6 de 10 à primeira: 60 %, abaixo dos 70 %.
        self.use_boss_with_ten_exercises()
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=4)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(
                screen.outcome,
                {"xp": 0, "passed": False, "stars": 0, "first_time": False, "loot": [],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": False},
            )
            await self.back_to_map(pilot)
            self.assertTrue(self.next_is_locked())
            self.assertEqual(ui.highlighted_id(self.app.screen), self.boss.id)
        self.assertEqual(
            self.state["levels"][self.boss.id],
            {"best_stars": 0, "best_score": 0.6, "attempts": 1,
             "first_passed_at": None, "last_played_at": FIXED_STAMP},
        )
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["inventory"]["tools"], [])
        self.assertEqual(self.state["inventory"]["flags"], [])
        self.assertFalse(progress.is_passed(self.state, self.boss.id))

    async def test_second_attempt_pays_sixty(self):
        # Primeira tentativa: 2 de 4 à primeira (50 %), falhada.
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen, wrong_first=2)
            self.assertFalse(screen.outcome["passed"])
            await self.back_to_map(pilot)
            second = await self.first_question(pilot)
            self.assertEqual(second.level.id, self.boss.id)
            await ui.play(pilot, second)
            self.assertTrue(second.outcome["passed"])
            self.assertEqual(second.outcome["xp"], 60)
            self.assertTrue(second.outcome["first_time"])
            await self.back_to_map(pilot)
            self.assertFalse(self.next_is_locked())
        self.assertEqual(self.state["xp"], 80)
        self.assertEqual(self.state["levels"][self.boss.id]["attempts"], 2)
        self.assertEqual(self.state["inventory"]["flags"], [self.boss.id])
        self.assertEqual(
            self.state["ledger"][-1],
            {"ts": FIXED_STAMP, "event": "zone_boss", "ref": self.boss.id, "xp_delta": 60},
        )

    async def test_replay_after_passing_pays_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.play(pilot, screen)
            await self.back_to_map(pilot)
            await ui.open_level(pilot, self.app, self.boss.id)
            again = self.app.screen
            await ui.play(pilot, again)
            self.assertEqual(again.outcome["xp"], 0)
            self.assertEqual(again.outcome["loot"], [])
        self.assertEqual(self.state["xp"], 100)

    async def test_bos04_boss_can_be_interrupted_and_resumed(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertNotIn(self.boss.id, self.state["levels"])
            resumed = await self.open_highlighted(pilot)
            self.assertEqual(resumed.level.id, self.boss.id)
            self.assertEqual(resumed.phase, "question")
            self.assertEqual(resumed.queue, [2, 3, 1])
            self.assertEqual(resumed.missed, {1})


# --- boss de mundo ----------------------------------------------------------------

class TestWorldBoss(UICase):
    def setUp(self):
        super().setUp()
        self.before, self.boss = ui.lesson(9), ui.world_boss(10)
        self.after = ui.lesson(1, world=2)
        ui.pass_lessons(self.state, [self.before])          # 20 XP
        self.build([self.before, self.boss, self.after])
        self.delivery = self.path.parent / "entregas" / f"{self.boss.id}.md"
        self.ledger_before = list(self.state["ledger"])

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        await ui.settle(pilot)
        await ui.open_level(pilot, self.app, self.boss.id)
        screen = self.app.screen
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def deliver(self, pilot, screen) -> None:
        """Primeira entrega (9.5 [v4]: sem nota nem comentário, que ainda não existem)."""
        await ui.deliver_world_boss(pilot, screen)

    async def deliver_and_reopen(self, pilot):
        """Entrega o boss, volta ao mapa e abre-o de novo, já entregue."""
        screen = await self.open_boss(pilot)
        await self.deliver(pilot, screen)
        await pilot.press("enter")
        again = await self.open_boss(pilot)
        self.assertIsNot(again, screen)
        self.assertEqual(again.phase, "open")
        return again

    async def test_enter_on_the_map_opens_the_world_boss_screen(self):
        from cyberjogo.ui.app import WorldBossScreen

        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, WorldBossScreen)
            self.assertEqual(screen.level.id, self.boss.id)

    async def test_opening_creates_the_delivery_file_and_records_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            self.assertEqual(screen.phase, "open")
            self.assertIsNone(screen.outcome)
            self.assertEqual(screen.delivery_path, self.delivery)
            self.assertTrue(self.delivery.is_file())
            text = self.delivery.read_text(encoding="utf-8")
            self.assertIn("ENUNCIADO-SINTETICO", text)
            self.assertIn("- CRITERIO-UM", text)
            self.assertIn("## A minha resposta", text)
        self.assertNotIn(self.boss.id, self.state["levels"])
        self.assertEqual(self.state["world_bosses"], {})
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["ledger"], self.ledger_before)
        self.assertEqual(self.state["inventory"]["titles"], [])
        self.assertIsNone(self.state["active_title"])

    async def test_screen_shows_statement_criteria_and_delivery_path(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            shown = ui.screen_text(screen)
            for expected in ("ENUNCIADO-SINTETICO", "CRITERIO-UM", "CRITERIO-DOIS", str(self.delivery)):
                with self.subTest(expected=expected):
                    self.assertIn(expected, shown)

    async def test_existing_delivery_file_is_never_overwritten(self):
        self.delivery.parent.mkdir(parents=True)
        self.delivery.write_text("O MEU TRABALHO\n", encoding="utf-8")
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
        self.assertEqual(self.delivery.read_text(encoding="utf-8"), "O MEU TRABALHO\n")

    async def test_escape_records_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await self.open_boss(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertTrue(ui.level_options(self.app.screen).get_option(self.after.id).disabled)
        self.assertNotIn(self.boss.id, self.state["levels"])
        self.assertEqual(self.state["world_bosses"], {})
        self.assertEqual(self.state["xp"], 20)
        self.assertEqual(self.state["ledger"], self.ledger_before)
        self.assertEqual(self.state["inventory"]["titles"], [])
        self.assertIsNone(self.state["active_title"])

    async def test_f5_marks_as_delivered_with_400_xp_and_the_title(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(
                screen.outcome,
                {"xp": 400, "passed": True, "stars": 0, "first_time": True,
                 "loot": [{"kind": "lab_node", "ref": self.boss.id}, {"kind": "title", "ref": self.boss.id}],
                 "rank_before": "Estagiário", "rank_after": "Estagiário", "week_counted": True},
            )
            self.assertEqual(self.saved(), self.state)
        self.assertEqual(self.state["xp"], 420)
        self.assertEqual(self.state["active_title"], self.boss.id)
        self.assertEqual(self.state["inventory"]["lab_nodes"], [self.boss.id])
        self.assertEqual(self.state["inventory"]["titles"], [self.boss.id])
        self.assertEqual(
            self.state["world_bosses"],
            {self.boss.id: {"delivered_at": FIXED_STAMP, "path": str(self.delivery), "grade": "", "note": ""}},
        )
        self.assertTrue(progress.is_passed(self.state, self.boss.id))

    async def test_result_shows_the_lab_node_and_the_title(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            shown = ui.screen_text(screen)
            self.assertIn("NO-SINTETICO", shown)
            self.assertIn("TITULO-SINTETICO", shown)

    async def test_enter_after_delivering_returns_to_an_updated_map(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertFalse(ui.level_options(self.app.screen).get_option(self.after.id).disabled)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.after.id)
            self.assertIn("TITULO-SINTETICO", self.app.screen.summary)
            self.assertIn("2/3", self.app.screen.summary)

    async def test_escape_after_delivering_also_returns_to_the_map(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["xp"], 420)

    async def test_grade_and_note_saved_after_the_delivery_are_stored(self):
        # 9.5 [v4]: a nota só pode ser escrita depois da entrega, ao reabrir o ecrã.
        async with self.app.run_test(size=SIZE) as pilot:
            again = await self.deliver_and_reopen(pilot)
            await ui.save_grade(pilot, again, grade="15", note="Falta o plano.")
            self.assertEqual(again.phase, "done")
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("15", "Falta o plano."))

    async def test_reopening_shows_the_stored_grade_and_note(self):
        async with self.app.run_test(size=SIZE) as pilot:
            again = await self.deliver_and_reopen(pilot)
            await ui.save_grade(pilot, again, grade="15", note="Falta o plano.")
            await pilot.press("enter")
            third = await self.open_boss(pilot)
            self.assertIsNot(third, again)
            self.assertEqual(third.phase, "open")
            self.assertEqual(third.query_one("#grade", Input).value, "15")
            self.assertEqual(third.query_one("#note", Input).value, "Falta o plano.")

    async def test_fields_are_empty_when_reopened_without_a_grade(self):
        async with self.app.run_test(size=SIZE) as pilot:
            again = await self.deliver_and_reopen(pilot)
            self.assertEqual(again.query_one("#grade", Input).value, "")
            self.assertEqual(again.query_one("#note", Input).value, "")

    async def test_f5_again_updates_the_note_without_more_xp(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("enter")
            ui.set_clock(self.app, LATER)
            again = await self.open_boss(pilot)
            await ui.save_grade(pilot, again, grade="18", note="Muito completo.")
            self.assertEqual(again.phase, "done")
            self.assertEqual(again.outcome["xp"], 0)
            self.assertEqual(again.outcome["loot"], [])
            self.assertFalse(again.outcome["first_time"])
            self.assertEqual(self.saved(), self.state)
        self.assertEqual(self.state["xp"], 420)
        self.assertEqual(
            self.state["world_bosses"][self.boss.id],
            {"delivered_at": FIXED_STAMP, "path": str(self.delivery), "grade": "18", "note": "Muito completo."},
        )
        self.assertEqual(len([e for e in self.state["ledger"] if e["event"] == "world_boss"]), 1)
        self.assertEqual(self.state["levels"][self.boss.id]["first_passed_at"], FIXED_STAMP)
        self.assertEqual(self.state["inventory"]["titles"], [self.boss.id])

    async def test_delivery_counts_once_for_the_week(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("enter")
            again = await self.open_boss(pilot)
            await ui.save_grade(pilot, again, grade="18")
            self.assertEqual(again.phase, "done")
        self.assertEqual(self.state["weekly"]["levels"], [self.before.id, self.boss.id])

    async def test_f4_without_an_editor_does_not_break_or_record(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "open")
        self.assertEqual(self.state["world_bosses"], {})


# --- inventário e semana ----------------------------------------------------------

class TestInventoryScreen(UICase):
    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    def earn_everything(self) -> None:
        from cyberjogo import rewards

        ui.pass_lessons(self.state, [lv for lv in self.levels if lv.kind == "lesson"])
        rewards.record_zone_boss(self.state, self.levels[4].id, 1.0, True, FIXED_NOW)
        rewards.record_world_boss(self.state, self.levels[9].id, FIXED_NOW)

    async def open_inventory(self, pilot):
        from cyberjogo.ui.app import InventoryScreen

        await ui.settle(pilot)
        await pilot.press("i")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, InventoryScreen)
        return self.app.screen

    async def test_i_opens_the_inventory_and_escape_returns_to_the_map(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await self.open_inventory(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_text_has_the_reference_cards_with_their_level_titles(self):
        ui.pass_lessons(self.state, self.levels[:2])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_inventory(pilot)
            self.assertIsInstance(screen.text, str)
            for expected in ("CONSULTA-1", "CONSULTA-2", self.levels[0].title, self.levels[1].title):
                with self.subTest(expected=expected):
                    self.assertIn(expected, screen.text)
            self.assertNotIn("CONSULTA-3", screen.text)

    async def test_text_has_flag_tool_tool_folder_lab_node_and_title(self):
        self.earn_everything()
        tool_folder = self.path.parent / "trabalho" / self.levels[4].id
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_inventory(pilot)
            for expected in ("FLAG{sintetica_5}", "FERRAMENTA-SINTETICA", str(tool_folder),
                             "NO-SINTETICO", "TITULO-SINTETICO", "CONSULTA-9"):
                with self.subTest(expected=expected):
                    self.assertIn(expected, screen.text)

    async def test_nothing_earned_shows_no_loot(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_inventory(pilot)
            for absent in ("CONSULTA-1", "FLAG{sintetica_5}", "FERRAMENTA-SINTETICA",
                           "NO-SINTETICO", "TITULO-SINTETICO"):
                with self.subTest(absent=absent):
                    self.assertNotIn(absent, screen.text)

    async def test_ids_missing_from_the_content_are_ignored(self):
        ui.pass_lessons(self.state, self.levels[:1])
        for key in ("cards", "tools", "flags", "lab_nodes", "titles"):
            self.state["inventory"][key].append("nivel-que-ja-nao-existe")
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_inventory(pilot)
            self.assertIn("CONSULTA-1", screen.text)
            self.assertNotIn("nivel-que-ja-nao-existe", screen.text)

    async def test_opening_the_inventory_changes_nothing(self):
        # Com tudo concluído o arranque liga a pausa automática (9.1 [v4]), por isso
        # o estado de comparação é o do mapa já aberto.
        self.earn_everything()
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            before = json.loads(json.dumps(self.state))
            await self.open_inventory(pilot)
            await pilot.press("escape")
            await ui.settle(pilot)
        self.assertEqual(self.state, before)


class TestWeeklyScreen(UICase):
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

    async def press(self, pilot, *keys) -> None:
        await pilot.press(*keys)
        await ui.settle(pilot)

    async def test_s_opens_the_weekly_screen_and_escape_returns_to_the_map(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            self.assertIsInstance(screen.text, str)
            self.assertNotEqual(screen.text.strip(), "")
            await self.press(pilot, "escape")
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_opening_alone_changes_nothing(self):
        before = json.loads(json.dumps(self.state))
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await self.open_weekly(pilot)
            await self.press(pilot, "escape")
        self.assertEqual(self.state, before)

    async def test_plus_and_right_raise_the_goal_by_one_and_save(self):
        # 9.3 [v4]: `+` ou seta para a direita (teclas `plus` e `right`).
        for key in ("plus", "right"):
            with self.subTest(key=key):
                async with self.fresh(self.levels).run_test(size=SIZE) as pilot:
                    await self.open_weekly(pilot)
                    await self.press(pilot, key)
                    self.assertEqual(self.state["weekly"]["goal"], 7)
                    self.assertEqual(self.saved()["weekly"]["goal"], 7)
                    await self.press(pilot, key)
                    self.assertEqual(self.saved()["weekly"]["goal"], 8)

    async def test_minus_and_left_lower_the_goal_by_one_and_save(self):
        # 9.3 [v4]: `-` ou seta para a esquerda (teclas `minus` e `left`).
        for key in ("minus", "left"):
            with self.subTest(key=key):
                async with self.fresh(self.levels).run_test(size=SIZE) as pilot:
                    await self.open_weekly(pilot)
                    await self.press(pilot, key)
                    self.assertEqual(self.state["weekly"]["goal"], 5)
                    self.assertEqual(self.saved()["weekly"]["goal"], 5)

    async def test_plus_and_right_stop_at_the_upper_bound(self):
        for key in ("plus", "right"):
            with self.subTest(key=key):
                self.fresh(self.levels)
                self.state["weekly"]["goal"] = 20
                async with self.app.run_test(size=SIZE) as pilot:
                    await self.open_weekly(pilot)
                    await self.press(pilot, key)
                    self.assertEqual(self.state["weekly"]["goal"], 21)
                    await self.press(pilot, key, key)
                    self.assertEqual(self.state["weekly"]["goal"], 21)
                    self.assertEqual(self.saved()["weekly"]["goal"], 21)

    async def test_minus_and_left_stop_at_the_lower_bound(self):
        for key in ("minus", "left"):
            with self.subTest(key=key):
                self.fresh(self.levels)
                self.state["weekly"]["goal"] = 2
                async with self.app.run_test(size=SIZE) as pilot:
                    await self.open_weekly(pilot)
                    await self.press(pilot, key)
                    self.assertEqual(self.state["weekly"]["goal"], 1)
                    await self.press(pilot, key, key)
                    self.assertEqual(self.state["weekly"]["goal"], 1)
                    self.assertEqual(self.saved()["weekly"]["goal"], 1)

    async def test_a_and_d_no_longer_change_the_goal(self):
        # 9.3 [v4]: as teclas `a` e `d` deixam de fazer alguma coisa.
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            before = screen.text
            await self.press(pilot, "a", "a", "d", "d", "d")
            self.assertIs(self.app.screen, screen)
            self.assertEqual(self.state["weekly"]["goal"], 6)
            self.assertEqual(self.app.screen.text, before)
        self.assertFalse(self.path.exists())

    async def test_p_toggles_the_pause_and_saves_each_time(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await self.open_weekly(pilot)
            await self.press(pilot, "p")
            self.assertIs(self.state["weekly"]["paused"], True)
            self.assertIs(self.state["weekly"]["pause_mark"], True)
            self.assertIs(self.saved()["weekly"]["paused"], True)
            await self.press(pilot, "p")
            self.assertIs(self.state["weekly"]["paused"], False)
            self.assertIs(self.state["weekly"]["pause_mark"], True)
            self.assertIs(self.saved()["weekly"]["paused"], False)

    async def test_changes_show_on_the_map_summary(self):
        ui.pass_lessons(self.state, self.levels[:2])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await self.open_weekly(pilot)
            await self.press(pilot, "minus", "left", "p", "escape")
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIn("Semana: 2/4", self.app.screen.summary)
            self.assertIn("Pausa", self.app.screen.summary)

    def goal_lines(self, text: str) -> list:
        """Linhas do texto que falam do objetivo (9.3: o ecrã mostra o objetivo)."""
        return [line for line in text.splitlines() if "objetivo" in line.casefold()]

    def assert_goal_line_has(self, text: str, number: int) -> None:
        lines = self.goal_lines(text)
        self.assertTrue(any(has_number(line, number) for line in lines),
                        f"nenhuma linha do objetivo tem o número {number}: {lines}")

    async def test_text_follows_the_goal(self):
        # O número tem de estar na linha do objetivo, não num sítio qualquer do texto.
        self.state["weekly"]["goal"] = 17
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            self.assert_goal_line_has(screen.text, 17)
            self.assertFalse(any(has_number(line, 18) for line in self.goal_lines(screen.text)), screen.text)
            await self.press(pilot, "plus")
            after = self.app.screen.text
            self.assert_goal_line_has(after, 18)
            self.assertFalse(any(has_number(line, 17) for line in self.goal_lines(after)), after)

    async def test_text_shows_the_repair_target_when_there_is_one(self):
        # Semana anterior não cumprida, com semanas seguidas por salvar (8 [v4]):
        # a linha começada por "Reparação" pede objetivo + 2 = 19 níveis.
        self.state["weekly"].update({"goal": 17, "repair": True, "streak": 3})
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            lines = ui.lines_starting_with(screen.text, "Reparação")
            self.assertEqual(len(lines), 1, screen.text)
            self.assertTrue(has_number(lines[0], 19), lines[0])

    async def test_repair_line_follows_the_goal(self):
        self.state["weekly"].update({"goal": 9, "repair": True, "streak": 3})
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            lines = ui.lines_starting_with(screen.text, "Reparação")
            self.assertEqual(len(lines), 1, screen.text)
            self.assertTrue(has_number(lines[0], 11), lines[0])
            self.assertFalse(has_number(lines[0], 19), lines[0])


# --- Mundo 1 real, do princípio ao fim ---------------------------------------------

class TestWorldOne(UICase):
    async def test_real_world_one_from_level_1_to_level_15(self):
        # Secção 10 [v4]: 15 níveis, 12 lições, bosses de zona 5 e 10, boss de mundo 15.
        from cyberjogo import rewards
        from cyberjogo.ui.app import WorldBossScreen

        levels = [level for level in content.load_levels(REAL_CONTENT) if level.world == 1]
        self.assertEqual([level.number for level in levels], list(range(1, 16)))
        self.assertEqual(
            [level.number for level in levels if level.kind != "lesson"], [5, 10, 15]
        )
        self.assertEqual([levels[4].kind, levels[9].kind, levels[14].kind],
                         ["zone_boss", "zone_boss", "world_boss"])
        async with self.build(levels).run_test(size=SIZE) as pilot:
            for level in levels:
                screen = await self.open_highlighted(pilot)
                self.assertEqual(screen.level.id, level.id)
                if level.kind == "world_boss":
                    self.assertIsInstance(screen, WorldBossScreen)
                    await ui.deliver_world_boss(pilot, screen)
                    self.assertEqual(screen.phase, "done")
                else:
                    self.assertIsInstance(screen, LessonScreen)
                    await ui.play(pilot, screen, solution=ui.real_solution)
                    self.assertEqual(screen.missed, set(), level.id)
                # V7.11: no resultado de um nível `case` passado o enter abre o nível seguinte;
                # aqui volta-se ao mapa com escape, para abrir cada nível da mesma maneira.
                await pilot.press("escape" if ui.is_case_screen(screen) else "enter")
                await ui.settle(pilot)
                self.assertIsInstance(self.app.screen, MapScreen)
                self.assertTrue(progress.is_passed(self.state, level.id), level.id)
            self.assertIn("Estagiário", self.app.screen.summary)
            self.assertIn("15/15", self.app.screen.summary)

        # Primeira passagem perfeita (secção 7 [v4]):
        # 12 lições x 20 + 2 bosses de zona x 80 + 400 (boss de mundo) = 800.
        self.assertEqual(self.state["xp"], 800)
        self.assertEqual(rewards.rank(self.state["xp"]), "Estagiário")
        self.assertEqual(rewards.balance(self.state["ledger"]), 800)
        self.assertTrue(all(progress.is_passed(self.state, level.id) for level in levels))
        lessons = [level.id for level in levels if level.kind == "lesson"]
        self.assertEqual(len(lessons), 12)
        self.assertEqual([progress.best_stars(self.state, level_id) for level_id in lessons], [2] * 12)
        zone_bosses = [levels[4].id, levels[9].id]
        self.assertEqual(
            self.state["inventory"],
            {"cards": lessons, "tools": zone_bosses, "flags": zone_bosses,
             "lab_nodes": [levels[14].id], "titles": [levels[14].id]},
        )
        self.assertEqual(self.state["active_title"], levels[14].id)
        self.assertIsNone(self.state["session"])
        saved, warning = progress.load(self.path, FIXED_NOW)
        self.assertIsNone(warning)
        self.assertEqual(saved, self.state)
        self.assertEqual(saved["schema_version"], 3)


class TestWorldOneVersionFive(UICase):
    """Níveis reais que a v5 e a v6 mudaram (secção 10, blocos v5 e v6), jogados um a um.

    Cada nível é aberto com os anteriores já concluídos e resolvido com as soluções
    de referência, procuradas pelo id do nível e pela posição do exercício (2.4).
    """

    def open_real_level(self, number: int):
        levels = ui.real_world(1)
        position = [level.number for level in levels].index(number)
        ui.pass_levels(self.state, levels[:position])
        self.build(levels)
        return levels[position]

    async def play_alone(self, level, size=SIZE):
        async with self.app.run_test(size=size) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertIsInstance(screen, LessonScreen)
            self.assertEqual(screen.level.id, level.id)
            await ui.play(pilot, screen, solution=ui.real_solution)
            self.assertEqual(screen.phase, "done")
            self.assertEqual(screen.missed, set())
            self.assertEqual(screen.outcome["stars"], 2)
        self.assertTrue(progress.is_passed(self.state, level.id))

    async def test_real_level_6_has_count_ones_and_is_solved_by_its_reference_solution(self):
        level = self.open_real_level(6)
        self.assertIn("count_ones", ui.code_functions(level))
        await self.play_alone(level)

    async def test_real_level_7_has_only_is_hex_text_and_is_solved_by_the_reference_solution(self):
        # Bloco v6, secção 10: o nível 7 fica só com o `is_hex_text`; o `byte_to_hex` passou para o 9.
        level = self.open_real_level(7)
        self.assertEqual(ui.code_functions(level), ["is_hex_text"])
        await self.play_alone(level)

    async def test_real_level_7_creates_one_file_for_its_only_code_exercise(self):
        # Secção 5: trabalho/<id>/exNN_<função>.py, com NN a posição (base 1) no nível.
        level = self.open_real_level(7)
        await self.play_alone(level)
        folder = self.path.parent / "trabalho" / level.id
        expected = [
            f"ex{index + 1:02d}_{exercise.function}.py"
            for index, exercise in enumerate(level.exercises) if exercise.type == "code"
        ]
        self.assertEqual(len(expected), 1)
        self.assertEqual(sorted(path.name for path in folder.iterdir()), expected)

    async def test_real_level_9_ends_with_byte_to_hex_and_is_solved_by_the_reference_solutions(self):
        # Bloco v6, secção 10: o `byte_to_hex` é o último exercício do nível 9, que fica com
        # exatamente 2 práticos (a missão com `patterns` e o `code`) e sem missão de confirmação.
        level = self.open_real_level(9)
        self.assertEqual(ui.code_functions(level), ["byte_to_hex"])
        last = level.exercises[-1]
        self.assertEqual((last.type, last.function), ("code", "byte_to_hex"))
        practical = [exercise for exercise in level.exercises if exercise.type in ("code", "mission")]
        self.assertEqual(len(practical), 2)
        missions = [exercise for exercise in practical if exercise.type == "mission"]
        self.assertEqual(len(missions), 1)
        self.assertTrue(missions[0].patterns)
        self.assertFalse(missions[0].confirm)
        await self.play_alone(level)

    async def test_real_level_9_creates_the_byte_to_hex_file_at_its_new_position(self):
        level = self.open_real_level(9)
        await self.play_alone(level)
        folder = self.path.parent / "trabalho" / level.id
        expected = f"ex{len(level.exercises):02d}_byte_to_hex.py"
        self.assertTrue(folder.is_dir(), f"o nível 9 não criou a pasta {folder}")
        self.assertEqual(sorted(path.name for path in folder.iterdir()), [expected])

    async def test_real_level_14_is_solved_by_its_reference_solutions_at_80x24(self):
        level = self.open_real_level(14)
        await self.play_alone(level, size=ui.SMALL)


# =============================================================================
# Versão 2 da especificação (alterações marcadas com [v2] nas secções 9.1 a 9.5)
# =============================================================================

SEEDS = (1, 2, 3, 4)
NEAR_RANK_XP = 1490          # a 10 XP de "Analista L1" (1500)


def lines_with(text: str, needle: str) -> list:
    return [line for line in text.splitlines() if needle in line]


def has_number_near(text: str, word: str, number: int) -> bool:
    """O número aparece na mesma linha da palavra, sem outros algarismos pelo meio."""
    after = rf"{word}[^\n\d]*(?<!\d){number}(?!\d)"
    before = rf"(?<!\d){number}(?!\d)[^\n\d]*{word}"
    return re.search(f"(?i){after}|{before}", text) is not None


def has_number(text: str, number: int) -> bool:
    """O número aparece inteiro (não como parte de outro número)."""
    return re.search(rf"(?<!\d){number}(?!\d)", text) is not None


# --- GameApp (9.1) ----------------------------------------------------------------

class TestAppRandomAndPalette(UICase):
    def new_app(self):
        from cyberjogo.ui.app import GameApp

        return GameApp(ui.synthetic_world(), self.state, self.path)

    def test_rng_is_a_random_generator_by_default(self):
        self.assertIsInstance(self.new_app().rng, random.Random)

    def test_default_rng_has_no_fixed_seed(self):
        first = [self.new_app().rng.random() for _ in range(3)]
        second = [self.new_app().rng.random() for _ in range(3)]
        self.assertNotEqual(first, second)

    def test_each_app_has_its_own_rng_and_not_the_global_one(self):
        first, second = self.new_app(), self.new_app()
        self.assertIsNot(first.rng, second.rng)
        self.assertIsNot(first.rng, random)

    def test_command_palette_is_disabled(self):
        from cyberjogo.ui.app import GameApp

        self.assertIs(GameApp.ENABLE_COMMAND_PALETTE, False)
        self.assertIs(self.new_app().ENABLE_COMMAND_PALETTE, False)


# --- opções baralhadas (9.4) --------------------------------------------------------

class TestShuffledChoice(LessonCase):
    def setUp(self):
        super().setUp()
        self.exercise = ui.wide_choice(answer=3)
        self.level = ui.lesson(1, [self.exercise, ui.truefalse(1)])

    def start(self, seed: int):
        return self.fresh([self.level], seed=seed).run_test(size=SIZE)

    async def test_shown_options_is_a_permutation_of_the_option_indexes(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                async with self.start(seed) as pilot:
                    screen = await self.first_question(pilot)
                    self.assertIsInstance(screen.shown_options, tuple)
                    self.assertEqual(sorted(screen.shown_options), [0, 1, 2, 3, 4])

    async def test_option_at_each_position_has_the_text_given_by_shown_options(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                async with self.start(seed) as pilot:
                    screen = await self.first_question(pilot)
                    texts = ui.option_texts(screen)
                    self.assertEqual(len(texts), 5)
                    for position, original in enumerate(screen.shown_options):
                        self.assertIn(self.exercise.options[original], texts[position])

    async def test_position_that_maps_to_the_answer_is_right_whatever_the_order(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                async with self.start(seed) as pilot:
                    screen = await self.first_question(pilot)
                    position = screen.shown_options.index(self.exercise.answer)
                    await ui.choose_option(pilot, screen, position)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, set())
                    self.assertEqual(self.saved()["session"]["queue"], [1])

    async def test_every_other_position_is_wrong(self):
        # Uma posição errada por arranque; em conjunto cobrem as quatro posições erradas.
        for wrong_original in (0, 1, 2, 4):
            with self.subTest(wrong_original=wrong_original):
                async with self.start(seed=wrong_original + 10) as pilot:
                    screen = await self.first_question(pilot)
                    position = screen.shown_options.index(wrong_original)
                    await ui.choose_option(pilot, screen, position)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, {0})
                    self.assertEqual(self.saved()["session"]["queue"], [1, 0])

    async def test_grading_uses_the_original_index_and_not_the_position(self):
        # Escolhe a posição com o número da resposta certa (3): só está certo
        # se a opção certa lá estiver. Pelo menos uma semente tem de a ter noutro sítio.
        moved = 0
        for seed in range(20, 26):
            with self.subTest(seed=seed):
                async with self.start(seed) as pilot:
                    screen = await self.first_question(pilot)
                    right_there = screen.shown_options[self.exercise.answer] == self.exercise.answer
                    moved += 0 if right_there else 1
                    await ui.choose_option(pilot, screen, self.exercise.answer)
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, set() if right_there else {0})
        self.assertGreater(moved, 0, "em seis sementes a opção certa ficou sempre na posição original")

    async def test_right_answer_text_in_the_feedback_is_the_right_option(self):
        async with self.start(seed=5) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            self.assertIn(self.exercise.options[self.exercise.answer], feedback_text(screen))


class TestShuffleOverManyQuestions(LessonCase):
    """Seis perguntas `choice` seguidas, todas com a resposta certa no índice 3."""

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.wide_choice(answer=3, number=n) for n in range(1, 7)])

    async def orders(self, seed: int) -> list:
        """Joga a lição sem erros e devolve o shown_options de cada pergunta."""
        seen = []
        async with self.fresh([self.level], seed=seed).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            while screen.phase != "done":
                seen.append(tuple(screen.shown_options))
                await ui.answer_current(pilot, screen)
                await pilot.press("enter")
                await pilot.pause()
            self.assertEqual(screen.missed, set())
        return seen

    async def test_right_answer_appears_in_more_than_one_position(self):
        seen = await self.orders(seed=7)
        self.assertEqual(len(seen), 6)
        for shown in seen:
            self.assertEqual(sorted(shown), [0, 1, 2, 3, 4])
        self.assertGreater(len({shown.index(3) for shown in seen}), 1)
        self.assertGreater(len(set(seen)), 1, "as opções apareceram sempre pela mesma ordem")

    async def test_order_comes_from_the_app_rng(self):
        # A mesma semente dá a mesma sequência; outra semente dá outra.
        first = await self.orders(seed=11)
        again = await self.orders(seed=11)
        other = await self.orders(seed=12)
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)


class TestShownOptionsElsewhere(LessonCase):
    async def test_shown_options_is_empty_for_the_other_types(self):
        level = ui.lesson(1, [ui.wide_choice(), ui.truefalse(1), ui.short(), ui.order(),
                              ui.mission_confirm(), ui.code()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertEqual(len(screen.shown_options), 5)
            for expected_type in ("truefalse", "short", "order", "mission", "code"):
                await ui.answer_current(pilot, screen)
                await pilot.press("enter")
                await ui.settle(pilot)
                with self.subTest(type=expected_type):
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(ui.current_exercise(screen).type, expected_type)
                    self.assertEqual(screen.shown_options, ())

    async def test_truefalse_order_is_fixed_whatever_the_seed(self):
        level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2)])
        for seed in SEEDS:
            with self.subTest(seed=seed):
                async with self.fresh([level], seed=seed).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    texts = ui.option_texts(screen)
                    self.assertEqual(len(texts), 2)
                    self.assertIn("Verdadeiro", texts[0])
                    self.assertIn("Falso", texts[1])
                    self.assertEqual(screen.shown_options, ())

    async def test_truefalse_first_position_means_true(self):
        # Afirmação 1 é verdadeira, afirmação 2 é falsa: a posição 0 acerta só na primeira.
        level = ui.lesson(1, [ui.truefalse(1), ui.truefalse(2)])
        async with self.build([level], seed=3).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.choose_option(pilot, screen, 0)
            await ui.settle(pilot)
            self.assertEqual(screen.missed, set())
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.choose_option(pilot, screen, 0)
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {1})


# --- sem resposta acidental (9.4) -----------------------------------------------------

class TestNoAccidentalAnswer(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.wide_choice(), ui.truefalse(1), ui.wide_choice(number=2), ui.truefalse(2)])
        self.build([self.level, ui.lesson(2)])

    def highlighted(self, screen):
        return ui.answer_options(screen).highlighted

    def assert_nothing_answered(self, screen, queue: list) -> None:
        self.assertEqual(screen.phase, "question")
        self.assertEqual(screen.queue, queue)
        self.assertEqual(screen.missed, set())
        self.assertIsNone(self.state["session"])
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())

    async def test_choice_after_the_last_card_has_no_highlighted_option(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.settle(pilot)
            self.assertIsNone(self.highlighted(screen))

    async def test_truefalse_after_the_last_card_has_no_highlighted_option(self):
        level = ui.lesson(1, [ui.truefalse(1), ui.wide_choice()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.settle(pilot)
            self.assertIsNone(self.highlighted(screen))

    async def test_enter_without_a_highlighted_option_does_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assert_nothing_answered(screen, [0, 1, 2, 3])
            await pilot.press("enter", "enter")
            await ui.settle(pilot)
            self.assert_nothing_answered(screen, [0, 1, 2, 3])
            self.assertIsNone(self.highlighted(screen))

    async def test_enter_on_a_truefalse_without_a_highlighted_option_does_nothing(self):
        level = ui.lesson(1, [ui.truefalse(1), ui.wide_choice()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assert_nothing_answered(screen, [0, 1])

    async def test_double_enter_on_the_last_card_does_not_answer_the_first_question(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "card")
            self.assertEqual(len(self.level.cards), 1)
            await pilot.press("enter", "enter")
            await ui.settle(pilot)
            self.assert_nothing_answered(screen, [0, 1, 2, 3])

    async def test_question_still_works_after_an_ignored_enter(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1, 2, 3])

    async def test_question_after_a_feedback_has_no_highlighted_option(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            for expected_type in ("truefalse", "choice", "truefalse"):
                await ui.answer_current(pilot, screen)
                await pilot.press("enter")
                await ui.settle(pilot)
                with self.subTest(next=expected_type, index=screen.queue[0]):
                    self.assertEqual(screen.phase, "question")
                    self.assertEqual(ui.current_exercise(screen).type, expected_type)
                    self.assertIsNone(self.highlighted(screen))

    async def test_double_enter_on_the_feedback_does_not_answer_the_next_truefalse(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter", "enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 2, 3])
            self.assertEqual(screen.missed, set())
            self.assertEqual(self.saved()["session"]["queue"], [1, 2, 3])

    async def test_double_enter_on_the_feedback_does_not_answer_the_next_choice(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            await ui.answer_current(pilot, screen, correctly=False)
            await pilot.press("enter", "enter", "enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [2, 3, 1])
            self.assertEqual(screen.missed, {1})
            self.assertEqual(self.saved()["session"]["queue"], [2, 3, 1])

    async def test_resumed_choice_has_no_highlighted_option_and_ignores_enter(self):
        progress.save_session(self.state, self.level.id, [2, 3, 0], [0], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertIsNone(self.highlighted(screen))
            await pilot.press("enter", "enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [2, 3, 0])
            self.assertEqual(screen.missed, {0})
            self.assertEqual(self.state["session"]["queue"], [2, 3, 0])
        self.assertFalse(self.path.exists())

    async def test_resumed_truefalse_has_no_highlighted_option_and_ignores_enter(self):
        progress.save_session(self.state, self.level.id, [1, 2], [], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertIsNone(self.highlighted(screen))
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 2])
            self.assertEqual(screen.missed, set())
        self.assertFalse(self.path.exists())

    async def test_double_enter_on_the_map_does_not_answer_a_resumed_question(self):
        progress.save_session(self.state, self.level.id, [1, 2], [], FIXED_NOW)
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            await pilot.press("enter", "enter")
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertIsInstance(screen, LessonScreen)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 2])

    async def test_first_down_highlights_the_first_option(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("down")
            await ui.settle(pilot)
            self.assertEqual(self.highlighted(screen), 0)
            self.assertEqual(screen.phase, "question")

    async def test_down_then_enter_answers_the_first_shown_option_of_a_choice(self):
        # Com sementes diferentes a primeira opção ora é a certa ora não é.
        outcomes = set()
        for seed in range(30, 38):
            with self.subTest(seed=seed):
                async with self.fresh([self.level], seed=seed).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    first_is_right = screen.shown_options[0] == self.level.exercises[0].answer
                    outcomes.add(first_is_right)
                    await pilot.press("down", "enter")
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, set() if first_is_right else {0})
            if outcomes == {True, False}:
                break
        self.assertIn(False, outcomes, "a primeira opção mostrada foi sempre a certa")

    async def test_down_then_enter_answers_true_on_a_truefalse(self):
        for number, expected_missed in ((1, set()), (2, {0})):       # 1 é verdadeira, 2 é falsa
            with self.subTest(statement=number):
                level = ui.lesson(1, [ui.truefalse(number), ui.wide_choice()])
                async with self.fresh([level]).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    await pilot.press("down", "enter")
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, expected_missed)

    async def test_two_downs_then_enter_answers_false_on_a_truefalse(self):
        level = ui.lesson(1, [ui.truefalse(2), ui.wide_choice()])   # a afirmação 2 é falsa
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("down", "down", "enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())


# --- a resposta dada aparece no feedback de uma resposta errada (9.4) -------------------

class TestWrongAnswerFeedback(LessonCase):
    async def test_wrong_choice_shows_the_chosen_option_before_the_right_one(self):
        exercise = ui.wide_choice(answer=3)
        level = ui.lesson(1, [exercise, ui.truefalse(1)])
        for wrong_original in (0, 4):
            with self.subTest(chosen=exercise.options[wrong_original]):
                async with self.fresh([level], seed=wrong_original + 40).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    await ui.choose_option(pilot, screen, screen.shown_options.index(wrong_original))
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "feedback")
                    shown = feedback_text(screen)
                    chosen, right = exercise.options[wrong_original], exercise.options[3]
                    self.assertIn(chosen, shown)
                    self.assertIn(right, shown)
                    self.assertLess(shown.index(chosen), shown.index(right))
                    for other in set(exercise.options) - {chosen, right}:
                        self.assertNotIn(other, shown)

    async def test_wrong_truefalse_shows_the_chosen_option(self):
        # Afirmação verdadeira respondida com Falso, e falsa respondida com Verdadeiro.
        for number, chosen in ((1, "Falso"), (2, "Verdadeiro")):
            with self.subTest(statement=number):
                level = ui.lesson(1, [ui.truefalse(number), ui.wide_choice()])
                async with self.fresh([level]).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    await ui.answer_current(pilot, screen, correctly=False)
                    self.assertEqual(screen.missed, {0})
                    self.assertIn(chosen, feedback_text(screen))

    async def test_wrong_short_answer_shows_the_typed_text_before_the_right_answer(self):
        level = ui.lesson(1, [ui.short(), ui.truefalse(1)])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.query_one("#answer", Input).value = "PALPITE-ERRADO-42"
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, {0})
            shown = feedback_text(screen)
            self.assertIn("PALPITE-ERRADO-42", shown)
            self.assertIn(ui.SHORT_ANSWER, shown)
            self.assertLess(shown.index("PALPITE-ERRADO-42"), shown.index(ui.SHORT_ANSWER))


# --- pistas e relatório ao mudar de exercício prático (9.4; mutante U9) -----------------

class TestPracticalExercisesInARow(LessonCase):
    async def use_hints_and_run(self, pilot, screen) -> None:
        await pilot.press("f2", "f2")
        await ui.settle(pilot)
        self.assertEqual(screen.hints_shown, 2)
        await self.run_code(pilot, screen)
        self.assertFalse(screen.last_report.passed)

    async def test_second_code_exercise_starts_without_hints_and_without_report(self):
        level = ui.lesson(1, [ui.code(), ui.second_code()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.use_hints_and_run(pilot, screen)
            await ui.answer_current(pilot, screen)             # resolve o primeiro
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1])
            self.assertEqual(screen.code_path, self.path.parent / "trabalho" / level.id / "ex02_is_odd.py")
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)
            shown = ui.screen_text(screen)
            for hint in ("PISTA-UM", "PISTA-DOIS", "PISTA-TRES"):
                self.assertNotIn(hint, shown)
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            self.assertIn("PISTA-TRES", ui.screen_text(screen))
            self.assertNotIn("PISTA-UM", ui.screen_text(screen))

    async def test_second_code_exercise_after_a_skip_starts_clean(self):
        level = ui.lesson(1, [ui.code(), ui.second_code()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.use_hints_and_run(pilot, screen)
            await pilot.press("f8", "enter")
            await ui.settle(pilot)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [1, 0])
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)

    async def test_mission_after_a_code_exercise_starts_clean(self):
        level = ui.lesson(1, [ui.code(), ui.mission_patterns()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.use_hints_and_run(pilot, screen)
            await pilot.press("f8", "enter")
            await ui.settle(pilot)
            self.assertEqual(ui.current_exercise(screen).type, "mission")
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)
            self.assertNotIn("PISTA-UM", ui.screen_text(screen))
            self.assertNotIn("PISTA-DA-MISSAO", ui.screen_text(screen))

    async def test_code_after_a_mission_starts_without_the_mission_hint(self):
        level = ui.lesson(1, [ui.mission_patterns(), ui.code()])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f2")
            await ui.settle(pilot)
            self.assertEqual(screen.hints_shown, 1)
            await ui.answer_current(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertEqual(ui.current_exercise(screen).type, "code")
            self.assertEqual(screen.hints_shown, 0)
            self.assertIsNone(screen.last_report)
            self.assertNotIn("PISTA-DA-MISSAO", ui.screen_text(screen))


# --- f4 com um editor que não pode ser lançado (9.4, 9.5; mutante U6) --------------------

MISSING_EDITOR = "/nao/existe/editor-do-cyberjogo --espera"
UNSPLITTABLE_EDITOR = 'editor "aspas por fechar'


class TestF4EditorFailures(LessonCase):
    """O piloto não permite suspender a aplicação: é um dos caminhos de falha da especificação."""

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(), ui.truefalse(1)])
        self.build([self.level])
        self.expected_path = self.path.parent / "trabalho" / self.level.id / "ex01_is_even.py"

    async def assert_still_playable(self, pilot, screen) -> None:
        self.assertIs(self.app.screen, screen)
        self.assertEqual(screen.phase, "question")
        self.assertEqual(screen.queue, [0, 1])
        self.assertEqual(screen.missed, set())
        self.assertFalse(self.path.exists())
        await pilot.press("f2")
        await ui.settle(pilot)
        self.assertEqual(screen.hints_shown, 1)
        await ui.answer_current(pilot, screen)
        self.assertEqual(screen.phase, "feedback")
        self.assertEqual(screen.missed, set())

    async def test_f4_with_a_missing_editor_program_shows_the_path_in_the_feedback(self):
        os.environ["CYBERJOGO_EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIn(str(self.expected_path), feedback_text(screen))
            await self.assert_still_playable(pilot, screen)

    async def test_f4_with_a_missing_program_in_editor_variable_shows_the_path(self):
        os.environ["EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIn(str(self.expected_path), feedback_text(screen))
            await self.assert_still_playable(pilot, screen)

    async def test_f4_twice_with_a_missing_editor_program_does_not_break(self):
        os.environ["CYBERJOGO_EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4", "f4")
            await ui.settle(pilot)
            await self.assert_still_playable(pilot, screen)

    async def test_f4_with_an_unsplittable_editor_value_is_treated_as_no_editor(self):
        os.environ["CYBERJOGO_EDITOR"] = UNSPLITTABLE_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIn(str(self.expected_path), ui.screen_text(screen))
            await self.assert_still_playable(pilot, screen)

    async def test_f4_does_not_change_the_player_file(self):
        os.environ["CYBERJOGO_EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            await self.first_question(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertEqual(self.expected_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)


class TestF4EditorFailuresOnTheWorldBoss(UICase):
    def setUp(self):
        super().setUp()
        self.boss = ui.world_boss(10)
        self.build([self.boss])
        self.delivery = self.path.parent / "entregas" / f"{self.boss.id}.md"

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def assert_still_usable(self, pilot, screen) -> None:
        self.assertIs(self.app.screen, screen)
        self.assertEqual(screen.phase, "open")
        self.assertIsNone(screen.outcome)
        self.assertEqual(self.state["world_bosses"], {})
        self.assertFalse(self.path.exists())
        await ui.deliver_world_boss(pilot, screen)
        self.assertEqual(screen.phase, "done")
        self.assertEqual(self.state["xp"], 400)

    async def test_f4_with_a_missing_editor_program_shows_the_delivery_path_in_the_feedback(self):
        os.environ["CYBERJOGO_EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIn(str(self.delivery), feedback_text(screen))
            await self.assert_still_usable(pilot, screen)

    async def test_f4_with_an_unsplittable_editor_value_is_treated_as_no_editor(self):
        os.environ["CYBERJOGO_EDITOR"] = UNSPLITTABLE_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIn(str(self.delivery), ui.screen_text(screen))
            await self.assert_still_usable(pilot, screen)

    async def test_f4_does_not_change_the_delivery_file(self):
        os.environ["CYBERJOGO_EDITOR"] = MISSING_EDITOR
        async with self.app.run_test(size=SIZE) as pilot:
            await self.open_boss(pilot)
            before = self.delivery.read_bytes()
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertEqual(self.delivery.read_bytes(), before)


# --- texto do resultado (9.4) -----------------------------------------------------------

class TestResultText(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1)                              # 2 exercícios
        self.others = [ui.lesson(2), ui.lesson(3)]
        self.build([self.level, *self.others])

    def give_xp(self, amount: int) -> None:
        """XP com o lançamento correspondente no ledger (invariante da secção 6.1)."""
        self.state["xp"] += amount
        self.state["ledger"].append({"ts": FIXED_STAMP, "event": "level", "ref": "x", "xp_delta": amount})

    async def finish(self, pilot, wrong_first: int = 0):
        await ui.open_level(pilot, self.app, self.level.id)
        screen = self.app.screen
        self.assertIsInstance(screen, LessonScreen)
        await ui.play(pilot, screen, wrong_first=wrong_first)
        self.assertEqual(screen.phase, "done")
        return screen

    async def test_result_shows_the_new_rank_when_the_rank_goes_up(self):
        self.give_xp(NEAR_RANK_XP)
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot)
            self.assertEqual(screen.outcome["rank_before"], "Estagiário")
            self.assertEqual(screen.outcome["rank_after"], "Analista L1")
            self.assertIn("Analista L1", ui.screen_text(screen))
        self.assertEqual(self.state["xp"], 1510)

    async def test_result_shows_the_rank_reached_at_a_higher_threshold(self):
        self.give_xp(3990)                                     # a 10 XP de "Analista L2" (4000)
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot)
            self.assertEqual(screen.outcome["rank_after"], "Analista L2")
            self.assertIn("Analista L2", ui.screen_text(screen))

    async def test_result_shows_the_week_after_counting_this_level(self):
        from cyberjogo import weekly

        weekly.set_goal(self.state["weekly"], 9)
        ui.pass_lessons(self.state, self.others)               # 2 níveis já contam nesta semana
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot)
            self.assertTrue(screen.outcome["week_counted"])
            self.assertIn("Semana: 3/9", ui.screen_text(screen))

    async def test_result_of_the_first_level_of_the_week_shows_one_done(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot)
            self.assertIn("Semana: 1/6", ui.screen_text(screen))

    async def test_result_of_a_failed_attempt_shows_the_week_unchanged(self):
        from cyberjogo import weekly

        weekly.set_goal(self.state["weekly"], 9)
        ui.pass_lessons(self.state, self.others)
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot, wrong_first=1)   # 1 de 2 à primeira: 50 %
            self.assertFalse(screen.outcome["passed"])
            self.assertIn("Semana: 2/9", ui.screen_text(screen))

    async def test_result_of_a_failed_attempt_shows_the_minimum_and_the_links(self):
        # 9.4 [v4]: as ligações do nível aparecem também quando a tentativa não passa
        # (revoga a regra [v2] "nenhuma ligação"); os 70% continuam lá.
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot, wrong_first=1)
            self.assertFalse(screen.outcome["passed"])
            shown = ui.screen_text(screen)
            self.assertIn("70%", shown)
            self.assertIn(ui.LINK_URL, shown)

    async def test_links_are_not_on_the_screen_before_the_result(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            await ui.open_level(pilot, self.app, self.level.id)
            screen = self.app.screen
            await ui.skip_cards(pilot, screen)
            self.assertEqual(screen.phase, "question")
            self.assertNotIn(ui.LINK_URL, ui.screen_text(screen))

    async def test_result_of_a_passed_attempt_shows_the_link_urls(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = await self.finish(pilot)
            self.assertTrue(screen.outcome["passed"])
            self.assertIn(ui.LINK_URL, ui.screen_text(screen))


class TestZoneBossResultText(LessonCase):
    def setUp(self):
        super().setUp()
        self.before, self.boss = ui.lesson(4), ui.zone_boss(5, size=4)
        ui.pass_lessons(self.state, [self.before])
        self.build([self.before, self.boss, ui.lesson(6)])

    def bonus_lines(self, screen) -> list:
        """Linhas do resultado que falam do bónus de 20 XP da primeira tentativa."""
        return [line for line in ui.screen_text(screen).splitlines()
                if re.search(r"20\s*XP", line) and "primeira" in line.lower()]

    async def attempt(self, pilot, wrong_first: int):
        screen = await self.open_highlighted(pilot)
        self.assertEqual(screen.level.id, self.boss.id)
        await ui.play(pilot, screen, wrong_first=wrong_first)
        self.assertEqual(screen.phase, "done")
        return screen

    async def test_failed_boss_result_shows_the_minimum_percentage(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.attempt(pilot, wrong_first=2)  # 2 de 4 à primeira: 50 %
            self.assertFalse(screen.outcome["passed"])
            self.assertIn("70%", ui.screen_text(screen))
            self.assertNotIn("FLAG{sintetica_5}", ui.screen_text(screen))

    async def test_boss_passed_at_the_second_attempt_mentions_the_first_attempt_bonus(self):
        async with self.app.run_test(size=SIZE) as pilot:
            first = await self.attempt(pilot, wrong_first=2)
            self.assertFalse(first.outcome["passed"])
            await pilot.press("enter")
            await ui.settle(pilot)
            second = await self.attempt(pilot, wrong_first=0)
            self.assertTrue(second.outcome["passed"])
            self.assertEqual(second.outcome["xp"], 60)
            self.assertNotEqual(self.bonus_lines(second), [], ui.screen_text(second))


# --- mapa (9.2) --------------------------------------------------------------------------

class TestMapVersionTwo(UICase):
    def setUp(self):
        super().setUp()
        self.levels = [ui.lesson(1, [ui.truefalse(1), ui.truefalse(2), ui.truefalse(3)]), ui.lesson(2), ui.lesson(3)]
        # Valores escolhidos para o número de congelamentos não se confundir com outro.
        self.state["weekly"].update({"goal": 9, "active_weeks": 37})

    def all_lines(self, screen) -> dict:
        options = ui.level_options(screen)
        return {option_id: ui.plain(options.get_option(option_id).prompt) for option_id in ui.option_ids(screen)}

    async def test_summary_shows_the_number_of_freezes(self):
        for freezes in (2, 1):
            with self.subTest(freezes=freezes):
                self.state["weekly"]["freezes"] = freezes
                async with self.build(self.levels).run_test(size=SIZE) as pilot:
                    await ui.settle(pilot)
                    summary = self.app.screen.summary
                    self.assertTrue(has_number_near(summary, "congelamento", freezes), summary)

    async def test_summary_shows_zero_freezes(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            summary = self.app.screen.summary
            self.assertTrue(has_number_near(summary, "congelamento", 0), summary)

    async def test_level_with_a_usable_session_is_marked_as_half_done(self):
        progress.save_session(self.state, self.levels[0].id, [2, 0], [0], FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            lines = self.all_lines(self.app.screen)
            self.assertIn("a meio", lines[self.levels[0].id])
            for option_id, line in lines.items():
                if option_id != self.levels[0].id:
                    with self.subTest(option=option_id):
                        self.assertNotIn("a meio", line)

    async def test_mark_follows_the_level_of_the_session(self):
        ui.pass_lessons(self.state, self.levels[:1])
        progress.save_session(self.state, self.levels[1].id, [1], [], FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            lines = self.all_lines(self.app.screen)
            self.assertIn("a meio", lines[self.levels[1].id])
            self.assertNotIn("a meio", lines[self.levels[0].id])
            self.assertNotIn("a meio", lines[self.levels[2].id])

    async def test_no_level_is_marked_without_a_session(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            for option_id, line in self.all_lines(self.app.screen).items():
                with self.subTest(option=option_id):
                    self.assertNotIn("a meio", line)

    async def test_unusable_session_marks_no_level(self):
        # Índice fora dos exercícios do nível: progress.get_session não a aceita.
        self.state["session"] = {"level_id": self.levels[0].id, "queue": [7], "missed": [], "saved_at": FIXED_STAMP}
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            for option_id, line in self.all_lines(self.app.screen).items():
                with self.subTest(option=option_id):
                    self.assertNotIn("a meio", line)

    async def test_mark_appears_after_leaving_a_lesson_half_way_and_goes_when_it_ends(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.skip_cards(pilot, screen)
            await ui.answer_current(pilot, screen)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertIn("a meio", self.all_lines(self.app.screen)[self.levels[0].id])
            resumed = await self.open_highlighted(pilot)
            await ui.play(pilot, resumed)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertNotIn("a meio", self.all_lines(self.app.screen)[self.levels[0].id])


# --- ecrã da semana e inventário (9.3) ----------------------------------------------------

class TestWeeklyScreenText(UICase):
    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()
        ui.pass_lessons(self.state, self.levels[:4])           # 4 feitos esta semana
        self.state["weekly"].update({"goal": 17, "streak": 13, "active_weeks": 38, "freezes": 2})

    async def open_weekly(self, pilot):
        from cyberjogo.ui.app import WeeklyScreen

        await ui.settle(pilot)
        await pilot.press("s")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, WeeklyScreen)
        return self.app.screen

    async def weekly_text(self) -> str:
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            return (await self.open_weekly(pilot)).text

    async def test_text_shows_goal_done_streak_and_active_weeks(self):
        text = await self.weekly_text()
        for label, number in (("objetivo", 17), ("feitos esta semana", 4),
                              ("semanas seguidas", 13), ("semanas ativas", 38)):
            with self.subTest(value=label):
                self.assertTrue(has_number(text, number), text)

    async def test_text_follows_the_levels_done_this_week(self):
        ui.pass_lessons(self.state, self.levels[5:9])          # mais 4: 8 feitos
        text = await self.weekly_text()
        self.assertTrue(has_number(text, 8), text)

    async def test_text_follows_the_streak_and_the_active_weeks(self):
        self.state["weekly"].update({"streak": 15, "active_weeks": 39})
        text = await self.weekly_text()
        self.assertTrue(has_number(text, 15), text)
        self.assertTrue(has_number(text, 39), text)
        self.assertFalse(has_number(text, 13), text)
        self.assertFalse(has_number(text, 38), text)

    async def test_text_shows_the_number_of_freezes(self):
        for freezes in (2, 1, 0):
            with self.subTest(freezes=freezes):
                self.state["weekly"]["freezes"] = freezes
                text = await self.weekly_text()
                self.assertTrue(has_number_near(text, "congelamento", freezes), text)

    async def test_text_shows_the_pause_state(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_weekly(pilot)
            off = screen.text
            await pilot.press("p")
            await ui.settle(pilot)
            on = self.app.screen.text
            self.assertIs(self.state["weekly"]["paused"], True)
            self.assertNotEqual(on, off)
            self.assertIn("pausa", on.lower())

    async def test_text_of_a_paused_week_differs_when_opened(self):
        unpaused = await self.weekly_text()
        self.state["weekly"].update({"paused": True, "pause_mark": True})
        paused = await self.weekly_text()
        self.assertNotEqual(paused, unpaused)
        self.assertIn("pausa", paused.lower())


class TestInventoryActiveTitle(UICase):
    TITLE_A, TITLE_B = "TITULO-ALFA", "TITULO-BETA"

    def setUp(self):
        from cyberjogo import rewards

        super().setUp()
        self.boss_a = ui.world_boss(10, world=1, title=self.TITLE_A)
        self.boss_b = ui.world_boss(20, world=2, title=self.TITLE_B)
        self.build([ui.lesson(9), self.boss_a, ui.lesson(11, world=2), self.boss_b])
        rewards.record_world_boss(self.state, self.boss_a.id, FIXED_NOW)
        rewards.record_world_boss(self.state, self.boss_b.id, FIXED_NOW)

    async def title_lines(self, pilot, active) -> tuple:
        """Linhas do inventário que falam de cada título, com o título ativo dado."""
        from cyberjogo.ui.app import InventoryScreen

        self.state["active_title"] = active
        await ui.settle(pilot)
        await pilot.press("i")
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, InventoryScreen)
        lines_a, lines_b = lines_with(screen.text, self.TITLE_A), lines_with(screen.text, self.TITLE_B)
        await pilot.press("escape")
        await ui.settle(pilot)
        self.assertNotEqual(lines_a, [])
        self.assertNotEqual(lines_b, [])
        return lines_a, lines_b

    async def test_mark_is_on_the_active_title_and_only_on_it(self):
        async with self.app.run_test(size=SIZE) as pilot:
            a_when_a, b_when_a = await self.title_lines(pilot, self.boss_a.id)
            a_when_b, b_when_b = await self.title_lines(pilot, self.boss_b.id)
            a_when_none, b_when_none = await self.title_lines(pilot, None)
        # A linha de um título muda quando ele passa a ser o ativo...
        self.assertNotEqual(a_when_a, a_when_none)
        self.assertNotEqual(b_when_b, b_when_none)
        # ...e não muda quando o ativo é o outro.
        self.assertEqual(a_when_b, a_when_none)
        self.assertEqual(b_when_a, b_when_none)

    async def test_with_one_title_the_active_line_differs_from_the_same_title_inactive(self):
        self.state["inventory"]["titles"] = [self.boss_a.id]
        self.state["inventory"]["lab_nodes"] = [self.boss_a.id]
        async with self.app.run_test(size=SIZE) as pilot:
            active, _ = await self.title_lines_single(pilot, self.boss_a.id)
            inactive, _ = await self.title_lines_single(pilot, None)
        self.assertNotEqual(active, inactive)

    async def title_lines_single(self, pilot, active) -> tuple:
        from cyberjogo.ui.app import InventoryScreen

        self.state["active_title"] = active
        await ui.settle(pilot)
        await pilot.press("i")
        await ui.settle(pilot)
        screen = self.app.screen
        self.assertIsInstance(screen, InventoryScreen)
        lines = lines_with(screen.text, self.TITLE_A)
        self.assertNotEqual(lines, [])
        self.assertEqual(lines_with(screen.text, self.TITLE_B), [])
        await pilot.press("escape")
        await ui.settle(pilot)
        return lines, screen.text


# --- boss de mundo (9.5) -------------------------------------------------------------------

class TestWorldBossVersionTwo(UICase):
    def setUp(self):
        super().setUp()
        self.boss = ui.world_boss(10)
        self.build([self.boss, ui.lesson(1, world=2)])

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        await ui.settle(pilot)
        await ui.open_level(pilot, self.app, self.boss.id)
        screen = self.app.screen
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def deliver(self, pilot, screen) -> None:
        await ui.deliver_world_boss(pilot, screen)

    async def deliver_and_reopen(self, pilot):
        """Entrega o boss e reabre o ecrã: só aí há campos para a nota (9.5 [v4])."""
        screen = await self.open_boss(pilot)
        await self.deliver(pilot, screen)
        await pilot.press("enter")
        again = await self.open_boss(pilot)
        self.assertEqual(again.phase, "open")
        return again

    async def test_reopening_after_delivery_shows_the_delivery_date(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("enter")
            ui.set_clock(self.app, LATER)                      # dois dias depois
            again = await self.open_boss(pilot)
            self.assertEqual(again.phase, "open")
            shown = ui.screen_text(again)
            self.assertIn("2026-01-07", shown)
            self.assertNotIn("2026-01-09", shown)

    async def test_delivery_date_follows_the_day_of_the_delivery(self):
        other_day = datetime(2026, 2, 14, 23, 30, 0)
        async with self.build(self.levels, now=other_day).run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await self.deliver(pilot, screen)
            await pilot.press("enter")
            again = await self.open_boss(pilot)
            self.assertIn("2026-02-14", ui.screen_text(again))

    async def test_no_delivery_date_before_the_first_delivery(self):
        async with self.app.run_test(size=SIZE) as pilot:
            ui.set_clock(self.app, LATER)
            screen = await self.open_boss(pilot)
            self.assertIsNone(re.search(r"\d{4}-\d{2}-\d{2}", ui.screen_text(screen)))

    async def test_grade_and_note_are_stored_without_surrounding_spaces(self):
        async with self.app.run_test(size=SIZE) as pilot:
            again = await self.deliver_and_reopen(pilot)
            await ui.save_grade(pilot, again, grade="  15 ", note="  Falta o plano.  ")
            self.assertEqual(again.phase, "done")
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("15", "Falta o plano."))

    async def test_clearing_the_fields_later_replaces_the_stored_values(self):
        async with self.app.run_test(size=SIZE) as pilot:
            again = await self.deliver_and_reopen(pilot)
            await ui.save_grade(pilot, again, grade="15", note="Falta o plano.")
            entry = self.state["world_bosses"][self.boss.id]
            self.assertEqual((entry["grade"], entry["note"]), ("15", "Falta o plano."))
            await pilot.press("enter")
            third = await self.open_boss(pilot)
            await ui.save_grade(pilot, third, grade="", note="   ")
        entry = self.state["world_bosses"][self.boss.id]
        self.assertEqual((entry["grade"], entry["note"]), ("", ""))


# === Ronda 3: precisões [v3] das secções 9.4 e 9.5 ==========================================

UNKNOWN_PROGRAM = "editor-inexistente-do-cyberjogo --espera"     # nome de programa, não um caminho
BLANK_PASTES = ("", "   ", " \n\t \n")


def no_suspend(app) -> None:
    """Troca `app.suspend` por um gestor de contexto que não faz nada (o piloto não suspende).

    Secções 9.4 e 9.5 [v4]: a suspensão para o editor é feita com `with self.app.suspend():`
    e os testes substituem `app.suspend` por um gestor de contexto vazio.
    """
    app.suspend = contextlib.nullcontext


# --- missão: f5 sem nada colado não mexe no #feedback (9.4 [v3]) ------------------------------

class TestMissionEmptyPasteKeepsTheFeedback(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.mission_patterns(), ui.truefalse(1)])
        self.build([self.level])

    async def press_f5_with(self, pilot, screen, text: str) -> None:
        await ui.paste_text(pilot, screen, text)
        await pilot.press("f5")
        await ui.settle(pilot)

    def assert_untouched(self, screen) -> None:
        self.assertEqual(screen.phase, "question")
        self.assertEqual(screen.queue, [0, 1])
        self.assertEqual(screen.missed, set())

    async def test_f5_with_an_empty_or_blank_paste_keeps_the_feedback_of_a_new_question(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            before = feedback_text(screen)
            for text in BLANK_PASTES:
                with self.subTest(paste=text):
                    await self.press_f5_with(pilot, screen, text)
                    self.assert_untouched(screen)
                    self.assertEqual(feedback_text(screen), before)
        self.assertFalse(self.path.exists())

    async def test_empty_paste_does_not_show_the_message_of_a_wrong_paste(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_with(pilot, screen, "")
            after_empty = feedback_text(screen)
            await self.press_f5_with(pilot, screen, "isto não é o que foi pedido")
            after_wrong = feedback_text(screen)
            self.assert_untouched(screen)
            self.assertNotEqual(after_wrong.strip(), "")
            self.assertNotEqual(after_empty, after_wrong)

    async def test_f5_with_an_empty_or_blank_paste_keeps_the_feedback_of_a_previous_wrong_paste(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_with(pilot, screen, "isto não é o que foi pedido")
            before = feedback_text(screen)
            self.assertNotEqual(before.strip(), "")
            for text in BLANK_PASTES:
                with self.subTest(paste=text):
                    await self.press_f5_with(pilot, screen, text)
                    self.assert_untouched(screen)
                    self.assertEqual(feedback_text(screen), before)
        self.assertFalse(self.path.exists())

    async def test_mission_can_still_be_passed_after_an_empty_paste(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.press_f5_with(pilot, screen, "  ")
            await self.press_f5_with(pilot, screen, ui.MISSION_PASTE)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())


# --- code: o ficheiro desapareceu com o exercício aberto (9.4 [v3]) ---------------------------

ALWAYS_TRUE = ui.ALWAYS_TRUE      # passa um check e falha o outro


class TestCodeFileDeletedWhileOpen(LessonCase):
    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(), ui.truefalse(1)])
        self.build([self.level])

    async def press_and_wait_for_the_file(self, pilot, screen, key: str) -> None:
        await pilot.press(key)
        back = await ui.wait_until(pilot, screen.code_path.exists, seconds=5.0)
        self.assertTrue(back, f"{key} não voltou a criar o ficheiro")
        await ui.settle(pilot)

    async def assert_no_new_report(self, pilot, screen, report) -> None:
        """Dá tempo a uma execução indevida para acabar e confirma que não houve nenhuma."""
        changed = await ui.wait_until(pilot, lambda: screen.last_report != report, seconds=1.5)
        self.assertFalse(changed, f"f5 correu os testes: {screen.last_report}")

    async def test_f5_recreates_the_file_with_the_starter_and_does_not_run(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f5")
            self.assertEqual(screen.code_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            await self.assert_no_new_report(pilot, screen, None)
            self.assertIsNone(screen.last_report)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            self.assertEqual(screen.missed, set())
        self.assertFalse(self.path.exists())

    async def test_f5_on_a_recreated_file_says_so_with_the_path(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertNotIn("criado", feedback_text(screen))
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f5")
            shown = feedback_text(screen)
            self.assertIn("criado", shown)
            self.assertIn(str(screen.code_path), shown)

    async def test_f5_on_a_recreated_file_keeps_the_previous_report(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.write_text(ALWAYS_TRUE, encoding="utf-8")
            await self.run_code(pilot, screen)
            report = screen.last_report
            self.assertEqual(report.status, "failed")
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f5")
            await self.assert_no_new_report(pilot, screen, report)
            self.assertEqual(screen.last_report, report)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.code_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            self.assertIn("criado", feedback_text(screen))

    async def test_second_f5_runs_the_recreated_file(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f5")
            await self.run_code(pilot, screen)
            self.assertEqual(screen.last_report.status, "failed")     # o starter não resolve o exercício
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.missed, set())

    async def test_f4_without_an_editor_recreates_the_file_with_the_starter(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f4")
            self.assertEqual(screen.code_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            self.assertEqual(screen.phase, "question")
            self.assertIsNone(screen.last_report)

    async def test_f4_with_an_editor_that_cannot_be_launched_recreates_the_file(self):
        os.environ["CYBERJOGO_EDITOR"] = UNKNOWN_PROGRAM
        no_suspend(self.app)
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            screen.code_path.unlink()
            await self.press_and_wait_for_the_file(pilot, screen, "f4")
            self.assertEqual(screen.code_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            self.assertEqual(screen.phase, "question")


# --- f4 com a suspensão possível mas o programa inexistente (9.4, 9.5) ------------------------

class TestF4UnknownProgramWithSuspend(LessonCase):
    """Com `app.suspend` a funcionar, o que falha é o lançamento do programa (`OSError`)."""

    def setUp(self):
        super().setUp()
        self.level = ui.lesson(1, [ui.code(), ui.truefalse(1)])
        self.build([self.level])
        no_suspend(self.app)
        self.expected_path = self.path.parent / "trabalho" / self.level.id / "ex01_is_even.py"

    async def test_f4_with_an_unknown_program_keeps_the_phase_and_shows_the_path(self):
        os.environ["CYBERJOGO_EDITOR"] = UNKNOWN_PROGRAM
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertNotIn(str(self.expected_path), feedback_text(screen))
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "question")
            self.assertEqual(screen.queue, [0, 1])
            self.assertEqual(screen.missed, set())
            self.assertEqual(screen.code_path, self.expected_path)
            self.assertIn(str(self.expected_path), feedback_text(screen))
        self.assertFalse(self.path.exists())

    async def test_f4_with_an_unknown_program_in_each_editor_variable(self):
        for name in ui.EDITOR_VARIABLES:
            with self.subTest(variable=name):
                for other in ui.EDITOR_VARIABLES:
                    os.environ.pop(other, None)
                os.environ[name] = UNKNOWN_PROGRAM
                app = self.fresh([self.level])
                no_suspend(app)
                async with app.run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    await pilot.press("f4")
                    await ui.settle(pilot)
                    self.assertEqual(screen.phase, "question")
                    self.assertIn(str(self.expected_path), feedback_text(screen))

    async def test_exercise_can_be_solved_after_the_failed_f4(self):
        os.environ["CYBERJOGO_EDITOR"] = UNKNOWN_PROGRAM
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await pilot.press("f4", "f4")
            await ui.settle(pilot)
            self.assertEqual(self.expected_path.read_text(encoding="utf-8"), ui.IS_EVEN_STARTER)
            await ui.answer_current(pilot, screen)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())


class TestF4UnknownProgramWithSuspendOnTheWorldBoss(UICase):
    def setUp(self):
        super().setUp()
        self.boss = ui.world_boss(10)
        self.build([self.boss])
        no_suspend(self.app)
        self.delivery = self.path.parent / "entregas" / f"{self.boss.id}.md"

    async def open_boss(self, pilot):
        from cyberjogo.ui.app import WorldBossScreen

        screen = await self.open_highlighted(pilot)
        self.assertIsInstance(screen, WorldBossScreen)
        return screen

    async def test_world_boss_screen_has_a_feedback_widget(self):
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            self.assertIsInstance(screen.query_one("#feedback"), Static)

    async def test_f4_with_an_unknown_program_keeps_the_phase_and_shows_the_delivery_path(self):
        os.environ["CYBERJOGO_EDITOR"] = UNKNOWN_PROGRAM
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            self.assertEqual(screen.delivery_path, self.delivery)
            self.assertNotIn(str(self.delivery), feedback_text(screen))
            before = self.delivery.read_bytes()
            await pilot.press("f4")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.phase, "open")
            self.assertIsNone(screen.outcome)
            self.assertIn(str(self.delivery), feedback_text(screen))
            self.assertEqual(self.delivery.read_bytes(), before)
        self.assertEqual(self.state["world_bosses"], {})
        self.assertFalse(self.path.exists())

    async def test_boss_can_be_delivered_after_the_failed_f4(self):
        os.environ["CYBERJOGO_EDITOR"] = UNKNOWN_PROGRAM
        async with self.app.run_test(size=SIZE) as pilot:
            screen = await self.open_boss(pilot)
            await pilot.press("f4")
            await ui.settle(pilot)
            await ui.deliver_world_boss(pilot, screen)
            self.assertEqual(screen.phase, "done")
        self.assertEqual(self.state["xp"], 400)


# --- order: a resposta dada aparece como itens (9.4 [v3]) -------------------------------------

class TestWrongOrderFeedback(LessonCase):
    RIGHT = ["ITEM-UM", "ITEM-DOIS", "ITEM-TRES"]

    async def answer_in_order(self, pilot, screen, items) -> None:
        positions = [str(screen.shown_items.index(item) + 1) for item in items]
        screen.query_one("#answer", Input).value = " ".join(positions)
        await pilot.press("enter")
        await ui.settle(pilot)

    async def test_wrong_order_shows_the_items_in_the_given_order_before_the_right_answer(self):
        level = ui.lesson(1, [ui.order(), ui.truefalse(1)])
        for given in (["ITEM-TRES", "ITEM-DOIS", "ITEM-UM"], ["ITEM-DOIS", "ITEM-TRES", "ITEM-UM"],
                      ["ITEM-UM", "ITEM-TRES", "ITEM-DOIS"]):
            with self.subTest(given=given):
                async with self.fresh([level]).run_test(size=SIZE) as pilot:
                    screen = await self.first_question(pilot)
                    await self.answer_in_order(pilot, screen, given)
                    self.assertEqual(screen.phase, "feedback")
                    self.assertEqual(screen.missed, {0})
                    named = re.findall(r"ITEM-(?:UM|DOIS|TRES)", feedback_text(screen))
                    self.assertEqual(named[:3], given, "o feedback não começa pelos itens na ordem dada")
                    self.assertEqual(named[-3:], self.RIGHT, "a resposta certa não vem depois da dada")
                    self.assertGreaterEqual(len(named), 6)

    async def test_right_order_does_not_show_a_wrong_order(self):
        level = ui.lesson(1, [ui.order(), ui.truefalse(1)])
        async with self.build([level]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            await self.answer_in_order(pilot, screen, self.RIGHT)
            self.assertEqual(screen.phase, "feedback")
            self.assertEqual(screen.missed, set())
            named = re.findall(r"ITEM-(?:UM|DOIS|TRES)", feedback_text(screen))
            self.assertEqual(named, self.RIGHT * (len(named) // 3))


# --- resultado: terceira estrela, segunda estrela e concordância com o objetivo (9.4 [v3]) ----

THIRD_STAR = re.compile(r"terceira\s+estrela|3\.?ª\s+estrela", re.IGNORECASE)
WEEK_WITH_GOAL_ONE_IN_PLURAL = re.compile(r"Semana: \d+/1 níveis")
GOAL_ONE_IN_PLURAL = re.compile(r"objetivo\D{0,20}(?<!\d)1 níveis", re.IGNORECASE)


class TestResultTextVersionThree(LessonCase):
    async def finish(self, pilot, wrong_first: int = 0):
        screen = await self.first_question(pilot)
        await ui.play(pilot, screen, wrong_first=wrong_first)
        self.assertEqual(screen.phase, "done")
        return screen

    def lesson_of(self, size: int):
        return ui.lesson(1, [ui.truefalse(n) for n in range(1, size + 1)])

    async def test_passed_lesson_says_the_third_star_comes_from_the_review(self):
        for size, wrong in ((2, 0), (8, 1)):                   # 2 estrelas e 1 estrela
            with self.subTest(exercises=size, wrong=wrong):
                async with self.fresh([self.lesson_of(size)]).run_test(size=SIZE) as pilot:
                    screen = await self.finish(pilot, wrong_first=wrong)
                    self.assertTrue(screen.outcome["passed"])
                    lines = [line for line in ui.screen_text(screen).splitlines() if THIRD_STAR.search(line)]
                    self.assertTrue(lines, "o resultado não fala da terceira estrela")
                    self.assertTrue(
                        any("revisão" in line.lower() for line in lines),
                        f"a linha da terceira estrela não fala da revisão: {lines}",
                    )

    async def test_third_star_line_is_not_on_the_screen_before_the_result(self):
        async with self.build([self.lesson_of(2)]).run_test(size=SIZE) as pilot:
            screen = await self.first_question(pilot)
            self.assertIsNone(THIRD_STAR.search(ui.screen_text(screen)))

    async def test_eight_exercises_with_one_miss_do_not_promise_ninety_percent(self):
        async with self.build([self.lesson_of(8)]).run_test(size=SIZE) as pilot:
            screen = await self.finish(pilot, wrong_first=1)   # 7 de 8 à primeira: 87,5 %
            self.assertTrue(screen.outcome["passed"])
            self.assertEqual(screen.outcome["stars"], 1)
            self.assertEqual(screen.outcome["xp"], 10)
            self.assertNotIn("90%", ui.screen_text(screen))
            self.assertNotIn("90 %", ui.screen_text(screen))

    async def test_passed_result_with_goal_one_does_not_say_niveis(self):
        from cyberjogo import weekly

        weekly.set_goal(self.state["weekly"], 1)
        async with self.build([self.lesson_of(2)]).run_test(size=SIZE) as pilot:
            screen = await self.finish(pilot)
            shown = ui.screen_text(screen)
            self.assertIn("Semana: 1/1", shown)
            self.assertIsNone(WEEK_WITH_GOAL_ONE_IN_PLURAL.search(shown), shown)

    async def test_failed_result_with_goal_one_does_not_say_niveis(self):
        from cyberjogo import weekly

        weekly.set_goal(self.state["weekly"], 1)
        async with self.build([self.lesson_of(2)]).run_test(size=SIZE) as pilot:
            screen = await self.finish(pilot, wrong_first=1)
            self.assertFalse(screen.outcome["passed"])
            shown = ui.screen_text(screen)
            self.assertIn("Semana: 0/1", shown)
            self.assertIsNone(WEEK_WITH_GOAL_ONE_IN_PLURAL.search(shown), shown)

    async def test_result_with_goal_eleven_keeps_the_week_format(self):
        # Controlo: a regra só fala do objetivo 1; 11 e 21 acabam em 1 e não são singular.
        from cyberjogo import weekly

        weekly.set_goal(self.state["weekly"], 11)
        async with self.build([self.lesson_of(2)]).run_test(size=SIZE) as pilot:
            screen = await self.finish(pilot)
            shown = ui.screen_text(screen)
            self.assertIn("Semana: 1/11", shown)
            self.assertIsNone(re.search(r"Semana: 1/11 nível\b", shown), shown)


class TestGoalOneWording(UICase):
    """`Semana: <feitos>/1` e o ecrã da semana com objetivo 1 (9.4 [v3])."""

    def setUp(self):
        super().setUp()
        from cyberjogo import weekly

        self.levels = ui.synthetic_world()
        weekly.set_goal(self.state["weekly"], 1)

    async def weekly_text(self, pilot) -> str:
        from cyberjogo.ui.app import WeeklyScreen

        await ui.settle(pilot)
        await pilot.press("s")
        await ui.settle(pilot)
        self.assertIsInstance(self.app.screen, WeeklyScreen)
        return self.app.screen.text

    async def test_weekly_screen_with_goal_one_does_not_say_one_niveis(self):
        for done in (0, 1, 2):
            with self.subTest(done=done):
                self.fresh(self.levels)
                self.state["weekly"]["goal"] = 1
                ui.pass_lessons(self.state, self.levels[:done])
                async with self.app.run_test(size=SIZE) as pilot:
                    text = await self.weekly_text(pilot)
                    self.assertTrue(has_number(text, 1), text)
                    self.assertNotIn("Objetivo: 1 níveis", text)
                    self.assertIsNone(GOAL_ONE_IN_PLURAL.search(text), text)
                    self.assertIsNone(WEEK_WITH_GOAL_ONE_IN_PLURAL.search(text), text)

    async def test_weekly_screen_after_lowering_the_goal_to_one_does_not_say_one_niveis(self):
        self.state["weekly"]["goal"] = 2
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await self.weekly_text(pilot)
            await pilot.press("minus")
            await ui.settle(pilot)
            self.assertEqual(self.state["weekly"]["goal"], 1)
            text = self.app.screen.text
            self.assertNotIn("Objetivo: 1 níveis", text)
            self.assertIsNone(GOAL_ONE_IN_PLURAL.search(text), text)

    async def test_map_summary_with_goal_one_does_not_say_niveis_after_the_week(self):
        for done in (0, 1):
            with self.subTest(done=done):
                self.fresh(self.levels)
                self.state["weekly"]["goal"] = 1
                ui.pass_lessons(self.state, self.levels[:done])
                async with self.app.run_test(size=SIZE) as pilot:
                    await ui.settle(pilot)
                    summary = self.app.screen.summary
                    self.assertIn(f"Semana: {done}/1", summary)
                    self.assertIsNone(WEEK_WITH_GOAL_ONE_IN_PLURAL.search(summary), summary)


# --- mapa: q sai (9.2) ------------------------------------------------------------------------

class TestMapQuit(UICase):
    async def test_q_on_the_map_exits_the_app(self):
        async with self.build(ui.synthetic_world()).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertTrue(self.app.is_running)
            await pilot.press("q")
            await pilot.pause()
            self.assertFalse(self.app.is_running)

    async def test_q_on_the_map_records_nothing(self):
        async with self.build(ui.synthetic_world()).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            await pilot.press("q")
            await pilot.pause()
        self.assertFalse(self.path.exists())
        self.assertEqual(self.state["levels"], {})

    async def test_other_letters_on_the_map_do_not_exit(self):
        async with self.build(ui.synthetic_world()).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            await pilot.press("x")
            await pilot.pause()
            self.assertTrue(self.app.is_running)
            self.assertIsInstance(self.app.screen, MapScreen)
