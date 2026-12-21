"""Joga os níveis de ponta a ponta, sem terminal, com o piloto do Textual.

Primeira parte: o comportamento da fase 1 que a especificação da fase 2 mantém,
com o conteúdo real (Mundo 1 de 15 níveis, secção 10 [v4]; desde a v7 os níveis 1
e 2 são `case` e jogam-se pelo CaseScreen, V7.16). Segunda parte: o mapa (secção
9.2), com níveis sintéticos.
"""

from datetime import datetime

from cyberjogo import content, grading, progress
from cyberjogo.ui.app import LessonScreen, MapScreen

from tests import ui_helpers as ui
from tests.ui_helpers import FIXED_NOW, REAL_CONTENT, SIZE, UICase


class TestGame(UICase):
    def setUp(self):
        super().setUp()
        self.build(content.load_levels(REAL_CONTENT))

    async def test_two_levels_from_start_to_finish(self):
        # V7.16: os níveis 1 e 2 jogam-se pelo CaseScreen; o enter no resultado de um nível
        # `case` passado abre o nível seguinte (V7.11), o escape volta ao mapa.
        async with self.app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            self.assertIsInstance(self.app.screen, MapScreen)
            await pilot.press("enter")
            await ui.settle(pilot)
            first, second = self.levels[0], self.levels[1]
            screen = self.app.screen
            self.assertIsInstance(screen, LessonScreen)
            self.assertEqual(screen.level.id, first.id)
            await ui.play(pilot, screen, solution=ui.real_solution)
            self.assertEqual(progress.best_stars(self.state, first.id), 2)
            await pilot.press("enter")
            await ui.settle(pilot)
            if ui.is_case_screen(screen):
                self.assertIsInstance(self.app.screen, LessonScreen)
                self.assertEqual(self.app.screen.level.id, second.id)
            else:
                self.assertIsInstance(self.app.screen, MapScreen)
                await pilot.press("enter")
                await ui.settle(pilot)
            screen = self.app.screen
            self.assertEqual(screen.level.id, second.id)
            await ui.play(pilot, screen, solution=ui.real_solution)
            self.assertEqual(progress.best_stars(self.state, second.id), 2)
            await pilot.press("escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["xp"], 40)
        saved, warning = progress.load(self.path, FIXED_NOW)
        self.assertIsNone(warning)
        self.assertEqual(saved, self.state)

    async def test_real_map_has_three_zones_of_five_levels(self):
        # Secção 10 [v4]: 15 níveis em 3 zonas; bosses de zona 5 e 10, boss de mundo 15.
        self.assertEqual([level.number for level in self.levels], list(range(1, 16)))
        self.assertEqual([level.number for level in self.levels if level.kind == "zone_boss"], [5, 10])
        self.assertEqual([level.number for level in self.levels if level.kind == "world_boss"], [15])
        ids = [level.id for level in self.levels]
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(
                ui.option_ids(self.app.screen),
                ["world-1", "zone-1", *ids[:5], "zone-2", *ids[5:10], "zone-3", *ids[10:]],
            )
            self.assertIn("0/15", self.app.screen.summary)

    async def test_locked_level_cannot_be_opened(self):
        # 9.2 (bloco v6): a seta para baixo para no nível 2, bloqueado, e o `enter` não abre
        # nada; o resumo passa a avisar que o nível está bloqueado.
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            map_screen = self.app.screen
            await pilot.press("down")
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(map_screen), self.levels[1].id)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIs(self.app.screen, map_screen)
            self.assertIn("Bloqueado", map_screen.summary)
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())

    async def test_enter_on_each_locked_real_level_opens_nothing(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            map_screen = self.app.screen
            for level in (self.levels[1], self.levels[4], self.levels[-1]):
                with self.subTest(level=level.id):
                    await ui.open_level(pilot, self.app, level.id)
                    self.assertIs(self.app.screen, map_screen)
        self.assertEqual(self.state["levels"], {})

    async def test_failed_lesson_repeats_misses_and_stays_locked(self):
        level = self.levels[0]
        total = len(level.exercises)
        async with self.app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            screen = self.app.screen
            await ui.play(pilot, screen, wrong_first=total, solution=ui.real_solution)
            self.assertEqual(len(screen.missed), total)
        self.assertEqual(grading.stars(0.0), 0)
        self.assertEqual(progress.best_stars(self.state, level.id), 0)
        self.assertEqual(self.state["levels"][level.id]["attempts"], 1)
        self.assertFalse(progress.is_passed(self.state, level.id))
        self.assertFalse(progress.is_unlocked(self.levels, self.state, self.levels[1].id))

    async def test_escape_leaves_without_recording(self):
        async with self.app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            await pilot.press("enter", "escape")
            await pilot.pause()
            self.assertIsInstance(self.app.screen, MapScreen)
        self.assertEqual(self.state["levels"], {})
        self.assertFalse(self.path.exists())

    async def test_one_mistake_in_a_lesson_is_asked_again_at_the_end(self):
        # LIC-04: o exercício falhado volta ao fim da fila.
        level = self.levels[0]
        total = len(level.exercises)
        async with self.app.run_test(size=SIZE) as pilot:
            await pilot.pause()
            await pilot.press("enter")
            await pilot.pause()
            screen = self.app.screen
            await ui.skip_cards(pilot, screen)
            self.assertEqual(screen.queue, list(range(total)))
            await ui.answer_current(pilot, screen, correctly=False, solution=ui.real_solution)
            await pilot.press("enter")
            await pilot.pause()
            self.assertEqual(screen.queue, list(range(1, total)) + [0])
            self.assertEqual(screen.missed, {0})


class TestMap(UICase):
    """Secção 9.2 (PRG-01), com um mundo sintético de 10 níveis."""

    def setUp(self):
        super().setUp()
        self.levels = ui.synthetic_world()

    def line(self, screen, option_id: str) -> str:
        return ui.plain(ui.level_options(screen).get_option(option_id).prompt)

    async def test_map_is_the_first_screen(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)

    async def test_summary_shows_rank_xp_and_what_is_missing_for_the_next_rank(self):
        ui.pass_lessons(self.state, self.levels[:2])       # 40 XP; faltam 1460 para Analista L1
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            summary = self.app.screen.summary
            self.assertIn("Estagiário", summary)
            self.assertIn("40", summary)
            self.assertIn("1460", summary)

    async def test_summary_shows_the_rank_reached_with_1500_xp(self):
        self.state["xp"] = 1500
        self.state["ledger"].append({"ts": ui.FIXED_STAMP, "event": "level", "ref": "x", "xp_delta": 1500})
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("Analista L1", self.app.screen.summary)
            self.assertIn("2500", self.app.screen.summary)   # falta para Analista L2 (4000)

    async def test_summary_shows_completed_levels_out_of_total(self):
        ui.pass_lessons(self.state, self.levels[:3])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("3/10", self.app.screen.summary)

    async def test_summary_shows_the_week_as_done_over_goal(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("Semana: 0/6", self.app.screen.summary)

    async def test_summary_week_counts_levels_passed_this_week(self):
        ui.pass_lessons(self.state, self.levels[:3])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("Semana: 3/6", self.app.screen.summary)

    async def test_summary_week_uses_the_current_goal(self):
        from cyberjogo import weekly

        ui.pass_lessons(self.state, self.levels[:2])
        weekly.set_goal(self.state["weekly"], 9)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("Semana: 2/9", self.app.screen.summary)

    async def test_summary_shows_the_warning(self):
        async with self.build(self.levels, warning="AVISO-DE-TESTE").run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("AVISO-DE-TESTE", self.app.screen.summary)

    async def test_summary_shows_pause_when_paused(self):
        from cyberjogo import weekly

        weekly.set_paused(self.state["weekly"], True, FIXED_NOW.date())
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("Pausa", self.app.screen.summary)

    async def test_summary_shows_total_of_active_weeks(self):
        self.state["weekly"]["active_weeks"] = 37
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("37", self.app.screen.summary)

    async def test_summary_shows_the_active_title(self):
        from cyberjogo import rewards

        rewards.record_world_boss(self.state, self.levels[9].id, FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertIn("TITULO-SINTETICO", self.app.screen.summary)

    async def test_summary_widget_has_the_same_text_as_the_attribute(self):
        from textual.widgets import Static

        ui.pass_lessons(self.state, self.levels[:2])
        async with self.build(self.levels, warning="AVISO-DE-TESTE").run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertIsInstance(screen.summary, str)
            self.assertEqual(ui.static_text(screen.query_one("#summary", Static)), screen.summary)

    async def test_options_are_world_header_zone_headers_and_levels(self):
        ids = [level.id for level in self.levels]
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(
                ui.option_ids(self.app.screen),
                ["world-1", "zone-1", *ids[:5], "zone-2", *ids[5:]],
            )

    async def test_headers_are_disabled_and_named(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            options = ui.level_options(screen)
            for header in ("world-1", "zone-1", "zone-2"):
                with self.subTest(header=header):
                    self.assertTrue(options.get_option(header).disabled)
            self.assertIn("Mundo 1 · Fundamentos de TI", self.line(screen, "world-1"))
            self.assertIn("Zona 1", self.line(screen, "zone-1"))
            self.assertIn("Zona 2", self.line(screen, "zone-2"))

    async def test_only_the_first_level_is_enabled_at_the_start(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            options = ui.level_options(self.app.screen)
            disabled = [options.get_option(level.id).disabled for level in self.levels]
            self.assertEqual(disabled, [False] + [True] * 9)

    async def test_passed_levels_and_the_next_one_are_enabled(self):
        ui.pass_lessons(self.state, self.levels[:2])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            options = ui.level_options(self.app.screen)
            disabled = [options.get_option(level.id).disabled for level in self.levels]
            self.assertEqual(disabled, [False] * 3 + [True] * 7)

    async def test_first_level_is_highlighted_at_the_start(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.levels[0].id)

    async def test_first_available_unfinished_level_is_highlighted(self):
        ui.pass_lessons(self.state, self.levels[:4])
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.levels[4].id)

    async def test_first_level_is_highlighted_when_everything_is_finished(self):
        from cyberjogo import rewards

        ui.pass_lessons(self.state, [lv for lv in self.levels if lv.kind == "lesson"])
        rewards.record_zone_boss(self.state, self.levels[4].id, 1.0, True, FIXED_NOW)
        rewards.record_world_boss(self.state, self.levels[9].id, FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.levels[0].id)

    async def test_level_lines_show_title_kind_and_state(self):
        from cyberjogo import rewards

        ui.pass_lessons(self.state, self.levels[:4])
        rewards.record_zone_boss(self.state, self.levels[4].id, 1.0, True, FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            screen = self.app.screen
            passed_lesson = self.line(screen, self.levels[0].id)
            passed_boss = self.line(screen, self.levels[4].id)
            available = self.line(screen, self.levels[5].id)
            locked = self.line(screen, self.levels[6].id)
            world_boss = self.line(screen, self.levels[9].id)
        self.assertIn(self.levels[0].title, passed_lesson)
        self.assertIn("Lição", passed_lesson)
        self.assertIn("★", passed_lesson)
        self.assertIn("Boss", passed_boss)
        self.assertIn("✔", passed_boss)
        self.assertIn("▶", available)
        self.assertIn("–", locked)
        self.assertIn("Boss de mundo", world_boss)
        self.assertIn(self.levels[9].title, world_boss)

    async def test_map_is_redrawn_when_coming_back_from_a_lesson(self):
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            await ui.play(pilot, screen)
            await pilot.press("enter")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, MapScreen)
            self.assertEqual(ui.highlighted_id(self.app.screen), self.levels[1].id)
            self.assertFalse(ui.level_options(self.app.screen).get_option(self.levels[1].id).disabled)
            self.assertIn("Semana: 1/6", self.app.screen.summary)
            self.assertIn("1/10", self.app.screen.summary)

    async def test_enter_opens_the_right_screen_for_each_kind(self):
        from cyberjogo import rewards
        from cyberjogo.ui.app import WorldBossScreen

        ui.pass_lessons(self.state, [lv for lv in self.levels if lv.kind == "lesson"])
        rewards.record_zone_boss(self.state, self.levels[4].id, 1.0, True, FIXED_NOW)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            await ui.settle(pilot)
            for level, expected in ((self.levels[0], LessonScreen), (self.levels[4], LessonScreen),
                                    (self.levels[9], WorldBossScreen)):
                with self.subTest(kind=level.kind):
                    await ui.open_level(pilot, self.app, level.id)
                    self.assertIsInstance(self.app.screen, expected)
                    self.assertEqual(self.app.screen.level.id, level.id)
                    await pilot.press("escape")
                    await ui.settle(pilot)
                    self.assertIsInstance(self.app.screen, MapScreen)

    async def test_lesson_timestamps_come_from_the_app_clock(self):
        later = datetime(2026, 1, 9, 21, 15, 0)
        async with self.build(self.levels).run_test(size=SIZE) as pilot:
            screen = await self.open_highlighted(pilot)
            ui.set_clock(self.app, later)
            await ui.play(pilot, screen)
        entry = self.state["levels"][self.levels[0].id]
        self.assertEqual(entry["first_passed_at"], "2026-01-09T21:15:00")
        self.assertEqual(entry["last_played_at"], "2026-01-09T21:15:00")
