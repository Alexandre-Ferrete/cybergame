"""Testes do motor do raid, `cyberjogo.raid` (especificação da fase 2, V8.2, V8.3 e V8.5).

Escritos a partir da especificação, sem ler a implementação. O módulo é importado
dentro das funções, para que a sua falta faça falhar cada teste em vez de partir
a recolha. O cenário de V8.5 vem de `tests/raid_fixtures.py`; as variantes dele
servem os casos que o exemplo não cobre e são verificáveis à mão.
"""

import ast
import copy
import dataclasses
import itertools
import unittest
from pathlib import Path

from tests import raid_fixtures as F
from tests.raid_fixtures import LOG_INV, LOG_WPA3, STEP_TEXTS, LABELS, RESULTS

PACKAGE = Path(__file__).resolve().parent.parent / "cyberjogo"
A1_DEBT = STEP_TEXTS["a1"][3]
B1_DEBT = STEP_TEXTS["b1"][3]
A1_ALERT = STEP_TEXTS["a1"][4]
A1_BLOCKED_ALERT = STEP_TEXTS["a1"][5]
B1_ALERT = STEP_TEXTS["b1"][4]


def R():
    return F.raid()


def ex():
    return F.example_scenario()


def start(profile="a", draft=LOG_INV, scenario=None):
    return R().new_raid(scenario or ex(), profile, draft)


def run(state, *action_ids):
    for action_id in action_ids:
        state = R().act(state, action_id)
    return state


def turn(state, *action_ids):
    """Faz as ações e termina o turno."""
    return R().end_turn(run(state, *action_ids))


def moves(state):
    return [record.move for record in state.history]


def played(profile, draft, plan, scenario=None):
    return R().play(scenario or ex(), profile, draft, plan)


def has_code(problems, code, fragment=None):
    for line in problems:
        if line.startswith(f"{code}: ") and (fragment is None or fragment in line):
            return True
    return False


# --------------------------------------------------------------------------
# V8.2: constantes e dados
# --------------------------------------------------------------------------

class TestConstants(unittest.TestCase):
    def test_v8_constants(self):
        raid = R()
        self.assertEqual(raid.ID_PATTERN, r"[a-z][a-z0-9_]{0,19}")
        self.assertEqual(raid.ACTION_KINDS, ("investigate", "contain"))
        self.assertEqual(raid.DEVICE_STATES, ("clean", "compromised", "isolated"))
        self.assertEqual(raid.VISIBLE_STATES,
                         ("unknown", "clean", "suspect", "compromised", "isolated"))
        self.assertEqual(raid.MARK_STATES, ("clean", "suspect", "compromised"))
        self.assertEqual(raid.OUTCOMES, ("contido", "contido_com_perdas", "comprometido"))
        self.assertEqual(raid.MOVES, ("advanced", "delayed", "blocked"))
        self.assertEqual(raid.NOT_COMPROMISED, "nao_comprometido")
        self.assertEqual(raid.DRAFT_SIZE, 2)
        self.assertEqual(raid.ACTION_KEYS, "123456789abc")

    def test_v8_twelve_action_keys_without_repetition(self):
        keys = R().ACTION_KEYS
        self.assertEqual(len(keys), 12)
        self.assertEqual(len(set(keys)), 12)


class TestDataclasses(unittest.TestCase):
    FIELDS = {
        "Device": ("id", "name"),
        "Control": ("id", "name", "text"),
        "Variant": ("when", "evidence", "intel", "marks"),
        "Action": ("id", "kind", "label", "device", "cost", "requires", "variants", "result",
                   "isolates", "resolves", "damage", "loss"),
        "Step": ("id", "text", "weakness", "device", "damage", "loss", "debt", "compromises",
                 "blocked_by", "delayed_by", "alert", "blocked_alert", "alert_if"),
        "Profile": ("id", "name", "tactics", "steps"),
        "Scenario": ("id", "title", "briefing", "turns", "action_points", "contained_max_damage",
                     "devices", "controls", "actions", "profiles"),
        "Finding": ("turn", "action", "variant"),
        "LogEntry": ("turn", "source", "text"),
        "TurnRecord": ("turn", "actions", "move", "step", "alert"),
        "RaidState": ("scenario", "profile", "draft", "turn", "ap", "position", "delayed", "done",
                      "resolved", "turn_actions", "visible", "findings", "log", "history",
                      "finished"),
        "TimelineRow": ("turn", "move", "step_text", "seen"),
        "Summary": ("outcome", "damage", "losses", "debt", "best_play", "weakness", "timeline"),
    }

    def test_v8_field_order(self):
        raid = R()
        for name, fields in self.FIELDS.items():
            with self.subTest(dataclass=name):
                cls = getattr(raid, name)
                self.assertTrue(dataclasses.is_dataclass(cls))
                self.assertEqual(tuple(f.name for f in dataclasses.fields(cls)), fields)

    def test_v8_all_dataclasses_are_frozen(self):
        raid = R()
        for name in self.FIELDS:
            with self.subTest(dataclass=name):
                self.assertTrue(getattr(raid, name).__dataclass_params__.frozen)

    def test_v8_frozen_instance_cannot_change(self):
        device = R().Device(id="router", name="Router")
        with self.assertRaises(dataclasses.FrozenInstanceError):
            device.name = "outro"

    def test_v8_action_defaults(self):
        action = R().Action(id="x", kind="contain", label="X", device="pc", cost=1)
        self.assertEqual(
            (action.requires, action.variants, action.result, action.isolates, action.resolves,
             action.damage, action.loss),
            ((), (), "", (), (), 0, ""),
        )

    def test_v8_step_defaults(self):
        step = R().Step(id="s", text="T", weakness="W")
        self.assertEqual(
            (step.device, step.damage, step.loss, step.debt, step.compromises, step.blocked_by,
             step.delayed_by, step.alert, step.blocked_alert, step.alert_if),
            ("", 0, "", "", (), (), (), "", "", ()),
        )


# --------------------------------------------------------------------------
# V8.2: tokens
# --------------------------------------------------------------------------

class TestHolds(unittest.TestCase):
    def test_v8_control_token(self):
        state = start("a", LOG_INV)
        holds = R().holds
        self.assertTrue(holds(state, "control:c_log"))
        self.assertTrue(holds(state, "control:c_inv"))
        self.assertFalse(holds(state, "control:c_wpa3"))
        self.assertFalse(holds(state, "!control:c_log"))
        self.assertTrue(holds(state, "!control:c_wpa3"))

    def test_v8_done_token(self):
        holds = R().holds
        state = start("a", LOG_INV)
        self.assertFalse(holds(state, "done:ver_wifi"))
        self.assertTrue(holds(state, "!done:ver_wifi"))
        state = run(state, "ver_wifi")
        self.assertTrue(holds(state, "done:ver_wifi"))
        self.assertFalse(holds(state, "!done:ver_wifi"))
        self.assertFalse(holds(state, "done:mudar_wifi"))

    def test_v8_step_token_counts_only_successful_steps(self):
        holds = R().holds
        state = start("a", LOG_INV)
        self.assertFalse(holds(state, "step:a1"))
        self.assertTrue(holds(state, "!step:a1"))
        state = turn(state)                      # a1 avança
        self.assertTrue(holds(state, "step:a1"))
        self.assertFalse(holds(state, "step:a2"))
        self.assertTrue(holds(state, "!step:a2"))

    def test_v8_step_token_of_another_profile_is_never_true(self):
        holds = R().holds
        state = played("a", LOG_INV, ())        # position == 3
        self.assertEqual(state.position, 3)
        self.assertFalse(holds(state, "step:b1"))
        self.assertTrue(holds(state, "!step:b1"))
        state_b = turn(start("b", LOG_INV))      # b1 avança
        self.assertEqual(state_b.position, 1)
        self.assertFalse(holds(state_b, "step:a1"))

    def test_v8_profile_token(self):
        holds = R().holds
        state = start("b", LOG_INV)
        self.assertTrue(holds(state, "profile:b"))
        self.assertFalse(holds(state, "profile:a"))
        self.assertTrue(holds(state, "!profile:a"))
        self.assertFalse(holds(state, "!profile:b"))

    def test_v8_unknown_prefix_is_an_error(self):
        state = start()
        for token in ("device:router", "zzz:x", "!action:ver_wifi"):
            with self.subTest(token=token):
                with self.assertRaises(ValueError):
                    R().holds(state, token)


# --------------------------------------------------------------------------
# V8.3: perfis, drafts e início
# --------------------------------------------------------------------------

class TestDraftsAndRounds(unittest.TestCase):
    def test_v8_profile_for_round_rotates(self):
        scenario = ex()
        ids = [R().profile_for_round(scenario, i).id for i in range(5)]
        self.assertEqual(ids, ["a", "b", "a", "b", "a"])

    def test_v8_profile_for_round_returns_the_profile(self):
        scenario = ex()
        self.assertIs(R().profile_for_round(scenario, 1), scenario.profiles[1])

    def test_v8_drafts_are_the_pairs_in_file_order(self):
        expected = tuple(itertools.combinations(F.CONTROLS, 2))
        self.assertEqual(R().drafts(ex()), expected)

    def test_v8_drafts_count(self):
        self.assertEqual(len(R().drafts(ex())), 10)
        six = dataclasses.replace(ex(), controls=ex().controls + (
            R().Control(id="c_extra", name="Extra", text="Mais um."),))
        self.assertEqual(len(R().drafts(six)), 15)


class TestNewRaid(unittest.TestCase):
    def test_v8_initial_state(self):
        scenario = ex()
        state = R().new_raid(scenario, "a", LOG_INV)
        self.assertEqual(state.scenario, scenario)
        self.assertEqual(state.profile, "a")
        self.assertEqual(state.draft, ("c_log", "c_inv"))
        self.assertEqual(state.turn, 1)
        self.assertEqual(state.ap, 2)
        self.assertEqual(state.position, 0)
        for name in ("delayed", "done", "resolved", "turn_actions", "findings", "log", "history"):
            with self.subTest(field=name):
                self.assertEqual(getattr(state, name), ())
        self.assertEqual(state.visible, (("router", "unknown"), ("pc", "unknown"),
                                         ("nas", "unknown"), ("imp", "unknown")))
        self.assertFalse(state.finished)

    def test_v8_ap_comes_from_the_scenario(self):
        scenario = dataclasses.replace(ex(), action_points=3)
        self.assertEqual(R().new_raid(scenario, "b", LOG_INV).ap, 3)

    def test_v8_draft_is_sorted_by_control_order(self):
        state = R().new_raid(ex(), "a", ("c_inv", "c_log"))
        self.assertEqual(state.draft, ("c_log", "c_inv"))
        state = R().new_raid(ex(), "a", ["c_bkp", "c_wpa3"])
        self.assertEqual(state.draft, ("c_wpa3", "c_bkp"))

    def test_v8_unknown_profile_is_an_error(self):
        with self.assertRaises(ValueError):
            R().new_raid(ex(), "c", LOG_INV)

    def test_v8_invalid_drafts_are_errors(self):
        for draft in ((), ("c_log",), ("c_log", "c_log"), ("c_log", "c_inv", "c_bkp"),
                      ("c_log", "nada")):
            with self.subTest(draft=draft):
                with self.assertRaises(ValueError):
                    R().new_raid(ex(), "a", draft)


class TestRaidActions(unittest.TestCase):
    def ids(self, draft, scenario=None):
        return [a.id for a in R().raid_actions(scenario or ex(), draft)]

    def test_v8_example_list_for_log_and_inventory(self):
        self.assertEqual(self.ids(LOG_INV), ["ver_wifi", "ver_inventario", "ver_pc", "mudar_wifi",
                                             "desligar_pc", "isolar_nas"])

    def test_v8_returns_the_action_objects(self):
        scenario = ex()
        actions = R().raid_actions(scenario, LOG_INV)
        self.assertIsInstance(actions, tuple)
        self.assertEqual(actions[0], scenario.actions[0])

    def test_v8_without_controls_required(self):
        self.assertEqual(self.ids(LOG_WPA3), ["ver_wifi", "ver_pc", "mudar_wifi", "desligar_pc",
                                              "isolar_nas"])

    def test_v8_both_optional_controls(self):
        self.assertEqual(self.ids(("c_inv", "c_bkp")), list(F.ACTION_ORDER))

    def test_v8_done_requirements_do_not_remove_an_action(self):
        # isolar_nas exige done:ver_wifi, mas está na lista desde o início.
        self.assertIn("isolar_nas", self.ids(LOG_WPA3))

    def test_v8_negated_control_requirement(self):
        scenario = F.replace_action(ex(), "ver_pc", requires=("!control:c_log",))
        self.assertNotIn("ver_pc", self.ids(LOG_INV, scenario))
        self.assertIn("ver_pc", self.ids(("c_wpa3", "c_inv"), scenario))

    def test_v8_action_keys_follow_positions(self):
        actions = R().raid_actions(ex(), LOG_INV)
        keys = {R().ACTION_KEYS[i]: a.id for i, a in enumerate(actions)}
        self.assertEqual(keys["1"], "ver_wifi")
        self.assertEqual(keys["6"], "isolar_nas")


class TestActionStatus(unittest.TestCase):
    def status(self, state, action_id):
        return R().action_status(state, action_id)

    def test_v8_available_at_start(self):
        state = start()
        for action_id in ("ver_wifi", "ver_inventario", "ver_pc", "mudar_wifi", "desligar_pc"):
            with self.subTest(action=action_id):
                self.assertEqual(self.status(state, action_id), "available")

    def test_v8_locked_while_done_requirement_false(self):
        state = start()
        self.assertEqual(self.status(state, "isolar_nas"), "locked")
        state = turn(state, "ver_wifi")
        self.assertEqual(self.status(state, "isolar_nas"), "available")

    def test_v8_negated_done_requirement_locks_after_the_action(self):
        scenario = F.replace_action(ex(), "desligar_pc", requires=("!done:ver_wifi",))
        state = start(scenario=scenario)
        self.assertEqual(self.status(state, "desligar_pc"), "available")
        state = run(state, "ver_wifi")
        self.assertEqual(self.status(state, "desligar_pc"), "locked")

    def test_v8_no_ap_when_cost_is_greater_than_ap(self):
        state = run(start(), "ver_wifi")         # resta 1 PA
        self.assertEqual(self.status(state, "mudar_wifi"), "no_ap")
        self.assertEqual(self.status(state, "ver_pc"), "available")   # custo == PA

    def test_v8_used_after_a_contain(self):
        state = run(start(), "desligar_pc")
        self.assertEqual(self.status(state, "desligar_pc"), "used")

    def test_v8_investigate_is_never_used(self):
        state = turn(start(), "ver_wifi")
        self.assertEqual(self.status(state, "ver_wifi"), "available")

    def test_v8_used_comes_before_locked(self):
        scenario = F.replace_action(ex(), "desligar_pc", requires=("!done:ver_wifi",))
        state = run(start(scenario=scenario), "desligar_pc", "ver_wifi")
        self.assertEqual(self.status(state, "desligar_pc"), "used")

    def test_v8_used_comes_before_no_ap(self):
        state = run(start(), "mudar_wifi")       # 0 PA
        self.assertEqual(self.status(state, "mudar_wifi"), "used")

    def test_v8_locked_comes_before_no_ap(self):
        state = run(start(), "mudar_wifi")       # 0 PA, isolar_nas exige done:ver_wifi
        self.assertEqual(self.status(state, "isolar_nas"), "locked")

    def test_v8_action_outside_the_raid_is_an_error(self):
        state = start("a", LOG_WPA3)
        for action_id in ("ver_inventario", "repor_copia", "nada"):
            with self.subTest(action=action_id):
                with self.assertRaises(ValueError):
                    self.status(state, action_id)


# --------------------------------------------------------------------------
# V8.3: act
# --------------------------------------------------------------------------

class TestAct(unittest.TestCase):
    def test_v8_cost_is_paid(self):
        state = run(start(), "ver_wifi")
        self.assertEqual(state.ap, 1)
        state = run(start(), "mudar_wifi")
        self.assertEqual(state.ap, 0)

    def test_v8_turn_actions_and_done(self):
        state = run(start(), "ver_wifi", "ver_wifi")
        self.assertEqual(state.turn_actions, ("ver_wifi", "ver_wifi"))
        self.assertEqual(state.done, ("ver_wifi",))
        state = turn(state)
        state = run(state, "desligar_pc", "ver_wifi")
        self.assertEqual(state.turn_actions, ("desligar_pc", "ver_wifi"))
        self.assertEqual(state.done, ("ver_wifi", "desligar_pc"))

    def test_v8_investigate_can_be_repeated_and_pays_again(self):
        state = run(start(), "ver_wifi", "ver_wifi")
        self.assertEqual(state.ap, 0)
        self.assertEqual(len(state.findings), 2)

    def test_v8_finding_records_turn_action_and_variant(self):
        state = run(start("a"), "ver_wifi")
        self.assertEqual(state.findings, (R().Finding(turn=1, action="ver_wifi", variant=1),))
        state = run(R().end_turn(state), "ver_wifi")    # turno 2: a1 já teve êxito
        self.assertEqual(state.findings[-1], R().Finding(turn=2, action="ver_wifi", variant=0))

    def test_v8_variant_is_chosen_before_the_action(self):
        raid = R()
        scenario = F.replace_action(ex(), "ver_wifi", variants=(
            raid.Variant(when=("!done:ver_wifi",), evidence="primeira vez", intel="I",
                         marks=(("router", "suspect"),)),
            raid.Variant(when=(), evidence="outra vez", intel="I", marks=()),
        ))
        state = run(start(scenario=scenario), "ver_wifi", "ver_wifi")
        self.assertEqual([f.variant for f in state.findings], [0, 1])

    def test_v8_first_variant_whose_when_holds(self):
        state = run(start("b", LOG_INV), "ver_inventario")     # when = profile:b
        self.assertEqual(state.findings[-1].variant, 0)
        state = run(start("a", LOG_INV), "ver_inventario")
        self.assertEqual(state.findings[-1].variant, 1)

    def test_v8_marks_replace_the_visible_state(self):
        state = run(start("b", LOG_INV), "ver_inventario")
        self.assertEqual(R().visible_states(state)["pc"], "suspect")
        state = run(state, "ver_pc")                            # variante 1: pc clean
        self.assertEqual(R().visible_states(state)["pc"], "clean")

    def test_v8_variant_without_marks_changes_nothing(self):
        state = run(start("a", LOG_INV), "ver_inventario")
        self.assertEqual(set(R().visible_states(state).values()), {"unknown"})

    def test_v8_marks_never_change_isolated(self):
        state = run(start("b", LOG_INV), "desligar_pc", "ver_pc")
        self.assertEqual(state.findings[-1].variant, 1)
        self.assertEqual(R().visible_states(state)["pc"], "isolated")

    def test_v8_investigate_log_entry(self):
        state = run(start(), "ver_wifi")
        self.assertEqual(state.log, (R().LogEntry(turn=1, source="player",
                                                  text=LABELS["ver_wifi"]),))

    def test_v8_contain_log_entry(self):
        state = turn(start())
        state = run(state, "desligar_pc")
        self.assertEqual(state.log[-1], R().LogEntry(
            turn=2, source="player", text=f"{LABELS['desligar_pc']}: {RESULTS['desligar_pc']}"))

    def test_v8_contain_isolates(self):
        state = run(start(), "desligar_pc")
        self.assertEqual(R().visible_states(state)["pc"], "isolated")
        self.assertEqual(state.findings, ())

    def test_v8_contain_does_not_add_findings(self):
        state = run(start(), "mudar_wifi")
        self.assertEqual(state.findings, ())

    def test_v8_isolated_stays_isolated_after_alert(self):
        # b1 é travado por desligar_pc, por isso o alerta não volta a mexer no pc.
        state = turn(start("b", LOG_INV), "desligar_pc")
        self.assertEqual(R().visible_states(state)["pc"], "isolated")

    def test_v8_contain_only_once(self):
        state = turn(start(), "desligar_pc")
        with self.assertRaises(ValueError):
            R().act(state, "desligar_pc")

    def test_v8_resolves_a_step_that_already_succeeded(self):
        state = turn(start("a", LOG_INV))       # a1 avança
        state = run(state, "mudar_wifi")
        self.assertEqual(state.resolved, ("a1",))

    def test_v8_resolve_before_the_step_does_nothing(self):
        state = run(start("a", LOG_INV), "mudar_wifi")
        self.assertEqual(state.resolved, ())
        state = turn(state)                      # a1 avança depois
        self.assertEqual(state.resolved, ())

    def test_v8_resolves_only_steps_of_the_profile_in_play(self):
        # repor_copia passa a saldar a1 e b1; contra a, depois de a1, só a1 entra.
        scenario = F.replace_action(ex(), "repor_copia", resolves=("b1", "a1"))
        state = turn(start("a", ("c_log", "c_bkp"), scenario))
        self.assertEqual(state.position, 1)
        state = run(state, "repor_copia")
        self.assertEqual(state.resolved, ("a1",))

    def test_v8_resolves_skips_steps_not_yet_successful(self):
        state = turn(start("a", ("c_log", "c_bkp")))   # só a1 teve êxito
        state = run(state, "repor_copia")              # resolves a3 e b3
        self.assertEqual(state.resolved, ())

    def test_v8_errors_for_unavailable_actions(self):
        cases = {
            "locked": (start(), "isolar_nas"),
            "no_ap": (run(start(), "mudar_wifi"), "ver_wifi"),
            "used": (turn(start(), "desligar_pc"), "desligar_pc"),
            "fora do raid": (start("a", LOG_WPA3), "ver_inventario"),
            "desconhecida": (start(), "nada"),
        }
        for name, (state, action_id) in cases.items():
            with self.subTest(case=name):
                with self.assertRaises(ValueError):
                    R().act(state, action_id)

    def test_v8_act_after_the_end_is_an_error(self):
        state = played("a", LOG_INV, ())
        with self.assertRaises(ValueError):
            R().act(state, "ver_wifi")

    def test_v8_act_does_not_change_the_input_state(self):
        for action_id in ("ver_wifi", "desligar_pc", "mudar_wifi"):
            with self.subTest(action=action_id):
                state = turn(start("a", LOG_INV))
                before = copy.deepcopy(state)
                after = R().act(state, action_id)
                self.assertEqual(state, before)
                self.assertNotEqual(after, before)


# --------------------------------------------------------------------------
# V8.3: end_turn
# --------------------------------------------------------------------------

class TestEndTurn(unittest.TestCase):
    def test_v8_advanced_moves_position(self):
        state = turn(start("a", LOG_INV))
        self.assertEqual(state.position, 1)
        self.assertEqual(state.history[-1].move, "advanced")
        self.assertEqual(state.history[-1].step, "a1")

    def test_v8_blocked_changes_nothing_and_stays_blocked(self):
        # P5: b1 tem êxito no turno 1 (dívida por saldar); desligar_pc trava b2 daí em diante.
        state = turn(start("b", LOG_INV))
        state = turn(state, "desligar_pc")
        self.assertEqual(state.position, 1)
        self.assertFalse(state.finished)
        state = turn(turn(state))
        self.assertEqual(moves(state), ["advanced", "blocked", "blocked", "blocked"])
        self.assertEqual(state.position, 1)
        self.assertEqual([r.step for r in state.history], ["b1", "b2", "b2", "b2"])

    def test_v8_delayed_only_once(self):
        state = turn(start("a", LOG_WPA3))
        self.assertEqual(state.history[-1].move, "delayed")
        self.assertEqual(state.delayed, ("a1",))
        self.assertEqual(state.position, 0)
        state = turn(state)
        self.assertEqual(state.history[-1].move, "advanced")
        self.assertEqual(state.position, 1)
        self.assertEqual(state.delayed, ("a1",))

    def test_v8_blocked_is_checked_before_delayed(self):
        scenario = F.replace_step(ex(), "a1", blocked_by=("control:c_wpa3",))
        state = turn(start("a", LOG_WPA3, scenario))
        self.assertEqual(state.history[-1].move, "blocked")
        self.assertEqual(state.delayed, ())

    def test_v8_raid_ends_when_the_plan_completes(self):
        # V8.3 end_turn, ponto 5: position == len(steps) acaba o raid; não há jogada "idle".
        state = start("a", LOG_INV)
        state = turn(turn(state))
        self.assertFalse(state.finished)
        state = turn(state)
        self.assertTrue(state.finished)
        self.assertEqual(moves(state), ["advanced", "advanced", "advanced"])
        self.assertEqual(state.turn, 3)
        self.assertEqual(state.ap, 0)
        self.assertEqual(state.history[-1], R().TurnRecord(turn=3, actions=(), move="advanced",
                                                           step="a3", alert=""))

    def test_v8_alert_on_advanced_is_logged(self):
        state = turn(start("a", LOG_INV))
        self.assertEqual(state.history[-1].alert, A1_ALERT)
        self.assertEqual(state.log[-1], R().LogEntry(turn=1, source="attacker", text=A1_ALERT))

    def test_v8_alert_marks_the_device_suspect(self):
        state = turn(start("a", LOG_INV))
        self.assertEqual(R().visible_states(state)["router"], "suspect")

    def test_v8_alert_turns_clean_into_suspect(self):
        state = run(start("a", LOG_INV), "ver_wifi")
        self.assertEqual(R().visible_states(state)["router"], "clean")
        state = R().end_turn(state)
        self.assertEqual(R().visible_states(state)["router"], "suspect")

    def test_v8_alert_does_not_change_compromised(self):
        raid = R()
        variants = ex().actions[2].variants
        scenario = F.replace_action(ex(), "ver_pc", variants=(
            variants[0], dataclasses.replace(variants[1], marks=(("pc", "compromised"),))))
        state = turn(start("b", ("c_log", "c_usb"), scenario), "ver_pc")   # b1 atrasado
        self.assertEqual(raid.visible_states(state)["pc"], "compromised")
        state = turn(state)                                                 # b1 avança, alerta
        self.assertEqual(state.history[-1].alert, B1_ALERT)
        self.assertEqual(raid.visible_states(state)["pc"], "compromised")

    def test_v8_alert_if_false_hides_the_alert(self):
        state = turn(start("a", ("c_inv", "c_bkp")))    # sem c_log
        self.assertEqual(state.history[-1].move, "advanced")
        self.assertEqual(state.history[-1].alert, "")
        self.assertEqual(state.log, ())
        self.assertEqual(R().visible_states(state)["router"], "unknown")

    def test_v8_empty_alert_if_always_shows(self):
        state = turn(start("b", LOG_WPA3))
        self.assertEqual(state.history[-1].alert, B1_ALERT)
        self.assertEqual(R().visible_states(state)["pc"], "suspect")

    def test_v8_alert_if_is_evaluated_after_the_move(self):
        scenario = F.replace_step(ex(), "a1", alert_if=("step:a1",))
        state = turn(start("a", LOG_INV, scenario))
        self.assertEqual(state.history[-1].alert, A1_ALERT)

    def test_v8_blocked_alert_on_delayed(self):
        state = turn(start("a", LOG_WPA3))
        self.assertEqual(state.history[-1].alert, A1_BLOCKED_ALERT)
        self.assertEqual(state.log[-1], R().LogEntry(turn=1, source="attacker",
                                                     text=A1_BLOCKED_ALERT))
        self.assertEqual(R().visible_states(state)["router"], "unknown")

    def test_v8_no_alert_on_blocked_even_with_blocked_alert(self):
        # V8.3 end_turn, ponto 3: num "blocked" não há alerta, mesmo com blocked_alert
        # e com alert_if (control:c_log) verdadeira.
        scenario = F.replace_step(ex(), "a1", blocked_by=("control:c_inv",))
        state = turn(start("a", LOG_INV, scenario))
        self.assertEqual(state.history[-1], R().TurnRecord(
            turn=1, actions=(), move="blocked", step="a1", alert=""))
        self.assertEqual([e for e in state.log if e.source == "attacker"], [])
        self.assertEqual(R().visible_states(state)["router"], "unknown")

    def test_v8_no_alert_on_a_later_blocked_after_a_delay(self):
        # P3: o blocked_alert de a1 aparece no turno 1 (delayed); no turno 4 (blocked) não.
        scenario = F.replace_step(ex(), "a3", blocked_alert="O NAS recusou uma ligação.",
                                  alert_if=())
        state = played("a", LOG_WPA3, ((), ("ver_wifi",), ("isolar_nas",)), scenario)
        self.assertEqual(moves(state), ["delayed", "advanced", "advanced", "blocked"])
        self.assertEqual(state.history[3].alert, "")
        self.assertEqual([e for e in state.log if e.source == "attacker" and e.turn == 4], [])

    def test_v8_empty_alert_text_shows_nothing(self):
        state = turn(start("b", LOG_INV), "desligar_pc")    # b1 sem blocked_alert
        self.assertEqual(state.history[-1].alert, "")
        self.assertEqual([e.source for e in state.log], ["player"])

    def test_v8_turn_record(self):
        state = turn(start("b", LOG_INV), "desligar_pc", "ver_pc")
        self.assertEqual(state.history, (R().TurnRecord(
            turn=1, actions=("desligar_pc", "ver_pc"), move="blocked", step="b1", alert=""),))

    def test_v8_turn_rollover(self):
        state = turn(start(), "ver_wifi")
        self.assertEqual(state.turn, 2)
        self.assertEqual(state.ap, 2)
        self.assertEqual(state.turn_actions, ())
        self.assertFalse(state.finished)

    def test_v8_finished_after_the_last_turn(self):
        # P2: travado com dívida por saldar, o raid só acaba no último turno.
        state = turn(start("a", LOG_INV), "mudar_wifi")
        state = turn(turn(state))
        self.assertFalse(state.finished)
        self.assertEqual(state.turn, 4)
        state = turn(state, "ver_wifi")
        self.assertTrue(state.finished)
        self.assertEqual(state.turn, 4)
        self.assertEqual(state.ap, 0)
        self.assertEqual(len(state.history), 4)

    def test_v8_blocked_without_debt_ends_the_raid(self):
        state = turn(start("b", LOG_INV), "desligar_pc")    # b1 travado, sem dívida
        self.assertEqual(R().debt(state), ())
        self.assertTrue(state.finished)
        self.assertEqual(state.turn, 1)
        self.assertEqual(state.ap, 0)
        self.assertEqual(moves(state), ["blocked"])

    def test_v8_blocked_with_debt_does_not_end_the_raid(self):
        scenario = F.replace_step(ex(), "a2", blocked_by=("done:desligar_pc",))
        state = turn(turn(start("a", LOG_INV, scenario)), "desligar_pc")
        self.assertEqual(moves(state), ["advanced", "blocked"])
        self.assertEqual(R().debt(state), (A1_DEBT,))
        self.assertFalse(state.finished)
        self.assertEqual(state.turn, 3)
        self.assertEqual(state.ap, 2)

    def test_v8_blocked_after_paying_the_debt_ends_the_raid(self):
        # a2 travado por desligar_pc no turno 2, com a dívida de a1; mudar_wifi salda-a
        # no turno 3 e o "blocked" desse turno, já sem dívida, acaba o raid.
        scenario = F.replace_step(ex(), "a2", blocked_by=("done:desligar_pc",))
        state = turn(turn(start("a", LOG_INV, scenario)), "desligar_pc")
        state = turn(state, "mudar_wifi")
        self.assertEqual(moves(state), ["advanced", "blocked", "blocked"])
        self.assertEqual(state.resolved, ("a1",))
        self.assertTrue(state.finished)
        self.assertEqual(state.turn, 3)
        self.assertEqual(state.ap, 0)
        self.assertEqual(R().outcome(state), "contido")

    def test_v8_delayed_does_not_end_the_raid(self):
        state = turn(start("a", LOG_WPA3))
        self.assertEqual(moves(state), ["delayed"])
        self.assertEqual(R().debt(state), ())
        self.assertFalse(state.finished)
        self.assertEqual(state.turn, 2)

    def test_v8_turn_is_the_turn_in_which_the_raid_ended(self):
        # Fim antecipado e fim no último turno: history tem um registo por turno jogado.
        cases = (
            ("b", LOG_INV, (("desligar_pc",),), 1),
            ("a", LOG_INV, (("ver_wifi",), ("mudar_wifi",)), 2),
            ("a", LOG_INV, (), 3),
            ("a", LOG_WPA3, (), 4),
            ("a", LOG_INV, (("mudar_wifi",),), 4),
        )
        for profile, draft, plan, last in cases:
            with self.subTest(profile=profile, draft=draft, plan=plan):
                state = played(profile, draft, plan)
                self.assertTrue(state.finished)
                self.assertEqual(state.turn, last)
                self.assertEqual([r.turn for r in state.history], list(range(1, last + 1)))
                self.assertEqual(state.ap, 0)

    def test_v8_end_turn_after_the_end_is_an_error(self):
        with self.assertRaises(ValueError):
            R().end_turn(played("a", LOG_INV, ()))

    def test_v8_end_turn_does_not_change_the_input_state(self):
        state = run(start("a", LOG_INV), "ver_wifi")
        before = copy.deepcopy(state)
        R().end_turn(state)
        self.assertEqual(state, before)


# --------------------------------------------------------------------------
# V8.3: leituras do estado
# --------------------------------------------------------------------------

class TestReadings(unittest.TestCase):
    def test_v8_visible_states_is_a_dict(self):
        state = run(start("a", LOG_INV), "desligar_pc")
        self.assertEqual(R().visible_states(state),
                         {"router": "unknown", "pc": "isolated", "nas": "unknown", "imp": "unknown"})

    def test_v8_device_states_start_clean(self):
        self.assertEqual(R().device_states(start()),
                         {"router": "clean", "pc": "clean", "nas": "clean", "imp": "clean"})

    def test_v8_device_states_compromised(self):
        state = played("a", LOG_INV, ())
        self.assertEqual(R().device_states(state),
                         {"router": "clean", "pc": "clean", "nas": "compromised", "imp": "clean"})

    def test_v8_device_states_isolated_wins(self):
        state = played("b", LOG_INV, ((), ("ver_pc", "desligar_pc")))   # P5: b1 comprometeu o pc
        self.assertEqual(R().device_states(state)["pc"], "isolated")

    def test_v8_device_states_hidden_from_visible(self):
        # O estado verdadeiro não depende do que o jogador viu.
        state = played("a", ("c_inv", "c_bkp"), ())
        self.assertEqual(R().visible_states(state)["nas"], "unknown")
        self.assertEqual(R().device_states(state)["nas"], "compromised")

    def test_v8_finding_text(self):
        raid, scenario = R(), ex()
        cases = {
            ("ver_wifi", 0): (LABELS["ver_wifi"], F.EVIDENCE["ver_wifi", 0], F.WIFI_INTEL),
            ("ver_wifi", 1): (LABELS["ver_wifi"], F.EVIDENCE["ver_wifi", 1], F.WIFI_V1_INTEL),
            ("ver_pc", 0): (LABELS["ver_pc"], F.EVIDENCE["ver_pc", 0], F.PC_INTEL),
        }
        for (action_id, index), expected in cases.items():
            with self.subTest(action=action_id, variant=index):
                finding = raid.Finding(turn=2, action=action_id, variant=index)
                self.assertEqual(raid.finding_text(scenario, finding), expected)

    def test_v8_damage_losses_and_debt_during_the_raid(self):
        state = turn(start("a", LOG_INV))
        self.assertEqual(R().damage(state), 0)
        self.assertEqual(R().losses(state), ())
        self.assertEqual(R().debt(state), (A1_DEBT,))
        state = turn(state)                      # a2 avança: damage 1
        self.assertEqual(R().damage(state), 1)
        self.assertEqual(R().losses(state), (STEP_TEXTS["a2"][2],))

    def test_v8_damage_counts_contain_actions(self):
        state = run(start("b", LOG_INV), "desligar_pc")
        self.assertEqual(R().damage(state), 1)
        self.assertEqual(R().losses(state), (F.DESLIGAR_LOSS,))

    def test_v8_losses_steps_first_then_actions(self):
        state = played("a", LOG_INV, (("desligar_pc",),))
        self.assertEqual(R().losses(state),
                         (STEP_TEXTS["a2"][2], STEP_TEXTS["a3"][2], F.DESLIGAR_LOSS))
        self.assertEqual(R().damage(state), 4)

    def test_v8_debt_in_plan_order_without_resolved(self):
        state = played("a", LOG_INV, ())
        self.assertEqual(R().debt(state), (A1_DEBT, STEP_TEXTS["a3"][3]))
        # a2 sem travão e mudar_wifi depois de a1: a dívida de a1 sai, a de a3 fica.
        scenario = F.replace_step(ex(), "a2", blocked_by=())
        state = played("a", LOG_INV, ((), ("mudar_wifi",)), scenario)
        self.assertEqual(state.resolved, ("a1",))
        self.assertEqual(R().debt(state), (STEP_TEXTS["a3"][3],))

    def test_v8_outcome_before_the_end_is_an_error(self):
        with self.assertRaises(ValueError):
            R().outcome(turn(start()))

    def test_v8_outcome_contained_at_the_damage_limit(self):
        state = played("b", LOG_INV, (("desligar_pc",),))
        self.assertEqual(R().damage(state), 1)
        self.assertEqual(R().outcome(state), "contido")

    def test_v8_outcome_with_losses_above_the_limit(self):
        scenario = dataclasses.replace(ex(), contained_max_damage=0)
        state = played("b", LOG_INV, (("desligar_pc",),), scenario)
        self.assertEqual(R().outcome(state), "contido_com_perdas")

    def test_v8_outcome_compromised_when_plan_complete(self):
        # Mesmo sem dano e sem dívida, o último passo é o objetivo do atacante.
        scenario = F.replace_step(ex(), "a2", blocked_by=(), damage=0, loss="")
        scenario = F.replace_step(scenario, "a3", damage=0, loss="", debt="")
        state = played("a", LOG_INV, ((), ("mudar_wifi",)), scenario)
        self.assertEqual(state.position, 3)
        self.assertEqual(R().damage(state), 0)
        self.assertEqual(R().debt(state), ())
        self.assertEqual(R().outcome(state), "comprometido")


# --------------------------------------------------------------------------
# V8.3: summary
# --------------------------------------------------------------------------

class TestSummary(unittest.TestCase):
    def summary(self, profile, draft, plan, scenario=None):
        return R().summary(played(profile, draft, plan, scenario))

    def test_v8_summary_before_the_end_is_an_error(self):
        with self.assertRaises(ValueError):
            R().summary(turn(start()))

    def test_v8_summary_repeats_the_readings(self):
        state = played("a", ("c_log", "c_wpa3"), ((), ("ver_wifi",), ("isolar_nas",)))
        result = R().summary(state)
        self.assertEqual(result.outcome, R().outcome(state))
        self.assertEqual(result.damage, R().damage(state))
        self.assertEqual(result.losses, R().losses(state))
        self.assertEqual(result.debt, R().debt(state))

    def test_v8_timeline_rows(self):
        result = self.summary("a", LOG_WPA3, ((), ("ver_wifi",), ("isolar_nas",)))
        raid = R()
        self.assertEqual(result.timeline, (
            raid.TimelineRow(turn=1, move="delayed", step_text=STEP_TEXTS["a1"][0],
                             seen=(A1_BLOCKED_ALERT,)),
            raid.TimelineRow(turn=2, move="advanced", step_text=STEP_TEXTS["a1"][0],
                             seen=(LABELS["ver_wifi"], A1_ALERT)),
            raid.TimelineRow(turn=3, move="advanced", step_text=STEP_TEXTS["a2"][0],
                             seen=(LABELS["isolar_nas"],)),
            raid.TimelineRow(turn=4, move="blocked", step_text=STEP_TEXTS["a3"][0], seen=()),
        ))

    def test_v8_timeline_repeats_actions(self):
        result = self.summary("a", LOG_INV, (("mudar_wifi",), ("ver_wifi", "ver_wifi")))
        row = result.timeline[1]
        self.assertEqual(row.move, "blocked")
        self.assertEqual(row.step_text, STEP_TEXTS["a2"][0])
        self.assertEqual(row.seen, (LABELS["ver_wifi"], LABELS["ver_wifi"]))

    def test_v8_timeline_has_one_row_per_turn_played(self):
        cases = ((("b", LOG_INV, (("desligar_pc",),)), 1),
                 (("a", LOG_INV, (("ver_wifi",), ("mudar_wifi",))), 2),
                 (("a", LOG_INV, ()), 3),
                 (("a", LOG_INV, (("mudar_wifi",),)), 4))
        for args, rows in cases:
            with self.subTest(case=args):
                result = self.summary(*args)
                self.assertEqual([row.turn for row in result.timeline], list(range(1, rows + 1)))
                self.assertTrue(all(row.step_text for row in result.timeline))

    def test_v8_best_play_blocked_by_action(self):
        result = self.summary("b", LOG_INV, (("desligar_pc",),))
        self.assertEqual(result.best_play, ("action", "desligar_pc", "blocked"))

    def test_v8_best_play_blocked_by_control(self):
        scenario = F.replace_step(ex(), "a2", blocked_by=("control:c_log",))
        result = self.summary("a", LOG_INV, (), scenario)
        self.assertEqual(result.best_play, ("control", "c_log", "blocked"))

    def test_v8_best_play_uses_tokens_true_at_the_time(self):
        # a2 é travado no turno 2 por c_log; mudar_wifi só é feito no turno 3.
        scenario = F.replace_step(ex(), "a2", blocked_by=("done:mudar_wifi", "control:c_log"))
        result = self.summary("a", LOG_INV, ((), (), ("mudar_wifi",)), scenario)
        self.assertEqual(result.best_play, ("control", "c_log", "blocked"))

    def test_v8_best_play_first_true_token_in_list_order(self):
        scenario = F.replace_step(ex(), "a2", blocked_by=("done:mudar_wifi", "control:c_log"))
        result = self.summary("a", LOG_INV, ((), ("mudar_wifi",)), scenario)
        self.assertEqual(result.best_play, ("action", "mudar_wifi", "blocked"))

    def test_v8_best_play_blocked_wins_over_delayed(self):
        result = self.summary("a", LOG_WPA3, ((), ("ver_wifi",), ("isolar_nas",)))
        self.assertEqual(result.best_play, ("action", "isolar_nas", "blocked"))

    def test_v8_best_play_delayed(self):
        result = self.summary("a", LOG_WPA3, ())
        self.assertEqual(result.best_play, ("control", "c_wpa3", "delayed"))

    def test_v8_best_play_delayed_first_true_token(self):
        scenario = F.replace_step(ex(), "a1", delayed_by=("control:c_usb", "control:c_wpa3"))
        result = self.summary("a", ("c_wpa3", "c_usb"), (), scenario)
        self.assertEqual(result.best_play, ("control", "c_usb", "delayed"))

    def test_v8_best_play_delayed_wins_over_resolved(self):
        # a2 sem travão: a1 atrasado no turno 1, saldado no turno 3; nenhum "blocked".
        scenario = F.replace_step(ex(), "a2", blocked_by=())
        state = played("a", ("c_wpa3", "c_inv"), ((), (), ("mudar_wifi",)), scenario)
        self.assertEqual(state.resolved, ("a1",))
        self.assertNotIn("blocked", moves(state))
        self.assertEqual(R().summary(state).best_play, ("control", "c_wpa3", "delayed"))

    def test_v8_best_play_resolved(self):
        scenario = F.replace_step(ex(), "a2", blocked_by=())
        state = played("a", LOG_INV, ((), ("mudar_wifi",)), scenario)
        self.assertEqual(moves(state), ["advanced", "advanced", "advanced"])
        self.assertEqual(R().summary(state).best_play, ("action", "mudar_wifi", "resolved"))

    def test_v8_best_play_resolved_first_in_done_order(self):
        # Duas ações saldam a1 no mesmo turno: conta a primeira de done.
        scenario = dataclasses.replace(F.replace_step(ex(), "a2", blocked_by=()),
                                       action_points=3)
        scenario = F.replace_action(scenario, "repor_copia", resolves=("a1",))
        draft = ("c_log", "c_bkp")
        result = self.summary("a", draft, ((), ("repor_copia", "mudar_wifi")), scenario)
        self.assertEqual(result.best_play, ("action", "repor_copia", "resolved"))
        result = self.summary("a", draft, ((), ("mudar_wifi", "repor_copia")), scenario)
        self.assertEqual(result.best_play, ("action", "mudar_wifi", "resolved"))

    def test_v8_best_play_resolved_needs_a_step_in_resolved(self):
        # repor_copia vem primeiro em done, mas só salda passos que nunca tiveram êxito.
        scenario = dataclasses.replace(F.replace_step(ex(), "a2", blocked_by=()),
                                       action_points=3)
        result = self.summary("a", ("c_log", "c_bkp"), ((), ("repor_copia", "mudar_wifi")),
                              scenario)
        self.assertEqual(result.best_play, ("action", "mudar_wifi", "resolved"))

    def test_v8_best_play_none(self):
        result = self.summary("a", LOG_INV, ())
        self.assertEqual(result.best_play, ("none", "", "none"))

    def test_v8_weakness_largest_damage_step(self):
        result = self.summary("a", LOG_INV, ())
        self.assertEqual(result.weakness, ("step", "a3"))

    def test_v8_weakness_step_with_zero_damage(self):
        result = self.summary("a", LOG_INV, (("ver_wifi",), ("mudar_wifi",)))
        self.assertEqual(result.weakness, ("step", "a1"))

    def test_v8_weakness_tie_picks_the_latest_step(self):
        scenario = F.replace_step(ex(), "a3", damage=1)
        result = self.summary("a", LOG_INV, (), scenario)
        self.assertEqual(result.weakness, ("step", "a3"))
        scenario = F.replace_step(ex(), "a2", damage=0, loss="")
        result = self.summary("a", LOG_INV, (("ver_wifi",), ("isolar_nas",)), scenario)
        self.assertEqual(result.weakness, ("step", "a2"))

    def test_v8_weakness_action_when_no_step_succeeded(self):
        result = self.summary("b", LOG_INV, (("desligar_pc", "ver_pc"),))
        self.assertEqual(result.weakness, ("action", "desligar_pc"))

    def test_v8_weakness_action_tie_picks_first_in_done(self):
        scenario = F.replace_action(ex(), "mudar_wifi", damage=1, loss="A rede WiFi parou.")
        scenario = dataclasses.replace(scenario, action_points=3)
        result = self.summary("b", LOG_INV, (("desligar_pc", "mudar_wifi"),), scenario)
        self.assertEqual(result.weakness, ("action", "desligar_pc"))
        result = self.summary("b", LOG_INV, (("mudar_wifi", "desligar_pc"),), scenario)
        self.assertEqual(result.weakness, ("action", "mudar_wifi"))

    def test_v8_weakness_none_when_actions_have_no_damage(self):
        scenario = F.replace_action(ex(), "desligar_pc", damage=0, loss="")
        result = self.summary("b", LOG_INV, (("desligar_pc",),), scenario)
        self.assertEqual(result.weakness, ("none", ""))


# --------------------------------------------------------------------------
# V8.3: play e naive_plan
# --------------------------------------------------------------------------

class TestPlay(unittest.TestCase):
    def test_v8_missing_turns_are_passes(self):
        # P2 vai até ao turno 4: os turnos 2 a 4 em falta são passados.
        short = played("a", LOG_INV, (("mudar_wifi",),))
        full = played("a", LOG_INV, (("mudar_wifi",), (), (), ()))
        self.assertEqual(short, full)
        self.assertTrue(short.finished)
        self.assertEqual(len(short.history), 4)
        self.assertEqual([r.actions for r in short.history], [("mudar_wifi",), (), (), ()])

    def test_v8_play_matches_act_and_end_turn(self):
        state = turn(turn(start("a", LOG_INV), "ver_wifi"), "mudar_wifi")
        self.assertTrue(state.finished)
        self.assertEqual(played("a", LOG_INV, (("ver_wifi",), ("mudar_wifi",))), state)
        state = turn(turn(turn(turn(start("a", LOG_INV), "mudar_wifi"), "ver_wifi")))
        self.assertEqual(played("a", LOG_INV, (("mudar_wifi",), ("ver_wifi",))), state)

    def test_v8_accepts_lists(self):
        self.assertEqual(played("a", LOG_INV, [["ver_wifi"]]), played("a", LOG_INV, (("ver_wifi",),)))

    def test_v8_too_many_turns_is_an_error(self):
        with self.assertRaises(ValueError):
            played("a", LOG_INV, ((),) * 5)

    def test_v8_too_many_turns_is_an_error_even_if_the_raid_ends_early(self):
        # O ValueError é logo à entrada, antes de jogar: contra b o raid acabaria no turno 1.
        with self.assertRaises(ValueError):
            played("b", LOG_INV, (("desligar_pc",),) + ((),) * 4)

    def test_v8_turns_after_the_end_are_ignored(self):
        plan = (("desligar_pc", "ver_wifi"), ("mudar_wifi",))
        state = played("b", LOG_INV, plan)
        self.assertEqual(state.turn, 1)
        self.assertEqual(len(state.history), 1)
        self.assertNotIn("mudar_wifi", state.done)
        self.assertEqual(state, played("b", LOG_INV, plan[:1]))

    def test_v8_turns_after_the_end_are_not_validated(self):
        base = (("desligar_pc",),)
        for ignored in ((("nada",),), (("isolar_nas",),), (("desligar_pc",),),
                        (("mudar_wifi", "ver_wifi"),), (("repor_copia",), ("nada",), ())):
            with self.subTest(ignored=ignored):
                state = played("b", LOG_INV, base + ignored)
                self.assertEqual(state, played("b", LOG_INV, base))

    def test_v8_exactly_all_turns_is_valid(self):
        self.assertTrue(played("a", LOG_INV, ((),) * 4).finished)

    def test_v8_invalid_action_is_an_error(self):
        for plan in ((("isolar_nas",),), (("mudar_wifi", "ver_wifi"),),
                     (("desligar_pc",), ("desligar_pc",)), (("repor_copia",),)):
            with self.subTest(plan=plan):
                with self.assertRaises(ValueError):
                    played("a", LOG_INV, plan)

    def test_v8_invalid_plan_is_invalid_for_every_profile(self):
        for profile in ("a", "b"):
            with self.subTest(profile=profile):
                with self.assertRaises(ValueError):
                    played(profile, LOG_INV, (("isolar_nas",),))


class TestNaivePlan(unittest.TestCase):
    def test_v8_naive_plan(self):
        self.assertEqual(R().naive_plan(ex(), LOG_INV), (
            ("ver_wifi", "ver_inventario"), ("ver_pc", "desligar_pc"), ("mudar_wifi",),
            ("isolar_nas",)))

    def test_v8_naive_plan_contain_only(self):
        self.assertEqual(R().naive_plan(ex(), LOG_INV, contain_only=True),
                         (("mudar_wifi",), ("desligar_pc",), (), ()))

    def test_v8_naive_plan_with_backup(self):
        draft = ("c_inv", "c_bkp")
        self.assertEqual(R().naive_plan(ex(), draft), (
            ("ver_wifi", "ver_inventario"), ("ver_pc", "desligar_pc"), ("mudar_wifi",),
            ("isolar_nas",)))
        self.assertEqual(R().naive_plan(ex(), draft, contain_only=True),
                         (("mudar_wifi",), ("desligar_pc", "repor_copia"), (), ()))

    def test_v8_naive_plan_has_one_tuple_per_turn(self):
        scenario = dataclasses.replace(ex(), turns=6)
        plan = R().naive_plan(scenario, LOG_WPA3)
        self.assertEqual(len(plan), 6)
        self.assertEqual(plan[4:], ((), ()))

    def test_v8_naive_plan_does_not_depend_on_the_profiles(self):
        # Contra b o raid de LOG_INV acaba cedo, mas o plano tem os 4 turnos.
        scenario = ex()
        expected = R().naive_plan(scenario, LOG_INV)
        for profiles in ((scenario.profiles[1],), (scenario.profiles[1], scenario.profiles[0])):
            with self.subTest(profiles=[p.id for p in profiles]):
                other = dataclasses.replace(scenario, profiles=profiles)
                self.assertEqual(R().naive_plan(other, LOG_INV), expected)
        unstoppable = scenario
        for step_id in ("a1", "a2", "a3", "b1", "b2", "b3"):
            unstoppable = F.replace_step(unstoppable, step_id, blocked_by=(), delayed_by=())
        for contain_only in (False, True):
            with self.subTest(contain_only=contain_only):
                self.assertEqual(R().naive_plan(unstoppable, LOG_INV, contain_only=contain_only),
                                 R().naive_plan(scenario, LOG_INV, contain_only=contain_only))

    def test_v8_naive_plan_is_playable_by_every_profile(self):
        for contain_only in (False, True):
            plan = R().naive_plan(ex(), LOG_INV, contain_only=contain_only)
            for profile in ("a", "b"):
                with self.subTest(contain_only=contain_only, profile=profile):
                    self.assertTrue(played(profile, LOG_INV, plan).finished)


# --------------------------------------------------------------------------
# V8.5: casos normativos
# --------------------------------------------------------------------------

class TestNormativeCases(unittest.TestCase):
    # O controlo que atrasa o primeiro passo de cada perfil (V8.5).
    FIRST_STEP_DELAY = {"a": "c_wpa3", "b": "c_usb"}

    def test_v8_p0_passing_every_turn(self):
        raid = R()
        for profile in ("a", "b"):
            for draft in F.all_drafts():
                with self.subTest(profile=profile, draft=draft):
                    state = played(profile, draft, ())
                    self.assertEqual(raid.outcome(state), "comprometido")
                    self.assertEqual(state.position, 3)
                    self.assertEqual(raid.damage(state), 3)
                    last = 4 if self.FIRST_STEP_DELAY[profile] in draft else 3
                    self.assertTrue(state.finished)
                    self.assertEqual(state.turn, last)
                    self.assertEqual(len(state.history), last)
                    self.assertEqual(state.ap, 0)

    def test_v8_p1(self):
        raid = R()
        state = played("a", LOG_INV, (("ver_wifi",), ("mudar_wifi",)))
        self.assertEqual(moves(state), ["advanced", "blocked"])
        self.assertEqual(state.turn, 2)
        self.assertEqual(len(state.history), 2)
        self.assertEqual(state.position, 1)
        self.assertEqual(raid.damage(state), 0)
        self.assertEqual(state.resolved, ("a1",))
        self.assertEqual(raid.debt(state), ())
        self.assertEqual(raid.outcome(state), "contido")
        result = raid.summary(state)
        self.assertEqual(len(result.timeline), 2)
        self.assertEqual(result.best_play, ("action", "mudar_wifi", "blocked"))
        self.assertEqual(result.weakness, ("step", "a1"))
        self.assertEqual(state.findings[0].variant, 1)
        self.assertEqual(result.timeline[0].seen, (LABELS["ver_wifi"], A1_ALERT))

    def test_v8_p1_turn_one_visible_states(self):
        raid = R()
        state = run(start("a", LOG_INV), "ver_wifi")
        self.assertEqual(raid.visible_states(state)["router"], "clean")
        state = raid.end_turn(state)
        self.assertEqual(raid.visible_states(state)["router"], "suspect")
        self.assertEqual(state.history[0].alert, A1_ALERT)

    def test_v8_p2(self):
        raid = R()
        state = played("a", LOG_INV, (("mudar_wifi",),))
        self.assertEqual(moves(state), ["advanced", "blocked", "blocked", "blocked"])
        self.assertEqual(state.turn, 4)
        self.assertEqual(state.position, 1)
        self.assertEqual(state.resolved, ())
        self.assertEqual(raid.debt(state), (A1_DEBT,))
        self.assertEqual(raid.outcome(state), "contido_com_perdas")

    def test_v8_p3(self):
        raid = R()
        state = played("a", LOG_WPA3, ((), ("ver_wifi",), ("isolar_nas",)))
        self.assertEqual(moves(state), ["delayed", "advanced", "advanced", "blocked"])
        self.assertEqual(state.history[0].alert, A1_BLOCKED_ALERT)
        self.assertEqual(state.history[3].alert, "")
        self.assertEqual([e.turn for e in state.log if e.source == "attacker"], [1, 2])
        self.assertEqual(state.position, 2)
        self.assertEqual(raid.damage(state), 1)
        self.assertEqual(raid.outcome(state), "contido_com_perdas")
        result = raid.summary(state)
        self.assertEqual(result.best_play, ("action", "isolar_nas", "blocked"))
        self.assertEqual(result.weakness, ("step", "a2"))

    def test_v8_p4(self):
        raid = R()
        state = played("b", LOG_INV, (("desligar_pc", "ver_pc"),))
        self.assertEqual(moves(state), ["blocked"])
        self.assertEqual(state.turn, 1)
        self.assertTrue(state.finished)
        self.assertEqual(state.position, 0)
        self.assertEqual(raid.damage(state), 1)
        self.assertEqual(raid.outcome(state), "contido")
        self.assertEqual(state.findings[0].variant, 1)
        self.assertEqual(raid.visible_states(state)["pc"], "isolated")
        self.assertEqual(raid.device_states(state)["pc"], "isolated")
        self.assertEqual(raid.summary(state).weakness, ("action", "desligar_pc"))

    def test_v8_p5(self):
        raid = R()
        after_turn_one = turn(start("b", LOG_INV))
        self.assertEqual(raid.visible_states(after_turn_one)["pc"], "suspect")
        state = played("b", LOG_INV, ((), ("ver_pc", "desligar_pc")))
        self.assertEqual(moves(state), ["advanced", "blocked", "blocked", "blocked"])
        self.assertEqual(state.turn, 4)
        self.assertEqual(state.findings[0].variant, 0)
        self.assertEqual(raid.damage(state), 1)
        self.assertEqual(raid.debt(state), (B1_DEBT,))
        self.assertEqual(raid.outcome(state), "contido_com_perdas")

    def test_v8_extra_isolar_nas_locked_at_start(self):
        state = start()
        self.assertEqual(R().action_status(state, "isolar_nas"), "locked")
        with self.assertRaises(ValueError):
            R().act(state, "isolar_nas")

    def test_v8_extra_statuses_after_mudar_wifi(self):
        state = run(start(), "mudar_wifi")
        self.assertEqual(R().action_status(state, "ver_wifi"), "no_ap")
        state = R().end_turn(state)
        self.assertEqual(R().action_status(state, "mudar_wifi"), "used")

    def test_v8_extra_find_plan_against_both_profiles(self):
        raid = R()
        plan = raid.find_plan(ex(), LOG_INV, ("a", "b"))
        self.assertIsNotNone(plan)
        for profile in ("a", "b"):
            with self.subTest(profile=profile):
                self.assertEqual(raid.outcome(played(profile, LOG_INV, plan)), "contido")

    def test_v8_extra_example_plan_is_contained(self):
        plan = (("desligar_pc", "ver_wifi"), ("mudar_wifi",))
        for profile in ("a", "b"):
            with self.subTest(profile=profile):
                self.assertEqual(R().outcome(played(profile, LOG_INV, plan)), "contido")

    def test_v8_extra_example_plan_ends_at_turn_one_against_b(self):
        state = played("b", LOG_INV, (("desligar_pc", "ver_wifi"), ("mudar_wifi",)))
        self.assertEqual(state.turn, 1)
        self.assertEqual(moves(state), ["blocked"])
        self.assertEqual(state.done, ("desligar_pc", "ver_wifi"))

    def test_v8_extra_contain_only_plan_avoids_compromised_in_every_draft(self):
        plan = (("desligar_pc",), ("mudar_wifi",))
        for profile in ("a", "b"):
            for draft in F.all_drafts():
                with self.subTest(profile=profile, draft=draft):
                    state = played(profile, draft, plan)
                    self.assertNotEqual(R().outcome(state), "comprometido")


# --------------------------------------------------------------------------
# V8.3: find_plan, comparado com uma procura exaustiva própria
# --------------------------------------------------------------------------

def unstoppable_b(scenario=None):
    """O exemplo com os passos de b sem travões: b chega sempre ao objetivo."""
    scenario = scenario or ex()
    for step_id in ("b1", "b2", "b3"):
        scenario = F.replace_step(scenario, step_id, blocked_by=())
    return scenario


def exclusive_pair():
    """Variante em que a e b se contêm um a um, mas nunca com a mesma sequência.

    Contra b é preciso desligar_pc antes de b1 (b1 deixa uma dívida que nada salda);
    contra a é preciso mudar_wifi depois de a1 (para saldar a dívida de a1). Com
    mudar_wifi a exigir `!done:desligar_pc`, as duas coisas não cabem no mesmo plano.
    """
    return F.replace_action(ex(), "mudar_wifi", requires=("!done:desligar_pc",))


ALL_KINDS = ("investigate", "contain")


class TestFindPlan(unittest.TestCase):
    PROFILE_SETS = (("a",), ("b",), ("a", "b"))
    KIND_SETS = (ALL_KINDS, ("contain",), ("investigate",))

    def targets(self):
        return R().OUTCOMES + (R().NOT_COMPROMISED,)

    def check(self, scenario, draft, profiles, target, kinds=ALL_KINDS):
        """Compara com a procura exaustiva de `raid_fixtures` e repete o plano com `play`."""
        raid = R()
        if kinds == ALL_KINDS:
            plan = raid.find_plan(scenario, draft, profiles, target)
        else:
            plan = raid.find_plan(scenario, draft, profiles, target, kinds=kinds)
        expected = F.brute_force_exists(scenario, draft, profiles, target, kinds)
        self.assertEqual(plan is not None, expected)
        if plan is not None:
            self.assertEqual(len(plan), scenario.turns)
            kind_of = {a.id: a.kind for a in scenario.actions}
            self.assertTrue(all(kind_of[a] in kinds for t in plan for a in t))
            for profile in profiles:
                state = raid.play(scenario, profile, draft, plan)
                self.assertTrue(F.meets(raid.outcome(state), target),
                                (profile, plan, raid.outcome(state)))
        return expected

    def sweep(self, scenario, drafts, kind_sets=KIND_SETS):
        answers = set()
        for draft in drafts:
            for profiles in self.PROFILE_SETS:
                for target in self.targets():
                    for kinds in kind_sets:
                        with self.subTest(draft=draft, profiles=profiles, target=target,
                                          kinds=kinds):
                            answers.add(self.check(scenario, draft, profiles, target, kinds))
        return answers

    def test_v8_matches_brute_force_on_the_example(self):
        answers = self.sweep(ex(), (LOG_INV, LOG_WPA3, ("c_usb", "c_bkp"), ("c_inv", "c_bkp")))
        self.assertEqual(answers, {True, False})     # há respostas com plano e sem plano

    def test_v8_matches_brute_force_with_one_action_point(self):
        scenario = dataclasses.replace(ex(), action_points=1)
        answers = self.sweep(scenario, (LOG_INV, ("c_wpa3", "c_bkp")))
        self.assertEqual(answers, {True, False})

    def test_v8_matches_brute_force_with_an_unstoppable_profile(self):
        answers = self.sweep(unstoppable_b(), (LOG_INV, ("c_usb", "c_bkp")))
        self.assertEqual(answers, {True, False})

    def test_v8_matches_brute_force_when_no_plan_fits_both_profiles(self):
        answers = self.sweep(exclusive_pair(), (LOG_INV, ("c_wpa3", "c_usb")), (ALL_KINDS,))
        self.assertEqual(answers, {True, False})

    def test_v8_none_when_the_debt_cannot_be_paid(self):
        # Com 1 PA, mudar_wifi (custo 2) nunca se faz: a dívida de a1 fica sempre.
        scenario = dataclasses.replace(ex(), action_points=1)
        self.assertIsNone(R().find_plan(scenario, LOG_INV, ("a",)))
        self.assertIsNone(R().find_plan(scenario, LOG_INV, ("a", "b")))

    def test_v8_none_against_an_unstoppable_profile(self):
        scenario = unstoppable_b()
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                self.assertIsNone(R().find_plan(scenario, draft, ("b",), "contido"))
                self.assertIsNone(R().find_plan(scenario, draft, ("b",), "contido_com_perdas"))
                self.assertIsNone(R().find_plan(scenario, draft, ("b",), R().NOT_COMPROMISED))

    def test_v8_none_when_no_plan_fits_both_profiles(self):
        scenario = exclusive_pair()
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                self.assertIsNotNone(R().find_plan(scenario, draft, ("a",)))
                self.assertIsNotNone(R().find_plan(scenario, draft, ("b",)))
                self.assertIsNone(R().find_plan(scenario, draft, ("a", "b")))

    def test_v8_default_target_is_contido(self):
        plan = R().find_plan(ex(), LOG_WPA3, ("a",))
        self.assertIsNotNone(plan)
        self.assertEqual(R().outcome(played("a", LOG_WPA3, plan)), "contido")

    def test_v8_default_kinds_allow_investigations(self):
        # mudar_wifi e isolar_nas passam a exigir done:ver_wifi: contra a, só com uma
        # investigação se trava o atacante.
        scenario = F.replace_action(ex(), "mudar_wifi", requires=("done:ver_wifi",))
        for target in ("contido", R().NOT_COMPROMISED):
            with self.subTest(target=target):
                plan = R().find_plan(scenario, LOG_INV, ("a",), target)
                self.assertIsNotNone(plan)
                self.assertIn("ver_wifi", [a for t in plan for a in t])
                self.assertIsNone(R().find_plan(scenario, LOG_INV, ("a",), target,
                                                kinds=("contain",)))
                self.assertIsNotNone(R().find_plan(scenario, LOG_INV, ("a",), target,
                                                   kinds=("contain", "investigate")))

    def test_v8_passing_finds_compromised(self):
        plan = R().find_plan(ex(), LOG_INV, ("a", "b"), "comprometido")
        self.assertIsNotNone(plan)
        for profile in ("a", "b"):
            self.assertEqual(R().outcome(played(profile, LOG_INV, plan)), "comprometido")

    def test_v8_not_compromised_accepts_contained_with_losses(self):
        # Sem nada que salde a dívida de a1, contra a não há "contido", mas dá para travar a2.
        scenario = F.replace_action(ex(), "mudar_wifi", resolves=())
        self.assertIsNone(R().find_plan(scenario, LOG_INV, ("a",)))
        plan = R().find_plan(scenario, LOG_INV, ("a",), R().NOT_COMPROMISED)
        self.assertIsNotNone(plan)
        self.assertEqual(R().outcome(played("a", LOG_INV, plan, scenario)), "contido_com_perdas")

    def test_v8_contain_only_plan_against_both_profiles(self):
        # V8.5: (("desligar_pc",), ("mudar_wifi",)) evita "comprometido" contra a e b.
        raid = R()
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                plan = raid.find_plan(ex(), draft, ("a", "b"), raid.NOT_COMPROMISED,
                                      kinds=("contain",))
                self.assertIsNotNone(plan)
                kind_of = {a.id: a.kind for a in ex().actions}
                self.assertEqual({kind_of[a] for t in plan for a in t}, {"contain"})

    def test_v8_returns_scenario_turns_tuples_even_when_the_raid_ends_early(self):
        plan = R().find_plan(ex(), LOG_INV, ("b",))
        self.assertIsNotNone(plan)
        self.assertEqual(len(plan), 4)
        self.assertLess(played("b", LOG_INV, plan).turn, 4)

    def test_v8_errors(self):
        raid = R()
        for profiles in ((), ("c",), ("a", "zz")):
            with self.subTest(profiles=profiles):
                with self.assertRaises(ValueError):
                    raid.find_plan(ex(), LOG_INV, profiles)
        for target in ("perdido", "", "nao comprometido", "Contido"):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    raid.find_plan(ex(), LOG_INV, ("a",), target)
        for kinds in ((), ("observe",), ("contain", "pass"), ("Contain",)):
            with self.subTest(kinds=kinds):
                with self.assertRaises(ValueError):
                    raid.find_plan(ex(), LOG_INV, ("a",), kinds=kinds)


# --------------------------------------------------------------------------
# V8.3: balance_problems
# --------------------------------------------------------------------------

LONG_IDS = {"a": "vizinho", "b": "pen_usb"}


class TestBalance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.example_error = None
        try:
            cls.problems = R().balance_problems(ex())
            cls.renamed = R().balance_problems(F.rename_profiles(ex(), LONG_IDS))
        except Exception as exc:   # o módulo pode ainda não existir
            cls.example_error = exc

    def setUp(self):
        if self.example_error is not None:
            raise self.example_error

    def test_v8_returns_a_tuple_of_sentences(self):
        self.assertIsInstance(self.problems, tuple)
        for line in self.problems:
            self.assertRegex(line, r"^EQ[1-8]: \S")

    def test_v8_example_has_eq3_and_no_eq2(self):
        self.assertTrue(has_code(self.problems, "EQ3"))
        self.assertFalse(has_code(self.problems, "EQ2"))

    def test_v8_example_has_no_eq1(self):
        # Cada perfil tem um draft com que se chega a contido (P1 e P4).
        self.assertFalse(has_code(self.problems, "EQ1"))

    def test_v8_example_has_eq4(self):
        # Sem c_inv nem c_bkp, a soma dos custos é 7 e 4 turnos x 2 PA = 8.
        self.assertTrue(has_code(self.problems, "EQ4"))

    def test_v8_example_has_eq5_for_both_profiles(self):
        # Contra a: mudar_wifi logo depois de a1. Contra b: desligar_pc no turno 1.
        # Os dois servem com qualquer draft, por isso os 10 drafts chegam a contido.
        self.assertTrue(has_code(self.renamed, "EQ5", "vizinho"))
        self.assertTrue(has_code(self.renamed, "EQ5", "pen_usb"))

    def test_v8_example_has_eq6(self):
        draft = ("c_log", "c_usb")
        plan = R().naive_plan(ex(), draft)
        self.assertEqual(plan, (("ver_wifi", "ver_pc"), ("mudar_wifi",), ("desligar_pc",),
                                ("isolar_nas",)))
        self.assertEqual(R().outcome(played("a", draft, plan)), "contido")
        self.assertTrue(has_code(self.problems, "EQ6"))

    def test_v8_eq1_names_the_profile(self):
        scenario = F.rename_profiles(ex(), LONG_IDS)
        for step_id in ("b1", "b2", "b3"):
            scenario = F.replace_step(scenario, step_id, blocked_by=())
        problems = R().balance_problems(scenario)
        self.assertTrue(has_code(problems, "EQ1", "pen_usb"))
        self.assertFalse(has_code(problems, "EQ1", "vizinho"))

    def test_v8_eq2_names_the_profile(self):
        # a2 travado por c_log: passar todos os turnos com c_log deixa a em a1.
        scenario = F.replace_step(F.rename_profiles(ex(), LONG_IDS), "a2",
                                  blocked_by=("control:c_log",))
        problems = R().balance_problems(scenario)
        self.assertTrue(has_code(problems, "EQ2", "vizinho"))
        self.assertFalse(has_code(problems, "EQ2", "pen_usb"))

    def test_v8_no_eq4_when_the_budget_is_short(self):
        # 4 turnos x 1 PA = 4, menor que 7 (a soma mais pequena).
        scenario = dataclasses.replace(ex(), action_points=1)
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ4"))

    def test_v8_no_eq6_when_every_naive_plan_pays_too_much(self):
        # Com limite 0 e mudar_wifi e desligar_pc com dano 1, nenhum plano ingénuo
        # chega a contido (a só se trava com mudar_wifi, b só com desligar_pc).
        scenario = dataclasses.replace(ex(), contained_max_damage=0)
        scenario = F.replace_action(scenario, "mudar_wifi", damage=1, loss="A rede WiFi parou.")
        raid = R()
        for draft in F.all_drafts():
            for contain_only in (False, True):
                plan = raid.naive_plan(scenario, draft, contain_only=contain_only)
                for profile in ("a", "b"):
                    with self.subTest(draft=draft, contain_only=contain_only, profile=profile):
                        state = played(profile, draft, plan, scenario)
                        self.assertNotEqual(raid.outcome(state), "contido")
        self.assertFalse(has_code(raid.balance_problems(scenario), "EQ6"))

    # Limites que os testes fixam (V8.3, depois da tabela)

    def contained_draft_count(self, scenario, profile):
        return sum(F.brute_force_exists(scenario, d, (profile,), "contido")
                   for d in F.all_drafts())

    def test_v8_eq5_with_exactly_one_draft(self):
        # desligar_pc (a única forma de conter b) só existe com c_usb e c_bkp.
        scenario = F.replace_action(F.rename_profiles(ex(), LONG_IDS), "desligar_pc",
                                    requires=("control:c_usb", "control:c_bkp"))
        self.assertEqual(self.contained_draft_count(scenario, "pen_usb"), 1)
        self.assertTrue(has_code(R().balance_problems(scenario), "EQ5", "pen_usb"))

    def test_v8_no_eq5_with_exactly_two_drafts(self):
        # desligar_pc só com c_usb e sem c_log nem c_wpa3: (c_usb, c_inv) e (c_usb, c_bkp).
        scenario = F.replace_action(F.rename_profiles(ex(), LONG_IDS), "desligar_pc",
                                    requires=("control:c_usb", "!control:c_log",
                                              "!control:c_wpa3"))
        self.assertEqual(self.contained_draft_count(scenario, "pen_usb"), 2)
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ5", "pen_usb"))

    def test_v8_eq6_when_only_the_contain_only_plan_contains(self):
        # a sem travões (nunca é contido). desligar_pc passa a ser a primeira contenção e
        # c_usb deixa de atrasar b1: o plano ingénuo investiga no turno 1 (b1 tem êxito,
        # e a dívida dele nunca se salda); o plano só de contenções desliga o PC logo.
        scenario = ex()
        for step_id in ("a1", "a2", "a3"):
            scenario = F.replace_step(scenario, step_id, blocked_by=(), delayed_by=())
        scenario = F.replace_step(scenario, "b1", delayed_by=())
        order = ("ver_wifi", "ver_inventario", "ver_pc", "desligar_pc", "mudar_wifi",
                 "isolar_nas", "repor_copia")
        by_id = {a.id: a for a in scenario.actions}
        scenario = dataclasses.replace(scenario, actions=tuple(by_id[i] for i in order))
        raid = R()
        contain_only_contained = []
        for draft in F.all_drafts():
            for profile in ("a", "b"):
                with self.subTest(draft=draft, profile=profile):
                    naive = raid.naive_plan(scenario, draft)
                    self.assertNotEqual(raid.outcome(played(profile, draft, naive, scenario)),
                                        "contido")
                    only = raid.naive_plan(scenario, draft, contain_only=True)
                    if raid.outcome(played(profile, draft, only, scenario)) == "contido":
                        contain_only_contained.append((draft, profile))
        self.assertTrue(contain_only_contained)
        self.assertTrue(has_code(raid.balance_problems(scenario), "EQ6"))

    def test_v8_eq4_when_the_budget_equals_the_cost(self):
        # Sem c_inv nem c_bkp a soma é 7; com ver_wifi a custar 2 passa a 8 = 4 turnos x 2 PA.
        scenario = F.replace_action(ex(), "ver_wifi", cost=2)
        sums = [sum(a.cost for a in R().raid_actions(scenario, d)) for d in F.all_drafts()]
        self.assertEqual(min(sums), 8)
        self.assertTrue(has_code(R().balance_problems(scenario), "EQ4"))

    def test_v8_no_eq4_when_the_budget_is_one_point_short(self):
        # Com ver_wifi a custar 3, a soma mais pequena é 9 = 8 + 1.
        scenario = F.replace_action(ex(), "ver_wifi", cost=3)
        sums = [sum(a.cost for a in R().raid_actions(scenario, d)) for d in F.all_drafts()]
        self.assertEqual(min(sums), 9)
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ4"))

    # EQ7: perfis com o mesmo nome e as mesmas táticas

    def test_v8_example_has_no_eq7(self):
        self.assertNotEqual(ex().profiles[0].name, ex().profiles[1].name)
        self.assertFalse(has_code(self.problems, "EQ7"))
        self.assertFalse(has_code(self.renamed, "EQ7"))

    def test_v8_eq7_names_both_profiles_of_a_family(self):
        scenario = F.rename_profiles(ex(), LONG_IDS)
        first = scenario.profiles[0]
        twin = dataclasses.replace(scenario.profiles[1], name=first.name, tactics=first.tactics)
        scenario = dataclasses.replace(scenario, profiles=(first, twin))
        problems = R().balance_problems(scenario)
        self.assertTrue(any(line.startswith("EQ7: ") and "vizinho" in line and "pen_usb" in line
                            for line in problems), problems)

    def test_v8_same_name_without_tactics_is_not_a_family(self):
        scenario = F.rename_profiles(ex(), LONG_IDS)
        first = scenario.profiles[0]
        twin = dataclasses.replace(scenario.profiles[1], name=first.name)
        scenario = dataclasses.replace(scenario, profiles=(first, twin))
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ7"))

    def test_v8_no_eq7_when_no_fixed_plan_contains_the_family(self):
        scenario = F.rename_profiles(exclusive_pair(), LONG_IDS)
        first = scenario.profiles[0]
        twin = dataclasses.replace(scenario.profiles[1], name=first.name, tactics=first.tactics)
        scenario = dataclasses.replace(scenario, profiles=(first, twin))
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                self.assertFalse(F.brute_force_exists(scenario, draft, ("vizinho", "pen_usb"),
                                                      "contido"))
        self.assertTrue(any(F.brute_force_exists(scenario, d, ("vizinho",), "contido")
                            for d in F.all_drafts()))
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ7"))

    # EQ8: uma sequência só de contenções que evita "comprometido" contra todos

    def test_v8_example_has_eq8(self):
        plan = (("desligar_pc",), ("mudar_wifi",))
        for draft in F.all_drafts():
            for profile in ("a", "b"):
                with self.subTest(draft=draft, profile=profile):
                    self.assertNotEqual(R().outcome(played(profile, draft, plan)), "comprometido")
        self.assertTrue(has_code(self.problems, "EQ8"))

    def test_v8_eq8_counts_contained_with_losses(self):
        # Sem nada que salde a dívida de a1, nenhuma sequência chega a "contido" contra a;
        # mas (("desligar_pc",), ("mudar_wifi",)) continua a evitar "comprometido".
        scenario = F.replace_action(ex(), "mudar_wifi", resolves=())
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                self.assertFalse(F.brute_force_exists(scenario, draft, ("a", "b"), "contido",
                                                      ("contain",)))
                self.assertTrue(F.brute_force_exists(scenario, draft, ("a", "b"),
                                                     "nao_comprometido", ("contain",)))
        self.assertTrue(has_code(R().balance_problems(scenario), "EQ8"))

    def test_v8_no_eq8_when_contain_actions_need_an_investigation(self):
        scenario = F.replace_action(ex(), "desligar_pc", requires=("done:ver_pc",))
        scenario = F.replace_action(scenario, "mudar_wifi", requires=("done:ver_wifi",))
        for draft in F.all_drafts():
            with self.subTest(draft=draft):
                self.assertFalse(F.brute_force_exists(scenario, draft, ("a", "b"),
                                                      "nao_comprometido", ("contain",)))
        self.assertFalse(has_code(R().balance_problems(scenario), "EQ8"))


# --------------------------------------------------------------------------
# V8.1 e V8.3: sem sorte e funções puras
# --------------------------------------------------------------------------

class TestDeterminism(unittest.TestCase):
    def test_v8_same_input_same_output(self):
        raid = R()
        plan = (("ver_wifi",), ("mudar_wifi",))
        self.assertEqual(played("a", LOG_INV, plan), played("a", LOG_INV, plan))
        self.assertEqual(raid.summary(played("a", LOG_INV, plan)),
                         raid.summary(played("a", LOG_INV, plan)))
        self.assertEqual(raid.naive_plan(ex(), LOG_INV), raid.naive_plan(ex(), LOG_INV))
        self.assertEqual(raid.find_plan(ex(), LOG_INV, ("a", "b")),
                         raid.find_plan(ex(), LOG_INV, ("a", "b")))
        self.assertEqual(raid.drafts(ex()), raid.drafts(ex()))

    def test_v8_balance_is_repeatable(self):
        scenario = dataclasses.replace(ex(), action_points=1)
        self.assertEqual(R().balance_problems(scenario), R().balance_problems(scenario))

    def test_v8_raid_modules_do_not_import_random(self):
        for name in ("raid.py", "raid_content.py"):
            with self.subTest(module=name):
                tree = ast.parse((PACKAGE / name).read_text(encoding="utf-8"))
                imported = set()
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        imported |= {alias.name.split(".")[0] for alias in node.names}
                    elif isinstance(node, ast.ImportFrom) and node.module:
                        imported.add(node.module.split(".")[0])
                self.assertNotIn("random", imported)
                self.assertNotIn("secrets", imported)


if __name__ == "__main__":
    unittest.main()
