"""Testes dos ecrãs do raid (especificação da fase 2, V8.9 e V8.10), com o piloto do Textual.

O comportamento é testado a 100x30; os requisitos de tamanho a 80x24 e a 100x30. Os
cenários são os de `tests/raid_ui_fixtures.py` (o exemplo de V8.5 e um cenário com
todos os textos nos limites de V8.4). Os valores esperados dos estados vêm das funções
públicas de `cyberjogo.raid` (V8.3), que o ecrã tem de usar.

Para não alongar a suite, os testes do ecrã final jogam cada plano de V8.5 uma vez e
verificam cada comportamento num `subTest` com nome próprio.

Ronda 2 (V8.14): o raid acaba mais cedo quando o atacante chega ao objetivo ou fica
travado sem dívida, por isso os planos de V8.5 acabam nos turnos que V8.5 indica
(P1 no 2, P4 no 1, P0 no 3, ou no 4 com o controlo que atrasa, P2 e P3 no 4).
"""

import ast
import re
import unittest
from pathlib import Path
from unittest import mock

from textual.widgets import Static

from tests import raid_ui_fixtures as fx
from tests import ui_helpers as ui
from tests.ui_helpers import UICase

RAID_SIZE = (100, 30)
RAID_SMALL = (80, 24)
UI_RAID = Path(__file__).resolve().parent.parent / "cyberjogo" / "ui" / "raid.py"
COLOUR_WORDS = ("red", "green", "yellow", "blue", "magenta", "cyan")
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}(?![0-9a-fA-F])")
END_WIDGETS = ("#end-outcome", "#end-damage", "#end-debt", "#end-summary", "#end-timeline", "#end-network",
               "#end-survey", "#end-hint")
RAID_WIDGETS = ("#raid-status", "#raid-network", "#raid-evidence", "#raid-actions", "#raid-log", "#raid-hint")
MOVES = ("advanced", "delayed", "blocked")                    # V8.2


# --- ajudas -------------------------------------------------------------------------

def title_of(widget) -> str:
    value = widget.border_title
    return "" if value is None else ui.plain(value)


def subtitle_of(widget) -> str:
    value = widget.border_subtitle
    return "" if value is None else ui.plain(value)


def is_shown(widget) -> bool:
    return bool(widget.display and widget.visible)


def flat(text: str) -> str:
    return " ".join(text.split())


def pa_glyphs(status: str) -> str:
    """Os `●` e `○` que vêm a seguir a `PA` na linha de estado, sem espaços."""
    found = re.search(r"PA[^●○]{0,3}((?:[●○] ?)+)", status)
    return found.group(1).replace(" ", "") if found else ""


def has_token(line: str, token: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(token)}(?![\w-])", line) is not None


def lines_with(text: str, fragment: str) -> list:
    return [line for line in text.splitlines() if fragment in line]


def timeline_block(text: str, turn: int) -> str:
    """O pedaço de `#end-timeline` do turno `turn` (de `T{n}` até `T{n+1}`)."""
    start = re.search(rf"(?<![A-Za-z0-9])T{turn}(?![0-9])", text)
    assert start, f"T{turn} não está na linha do tempo: {text!r}"
    after = re.search(rf"(?<![A-Za-z0-9])T{turn + 1}(?![0-9])", text[start.end():])
    return text[start.start():start.end() + after.start()] if after else text[start.start():]


def after_you(block: str) -> str:
    assert "Tu:" in block, block
    return block.split("Tu:", 1)[1]


def screen_texts(screen) -> str:
    """Textos próprios do ecrã: os Static mostrados e as molduras de todos os widgets."""
    parts = [ui.static_text(widget) for widget in screen.query(Static) if widget.display]
    for widget in screen.query("*"):
        parts.append(title_of(widget))
        parts.append(subtitle_of(widget))
    return "\n".join(parts)


def judgement_problems(text: str, scenario, glyphs: bool = True) -> list:
    """Violações da regra principal de V8.1 e V8.10 num texto mostrado durante o draft ou o raid."""
    problems = []
    for word in re.findall(r"[^\W\d_]+", text.lower()):
        if word in fx.FORBIDDEN_WORDS:
            problems.append(f"palavra proibida {word!r}")
    for mark in ("✔", "✘", "%"):
        if mark in text:
            problems.append(f"marca {mark!r}")
    for profile in scenario.profiles:
        for step in profile.steps:
            if step.text in text:
                problems.append(f"texto do passo {step.id}")
            if step.weakness in text:
                problems.append(f"falha do passo {step.id}")
    for char in text if glyphs else "":
        if not (char == "\n" or (char.isascii() and char.isprintable()) or char.isalpha()
                or char in fx.ALLOWED_GLYPHS):
            problems.append(f"carácter {char!r}")
    return sorted(set(problems))


class RaidCase(UICase):
    size = RAID_SIZE

    def launch(self, scenario=None, survey: bool = False, raid_round: int = 0, start_raid: bool = False):
        self.scenario = scenario if scenario is not None else fx.example_scenario()
        app = fx.build_raid_app(self, self.scenario, survey=survey, raid_round=raid_round)
        if start_raid:
            app.start_raid = True
        return app.run_test(size=self.size)

    def raid(self):
        return fx.raid()

    def new_events(self, before: int) -> list:
        return fx.raid_events(self.app)[before:]


# =============================================================================
# V8.9: GameApp e MapScreen
# =============================================================================

class TestGameAppRaidV89(RaidCase):
    def test_v8_game_app_defaults(self):
        app = self.build(ui.synthetic_world())
        self.assertEqual(list(app.raids), [])
        self.assertEqual(app.raid_round, 0)
        self.assertIs(app.start_raid, False)

    async def test_v8_open_raid_without_scenarios_notifies_and_returns_false(self):
        self.build(ui.synthetic_world())
        async with self.app.run_test(size=self.size) as pilot:
            await ui.settle(pilot)
            with mock.patch.object(self.app, "notify", wraps=self.app.notify) as notify:
                result = self.app.open_raid()
                await ui.settle(pilot)
            self.assertIs(result, False)
            notify.assert_called()
            self.assertIsInstance(self.app.screen, fx.map_class())

    async def test_v8_open_raid_pushes_the_draft_for_the_first_scenario_and_round(self):
        async with self.launch(raid_round=1) as pilot:
            await ui.settle(pilot)
            result = self.app.open_raid()
            await ui.settle(pilot)
            self.assertIs(result, True)
            screen = self.app.screen
            self.assertIsInstance(screen, fx.draft_class())
            self.assertEqual(screen.scenario, self.scenario)
            self.assertEqual(screen.round_index, 1)
            self.assertIsInstance(self.app.screen_stack[-2], fx.map_class())

    async def test_v8_map_key_r_opens_the_draft(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            self.assertEqual(screen.round_index, 0)
            self.assertIsInstance(self.app.screen_stack[-2], fx.map_class())

    async def test_v8_map_binding_r_is_described_as_raid(self):
        async with self.launch() as pilot:
            await ui.settle(pilot)
            bindings = [active.binding for active in self.app.screen.active_bindings.values()]
            self.assertTrue(any(binding.key == "r" and binding.description == "Raid" for binding in bindings),
                            [(binding.key, binding.description) for binding in bindings])

    async def test_v8_map_key_r_without_scenarios_stays_on_the_map(self):
        self.build(ui.synthetic_world())
        async with self.app.run_test(size=self.size) as pilot:
            await ui.settle(pilot)
            await pilot.press("r")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, fx.map_class())

    async def test_v8_start_raid_opens_the_draft_over_the_map(self):
        async with self.launch(start_raid=True, raid_round=1) as pilot:
            arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.draft_class()), 5.0)
            self.assertTrue(arrived, type(self.app.screen).__name__)
            self.assertIsInstance(self.app.screen_stack[-2], fx.map_class())
            self.assertEqual(self.app.screen.profile.id, "b")


# =============================================================================
# V8.10: RaidDraftScreen
# =============================================================================

class TestRaidDraftScreenV810(RaidCase):
    async def test_v8_profile_comes_from_the_rotation(self):
        async with self.launch() as pilot:
            await ui.settle(pilot)
            for round_index, expected in ((0, "a"), (1, "b"), (2, "a"), (3, "b")):
                with self.subTest(round_index=round_index):
                    self.app.raid_round = round_index
                    self.app.open_raid()
                    await ui.settle(pilot)
                    screen = self.app.screen
                    self.assertEqual(screen.round_index, round_index)
                    self.assertEqual(screen.profile, self.raid().profile_for_round(self.scenario, round_index))
                    self.assertEqual(screen.profile.id, expected)
                    await pilot.press("escape")
                    await ui.settle(pilot)

    async def test_v8_opens_with_nothing_picked(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            self.assertEqual(tuple(screen.picked), ())
            self.assertEqual(screen.scenario, self.scenario)

    async def test_v8_opening_records_raid_start(self):
        async with self.launch(raid_round=1) as pilot:
            await fx.open_draft(pilot, self.app)
            found = fx.raid_events(self.app)
            self.assertEqual([event["kind"] for event in found], ["raid_start"])
            self.assertEqual(found[0]["level"], fx.EXAMPLE_ID)
            self.assertEqual(fx.fields_of(found[0]), {"profile": "b"})

    async def test_v8_briefing_widget_shows_title_and_briefing(self):
        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            text = flat(fx.drawn(self.app, "#draft-briefing"))
            self.assertIn(fx.EXAMPLE_TITLE, text)
            self.assertIn(fx.EXAMPLE_BRIEFING, text)

    async def test_v8_profile_widget_shows_name_and_tactics(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            self.assertEqual(title_of(screen.query_one("#draft-profile")), "Perfil do atacante")
            text = flat(fx.drawn(self.app, "#draft-profile"))
            self.assertIn(fx.PROFILE_NAMES["a"], text)
            for tactic in fx.TACTICS["a"]:
                self.assertIn(tactic, text)
            self.assertNotIn(fx.PROFILE_NAMES["b"], text)

    async def test_v8_controls_widget_shows_every_control_unpicked(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            self.assertIn("Controlos", title_of(screen.query_one("#draft-controls")))
            text = fx.drawn(self.app, "#draft-controls")
            for key, number in fx.CONTROL_KEYS.items():
                with self.subTest(control=key):
                    self.assertIn(fx.CONTROL_NAMES[key], text)
                    for word in fx.CONTROL_TEXTS[key].split():
                        self.assertIn(word, text)
                    self.assertTrue(has_token(text, number), text)
            self.assertEqual(text.count("○"), len(fx.CONTROL_KEYS))
            self.assertEqual(text.count("●"), 0)

    async def test_v8_number_key_toggles_a_control(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "1")
            self.assertEqual(tuple(screen.picked), ("c_log",))
            text = fx.drawn(self.app, "#draft-controls")
            self.assertEqual((text.count("●"), text.count("○")), (1, 4))
            await fx.press(pilot, "1")
            self.assertEqual(tuple(screen.picked), ())

    async def test_v8_picked_follows_the_order_of_the_controls(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "4", "1")
            self.assertEqual(tuple(screen.picked), ("c_log", "c_inv"))

    async def test_v8_third_pick_is_ignored(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "1", "2", "3")
            self.assertEqual(tuple(screen.picked), ("c_log", "c_wpa3"))
            self.assertEqual(fx.drawn(self.app, "#draft-controls").count("●"), 2)
            await fx.press(pilot, "2", "5")
            self.assertEqual(tuple(screen.picked), ("c_log", "c_bkp"))

    async def test_v8_key_beyond_the_controls_does_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "6", "9")
            self.assertEqual(tuple(screen.picked), ())

    async def test_v8_enter_with_fewer_than_two_does_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "enter", "1", "enter")
            self.assertIs(self.app.screen, screen)
            self.assertEqual(tuple(screen.picked), ("c_log",))
            self.assertEqual([event["kind"] for event in fx.raid_events(self.app)], ["raid_start"])

    async def test_v8_enter_with_two_switches_to_the_raid(self):
        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "4", "1", "enter")
            await ui.settle(pilot)
            screen = self.app.screen
            self.assertIsInstance(screen, fx.raid_class())
            self.assertEqual(screen.state.draft, ("c_log", "c_inv"))
            self.assertEqual(screen.state.profile, "a")
            self.assertEqual(screen.round_index, 0)
            # switch_screen: o draft não fica por baixo do raid.
            self.assertIsInstance(self.app.screen_stack[-2], fx.map_class())

    async def test_v8_enter_records_one_raid_draft_per_control_in_order(self):
        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "4", "1", "enter")
            drafts = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_draft"]
            self.assertEqual([fx.fields_of(event) for event in drafts],
                             [{"control": "c_log", "index": 0}, {"control": "c_inv", "index": 1}])
            self.assertEqual({event["level"] for event in drafts}, {fx.EXAMPLE_ID})

    async def test_v8_hint_counts_missing_controls_then_says_enter(self):
        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            hint = fx.drawn(self.app, "#draft-hint")
            self.assertIn("Esc", hint)
            self.assertIn("2", hint)
            self.assertNotIn("Enter", hint)
            await fx.press(pilot, "1")
            hint = fx.drawn(self.app, "#draft-hint")
            self.assertIn("1", hint)
            self.assertNotIn("Enter", hint)
            await fx.press(pilot, "4")
            hint = fx.drawn(self.app, "#draft-hint")
            self.assertIn("Enter", hint)
            self.assertIn("Esc", hint)

    async def test_v8_escape_records_raid_leave_and_returns_to_the_map(self):
        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            await fx.press(pilot, "1", "escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, fx.map_class())
            found = fx.raid_events(self.app)
            self.assertEqual([event["kind"] for event in found], ["raid_start", "raid_leave"])
            self.assertEqual(found[1]["level"], fx.EXAMPLE_ID)
            self.assertEqual(fx.fields_of(found[1]), {})

    async def test_v8_draft_and_raid_screens_have_no_footer(self):
        from textual.widgets import Footer

        async with self.launch() as pilot:
            draft = await fx.open_draft(pilot, self.app)
            self.assertEqual(list(draft.query(Footer)), [])
            await fx.press(pilot, "1", "4", "enter")
            await ui.settle(pilot)
            self.assertEqual(list(self.app.screen.query(Footer)), [])


# =============================================================================
# V8.10: RaidScreen
# =============================================================================

class TestRaidScreenStateV810(RaidCase):
    async def test_v8_initial_state_is_new_raid(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            raid = self.raid()
            self.assertEqual(screen.state, raid.new_raid(self.scenario, "a", ("c_log", "c_inv")))
            self.assertEqual(tuple(screen.actions), raid.raid_actions(self.scenario, ("c_log", "c_inv")))
            self.assertEqual(screen.round_index, 0)
            self.assertIsNone(screen.evidence_index)
            self.assertEqual(screen.notice, "")

    async def test_v8_status_line(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            status = fx.drawn(self.app, "#raid-status")
            self.assertIn(fx.EXAMPLE_TITLE, status)
            self.assertIn("Turno 1/4", status)
            self.assertIn(fx.PROFILE_NAMES["a"], status)
            self.assertEqual(pa_glyphs(status), "●●")

    async def test_v8_status_follows_action_points_and_turns(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            self.assertEqual(pa_glyphs(fx.drawn(self.app, "#raid-status")), "●○")
            await fx.press(pilot, "enter")
            status = fx.drawn(self.app, "#raid-status")
            self.assertIn("Turno 2/4", status)
            self.assertEqual(pa_glyphs(status), "●●")

    async def test_v8_network_shows_every_device_unknown(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            text = fx.drawn(self.app, "#raid-network")
            for name in fx.DEVICE_NAMES.values():
                self.assertIn(name, text)
            self.assertEqual(text.count(fx.STATE_WORDS["unknown"]), 4)
            self.assertIn(fx.STATE_GLYPHS["unknown"], text)

    async def test_v8_network_shows_the_mark_of_an_evidence(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])     # variante 1: router "clean"
            text = fx.drawn(self.app, "#raid-network")
            self.assertEqual(text.count("limpo"), 1)
            self.assertIn(fx.STATE_GLYPHS["clean"], text)
            self.assertEqual(text.count(fx.STATE_WORDS["unknown"]), 3)

    async def test_v8_network_shows_suspect_after_an_alert(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "enter")   # a1 avança com alerta
            text = fx.drawn(self.app, "#raid-network")
            self.assertEqual(text.count("suspeito"), 1)
            self.assertIn(fx.STATE_GLYPHS["suspect"], text)
            self.assertNotIn("limpo", text)

    async def test_v8_briefing_is_shown_before_any_evidence(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            self.assertEqual(title_of(screen.query_one("#raid-evidence")), "Briefing")
            self.assertIn(fx.EXAMPLE_BRIEFING, ui.widget_text(screen, "#raid-evidence-text"))
            self.assertFalse(is_shown(screen.query_one("#raid-intel", Static)))

    async def test_v8_actions_panel_lists_the_unlocked_actions(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            self.assertIn("Ações", title_of(screen.query_one("#raid-actions")))
            text = fx.drawn(self.app, "#raid-actions")
            costs = {"ver_wifi": 1, "ver_inventario": 1, "ver_pc": 1, "mudar_wifi": 2, "desligar_pc": 1}
            for action_id, cost in costs.items():
                with self.subTest(action=action_id):
                    lines = lines_with(text, fx.LABELS[action_id])
                    self.assertEqual(len(lines), 1, text)
                    line = lines[0]
                    self.assertIn(f"{cost} PA", line)
                    rest = line.replace(fx.LABELS[action_id], " ").replace(f"{cost} PA", " ")
                    self.assertTrue(has_token(rest, fx.KEYS_LOG_INV[action_id]), line)
            self.assertNotIn(fx.LABELS["isolar_nas"], text)
            self.assertNotIn(fx.LABELS["repor_copia"], text)
            self.assertNotIn("feito", text)

    async def test_v8_unlocked_action_appears_with_its_reserved_key(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])     # isolar_nas pede done:ver_wifi
            lines = lines_with(fx.drawn(self.app, "#raid-actions"), fx.LABELS["isolar_nas"])
            self.assertEqual(len(lines), 1)
            rest = lines[0].replace(fx.LABELS["isolar_nas"], " ").replace("2 PA", " ")
            self.assertTrue(has_token(rest, "6"), lines[0])
            self.assertIn("2 PA", lines[0])

    async def test_v8_used_action_shows_its_key_label_and_feito(self):
        # V8.10: uma entrada "used" tem a tecla, o label e "feito"; o custo pode ser omitido.
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"])
            lines = lines_with(fx.drawn(self.app, "#raid-actions"), fx.LABELS["mudar_wifi"])
            self.assertEqual(len(lines), 1)
            self.assertIn("feito", lines[0])
            rest = lines[0].replace(fx.LABELS["mudar_wifi"], " ").replace("2 PA", " ").replace("feito", " ")
            self.assertTrue(has_token(rest, fx.KEYS_LOG_INV["mudar_wifi"]), lines[0])

    async def test_v8_other_entries_keep_their_cost_next_to_a_used_one(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["desligar_pc"])     # used; ainda resta 1 PA
            text = fx.drawn(self.app, "#raid-actions")
            for action_id, cost in (("ver_wifi", 1), ("ver_pc", 1), ("mudar_wifi", 2)):
                with self.subTest(action=action_id):
                    lines = lines_with(text, fx.LABELS[action_id])
                    self.assertEqual(len(lines), 1, text)
                    self.assertIn(f"{cost} PA", lines[0])
                    self.assertNotIn("feito", lines[0])

    async def test_v8_locked_action_key_does_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            before, count = screen.state, len(fx.raid_events(self.app))
            await fx.press(pilot, fx.KEYS_LOG_INV["isolar_nas"])
            self.assertEqual(screen.state, before)
            self.assertEqual(screen.notice, "")
            self.assertEqual(self.new_events(count), [])

    async def test_v8_key_without_action_does_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            before, count = screen.state, len(fx.raid_events(self.app))
            await fx.press(pilot, "9", "c")
            self.assertEqual(screen.state, before)
            self.assertEqual(screen.notice, "")
            self.assertEqual(self.new_events(count), [])

    async def test_v8_action_key_performs_act(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            before = screen.state
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            self.assertEqual(screen.state, self.raid().act(before, "ver_wifi"))
            before = screen.state
            await fx.press(pilot, fx.KEYS_LOG_INV["desligar_pc"])
            self.assertEqual(screen.state, self.raid().act(before, "desligar_pc"))

    async def test_v8_action_records_raid_action(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            count = len(fx.raid_events(self.app))
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "enter", fx.KEYS_LOG_INV["mudar_wifi"])
            actions = [event for event in self.new_events(count) if event["kind"] == "raid_action"]
            self.assertEqual([fx.fields_of(event) for event in actions], [
                {"turn": 1, "action": "ver_wifi", "type": "investigate", "ap": 1},
                {"turn": 2, "action": "mudar_wifi", "type": "contain", "ap": 0},
            ])
            self.assertEqual({event["level"] for event in actions}, {fx.EXAMPLE_ID})

    async def test_v8_hint_names_enter_esc_and_the_action_keys(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            hint = fx.drawn(self.app, "#raid-hint")
            self.assertIn("Enter", hint)
            self.assertIn("Esc", hint)
            self.assertIn("1", hint)

    async def test_v8_escape_records_raid_leave_and_returns_to_the_map(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, fx.map_class())
            kinds = [event["kind"] for event in fx.raid_events(self.app)]
            self.assertEqual(kinds[-1], "raid_leave")
            self.assertEqual(kinds.count("raid_end"), 0)
            self.assertEqual(fx.fields_of(fx.raid_events(self.app)[-1]), {})


class TestRaidScreenEvidenceV810(RaidCase):
    async def test_v8_investigate_shows_its_evidence(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            self.assertEqual(screen.evidence_index, 0)
            title = title_of(screen.query_one("#raid-evidence"))
            self.assertIn("Evidência", title)
            self.assertIn(fx.LABELS["ver_wifi"], title)
            self.assertIn("turno 1", title)
            shown = ui.widget_text(screen, "#raid-evidence-text").splitlines()
            for line in fx.EVIDENCE[("ver_wifi", 1)].splitlines():
                self.assertIn(line, shown)
            self.assertNotIn(fx.EXAMPLE_BRIEFING, ui.widget_text(screen, "#raid-evidence-text"))

    async def test_v8_intel_starts_with_intel_and_has_the_note(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            intel = screen.query_one("#raid-intel", Static)
            self.assertTrue(is_shown(intel))
            text = ui.static_text(intel)
            self.assertTrue(text.startswith("Intel:"), text)
            self.assertIn(fx.INTEL[("ver_wifi", 1)], flat(text))

    async def test_v8_contain_does_not_move_the_evidence(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], fx.KEYS_LOG_INV["desligar_pc"])
            self.assertEqual(screen.evidence_index, 0)
            self.assertIn(fx.LABELS["ver_wifi"], title_of(screen.query_one("#raid-evidence")))

    async def test_v8_newest_evidence_and_position(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], fx.KEYS_LOG_INV["ver_pc"])
            self.assertEqual(screen.evidence_index, 1)
            title = title_of(screen.query_one("#raid-evidence"))
            self.assertIn(fx.LABELS["ver_pc"], title)
            self.assertIn("2/2", title)
            self.assertIn("EVID-P1A", ui.widget_text(screen, "#raid-evidence-text"))

    async def test_v8_left_and_right_browse_and_stop_at_the_ends(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], fx.KEYS_LOG_INV["ver_pc"])
            await fx.press(pilot, "left")
            self.assertEqual(screen.evidence_index, 0)
            title = title_of(screen.query_one("#raid-evidence"))
            self.assertIn("1/2", title)
            self.assertIn(fx.LABELS["ver_wifi"], title)
            self.assertIn("EVID-W1A", ui.widget_text(screen, "#raid-evidence-text"))
            await fx.press(pilot, "left")
            self.assertEqual(screen.evidence_index, 0)
            await fx.press(pilot, "right")
            self.assertEqual(screen.evidence_index, 1)
            await fx.press(pilot, "right")
            self.assertEqual(screen.evidence_index, 1)
            self.assertIn("EVID-P1A", ui.widget_text(screen, "#raid-evidence-text"))

    async def test_v8_evidence_title_has_the_turn_it_was_seen(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "enter", fx.KEYS_LOG_INV["ver_wifi"])
            self.assertIn("turno 2", title_of(screen.query_one("#raid-evidence")))
            # No turno 2, a1 já avançou: a variante 0.
            self.assertIn("EVID-W0A", ui.widget_text(screen, "#raid-evidence-text"))
            await fx.press(pilot, "left")
            self.assertIn("turno 1", title_of(screen.query_one("#raid-evidence")))

    async def test_v8_browsing_keys_without_evidence_do_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, "left", "right")
            self.assertIsNone(screen.evidence_index)
            self.assertEqual(title_of(screen.query_one("#raid-evidence")), "Briefing")


class TestRaidScreenNoticesV810(RaidCase):
    async def test_v8_no_ap_sets_a_notice_with_pa_and_changes_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"])           # ap 0
            before, count = screen.state, len(fx.raid_events(self.app))
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            self.assertIn("PA", screen.notice)
            self.assertEqual(screen.state, before)
            self.assertEqual(self.new_events(count), [])

    async def test_v8_used_sets_a_notice_with_ja_and_changes_nothing(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["desligar_pc"])
            before, count = screen.state, len(fx.raid_events(self.app))
            await fx.press(pilot, fx.KEYS_LOG_INV["desligar_pc"])
            self.assertIn("já", screen.notice)
            self.assertEqual(screen.state, before)
            self.assertEqual(self.new_events(count), [])

    async def test_v8_notice_is_the_last_log_line(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"], fx.KEYS_LOG_INV["ver_wifi"])
            self.assertTrue(screen.notice)
            self.assertEqual(screen.log_lines[-1], screen.notice)

    async def test_v8_end_of_turn_clears_the_notice(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"], fx.KEYS_LOG_INV["mudar_wifi"])
            self.assertIn("já", screen.notice)
            await fx.press(pilot, "enter")
            self.assertEqual(screen.notice, "")

    async def test_v8_action_clears_the_notice(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["desligar_pc"], fx.KEYS_LOG_INV["desligar_pc"])
            self.assertTrue(screen.notice)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            self.assertEqual(screen.notice, "")


class TestRaidScreenTurnsV810(RaidCase):
    async def test_v8_turn_one_log_is_one_opening_line(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            self.assertEqual(len(screen.log_lines), 1)
            self.assertTrue(screen.log_lines[0].strip())

    async def test_v8_enter_ends_the_turn_with_end_turn(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"])
            before = screen.state
            await fx.press(pilot, "enter")
            self.assertEqual(screen.state, self.raid().end_turn(before))
            self.assertEqual(screen.state.turn, 2)

    async def test_v8_enter_records_raid_turn(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            count = len(fx.raid_events(self.app))
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "enter", fx.KEYS_LOG_INV["mudar_wifi"], "enter")
            turns = [event for event in self.new_events(count) if event["kind"] == "raid_turn"]
            self.assertEqual([fx.fields_of(event) for event in turns], [
                {"turn": 1, "attacker": "advanced", "ap": 1},
                {"turn": 2, "attacker": "blocked", "ap": 0},
            ])
            self.assertEqual({event["level"] for event in turns}, {fx.EXAMPLE_ID})

    async def test_v8_next_turn_log_starts_with_the_attacker_alert(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["ver_wifi"], "enter")
            self.assertEqual(screen.log_lines[0], fx.ALERTS["a1"])
            self.assertEqual(len(screen.log_lines), 1)

    async def test_v8_quiet_turn_gives_a_nada_de_novo_line(self):
        # Plano P2: o turno 2 é "blocked" sem alerta e com a dívida de a1, por isso há turno 3.
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"], "enter", "enter")
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.state.turn, 3)
            self.assertEqual(len(screen.log_lines), 1, screen.log_lines)
            first = screen.log_lines[0]
            self.assertIn("Turno 2", first)
            self.assertIn("nada de novo", first)

    async def test_v8_delayed_turn_log_starts_with_the_blocked_alert(self):
        # V8.3 ponto 3: o blocked_alert é mostrado no turno "delayed" (plano P3, turno 1).
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app, ("1", "2"))
            await fx.press(pilot, "enter")
            self.assertEqual(screen.state.history[-1].move, "delayed")
            self.assertEqual(tuple(screen.log_lines), (fx.BLOCKED_ALERTS["a1"],))

    async def test_v8_blocked_turn_never_shows_the_blocked_alert(self):
        # Variante: b2 tem blocked_alert. Turno 1: b1 avança (sem alerta, deixa dívida);
        # turno 2: desligar o PC trava b2. O turno 3 começa com "nada de novo", sem o blocked_alert.
        scenario = fx.variant_scenario()
        async with self.launch(scenario, raid_round=1) as pilot:
            screen = await fx.open_raid(pilot, self.app)
            self.assertEqual(screen.state.profile, fx.VARIANT_PROFILE_IDS[1])
            await fx.press(pilot, "enter", fx.KEYS_LOG_INV["desligar_pc"], "enter")
            self.assertIs(self.app.screen, screen)
            self.assertEqual([record.move for record in screen.state.history], ["advanced", "blocked"])
            self.assertEqual(screen.state.turn, 3)
            self.assertEqual(len(screen.log_lines), 1, screen.log_lines)
            self.assertIn("Turno 2", screen.log_lines[0])
            self.assertIn("nada de novo", screen.log_lines[0])
            self.assertNotIn(fx.B2_BLOCKED_ALERT, "\n".join(screen.log_lines))
            self.assertNotIn("BLOQUEIO-B2", fx.rendered_text(self.app))

    async def test_v8_log_lists_the_player_entries_of_the_turn(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, "enter", fx.KEYS_LOG_INV["ver_wifi"], fx.KEYS_LOG_INV["desligar_pc"])
            # Turno 2, depois de um turno 1 em que a1 avançou com alerta.
            self.assertEqual(tuple(screen.log_lines), (
                fx.ALERTS["a1"],
                fx.LABELS["ver_wifi"],
                f"{fx.LABELS['desligar_pc']}: {fx.RESULTS['desligar_pc']}",
            ))

    async def test_v8_log_panel_shows_the_last_line(self):
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app)
            await fx.press(pilot, "enter", fx.KEYS_LOG_INV["desligar_pc"])
            text = flat(fx.drawn(self.app, "#raid-log"))
            self.assertIn(fx.RESULTS["desligar_pc"], text)

    async def test_v8_after_the_last_turn_the_end_screen_opens(self):
        # Plano P2: travado mas com dívida, o raid vai até ao último turno.
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, fx.KEYS_LOG_INV["mudar_wifi"], "enter", "enter", "enter")
            self.assertIs(self.app.screen, screen)
            self.assertEqual(screen.state.turn, 4)
            last = screen.state
            await fx.press(pilot, "enter")
            arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.end_class()), 5.0)
            self.assertTrue(arrived, type(self.app.screen).__name__)
            end = self.app.screen
            self.assertEqual(end.state, self.raid().end_turn(last))
            self.assertIs(end.state.finished, True)
            self.assertEqual(end.round_index, 0)

    async def assert_ends_on_enter(self, pilot, screen, keys, turn: int) -> None:
        """Carrega nas teclas; o último `enter` acaba o raid no turno `turn` e abre o ecrã final."""
        *before, last = keys
        await fx.press(pilot, *before)
        self.assertIs(self.app.screen, screen, "o raid acabou antes do enter que o devia acabar")
        self.assertEqual(last, "enter")
        state = screen.state
        await fx.press(pilot, last)
        arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.end_class()), 5.0)
        self.assertTrue(arrived, type(self.app.screen).__name__)
        end = self.app.screen
        self.assertEqual(end.state, self.raid().end_turn(state))
        self.assertIs(end.state.finished, True)
        self.assertEqual(end.state.turn, turn)
        self.assertEqual(len(end.state.history), turn)

    async def test_v8_blocked_without_debt_ends_the_raid_at_turn_2_p1(self):
        keys = fx.KEYS_LOG_INV
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await self.assert_ends_on_enter(pilot, screen, (keys["ver_wifi"], "enter", keys["mudar_wifi"], "enter"), 2)

    async def test_v8_blocked_without_debt_ends_the_raid_at_turn_1_p4(self):
        keys = fx.KEYS_LOG_INV
        async with self.launch(raid_round=1) as pilot:
            screen = await fx.open_raid(pilot, self.app)
            self.assertEqual(screen.state.profile, "b")
            await self.assert_ends_on_enter(pilot, screen, (keys["desligar_pc"], keys["ver_pc"], "enter"), 1)

    async def test_v8_attacker_reaching_the_goal_ends_the_raid_at_turn_3_p0(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await self.assert_ends_on_enter(pilot, screen, ("enter", "enter", "enter"), 3)

    async def test_v8_with_the_delaying_control_p0_ends_at_turn_4(self):
        async with self.launch() as pilot:
            screen = await fx.open_raid(pilot, self.app, ("1", "2"))
            await self.assert_ends_on_enter(pilot, screen, ("enter", "enter", "enter", "enter"), 4)

    async def test_v8_raid_turn_attacker_is_one_of_the_moves(self):
        # Plano P3: delayed, advanced, advanced, blocked.
        keys = fx.KEYS_LOG_WPA3
        async with self.launch() as pilot:
            await fx.open_raid(pilot, self.app, ("1", "2"))
            await fx.play_turns(pilot, self.app, ((), (keys["ver_wifi"],), (keys["isolar_nas"],)), 4)
            turns = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_turn"]
            self.assertEqual([event["attacker"] for event in turns], ["delayed", "advanced", "advanced", "blocked"])
            for event in turns:
                self.assertIn(event["attacker"], MOVES)


class TestRaidScreenHidesWhatWasNotSeenV810(RaidCase):
    async def test_v8_truly_compromised_device_not_investigated_is_drawn_as_por_ver(self):
        # Variante: b1 não tem alerta. Depois do turno 1 contra b, o pc está comprometido.
        scenario = fx.variant_scenario()
        async with self.launch(scenario, raid_round=1) as pilot:
            screen = await fx.open_raid(pilot, self.app)
            await fx.press(pilot, "enter")
            self.assertIs(self.app.screen, screen)
            raid = self.raid()
            self.assertEqual(raid.device_states(screen.state)["pc"], "compromised")
            self.assertEqual(raid.visible_states(screen.state)["pc"], "unknown")
            network = fx.drawn(self.app, "#raid-network")
            self.assertEqual(network.count(fx.STATE_WORDS["unknown"]), 4, network)
            self.assertNotIn("comprometido", network)
            self.assertNotIn(fx.STATE_GLYPHS["compromised"], network)
            self.assertNotIn("comprometido", ui.static_text(screen.query_one("#raid-network")))

    async def test_v8_profile_id_never_appears_on_the_draft_or_raid_screens(self):
        # V8.10: as duas variantes de uma família têm de parecer iguais, por isso o id do perfil
        # (aqui uma palavra que não existe em mais lado nenhum) nunca é desenhado.
        scenario = fx.variant_scenario()
        keys = fx.KEYS_LOG_INV
        for round_index in (0, 1):
            with self.subTest(round_index=round_index):
                seen = []

                def collect():
                    screen = self.app.screen
                    if isinstance(screen, (fx.draft_class(), fx.raid_class())):
                        seen.append(screen_texts(screen) + "\n" + fx.rendered_text(self.app))

                async with self.launch(scenario, raid_round=round_index) as pilot:
                    await fx.open_draft(pilot, self.app)
                    collect()
                    for key in ("1", "4", "enter", keys["ver_inventario"], keys["ver_pc"], "enter",
                                keys["ver_wifi"], "left", "enter"):
                        await fx.press(pilot, key)
                        collect()
                self.assertGreater(len(seen), 3)
                for index, text in enumerate(seen):
                    for profile_id in fx.VARIANT_PROFILE_IDS:
                        self.assertNotIn(profile_id, text.lower(), f"passo {index}")
                        self.assertNotIn("zzperfil", text.lower(), f"passo {index}")


class TestNoJudgementV810(RaidCase):
    """V8.1 e V8.10: do draft ao último turno, nada marca uma ação como certa ou errada."""

    async def test_v8_whole_raid_against_profile_a(self):
        draft_keys = ("1", "2", "3", "2", "4", "enter")
        # O turno 2 trava a2 e salda a dívida de a1, por isso o segundo enter acaba o raid (V8.3).
        raid_keys = ("6", "9", "1", "3", "left", "right", "6", "4", "enter", "4", "1", "5", "down", "up",
                     "enter")
        seen = []

        def collect():
            screen = self.app.screen
            if isinstance(screen, (fx.draft_class(), fx.raid_class())):
                seen.append((type(screen).__name__, screen_texts(screen), fx.rendered_text(self.app)))

        async with self.launch() as pilot:
            await fx.open_draft(pilot, self.app)
            collect()
            for key in draft_keys + raid_keys:
                await fx.press(pilot, key)
                collect()
            self.assertIsInstance(self.app.screen, fx.end_class())
        self.assertIn(fx.raid_class().__name__, {name for name, _own, _drawn in seen})
        for index, (name, own, drawn_text) in enumerate(seen):
            with self.subTest(step=index, screen=name):
                self.assertEqual(judgement_problems(own, self.scenario), [])
                # No que está desenhado, as barras de deslocamento e o cabeçalho não são texto do raid:
                # verificam-se só as palavras e as marcas.
                self.assertEqual(judgement_problems(drawn_text, self.scenario, glyphs=False), [])


# =============================================================================
# V8.10: RaidEndScreen
# =============================================================================

class EndCase(RaidCase):
    async def play(self, pilot, draft_keys, plan, raid_round: int = 0):
        """Abre o raid com o draft dado, joga o plano (teclas por turno) e devolve o ecrã final."""
        await fx.open_raid(pilot, self.app, draft_keys)
        end = await fx.play_turns(pilot, self.app, plan, self.scenario.turns)
        arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.end_class()), 5.0)
        self.assertTrue(arrived, type(self.app.screen).__name__)
        return self.app.screen

    def end_text(self, screen, selector: str) -> str:
        return ui.widget_text(screen, selector)


class TestRaidEndScreenPlansV810(EndCase):
    async def test_v8_plan_p1_contained(self):
        keys = fx.KEYS_LOG_INV
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "4"), ((keys["ver_wifi"],), (keys["mudar_wifi"],)))
            raid = self.raid()
            with self.subTest("summary attribute"):
                self.assertEqual(end.summary, raid.summary(end.state))
                self.assertEqual(end.state.position, 1)
            with self.subTest("widgets in order"):
                ids = [f"#{widget.id}" for widget in end.query(Static) if f"#{widget.id}" in END_WIDGETS]
                self.assertEqual(ids, list(END_WIDGETS))
            with self.subTest("outcome label, profile and controls"):
                text = self.end_text(end, "#end-outcome")
                self.assertIn("CONTIDO", text)
                self.assertNotIn("PERDAS", text)
                self.assertNotIn("COMPROMETIDO", text)
                self.assertIn(fx.PROFILE_NAMES["a"], text)
                self.assertIn(fx.CONTROL_NAMES["c_log"], text)
                self.assertIn(fx.CONTROL_NAMES["c_inv"], text)
            with self.subTest("outcome says the turn it ended"):
                self.assertEqual(end.state.turn, 2)
                self.assertIn("Fim no turno 2 de 4", flat(self.end_text(end, "#end-outcome")))
            with self.subTest("damage"):
                text = self.end_text(end, "#end-damage")
                self.assertIn("Dano: 0", text)
                self.assertNotIn("PERDA-", text)
            with self.subTest("no debt"):
                text = self.end_text(end, "#end-debt")
                self.assertIn("Nada ficou por resolver.", text)
                self.assertNotIn("Por resolver:", text)
            with self.subTest("best play blocked"):
                best = ui.lines_starting_with(self.end_text(end, "#end-summary"), "Melhor jogada:")
                self.assertEqual(len(best), 1)
                self.assertIn(fx.LABELS["mudar_wifi"], best[0])
                self.assertIn("travou", best[0])
            with self.subTest("weakness of a step"):
                weak = ui.lines_starting_with(self.end_text(end, "#end-summary"), "Falha exposta:")
                self.assertEqual(len(weak), 1)
                self.assertIn(fx.STEP_WEAKNESS["a1"], weak[0])
            with self.subTest("timeline"):
                timeline = end.query_one("#end-timeline", Static)
                self.assertIn("Linha do tempo", title_of(timeline))
                text = ui.static_text(timeline)
                first = timeline_block(text, 1)
                self.assertIn(fx.STEP_TEXTS["a1"], first)
                self.assertNotIn("Travado", first)
                self.assertIn(fx.LABELS["ver_wifi"], after_you(first))
                self.assertIn(fx.ALERTS["a1"], after_you(first))
                second = timeline_block(text, 2)
                self.assertIn("Travado", second)
                self.assertNotIn("Continuou travado", second)
                self.assertIn(fx.STEP_TEXTS["a2"], second)
                self.assertIn(fx.LABELS["mudar_wifi"], after_you(second))
            with self.subTest("timeline has one line per played turn"):
                text = ui.widget_text(end, "#end-timeline")
                self.assertIsNone(re.search(r"(?<![A-Za-z0-9])T3(?![0-9])", text), text)
                self.assertIsNone(re.search(r"(?<![A-Za-z0-9])T4(?![0-9])", text), text)
            with self.subTest("true device states"):
                text = self.end_text(end, "#end-network")
                for name in fx.DEVICE_NAMES.values():
                    self.assertIn(name, text)
                self.assertEqual(text.count("limpo"), 4)
                self.assertIn(fx.STATE_GLYPHS["clean"], text)
            with self.subTest("raid_end event"):
                ends = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_end"]
                self.assertEqual(len(ends), 1)
                self.assertEqual(ends[0]["level"], fx.EXAMPLE_ID)
                self.assertEqual(fx.fields_of(ends[0]),
                                 {"profile": "a", "outcome": "contido", "damage": 0, "debt": 0})
            with self.subTest("round advances"):
                self.assertEqual(self.app.raid_round, 1)
            with self.subTest("no raid_leave"):
                kinds = [event["kind"] for event in fx.raid_events(self.app)]
                self.assertNotIn("raid_leave", kinds)

    async def test_v8_plan_p2_blocked_with_debt_runs_to_the_last_turn(self):
        keys = fx.KEYS_LOG_INV
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "4"), ((keys["mudar_wifi"],),))
            with self.subTest("state"):
                self.assertEqual([record.move for record in end.state.history],
                                 ["advanced", "blocked", "blocked", "blocked"])
                self.assertEqual(end.state.turn, 4)
            with self.subTest("outcome"):
                text = flat(self.end_text(end, "#end-outcome"))
                self.assertIn("CONTIDO COM PERDAS", text)
                self.assertIn("Fim no turno 4 de 4", text)
            with self.subTest("debt"):
                text = self.end_text(end, "#end-debt")
                self.assertIn("Por resolver:", text)
                self.assertEqual(len(lines_with(text, fx.STEP_DEBT["a1"])), 1)
            with self.subTest("first blocked line says Travado and the step"):
                text = ui.widget_text(end, "#end-timeline")
                first = timeline_block(text, 1)
                self.assertIn(fx.STEP_TEXTS["a1"], first)
                self.assertIn(fx.LABELS["mudar_wifi"], after_you(first))
                second = timeline_block(text, 2)
                self.assertIn("Travado", second)
                self.assertNotIn("Continuou travado", second)
                self.assertIn(fx.STEP_TEXTS["a2"], second)
            with self.subTest("later blocked lines say Continuou travado without the step"):
                text = ui.widget_text(end, "#end-timeline")
                for turn in (3, 4):
                    block = timeline_block(text, turn)
                    self.assertIn("Continuou travado", block)
                    self.assertNotIn(fx.STEP_TEXTS["a2"], block)
                    self.assertIn("nada", after_you(block))
                self.assertEqual(text.count(fx.STEP_TEXTS["a2"]), 1, text)
            with self.subTest("raid_end event"):
                ends = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_end"]
                self.assertEqual(fx.fields_of(ends[-1]),
                                 {"profile": "a", "outcome": "contido_com_perdas", "damage": 0, "debt": 1})

    async def test_v8_plan_p3_contained_with_losses(self):
        keys = fx.KEYS_LOG_WPA3
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "2"), ((), (keys["ver_wifi"],), (keys["isolar_nas"],)))
            with self.subTest("outcome label"):
                self.assertIn("CONTIDO COM PERDAS", self.end_text(end, "#end-outcome"))
                self.assertIn(fx.CONTROL_NAMES["c_wpa3"], self.end_text(end, "#end-outcome"))
                self.assertIn("Fim no turno 4 de 4", flat(self.end_text(end, "#end-outcome")))
            with self.subTest("damage and losses"):
                text = self.end_text(end, "#end-damage")
                self.assertIn("Dano: 1", text)
                self.assertEqual(len(lines_with(text, fx.STEP_LOSS["a2"])), 1)
            with self.subTest("debt"):
                text = self.end_text(end, "#end-debt")
                self.assertIn("Por resolver:", text)
                self.assertEqual(len(lines_with(text, fx.STEP_DEBT["a1"])), 1)
                self.assertNotIn("Nada ficou por resolver", text)
            with self.subTest("best play and weakness"):
                summary = self.end_text(end, "#end-summary")
                best = ui.lines_starting_with(summary, "Melhor jogada:")
                self.assertIn(fx.LABELS["isolar_nas"], best[0])
                self.assertIn("travou", best[0])
                weak = ui.lines_starting_with(summary, "Falha exposta:")
                self.assertIn(fx.STEP_WEAKNESS["a2"], weak[0])
            with self.subTest("timeline delayed, advanced and blocked"):
                text = ui.widget_text(end, "#end-timeline")
                first = timeline_block(text, 1)
                self.assertIn("Atrasado", first)
                self.assertIn(fx.STEP_TEXTS["a1"], first)
                self.assertIn(fx.BLOCKED_ALERTS["a1"], after_you(first))
                second = timeline_block(text, 2)
                self.assertIn(fx.STEP_TEXTS["a1"], second)
                self.assertNotIn("Atrasado", second)
                self.assertNotIn("Travado", second)
                third = timeline_block(text, 3)
                self.assertIn(fx.STEP_TEXTS["a2"], third)
                self.assertIn(fx.LABELS["isolar_nas"], after_you(third))
                fourth = timeline_block(text, 4)
                self.assertIn("Travado", fourth)
                self.assertNotIn("Continuou travado", fourth)
                self.assertIn(fx.STEP_TEXTS["a3"], fourth)
                # V8.3 ponto 3: num "blocked" não há alerta, nem o blocked_alert.
                self.assertNotIn(fx.BLOCKED_ALERTS["a1"], fourth)
                self.assertEqual(text.count(fx.BLOCKED_ALERTS["a1"]), 1, text)
            with self.subTest("true device states"):
                text = self.end_text(end, "#end-network")
                self.assertEqual(text.count("isolado"), 1)
                self.assertIn(fx.STATE_GLYPHS["isolated"], text)
                self.assertEqual(text.count("limpo"), 3)
            with self.subTest("raid_end event"):
                ends = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_end"]
                self.assertEqual(fx.fields_of(ends[-1]),
                                 {"profile": "a", "outcome": "contido_com_perdas", "damage": 1, "debt": 1})

    async def test_v8_plan_p0_compromised(self):
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "4"), ())
            with self.subTest("outcome label"):
                self.assertIn("COMPROMETIDO", self.end_text(end, "#end-outcome"))
            with self.subTest("ends when the attacker reaches the goal"):
                self.assertEqual(end.state.turn, 3)
                self.assertIn("Fim no turno 3 de 4", flat(self.end_text(end, "#end-outcome")))
            with self.subTest("damage and losses"):
                text = self.end_text(end, "#end-damage")
                self.assertIn("Dano: 3", text)
                self.assertEqual(len(lines_with(text, fx.STEP_LOSS["a2"])), 1)
                self.assertEqual(len(lines_with(text, fx.STEP_LOSS["a3"])), 1)
            with self.subTest("debt"):
                text = self.end_text(end, "#end-debt")
                self.assertIn("Por resolver:", text)
                self.assertEqual(len(lines_with(text, fx.STEP_DEBT["a1"])), 1)
                self.assertEqual(len(lines_with(text, fx.STEP_DEBT["a3"])), 1)
            with self.subTest("no best play"):
                best = ui.lines_starting_with(self.end_text(end, "#end-summary"), "Melhor jogada:")
                self.assertEqual(len(best), 1)
                self.assertIn("Nenhuma", best[0])
            with self.subTest("weakness is the most damaging step"):
                weak = ui.lines_starting_with(self.end_text(end, "#end-summary"), "Falha exposta:")
                self.assertIn(fx.STEP_WEAKNESS["a3"], weak[0])
            with self.subTest("timeline has the three advanced turns only"):
                text = ui.widget_text(end, "#end-timeline")
                for turn, step in ((1, "a1"), (2, "a2"), (3, "a3")):
                    block = timeline_block(text, turn)
                    self.assertIn(fx.STEP_TEXTS[step], block)
                    self.assertNotIn("Travado", block)
                    self.assertNotIn("Atrasado", block)
                self.assertIn("nada", after_you(timeline_block(text, 2)))
                self.assertIsNone(re.search(r"(?<![A-Za-z0-9])T4(?![0-9])", text), text)
            with self.subTest("true device states"):
                text = self.end_text(end, "#end-network")
                self.assertEqual(text.count("comprometido"), 1)
                self.assertIn(fx.STATE_GLYPHS["compromised"], text)
                self.assertEqual(text.count("limpo"), 3)
            with self.subTest("raid_end event"):
                ends = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_end"]
                self.assertEqual(fx.fields_of(ends[-1]),
                                 {"profile": "a", "outcome": "comprometido", "damage": 3, "debt": 2})

    async def test_v8_plan_p4_weakness_is_the_loss_of_a_contain(self):
        keys = fx.KEYS_LOG_INV
        async with self.launch(raid_round=1) as pilot:
            end = await self.play(pilot, ("1", "4"), ((keys["desligar_pc"], keys["ver_pc"]),))
            self.assertEqual(end.state.profile, "b")
            self.assertEqual(end.state.turn, 1)
            outcome = flat(self.end_text(end, "#end-outcome"))
            self.assertIn("CONTIDO", outcome)
            self.assertNotIn("PERDAS", outcome)
            self.assertIn("Fim no turno 1 de 4", outcome)
            timeline = ui.widget_text(end, "#end-timeline")
            first = timeline_block(timeline, 1)
            self.assertIn("Travado", first)
            self.assertIn(fx.STEP_TEXTS["b1"], first)
            self.assertIsNone(re.search(r"(?<![A-Za-z0-9])T2(?![0-9])", timeline), timeline)
            weak = ui.lines_starting_with(self.end_text(end, "#end-summary"), "Falha exposta:")
            self.assertIn(fx.ACTION_LOSS["desligar_pc"], weak[0])
            self.assertEqual(self.app.raid_round, 2)


class TestRaidEndScreenFlowV810(EndCase):
    async def test_v8_without_survey_the_phase_starts_done(self):
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "4"), ())
            self.assertEqual(end.phase, "done")
            self.assertFalse(is_shown(end.query_one("#end-survey", Static)))

    async def test_v8_survey_asks_the_questions_and_records_answers(self):
        from cyberjogo import events

        async with self.launch(survey=True) as pilot:
            end = await self.play(pilot, ("1", "4"), ())
            self.assertEqual(end.phase, "survey")
            survey = end.query_one("#end-survey", Static)
            self.assertTrue(is_shown(survey))
            text = ui.static_text(survey)
            self.assertIn(events.SURVEY_QUESTIONS[0][1], text)
            self.assertIn("1 = nada, 5 = muito", text)
            self.assertTrue(ui.is_on_screen(end, end.query_one("#end-outcome", Static)))
            count = len(fx.raid_events(self.app))
            await fx.press(pilot, "3")
            self.assertEqual(end.survey_answers, {"continuar": 3})
            self.assertIn(events.SURVEY_QUESTIONS[1][1], ui.static_text(survey))
            await fx.press(pilot, "enter")
            self.assertEqual(end.phase, "survey")
            self.assertIn(events.SURVEY_QUESTIONS[2][1], ui.static_text(survey))
            await fx.press(pilot, "5")
            self.assertEqual(end.phase, "done")
            self.assertEqual(end.survey_answers, {"continuar": 3, "aprendi": 5})
            self.assertFalse(is_shown(survey))
            recorded = self.new_events(count)
            self.assertEqual([event["kind"] for event in recorded], ["survey", "survey"])
            self.assertEqual([fx.fields_of(event) for event in recorded],
                             [{"question": "continuar", "value": 3}, {"question": "aprendi", "value": 5}])
            self.assertEqual({event["level"] for event in recorded}, {fx.EXAMPLE_ID})
            self.assertIsInstance(self.app.screen, fx.end_class())
            self.assertTrue(is_shown(end.query_one("#end-outcome", Static)))

    async def test_v8_survey_hint_names_the_keys(self):
        async with self.launch(survey=True) as pilot:
            end = await self.play(pilot, ("1", "4"), ())
            hint = ui.widget_text(end, "#end-hint")
            for key in ("1 a 5", "Enter", "Esc"):
                self.assertIn(key, hint)
            await fx.press(pilot, "enter", "enter", "enter")
            self.assertEqual(end.phase, "done")
            hint = ui.widget_text(end, "#end-hint")
            self.assertIn("Enter", hint)
            self.assertIn("Esc", hint)
            self.assertNotIn("1 a 5", hint)

    async def test_v8_done_hint_without_survey_has_no_1_a_5(self):
        async with self.launch() as pilot:
            end = await self.play(pilot, ("1", "4"), ())
            self.assertEqual(end.phase, "done")
            hint = ui.widget_text(end, "#end-hint")
            self.assertIn("Enter", hint)
            self.assertIn("Esc", hint)
            self.assertNotIn("1 a 5", hint)

    async def test_v8_enter_when_done_opens_the_draft_with_the_next_profile(self):
        async with self.launch() as pilot:
            await self.play(pilot, ("1", "4"), ())
            await fx.press(pilot, "enter")
            arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.draft_class()), 5.0)
            self.assertTrue(arrived, type(self.app.screen).__name__)
            draft = self.app.screen
            self.assertEqual(draft.round_index, 1)
            self.assertEqual(draft.profile.id, "b")
            starts = [event for event in fx.raid_events(self.app) if event["kind"] == "raid_start"]
            self.assertEqual([fx.fields_of(event) for event in starts], [{"profile": "a"}, {"profile": "b"}])

    async def test_v8_escape_returns_to_the_map_without_raid_leave(self):
        async with self.launch() as pilot:
            await self.play(pilot, ("1", "4"), ())
            await fx.press(pilot, "escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, fx.map_class())
            self.assertNotIn("raid_leave", [event["kind"] for event in fx.raid_events(self.app)])

    async def test_v8_escape_during_the_survey_returns_to_the_map(self):
        async with self.launch(survey=True) as pilot:
            await self.play(pilot, ("1", "4"), ())
            await fx.press(pilot, "escape")
            await ui.settle(pilot)
            self.assertIsInstance(self.app.screen, fx.map_class())
            kinds = [event["kind"] for event in fx.raid_events(self.app)]
            self.assertNotIn("raid_leave", kinds)
            self.assertNotIn("survey", kinds)


class TestRaidLeavesProgressAloneV81(EndCase):
    async def test_v8_full_raid_changes_neither_the_progress_file_nor_the_state(self):
        import copy

        from cyberjogo import progress

        progress.save(self.path, self.state)
        keys = fx.KEYS_LOG_INV
        async with self.launch() as pilot:
            await ui.settle(pilot)
            saved = self.path.read_bytes()
            state = copy.deepcopy(self.app.state)
            await self.play(pilot, ("1", "4"), ((keys["ver_wifi"],), (keys["mudar_wifi"],)))
            await fx.press(pilot, "escape")
            await ui.settle(pilot)
            self.assertEqual(self.path.read_bytes(), saved)
            self.assertEqual(self.app.state, state)


# =============================================================================
# Módulo ui/raid.py
# =============================================================================

def string_constants(source: str) -> list:
    tree = ast.parse(source)
    return [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)]


def imported_modules(source: str) -> list:
    names = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            names.append(base)
            if not node.module:
                names.extend("." * node.level + alias.name for alias in node.names)
    return names


class TestRaidUIModuleV810(unittest.TestCase):
    def source(self) -> str:
        self.assertTrue(UI_RAID.is_file(), "falta cyberjogo/ui/raid.py")
        return UI_RAID.read_text(encoding="utf-8")

    def test_v8_raid_ui_has_no_colour_literals(self):
        words = re.compile(r"(?<![a-z])(" + "|".join(COLOUR_WORDS) + r")(?![a-z])", re.IGNORECASE)
        for text in string_constants(self.source()):
            with self.subTest(text=text[:40]):
                self.assertIsNone(HEX_COLOUR.search(text), f"cor literal em {text!r}")
                self.assertIsNone(words.search(text), f"nome de cor em {text!r}")

    def test_v8_raid_ui_does_not_import_the_app_module(self):
        for name in imported_modules(self.source()):
            with self.subTest(module=name):
                self.assertNotIn(name, ("cyberjogo.ui.app", ".app", "..ui.app"))

    def test_v8_state_glyphs_and_words(self):
        from cyberjogo.ui import raid as module

        self.assertEqual(module.STATE_GLYPHS, fx.STATE_GLYPHS)
        self.assertEqual(module.STATE_WORDS, fx.STATE_WORDS)

    def test_v8_outcome_labels(self):
        from cyberjogo.ui import raid as module

        labels = getattr(module, "OUTCOME_LABELS", None) or getattr(module.RaidEndScreen, "OUTCOME_LABELS")
        self.assertEqual(labels, {"contido": "CONTIDO", "contido_com_perdas": "CONTIDO COM PERDAS",
                                  "comprometido": "COMPROMETIDO"})

    def test_v8_raid_ui_uses_no_random_and_no_clock(self):
        names = imported_modules(self.source())
        self.assertNotIn("random", names)
        self.assertNotIn("time", names)


# =============================================================================
# Tamanhos: 80x24 e 100x30 (V8.10)
# =============================================================================

class LayoutChecks:
    """Requisitos de tamanho de V8.10, corridos com o cenário máximo em cada tamanho."""

    def visible(self) -> str:
        return fx.rendered_text(self.app)

    def assert_visible(self, *fragments) -> None:
        text = self.visible()
        for fragment in fragments:
            self.assertIn(fragment, text, f"{fragment!r} não está desenhado a {self.size}")

    async def open_max_raid(self, pilot):
        return await fx.open_raid(pilot, self.app, ("1", "2"))

    async def test_v8_draft_fits_without_scrolling(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            draft = await fx.open_draft(pilot, self.app)
            self.assert_visible(fx.MAX_TITLE, "BRIEFINI", "BRIEFFIM", "Perfil do atacante")
            self.assert_visible(fx.MAX_PROFILE_NAMES[0].split()[0], fx.MAX_PROFILE_NAMES[0].split()[-1])
            for tactic in fx.MAX_TACTICS[0]:
                self.assert_visible(tactic.split()[0], tactic.split()[-1])
            for name, text in zip(fx.MAX_CONTROL_NAMES, fx.MAX_CONTROL_TEXTS):
                self.assert_visible(name.split()[0], name.split()[-1], text.split()[0], text.split()[-1])
            hint = draft.query_one("#draft-hint")
            self.assertTrue(ui.is_on_screen(draft, hint))
            self.assertIn("Esc", fx.drawn(self.app, "#draft-hint"))

    async def test_v8_the_six_raid_widgets_are_on_screen(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            screen = await self.open_max_raid(pilot)
            for selector in RAID_WIDGETS:
                with self.subTest(widget=selector):
                    self.assertTrue(ui.is_on_screen(screen, screen.query_one(selector)), selector)

    async def test_v8_all_devices_and_twelve_actions_are_visible(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            screen = await self.open_max_raid(pilot)
            self.assertEqual(len(screen.actions), 12)
            network = fx.drawn(self.app, "#raid-network")
            for name in fx.MAX_DEVICE_NAMES:
                self.assertIn(name, network)
            actions = fx.drawn(self.app, "#raid-actions")
            for label in fx.MAX_LABELS:
                self.assertIn(label.split()[0], actions)
                self.assertIn(label.split()[-1], actions)

    async def test_v8_first_evidence_line_is_visible_unwrapped(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            await self.open_max_raid(pilot)
            await fx.press(pilot, fx.KEY_EVIDENCE_6)
            self.assert_visible(fx.EVIDENCE_6_LINES[0])

    async def test_v8_log_panel_shows_the_last_two_lines(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            screen = await self.open_max_raid(pilot)
            await fx.press(pilot, "enter", "3", "4", "5")
            self.assertGreaterEqual(len(screen.log_lines), 2)
            log = fx.drawn(self.app, "#raid-log")
            for line in screen.log_lines[-2:]:
                with self.subTest(line=line):
                    self.assertIn(line.split()[0], log)
                    self.assertIn(line.split()[-1], log)

    async def test_v8_scroll_marker_matches_whether_the_evidence_fits(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            screen = await self.open_max_raid(pilot)
            await fx.press(pilot, fx.KEY_EVIDENCE_6)
            panel = screen.query_one("#raid-evidence")

            def consistent() -> bool:
                if panel.max_scroll_y > 0:
                    return "▼" in subtitle_of(panel)
                return subtitle_of(panel) == ""

            settled = await ui.wait_until(pilot, consistent, seconds=3.0)
            self.assertTrue(settled, f"max_scroll_y={panel.max_scroll_y}, subtitle={subtitle_of(panel)!r}")


class TestRaidLayoutSmallV810(LayoutChecks, RaidCase):
    size = RAID_SMALL

    async def test_v8_intel_first_line_is_visible_after_a_four_line_evidence(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            await self.open_max_raid(pilot)
            await fx.press(pilot, fx.KEY_EVIDENCE_4)
            for line in fx.EVIDENCE_4_LINES:
                self.assert_visible(line)
            evidence = fx.drawn(self.app, "#raid-evidence")
            self.assertIn("Intel:", evidence)
            self.assertIn("INTEL4INI", evidence)

    async def test_v8_no_evidence_line_is_wrapped_at_80_columns(self):
        # A intel de INTEL_SCROLL não cabe em 24 linhas: o painel tem de deslocar (V8.10).
        async with self.launch(fx.maximal_scenario(intel_6=fx.INTEL_SCROLL)) as pilot:
            screen = await self.open_max_raid(pilot)
            await fx.press(pilot, fx.KEY_EVIDENCE_6)
            panel = screen.query_one("#raid-evidence")
            scrolls = await ui.wait_until(pilot, lambda: panel.max_scroll_y > 0, seconds=3.0)
            self.assertTrue(scrolls, f"max_scroll_y={panel.max_scroll_y}")
            marked = await ui.wait_until(pilot, lambda: "▼" in subtitle_of(panel), seconds=3.0)
            self.assertTrue(marked, f"subtitle={subtitle_of(panel)!r}")
            seen = set(fx.rendered_lines(self.app))
            start = panel.scroll_y
            for _ in range(12):
                await fx.press(pilot, "down")
                seen.update(fx.rendered_lines(self.app))
            moved = await ui.wait_until(pilot, lambda: panel.scroll_y != start, seconds=3.0)
            self.assertTrue(moved, "down não deslocou o painel da evidência")
            self.assertGreater(panel.scroll_y, start)
            drawn_text = "\n".join(seen)
            for line in fx.EVIDENCE_6_LINES:
                with self.subTest(line=line[:6]):
                    self.assertIn(line, drawn_text)

    async def test_v8_end_screen_top_fits_with_the_real_scenario(self):
        scenario = fx.real_scenario()
        async with self.launch(scenario) as pilot:
            await fx.open_raid(pilot, self.app, ("1", "2"))
            await fx.play_turns(pilot, self.app, (), scenario.turns)
            arrived = await ui.wait_until(pilot, lambda: isinstance(self.app.screen, fx.end_class()), 5.0)
            self.assertTrue(arrived, type(self.app.screen).__name__)
            end = self.app.screen
            for selector in ("#end-outcome", "#end-damage", "#end-debt"):
                with self.subTest(widget=selector):
                    self.assertTrue(ui.is_on_screen(end, end.query_one(selector, Static)), selector)
            summary = end.query_one("#end-summary", Static)
            self.assertTrue(summary.display and 0 <= summary.region.y < end.size.height)
            self.assert_visible("Melhor jogada:", "Dano:")
            # O resto alcança-se com down.
            seen = fx.rendered_text(self.app)
            for _ in range(40):
                await fx.press(pilot, "down")
                seen += "\n" + fx.rendered_text(self.app)
            self.assertIn("Linha do tempo", seen)
            self.assertIn(scenario.devices[-1].name, seen)


class TestRaidLayoutLargeV810(LayoutChecks, RaidCase):
    size = RAID_SIZE

    async def test_v8_six_line_evidence_with_long_intel_fits(self):
        async with self.launch(fx.maximal_scenario()) as pilot:
            screen = await self.open_max_raid(pilot)
            await fx.press(pilot, fx.KEY_EVIDENCE_6)
            for line in fx.EVIDENCE_6_LINES:
                self.assert_visible(line)
            evidence = fx.drawn(self.app, "#raid-evidence")
            self.assertIn("INTEL6INI", evidence)
            self.assertIn("INTEL6FIM", evidence)
            self.assertEqual(subtitle_of(screen.query_one("#raid-evidence")), "")


if __name__ == "__main__":
    unittest.main()
