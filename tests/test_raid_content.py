"""Testes de `cyberjogo.raid_content` (especificação da fase 2, V8.1 e V8.4).

Cada teste parte do exemplo de V8.5 em forma de dicionário (`raid_fixtures.example_data`)
e estraga um só campo. Os módulos do jogo são importados dentro das funções, para
que a falta de um módulo faça falhar cada teste em vez de partir a recolha.
"""

import tempfile
import tomllib
import unittest
from pathlib import Path

from tests import raid_fixtures as F
from tests.raid_fixtures import WHERE, action_data, example_data, profile_data, step_data, words

# Um nível mínimo válido, no formato de tests/test_content.py.
LESSON_TOML = """
id = "t1"
world = 1
number = 1
title = "Teste"
kind = "lesson"
roadmap = "Tópico"
reference = "Cartão de consulta."

[[cards]]
title = "Cartão"
text = "Texto"

[[exercises]]
type = "choice"
prompt = "?"
options = ["a", "b"]
answer = 0
"""


def RC():
    return F.raid_content()


def parse(data):
    return RC().parse_scenario(data, WHERE)


def investigate(action_id, label="Ver mais", requires=None, device="router"):
    action = {"id": action_id, "kind": "investigate", "label": label, "device": device,
              "cost": 1, "variants": [{"evidence": "linha de log", "intel": "Uma nota curta."}]}
    if requires is not None:
        action["requires"] = requires
    return action


def extra_step(step_id):
    return {"id": step_id, "text": "Fez mais uma coisa.", "weakness": "Ninguém reparou."}


def extra_profile(profile_id, step_prefix):
    return {"id": profile_id, "name": "Outro atacante",
            "tactics": ["Tenta uma coisa.", "Tenta outra coisa."],
            "steps": [extra_step(f"{step_prefix}1"), extra_step(f"{step_prefix}2")]}


def four_actions():
    """O exemplo só com ver_wifi, mudar_wifi, desligar_pc e isolar_nas (4 ações).

    c_inv e c_bkp passam a ser referidos por `alert_if` de b2, para a regra 6.
    """
    data = example_data()
    keep = ("ver_wifi", "mudar_wifi", "desligar_pc", "isolar_nas")
    data["actions"] = [a for a in data["actions"] if a["id"] in keep]
    step_data(data, "b2")["alert_if"] = ["control:c_inv", "control:c_bkp"]
    return data


class Base(unittest.TestCase):
    def assert_error(self, data, *fields):
        """`ContentError` cuja mensagem tem `WHERE` e pelo menos um dos campos."""
        content = F.content()
        with self.assertRaises(content.ContentError) as caught:
            parse(data)
        message = str(caught.exception)
        self.assertIn(WHERE, message)
        if fields:
            self.assertTrue(any(field in message for field in fields),
                            f"a mensagem devia indicar um de {fields}: {message}")
        return message

    def assert_ok(self, data):
        try:
            return parse(data)
        except Exception as exc:  # mensagem mais útil do que o traceback
            self.fail(f"devia ser válido: {exc!r}")


# --------------------------------------------------------------------------
# O exemplo e as constantes
# --------------------------------------------------------------------------

class TestExample(Base):
    def test_v8_example_parses_to_the_dataclasses(self):
        self.assertEqual(parse(example_data()), F.example_scenario())

    def test_v8_returns_a_scenario(self):
        scenario = parse(example_data())
        raid = F.raid()
        self.assertIsInstance(scenario, raid.Scenario)
        self.assertIsInstance(scenario.actions[0], raid.Action)
        self.assertIsInstance(scenario.actions[0].variants[0], raid.Variant)
        self.assertIsInstance(scenario.profiles[0].steps[0], raid.Step)

    def test_v8_lists_are_tuples(self):
        scenario = parse(example_data())
        self.assertIsInstance(scenario.devices, tuple)
        self.assertIsInstance(scenario.actions[3].resolves, tuple)
        self.assertIsInstance(scenario.profiles[0].tactics, tuple)
        self.assertIsInstance(scenario.actions[0].variants[0].marks, tuple)

    def test_v8_variant_intel_comes_from_the_action_default(self):
        scenario = parse(example_data())
        ver_wifi, ver_inventario = scenario.actions[0], scenario.actions[1]
        self.assertEqual(ver_wifi.variants[0].intel, F.WIFI_INTEL)
        self.assertEqual(ver_wifi.variants[1].intel, F.WIFI_V1_INTEL)
        self.assertEqual([v.intel for v in ver_inventario.variants], [F.INV_INTEL, F.INV_INTEL])

    def test_v8_parse_does_not_run_balance(self):
        # O exemplo não cumpre as regras de equilíbrio (V8.5), mas a estrutura é válida.
        self.assertEqual(parse(example_data()).id, "exemplo")

    def test_v8_toml_text_and_dict_agree(self):
        self.assertEqual(parse(tomllib.loads(F.example_toml())), parse(example_data()))

    def test_v8_constants(self):
        rc = RC()
        self.assertEqual(rc.RAIDS_DIR, "raids")
        self.assertEqual(rc.BRIEFING_MAX_WORDS, 45)
        self.assertEqual(rc.INTEL_MAX_WORDS, 45)
        self.assertEqual(rc.LABEL_MAX_CHARS, 30)
        self.assertEqual(rc.DEVICE_NAME_MAX_CHARS, 10)
        self.assertEqual(rc.EVIDENCE_MAX_LINES, 6)
        self.assertEqual(rc.EVIDENCE_MAX_COLUMNS, 56)
        self.assertEqual(rc.ALLOWED_GLYPHS, "┌─┐│└┘╭╮╰╯█▓▒░▀▄▌▐▶▼●◉○◆◇▲×·★☆")
        self.assertEqual(rc.FORBIDDEN_WORDS, ("certo", "certa", "errado", "errada", "correto",
                                              "correta", "incorreto", "incorreta", "pontuação"))


# --------------------------------------------------------------------------
# Regra 1: campos obrigatórios, tipos, limites e contagens
# --------------------------------------------------------------------------

class TestRequiredFields(Base):
    def test_v8_missing_top_level_fields(self):
        for key in ("id", "title", "briefing", "turns", "action_points", "contained_max_damage",
                    "devices", "controls", "actions", "profiles"):
            with self.subTest(field=key):
                data = example_data()
                del data[key]
                self.assert_error(data, key)

    def test_v8_missing_device_and_control_fields(self):
        for table, key in (("devices", "id"), ("devices", "name"), ("controls", "id"),
                           ("controls", "name"), ("controls", "text")):
            with self.subTest(table=table, field=key):
                data = example_data()
                del data[table][-1][key]
                self.assert_error(data, key)

    def test_v8_missing_action_fields(self):
        for action_id, key in (("ver_wifi", "kind"), ("ver_wifi", "label"), ("ver_wifi", "device"),
                               ("ver_wifi", "cost"), ("ver_wifi", "variants"),
                               ("mudar_wifi", "result"), ("mudar_wifi", "id")):
            with self.subTest(action=action_id, field=key):
                data = example_data()
                del action_data(data, action_id)[key]
                self.assert_error(data, key)

    def test_v8_missing_variant_evidence(self):
        data = example_data()
        del action_data(data, "ver_pc")["variants"][1]["evidence"]
        self.assert_error(data, "evidence")

    def test_v8_missing_profile_fields(self):
        for key in ("id", "name", "tactics", "steps"):
            with self.subTest(field=key):
                data = example_data()
                data["profiles"].append(extra_profile("c", "c"))   # perfil que ninguém refere
                del data["profiles"][-1][key]
                self.assert_error(data, key)

    def test_v8_missing_step_fields(self):
        for key in ("id", "text", "weakness"):
            with self.subTest(field=key):
                data = example_data()
                del step_data(data, "b2")[key]
                self.assert_error(data, key)

    def test_v8_blank_texts(self):
        setters = {
            "title": lambda d, v: d.__setitem__("title", v),
            "briefing": lambda d, v: d.__setitem__("briefing", v),
            "name": lambda d, v: d["devices"][0].__setitem__("name", v),
            "text": lambda d, v: d["controls"][0].__setitem__("text", v),
            "label": lambda d, v: action_data(d, "ver_pc").__setitem__("label", v),
            "result": lambda d, v: action_data(d, "mudar_wifi").__setitem__("result", v),
            "weakness": lambda d, v: step_data(d, "a2").__setitem__("weakness", v),
            "evidence": lambda d, v: action_data(d, "ver_pc")["variants"][0].__setitem__(
                "evidence", v),
        }
        for field, setter in setters.items():
            for blank in ("", "   "):
                with self.subTest(field=field, value=blank):
                    data = example_data()
                    setter(data, blank)
                    self.assert_error(data, field)

    def test_v8_wrong_types(self):
        cases = {
            "turns": lambda d: d.__setitem__("turns", "4"),
            "action_points": lambda d: d.__setitem__("action_points", 2.0),
            "contained_max_damage": lambda d: d.__setitem__("contained_max_damage", True),
            "title": lambda d: d.__setitem__("title", 5),
            "devices": lambda d: d.__setitem__("devices", "router"),
            "cost": lambda d: action_data(d, "ver_wifi").__setitem__("cost", "1"),
            "requires": lambda d: action_data(d, "isolar_nas").__setitem__(
                "requires", "done:ver_wifi"),
            "tactics": lambda d: profile_data(d, "a").__setitem__("tactics", "Entra pelo WiFi."),
            "marks": lambda d: action_data(d, "ver_pc")["variants"][1].__setitem__(
                "marks", ["pc", "clean"]),
        }
        for field, change in cases.items():
            with self.subTest(field=field):
                data = example_data()
                change(data)
                self.assert_error(data, field)

    def test_v8_unknown_kind(self):
        data = example_data()
        action_data(data, "ver_wifi")["kind"] = "observe"
        self.assert_error(data, "kind")


class TestTextLimits(Base):
    """Cada limite: o valor no limite passa e o seguinte falha."""

    def check(self, field, setter, ok, bad):
        data = example_data()
        setter(data, ok)
        self.assert_ok(data)
        data = example_data()
        setter(data, bad)
        self.assert_error(data, field)

    def test_v8_title_40_chars(self):
        self.check("title", lambda d, v: d.__setitem__("title", v), "t" * 40, "t" * 41)

    def test_v8_briefing_45_words(self):
        self.check("briefing", lambda d, v: d.__setitem__("briefing", v), words(45), words(46))

    def test_v8_action_intel_45_words(self):
        self.check("intel", lambda d, v: action_data(d, "ver_pc").__setitem__("intel", v),
                   words(45), words(46))

    def test_v8_variant_intel_45_words(self):
        def setter(d, v):
            action_data(d, "ver_wifi")["variants"][1]["intel"] = v
        self.check("intel", setter, words(45), words(46))

    def test_v8_label_30_chars(self):
        self.check("label", lambda d, v: action_data(d, "ver_pc").__setitem__("label", v),
                   "l" * 30, "l" * 31)

    def test_v8_device_name_10_chars(self):
        self.check("name", lambda d, v: d["devices"][3].__setitem__("name", v), "n" * 10, "n" * 11)

    def test_v8_control_name_24_chars(self):
        self.check("name", lambda d, v: d["controls"][0].__setitem__("name", v), "n" * 24, "n" * 25)

    def test_v8_control_text_12_words(self):
        self.check("text", lambda d, v: d["controls"][0].__setitem__("text", v),
                   words(12), words(13))

    def test_v8_result_20_words(self):
        self.check("result", lambda d, v: action_data(d, "mudar_wifi").__setitem__("result", v),
                   words(20), words(21))

    def test_v8_action_loss_12_words(self):
        self.check("loss", lambda d, v: action_data(d, "desligar_pc").__setitem__("loss", v),
                   words(12), words(13))

    def test_v8_profile_name_30_chars(self):
        self.check("name", lambda d, v: profile_data(d, "a").__setitem__("name", v),
                   "n" * 30, "n" * 31)

    def test_v8_tactic_12_words(self):
        self.check("tactics", lambda d, v: profile_data(d, "a")["tactics"].__setitem__(0, v),
                   words(12), words(13))

    def test_v8_step_texts(self):
        for field, limit in (("text", 20), ("weakness", 25), ("debt", 12), ("alert", 20),
                             ("blocked_alert", 20)):
            with self.subTest(field=field):
                self.check(field, lambda d, v: step_data(d, "a1").__setitem__(field, v),
                           words(limit), words(limit + 1))

    def test_v8_step_loss_12_words(self):
        self.check("loss", lambda d, v: step_data(d, "a2").__setitem__("loss", v),
                   words(12), words(13))

    def test_v8_single_line_texts(self):
        cases = {
            "briefing": lambda d: d.__setitem__("briefing", "Uma linha.\nOutra linha."),
            "label": lambda d: action_data(d, "ver_pc").__setitem__("label", "Ver\nPC"),
            "alert": lambda d: step_data(d, "a1").__setitem__("alert", "Um alerta.\nMais."),
        }
        for field, change in cases.items():
            with self.subTest(field=field):
                data = example_data()
                change(data)
                self.assert_error(data, field)


class TestEvidence(Base):
    def set_evidence(self, value):
        data = example_data()
        action_data(data, "ver_pc")["variants"][1]["evidence"] = value
        return data

    def test_v8_six_lines_pass_seven_fail(self):
        self.assert_ok(self.set_evidence("\n".join(["linha"] * 6)))
        self.assert_error(self.set_evidence("\n".join(["linha"] * 7)), "evidence")

    def test_v8_56_columns_pass_57_fail(self):
        self.assert_ok(self.set_evidence("a" * 56))
        self.assert_ok(self.set_evidence("curta\n" + "b" * 56))
        self.assert_error(self.set_evidence("a" * 57), "evidence")
        self.assert_error(self.set_evidence("curta\n" + "b" * 57), "evidence")

    def test_v8_empty_line_fails(self):
        self.assert_error(self.set_evidence("primeira\n\nterceira"), "evidence")

    def test_v8_tab_fails(self):
        self.assert_error(self.set_evidence("lsusb\tBus 001"), "evidence")

    def test_v8_evidence_keeps_its_lines(self):
        text = "Bus 001 Device 004: ID 0781:5567 SanDisk Cruzer Blade\nBus 001 Device 001: hub"
        scenario = self.assert_ok(self.set_evidence(text))
        self.assertEqual(scenario.actions[2].variants[1].evidence, text)


class TestCounts(Base):
    def test_v8_devices_4_to_6(self):
        data = example_data()
        data["devices"] = [d for d in data["devices"] if d["id"] != "imp"]
        self.assert_error(data, "devices")
        data = example_data()
        data["devices"] += [{"id": "tv", "name": "TV"}, {"id": "tlm", "name": "Telemóvel"}]
        self.assert_ok(data)
        data["devices"].append({"id": "cam", "name": "Câmara"})
        self.assert_error(data, "devices")

    def add_controls(self, data, count):
        for index in range(count):
            control_id = f"c_extra{index}"
            data["controls"].append({"id": control_id, "name": "Extra", "text": "Mais um."})
            step_data(data, "b2").setdefault("alert_if", []).append(f"control:{control_id}")

    def test_v8_controls_5_or_6(self):
        data = example_data()
        data["controls"] = [c for c in data["controls"] if c["id"] != "c_bkp"]
        data["actions"] = [a for a in data["actions"] if a["id"] != "repor_copia"]
        self.assert_error(data, "controls")
        data = example_data()
        self.add_controls(data, 1)
        self.assert_ok(data)
        data = example_data()
        self.add_controls(data, 2)
        self.assert_error(data, "controls")

    def test_v8_actions_4_to_20(self):
        self.assert_ok(four_actions())
        data = four_actions()
        data["actions"] = [a for a in data["actions"] if a["id"] != "isolar_nas"]
        for step_id in ("a3", "b3"):
            del step_data(data, step_id)["blocked_by"]
        self.assert_error(data, "actions")

    def twenty_actions(self):
        """5 ações sempre presentes e 3 por controlo (c_inv e c_bkp já têm 1 cada):
        20 ações e no máximo 5 + 3 + 3 = 11 por draft."""
        data = example_data()
        extra = {"c_log": 3, "c_wpa3": 3, "c_usb": 3, "c_inv": 2, "c_bkp": 2}
        for control, count in extra.items():
            for index in range(count):
                data["actions"].append(investigate(f"ver_{control}_{index}",
                                                   requires=[f"control:{control}"]))
        return data

    def test_v8_twenty_actions_pass(self):
        self.assertEqual(len(self.twenty_actions()["actions"]), 20)
        self.assert_ok(self.twenty_actions())

    def test_v8_twenty_one_actions_fail(self):
        # Com mais uma ação de c_inv, cada draft continua com no máximo 5 + 4 + 3 = 12.
        data = self.twenty_actions()
        data["actions"].append(investigate("ver_mais_inv", requires=["control:c_inv"]))
        self.assertEqual(len(data["actions"]), 21)
        self.assert_error(data, "actions")

    def test_v8_profiles_2_to_4(self):
        data = example_data()
        data["profiles"] += [extra_profile("c", "c"), extra_profile("d", "d")]
        self.assert_ok(data)
        data["profiles"].append(extra_profile("e", "e"))
        self.assert_error(data, "profiles")

    def test_v8_one_profile_fails(self):
        data = example_data()
        data["profiles"] = [profile_data(data, "a")]
        action_data(data, "ver_inventario")["variants"][0]["when"] = ["profile:a"]
        action_data(data, "ver_pc")["variants"][0]["when"] = ["step:a1"]
        action_data(data, "repor_copia")["resolves"] = ["a3"]
        step_data(data, "a2")["delayed_by"] = ["control:c_usb"]
        self.assert_error(data, "profiles")

    def test_v8_tactics_2_or_3(self):
        for count, valid in ((1, False), (2, True), (3, True), (4, False)):
            with self.subTest(count=count):
                data = example_data()
                profile_data(data, "a")["tactics"] = [f"Tática número {i}." for i in range(count)]
                if valid:
                    self.assert_ok(data)
                else:
                    self.assert_error(data, "tactics")

    def test_v8_steps_from_2_to_turns(self):
        data = example_data()
        profile_data(data, "a")["steps"].append(extra_step("a4"))   # 4 passos, 4 turnos
        self.assert_ok(data)
        profile_data(data, "a")["steps"].append(extra_step("a5"))   # 5 passos, 4 turnos
        self.assert_error(data, "steps")

    def test_v8_steps_limited_by_turns(self):
        data = example_data()
        data["turns"] = 3                                         # 3 passos, 3 turnos
        self.assert_ok(data)
        profile_data(data, "a")["steps"].append(extra_step("a4"))
        self.assert_error(data, "steps", "turns")

    def test_v8_one_step_fails(self):
        data = example_data()
        profile_data(data, "b")["steps"] = [step_data(data, "b1")]
        action_data(data, "repor_copia")["resolves"] = ["a3"]
        self.assert_error(data, "steps")

    def test_v8_variants_1_to_6(self):
        data = example_data()
        action = action_data(data, "ver_pc")
        last = action["variants"][-1]
        action["variants"] = [{"when": ["control:c_log"], "evidence": "linha"}] * 5 + [last]
        self.assert_ok(data)
        action["variants"] = [{"when": ["control:c_log"], "evidence": "linha"}] * 6 + [last]
        self.assert_error(data, "variants")
        action["variants"] = [last]
        self.assert_ok(data)
        action["variants"] = []
        self.assert_error(data, "variants")


class TestNumberRanges(Base):
    def check(self, field, setter, valid, invalid):
        for value in valid:
            with self.subTest(field=field, value=value):
                data = example_data()
                setter(data, value)
                self.assert_ok(data)
        for value in invalid:
            with self.subTest(field=field, value=value):
                data = example_data()
                setter(data, value)
                self.assert_error(data, field)

    def test_v8_turns_3_to_8(self):
        self.check("turns", lambda d, v: d.__setitem__("turns", v), (3, 8), (2, 9))

    def test_v8_action_points_2_to_4(self):
        self.check("action_points", lambda d, v: d.__setitem__("action_points", v), (2, 4), (1, 5))

    def test_v8_contained_max_damage_0_to_5(self):
        self.check("contained_max_damage",
                   lambda d, v: d.__setitem__("contained_max_damage", v), (0, 5), (-1, 6))

    def test_v8_cost_1_to_3(self):
        self.check("cost", lambda d, v: action_data(d, "ver_pc").__setitem__("cost", v),
                   (1, 3), (0, 4))

    def test_v8_action_damage_0_to_3(self):
        self.check("damage", lambda d, v: action_data(d, "desligar_pc").__setitem__("damage", v),
                   (1, 3), (-1, 4))

    def test_v8_step_damage_0_to_3(self):
        self.check("damage", lambda d, v: step_data(d, "a2").__setitem__("damage", v),
                   (1, 3), (-1, 4))


class TestLossAndDamage(Base):
    def test_v8_action_loss_required_with_damage(self):
        data = example_data()
        del action_data(data, "desligar_pc")["loss"]
        self.assert_error(data, "loss")

    def test_v8_action_loss_forbidden_without_damage(self):
        data = example_data()
        action_data(data, "mudar_wifi")["loss"] = "Perdeu-se uma coisa."
        self.assert_error(data, "loss")
        data = example_data()
        action_data(data, "desligar_pc")["damage"] = 0
        self.assert_error(data, "loss")

    def test_v8_action_damage_defaults_to_zero(self):
        scenario = self.assert_ok(example_data())
        self.assertEqual(scenario.actions[3].damage, 0)
        self.assertEqual(scenario.actions[3].loss, "")

    def test_v8_step_loss_required_with_damage(self):
        data = example_data()
        del step_data(data, "a2")["loss"]
        self.assert_error(data, "loss")

    def test_v8_step_loss_forbidden_without_damage(self):
        data = example_data()
        step_data(data, "a1")["loss"] = "Perdeu-se uma coisa."
        self.assert_error(data, "loss")


class TestVariants(Base):
    def test_v8_when_required_except_on_the_last(self):
        data = example_data()
        del action_data(data, "ver_pc")["variants"][0]["when"]
        self.assert_error(data, "when")

    def test_v8_when_not_empty_except_on_the_last(self):
        data = example_data()
        action_data(data, "ver_pc")["variants"][0]["when"] = []
        self.assert_error(data, "when")

    def test_v8_when_forbidden_on_the_last(self):
        data = example_data()
        action_data(data, "ver_pc")["variants"][1]["when"] = ["control:c_log"]
        self.assert_error(data, "when")

    def test_v8_final_intel_is_required(self):
        data = example_data()
        del action_data(data, "ver_pc")["intel"]
        self.assert_error(data, "intel")

    def test_v8_variant_intel_without_action_intel(self):
        data = example_data()
        action = action_data(data, "ver_pc")
        del action["intel"]
        for variant in action["variants"]:
            variant["intel"] = "O dmesg mostra o que o kernel viu."
        self.assertEqual(self.assert_ok(data).actions[2].variants[0].intel,
                         "O dmesg mostra o que o kernel viu.")

    def test_v8_marks_values(self):
        for value, valid in (("clean", True), ("suspect", True), ("compromised", True),
                             ("isolated", False), ("unknown", False), ("limpo", False)):
            with self.subTest(mark=value):
                data = example_data()
                action_data(data, "ver_pc")["variants"][1]["marks"] = {"pc": value}
                if valid:
                    self.assert_ok(data)
                else:
                    self.assert_error(data, "marks")

    def test_v8_marks_are_optional(self):
        data = example_data()
        del action_data(data, "ver_pc")["variants"][1]["marks"]
        self.assertEqual(self.assert_ok(data).actions[2].variants[1].marks, ())

    def test_v8_marks_are_pairs(self):
        scenario = self.assert_ok(example_data())
        self.assertEqual(scenario.actions[0].variants[0].marks, (("router", "suspect"),))


class TestFieldsByKind(Base):
    def test_v8_contain_fields_forbidden_in_investigate(self):
        for key, value in (("result", "Mudou."), ("isolates", ["pc"]), ("resolves", ["a1"]),
                           ("damage", 1), ("loss", "Perdeu.")):
            with self.subTest(field=key):
                data = example_data()
                action_data(data, "ver_pc")[key] = value
                self.assert_error(data, key)

    def test_v8_damage_zero_also_forbidden_in_investigate(self):
        data = example_data()
        action_data(data, "ver_pc")["damage"] = 0
        self.assert_error(data, "damage")

    def test_v8_investigate_fields_forbidden_in_contain(self):
        for key, value in (("variants", [{"evidence": "linha", "intel": "Nota."}]),
                           ("intel", "Uma nota.")):
            with self.subTest(field=key):
                data = example_data()
                action_data(data, "mudar_wifi")[key] = value
                self.assert_error(data, key)


class TestUnknownKeys(Base):
    def test_v8_unknown_keys_at_every_level(self):
        cases = {
            "topo": lambda d: d,
            "devices": lambda d: d["devices"][0],
            "controls": lambda d: d["controls"][0],
            "investigate": lambda d: action_data(d, "ver_wifi"),
            "contain": lambda d: action_data(d, "mudar_wifi"),
            "variants": lambda d: action_data(d, "ver_wifi")["variants"][0],
            "profiles": lambda d: profile_data(d, "a"),
            "steps": lambda d: step_data(d, "a1"),
        }
        for where, table in cases.items():
            with self.subTest(table=where):
                data = example_data()
                table(data)["gralha_x"] = "valor"
                self.assert_error(data, "gralha_x")


# --------------------------------------------------------------------------
# Regras 2 e 3: ids e referências
# --------------------------------------------------------------------------

class TestIds(Base):
    def test_v8_id_pattern(self):
        for value, valid in (("a" * 20, True), ("x9_y", True), ("a" * 21, False),
                             ("Router", False), ("1pc", False), ("pc-1", False), ("_pc", False),
                             ("", False)):
            with self.subTest(id=value):
                data = example_data()
                data["devices"][3]["id"] = value      # imp não é referido
                if valid:
                    self.assert_ok(data)
                else:
                    self.assert_error(data, "id")

    def test_v8_every_id_follows_the_pattern(self):
        cases = {
            "cenário": lambda d: d.__setitem__("id", "Exemplo"),
            "controlo": lambda d: d["controls"][4].__setitem__("id", "C-bkp"),
            "ação": lambda d: action_data(d, "ver_pc").__setitem__("id", "VerPc"),
            "perfil": lambda d: profile_data(d, "a").__setitem__("id", "A"),
            "passo": lambda d: step_data(d, "a2").__setitem__("id", "2a"),
        }
        for name, change in cases.items():
            with self.subTest(kind=name):
                data = example_data()
                change(data)
                # c_bkp também é referido por repor_copia: aceita-se a mensagem do id ou do token.
                self.assert_error(data, "id", "C-bkp")

    def test_v8_duplicate_ids(self):
        cases = {
            "devices": lambda d: d["devices"][3].__setitem__("id", "router"),
            "controls": lambda d: d["controls"].append(dict(d["controls"][0])),
            "actions": lambda d: d["actions"].append(dict(action_data(d, "ver_pc"))),
            "profiles": lambda d: (profile_data(d, "b").__setitem__("id", "a"),
                                   action_data(d, "ver_inventario")["variants"][0].__setitem__(
                                       "when", ["profile:a"])),
        }
        for table, change in cases.items():
            with self.subTest(table=table):
                data = example_data()
                change(data)
                self.assert_error(data, "id", table)

    def test_v8_step_ids_unique_across_profiles(self):
        data = example_data()
        profile_data(data, "b")["steps"].append(extra_step("a2"))
        self.assert_error(data, "id", "steps")


class TestReferences(Base):
    def test_v8_unknown_device_references(self):
        cases = {
            "device": lambda d: action_data(d, "ver_pc").__setitem__("device", "nada"),
            "isolates": lambda d: action_data(d, "desligar_pc").__setitem__("isolates", ["nada"]),
            "compromises": lambda d: step_data(d, "a2").__setitem__("compromises", ["nada"]),
            "marks": lambda d: action_data(d, "ver_pc")["variants"][1].__setitem__(
                "marks", {"nada": "clean"}),
        }
        for field, change in cases.items():
            with self.subTest(field=field):
                data = example_data()
                change(data)
                self.assert_error(data, field)

    def test_v8_unknown_step_device(self):
        data = example_data()
        step_data(data, "a2")["device"] = "nada"
        self.assert_error(data, "device")

    def test_v8_step_device_is_optional(self):
        data = example_data()
        del step_data(data, "a2")["device"]
        self.assertEqual(self.assert_ok(data).profiles[0].steps[1].device, "")

    def test_v8_resolves_must_be_a_step_with_debt(self):
        for value in (["nada"], ["a2"], ["b2"]):
            with self.subTest(resolves=value):
                data = example_data()
                action_data(data, "mudar_wifi")["resolves"] = value
                self.assert_error(data, "resolves")


# --------------------------------------------------------------------------
# Regras 4 e 5: tokens
# --------------------------------------------------------------------------

class TestTokens(Base):
    def test_v8_malformed_tokens(self):
        for token in ("control", "control:", "c_log", "!!control:c_log", " control:c_log",
                      "controlo:c_log", "control c_log"):
            with self.subTest(token=token):
                data = example_data()
                step_data(data, "a2")["blocked_by"] = ["done:mudar_wifi", token]
                self.assert_error(data, "blocked_by")

    def test_v8_token_ids_must_exist(self):
        for token in ("control:nada", "done:nada", "step:nada", "profile:nada", "!step:zz9"):
            with self.subTest(token=token):
                data = example_data()
                action_data(data, "ver_pc")["variants"][0]["when"] = [token]
                self.assert_error(data, "when")

    def test_v8_requires_accepts_control_and_done(self):
        data = example_data()
        action_data(data, "desligar_pc")["requires"] = ["!control:c_usb", "!done:ver_wifi"]
        self.assert_ok(data)

    def test_v8_requires_rejects_step_and_profile(self):
        for token in ("step:a1", "!step:a1", "profile:a", "!profile:b"):
            with self.subTest(token=token):
                data = example_data()
                action_data(data, "desligar_pc")["requires"] = [token]
                self.assert_error(data, "requires")

    def test_v8_when_accepts_the_four_prefixes(self):
        data = example_data()
        action_data(data, "ver_pc")["variants"][0]["when"] = [
            "step:b1", "!step:a2", "control:c_log", "!control:c_usb", "done:ver_wifi",
            "!done:desligar_pc", "profile:b", "!profile:a"]
        self.assert_ok(data)

    def test_v8_attacker_lists_accept_control_and_done(self):
        data = example_data()
        step = step_data(data, "a2")
        step["blocked_by"] = ["done:mudar_wifi", "control:c_inv"]
        step["delayed_by"] = ["control:c_usb", "done:ver_pc"]
        step["alert_if"] = ["done:ver_wifi", "control:c_log"]
        self.assert_ok(data)

    def test_v8_attacker_lists_reject_negation_step_and_profile(self):
        for field in ("blocked_by", "delayed_by", "alert_if"):
            for token in ("!control:c_log", "!done:ver_wifi", "step:a1", "profile:a"):
                with self.subTest(field=field, token=token):
                    data = example_data()
                    step = step_data(data, "a2")
                    step[field] = step.get(field, []) + [token]
                    self.assert_error(data, field)

    def test_v8_done_in_requires_refers_to_an_earlier_action(self):
        cases = {
            "depois": ("ver_wifi", ["done:mudar_wifi"]),
            "negada depois": ("ver_wifi", ["!done:isolar_nas"]),
            "a própria": ("isolar_nas", ["done:isolar_nas"]),
        }
        for name, (action_id, requires) in cases.items():
            with self.subTest(case=name):
                data = example_data()
                action_data(data, action_id)["requires"] = requires
                self.assert_error(data, "requires")

    def test_v8_done_in_when_may_refer_to_a_later_action(self):
        # ver_pc usa !done:desligar_pc, que vem depois no ficheiro: a regra 5 é só para requires.
        self.assert_ok(example_data())


# --------------------------------------------------------------------------
# Regras 6, 7 e 8
# --------------------------------------------------------------------------

class TestScenarioRules(Base):
    def test_v8_unreferenced_control(self):
        data = example_data()
        data["controls"].append({"id": "c_solto", "name": "Solto", "text": "Ninguém o usa."})
        self.assert_error(data, "controls", "c_solto")

    def test_v8_control_referenced_only_negated_counts(self):
        data = example_data()
        action_data(data, "repor_copia")["requires"] = ["!control:c_bkp"]
        self.assert_ok(data)

    def test_v8_control_referenced_only_in_when_counts(self):
        data = example_data()
        del action_data(data, "ver_inventario")["requires"]
        action_data(data, "ver_inventario")["variants"][0]["when"] = ["control:c_inv"]
        self.assert_ok(data)

    def test_v8_isolation_coherence(self):
        data = example_data()
        step_data(data, "a3")["blocked_by"] = []
        self.assert_error(data, "blocked_by", "isolates", "compromises")

    def test_v8_isolation_coherence_with_a_second_isolating_action(self):
        data = example_data()
        data["actions"].append({"id": "tirar_cabo", "kind": "contain", "label": "Tirar o cabo",
                                "device": "pc", "cost": 1, "result": "O PC fica sem cabo.",
                                "isolates": ["pc"]})
        self.assert_error(data, "blocked_by", "isolates", "compromises")
        step_data(data, "b1")["blocked_by"].append("done:tirar_cabo")
        self.assert_ok(data)

    def test_v8_isolation_rule_only_for_compromising_steps(self):
        data = example_data()
        del step_data(data, "b2")["blocked_by"]      # b2 não compromete o pc
        self.assert_ok(data)

    def test_v8_twelve_actions_in_a_draft_pass(self):
        data = example_data()
        for index in range(5):                       # 10 sempre, 12 com c_inv e c_bkp
            data["actions"].append(investigate(f"ver_extra{index}"))
        self.assert_ok(data)

    def test_v8_thirteen_actions_in_a_draft_fail(self):
        data = example_data()
        for index in range(6):                       # 13 com c_inv e c_bkp
            data["actions"].append(investigate(f"ver_extra{index}"))
        self.assert_error(data, "actions", "requires")

    def test_v8_every_draft_needs_a_contain(self):
        data = example_data()
        for action_id in ("mudar_wifi", "desligar_pc", "isolar_nas"):
            action = action_data(data, action_id)
            action["requires"] = action.get("requires", []) + ["control:c_inv"]
        self.assert_error(data, "actions", "requires")

    def test_v8_every_draft_needs_an_investigate(self):
        data = example_data()
        for action_id in ("ver_wifi", "ver_pc"):
            action_data(data, action_id)["requires"] = ["control:c_inv"]
        self.assert_error(data, "actions", "requires")


# --------------------------------------------------------------------------
# Regra 9 e V8.1: caracteres e palavras proibidas
# --------------------------------------------------------------------------

TEXT_SETTERS = {
    "title": lambda d, v: d.__setitem__("title", v),
    "briefing": lambda d, v: d.__setitem__("briefing", v),
    "name": lambda d, v: d["devices"][0].__setitem__("name", v[:10]),
    "text": lambda d, v: d["controls"][0].__setitem__("text", v),
    "label": lambda d, v: action_data(d, "ver_pc").__setitem__("label", v),
    "evidence": lambda d, v: action_data(d, "ver_pc")["variants"][0].__setitem__("evidence", v),
    "intel": lambda d, v: action_data(d, "ver_pc").__setitem__("intel", v),
    "result": lambda d, v: action_data(d, "mudar_wifi").__setitem__("result", v),
    "loss": lambda d, v: action_data(d, "desligar_pc").__setitem__("loss", v),
    "debt": lambda d, v: step_data(d, "a1").__setitem__("debt", v),
    "weakness": lambda d, v: step_data(d, "a1").__setitem__("weakness", v),
    "tactics": lambda d, v: profile_data(d, "b")["tactics"].__setitem__(1, v),
    "alert": lambda d, v: step_data(d, "a1").__setitem__("alert", v),
    "blocked_alert": lambda d, v: step_data(d, "a1").__setitem__("blocked_alert", v),
}


class TestForbiddenWords(Base):
    def test_v8_each_forbidden_word_is_rejected(self):
        for word in ("certo", "certa", "errado", "errada", "correto", "correta", "incorreto",
                     "incorreta", "pontuação"):
            with self.subTest(word=word):
                data = example_data()
                data["briefing"] = f"Isto está {word} hoje."
                self.assert_error(data, "briefing")

    def test_v8_forbidden_words_in_every_text_field(self):
        for field, setter in TEXT_SETTERS.items():
            with self.subTest(field=field):
                data = example_data()
                setter(data, "Certo")
                self.assert_error(data, field)

    def test_v8_profile_and_step_texts(self):
        cases = {
            "name": lambda d: profile_data(d, "a").__setitem__("name", "O errado"),
            "text": lambda d: step_data(d, "b2").__setitem__("text", "Fez a escolha certa."),
        }
        for field, change in cases.items():
            with self.subTest(field=field):
                data = example_data()
                change(data)
                self.assert_error(data, field)

    def test_v8_comparison_ignores_case(self):
        for text in ("Tudo CERTO.", "A Pontuação sobe.", "ERRADA"):
            with self.subTest(text=text):
                data = example_data()
                data["briefing"] = text
                self.assert_error(data, "briefing")

    def test_v8_whole_words_only(self):
        data = example_data()
        data["briefing"] = ("O caso ficou encerrado. Há certos acertos feitos corretamente "
                            "e incertezas na correção.")
        self.assert_ok(data)

    def test_v8_digits_and_underscores_split_words(self):
        for text in ("estado=certo1", "passo_errado", "2correta"):
            with self.subTest(text=text):
                data = example_data()
                action_data(data, "ver_pc")["variants"][0]["evidence"] = text
                self.assert_error(data, "evidence")


class TestCharacters(Base):
    BAD = {
        "travessão": "—",
        "check": "✔",
        "cruz": "✘",
        "seta direita": "→",
        "seta esquerda": "←",
        "seta cima": "↑",
        "seta baixo": "↓",
        "reticências": "…",
        "aspas curvas": "“",
        "euro": "€",
    }

    def test_v8_disallowed_characters_in_text_fields(self):
        for name, char in self.BAD.items():
            for field in ("briefing", "label", "evidence", "intel", "tactics", "alert"):
                with self.subTest(char=name, field=field):
                    data = example_data()
                    TEXT_SETTERS[field](data, f"Texto {char} aqui")
                    self.assert_error(data, field)

    def test_v8_tab_outside_evidence(self):
        data = example_data()
        data["briefing"] = "Uma\tauditoria."
        self.assert_error(data, "briefing")

    def test_v8_allowed_glyphs_and_letters(self):
        data = example_data()
        action_data(data, "ver_pc")["variants"][0]["evidence"] = "┌─┐ ● ◉ ○ █▓▒░ ▲ × · ★ ☆\nção ü ñ"
        data["briefing"] = "Auditoria à rede: ligações, ações e opções (só local) ◆ ◇."
        self.assert_ok(data)


# --------------------------------------------------------------------------
# load_raids e load_levels
# --------------------------------------------------------------------------

class TestLoadRaids(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def load(self):
        return RC().load_raids(self.root)

    def load_error(self):
        with self.assertRaises(F.content().ContentError) as caught:
            self.load()
        return str(caught.exception)

    def test_v8_missing_folder_gives_empty_list(self):
        self.assertEqual(self.load(), [])

    def test_v8_empty_folder_gives_empty_list(self):
        (self.root / "raids").mkdir()
        self.assertEqual(self.load(), [])

    def test_v8_loads_a_scenario(self):
        self.write("raids/exemplo.toml", F.example_toml())
        self.assertEqual(self.load(), [F.example_scenario()])

    def test_v8_files_sorted_by_name(self):
        self.write("raids/b.toml", F.example_toml("alfa"))
        self.write("raids/a.toml", F.example_toml("zulu"))
        self.write("raids/c.toml", F.example_toml("meio"))
        self.assertEqual([s.id for s in self.load()], ["zulu", "alfa", "meio"])

    def test_v8_only_toml_files_directly_in_raids(self):
        self.write("raids/exemplo.toml", F.example_toml())
        self.write("raids/sub/outro.toml", "isto não é TOML = [")
        self.write("raids/notas.txt", "isto não é TOML = [")
        self.write("fora.toml", "isto não é TOML = [")
        self.write("mundo-01/nivel-001.toml", LESSON_TOML)
        self.assertEqual([s.id for s in self.load()], ["exemplo"])

    def test_v8_duplicate_ids_are_an_error(self):
        self.write("raids/a.toml", F.example_toml("igual"))
        self.write("raids/b.toml", F.example_toml("igual"))
        self.load_error()

    def test_v8_invalid_toml_names_the_file(self):
        self.write("raids/exemplo.toml", F.example_toml())
        self.write("raids/partido.toml", "id = ")
        self.assertIn("partido.toml", self.load_error())

    def test_v8_unreadable_file_names_the_file(self):
        (self.root / "raids" / "pasta.toml").mkdir(parents=True)
        self.assertIn("pasta.toml", self.load_error())

    def test_v8_invalid_scenario_names_file_and_field(self):
        self.write("raids/mau.toml", F.example_toml().replace("turns = 4", "turns = 99"))
        message = self.load_error()
        self.assertIn("mau.toml", message)
        self.assertIn("turns", message)


class TestLoadLevelsIgnoresRaids(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.root = Path(self.dir.name)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_v8_level_and_raid_load_one_level(self):
        self.write("mundo-01/nivel-001.toml", LESSON_TOML)
        self.write("raids/exemplo.toml", F.example_toml())
        levels = F.content().load_levels(self.root)
        self.assertEqual([level.id for level in levels], ["t1"])

    def test_v8_invalid_raid_file_does_not_affect_levels(self):
        self.write("mundo-01/nivel-001.toml", LESSON_TOML)
        self.write("raids/partido.toml", "id = ")
        self.assertEqual(len(F.content().load_levels(self.root)), 1)

    def test_v8_only_raids_is_still_no_content(self):
        self.write("raids/exemplo.toml", F.example_toml())
        content = F.content()
        with self.assertRaises(content.ContentError) as caught:
            content.load_levels(self.root)
        self.assertIn("não há ficheiros de conteúdo", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
