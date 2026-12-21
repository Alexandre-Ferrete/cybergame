"""Testes do cenário entregue, `conteudo/raids/escritorio.toml` (especificação da fase 2, V8.6).

Lê o conteúdo real com `raid_content.load_raids`. O equilíbrio é calculado uma só
vez em `setUpClass` com o motor (`find_plan` é a parte lenta). Os módulos do jogo
são importados dentro das funções, para que a falta de um módulo faça falhar cada
teste em vez de partir a recolha.
"""

import ipaddress
import random
import re
import unittest

from tests import raid_fixtures as F
from tests.raid_fixtures import REAL_CONTENT

FORBIDDEN_CHARS = "—–✔✘←→↑↓…“”‘’"
IPV4 = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")

# Temas do Mundo 1 (V8.6) e palavras que os denunciam nos textos. Só serve um teste
# de fumo: a contagem por palavras-chave não prova que os temas são bem usados.
WORLD_ONE_TOPICS = {
    "hardware": (r"hardware",),
    "RAM": (r"\bram\b", r"memória"),
    "disco": (r"\bdisco", r"\bssd\b", r"/dev/sd", r"\bdisk\b"),
    "firmware": (r"firmware",),
    "MAC address": (r"\bmac\b",),
    "WiFi": (r"wi-?fi", r"\bwlan", r"\bwpa"),
    "Bluetooth": (r"bluetooth",),
    "NFC": (r"\bnfc\b",),
    "USB": (r"\busb",),
    "ligações com fios": (r"\bcabo", r"ethernet", r"\beth\d", r"\benp\d"),
}


def scenario_texts(scenario):
    """Todos os textos do cenário (regra 9 de V8.4), com o nome do campo."""
    texts = [("title", scenario.title), ("briefing", scenario.briefing)]
    texts += [("name", d.name) for d in scenario.devices]
    for control in scenario.controls:
        texts += [("name", control.name), ("text", control.text)]
    for action in scenario.actions:
        texts += [("label", action.label), ("result", action.result), ("loss", action.loss)]
        for variant in action.variants:
            texts += [("evidence", variant.evidence), ("intel", variant.intel)]
    for profile in scenario.profiles:
        texts.append(("name", profile.name))
        texts += [("tactics", t) for t in profile.tactics]
        for step in profile.steps:
            texts += [("text", step.text), ("weakness", step.weakness), ("loss", step.loss),
                      ("debt", step.debt), ("alert", step.alert),
                      ("blocked_alert", step.blocked_alert)]
    return [(field, text) for field, text in texts if text]


def open_texts(scenario):
    """Os textos que o jogador vê durante o raid (evidência, intel, label, result, alertas, controlos)."""
    texts = [c.name for c in scenario.controls] + [c.text for c in scenario.controls]
    for action in scenario.actions:
        texts += [action.label, action.result]
        for variant in action.variants:
            texts += [variant.evidence, variant.intel]
    for profile in scenario.profiles:
        for step in profile.steps:
            texts += [step.alert, step.blocked_alert]
    return [t for t in texts if t]


def pre_end_texts(scenario):
    """Os textos que o jogador vê antes do fim (draft e raid), sem as evidências."""
    texts = [scenario.title, scenario.briefing]
    texts += [d.name for d in scenario.devices]
    for control in scenario.controls:
        texts += [control.name, control.text]
    for action in scenario.actions:
        texts += [action.label, action.result, action.loss]
    for profile in scenario.profiles:
        texts.append(profile.name)
        texts += list(profile.tactics)
    return [t for t in texts if t]


def families(scenario):
    """Os perfis agrupados por (name, tactics), pela ordem do ficheiro."""
    groups = {}
    for profile in scenario.profiles:
        groups.setdefault((profile.name, tuple(profile.tactics)), []).append(profile)
    return list(groups.values())


def done_ids(tokens):
    return {t.split(":", 1)[1] for t in tokens if t.startswith("done:")}


RANDOM_SEED = 20261221
RANDOM_GAMES = 200


def random_game(raid, scenario, profile_id, draft, rng):
    """Um jogo de quem carrega em teclas ao acaso: em cada turno, enquanto houver ações
    disponíveis, termina o turno com probabilidade 1/3 ou faz uma ação disponível escolhida
    ao acaso."""
    state = raid.new_raid(scenario, profile_id, draft)
    actions = raid.raid_actions(scenario, draft)
    while not state.finished:
        while True:
            available = [a.id for a in actions if raid.action_status(state, a.id) == "available"]
            if not available or rng.randrange(3) == 0:
                break
            state = raid.act(state, rng.choice(available))
        state = raid.end_turn(state)
    return raid.outcome(state)


class TestShippedScenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.error = None
        try:
            cls.compute()
        except Exception as exc:   # o módulo ou o ficheiro podem ainda não existir
            cls.error = exc

    @classmethod
    def compute(cls):
        raid = F.raid()
        cls.scenarios = F.raid_content().load_raids(REAL_CONTENT)
        cls.scenario = sc = cls.scenarios[0]
        cls.drafts = raid.drafts(sc)
        cls.profile_ids = tuple(p.id for p in sc.profiles)
        cls.single = {(p, d): raid.find_plan(sc, d, (p,))
                      for p in cls.profile_ids for d in cls.drafts}
        cls.together = {d: raid.find_plan(sc, d, cls.profile_ids) for d in cls.drafts}
        cls.families = families(sc)
        family_ids = [tuple(p.id for p in family) for family in cls.families]
        cls.pairs = {(ids, d): raid.find_plan(sc, d, ids)
                     for ids in family_ids if len(ids) == 2 for d in cls.drafts}
        cls.safe = {d: raid.find_plan(sc, d, cls.profile_ids, raid.NOT_COMPROMISED,
                                      kinds=("contain",))
                    for d in cls.drafts}
        cls.problems = raid.balance_problems(sc)

    def setUp(self):
        if self.error is not None:
            raise self.error
        self.raid = F.raid()

    # identidade e tamanho

    def test_v8_only_the_office_scenario(self):
        self.assertEqual([s.id for s in self.scenarios], ["escritorio"])
        self.assertEqual(self.scenario.title, "Intruso no escritório")

    def test_v8_devices_controls_and_profiles(self):
        sc = self.scenario
        self.assertIn(len(sc.devices), (5, 6))
        self.assertEqual(len(sc.controls), 6)
        self.assertEqual(len(sc.profiles), 4)

    # famílias de perfis (V8.6)

    def test_v8_four_profiles_in_two_families_of_two(self):
        self.assertEqual(len(self.families), 2)
        self.assertEqual([len(f) for f in self.families], [2, 2])

    def test_v8_families_alternate_in_file_order(self):
        p = self.scenario.profiles
        key = [(x.name, tuple(x.tactics)) for x in p]
        self.assertEqual(key[0], key[2])
        self.assertEqual(key[1], key[3])
        self.assertNotEqual(key[0], key[1])

    def test_v8_profiles_of_a_family_look_the_same(self):
        for family in self.families:
            first, second = family
            with self.subTest(profiles=(first.id, second.id)):
                self.assertEqual(first.name, second.name)
                self.assertEqual(tuple(first.tactics), tuple(second.tactics))

    def test_v8_the_two_families_have_different_names(self):
        self.assertNotEqual(self.families[0][0].name, self.families[1][0].name)

    def test_v8_variants_of_a_family_have_different_plans(self):
        for family in self.families:
            first, second = family
            with self.subTest(profiles=(first.id, second.id)):
                self.assertNotEqual([s.id for s in first.steps], [s.id for s in second.steps])
                shape = lambda p: [(s.device, frozenset(s.blocked_by)) for s in p.steps]
                self.assertNotEqual(shape(first), shape(second))

    def test_v8_families_have_different_plans(self):
        one, two = self.families
        for p in one:
            for q in two:
                with self.subTest(profiles=(p.id, q.id)):
                    self.assertNotEqual([s.id for s in p.steps], [s.id for s in q.steps])
                    self.assertNotEqual([s.device for s in p.steps], [s.device for s in q.steps])
                    self.assertNotEqual({t for s in p.steps for t in s.blocked_by},
                                        {t for s in q.steps for t in s.blocked_by})

    # ações (V8.6)

    def test_v8_isolating_or_final_blocking_contain_needs_an_investigation(self):
        sc = self.scenario
        kind = {a.id: a.kind for a in sc.actions}
        final_blockers = set()
        for profile in sc.profiles:
            final_blockers |= done_ids(profile.steps[-1].blocked_by)
        for action in sc.actions:
            if action.kind != "contain":
                continue
            if not (action.isolates or action.id in final_blockers):
                continue
            with self.subTest(action=action.id):
                investigations = [x for x in done_ids(action.requires)
                                  if kind.get(x) == "investigate"]
                self.assertTrue(investigations, action.requires)

    def test_v8_every_device_has_an_action(self):
        used = {a.device for a in self.scenario.actions}
        for device in self.scenario.devices:
            with self.subTest(device=device.id):
                self.assertIn(device.id, used)

    def test_v8_every_investigation_variant_marks_a_device(self):
        for action in self.scenario.actions:
            if action.kind != "investigate":
                continue
            for index, variant in enumerate(action.variants):
                with self.subTest(action=action.id, variant=index):
                    self.assertTrue(variant.marks)

    def test_v8_ram_decision(self):
        # V8.6: uma contenção X cuja perda fala da RAM ou da memória, e outra contenção
        # que salda uma dívida e exige !done:X (quem desliga primeiro já não a salda).
        contains = [a for a in self.scenario.actions if a.kind == "contain"]
        ram = [a.id for a in contains if re.search(r"\bram\b|memória", a.loss.lower())]
        self.assertTrue(ram, "nenhuma contenção perde a RAM ou a memória")
        pairs = [(x, a.id) for x in ram for a in contains
                 if a.id != x and a.resolves and f"!done:{x}" in a.requires]
        self.assertTrue(pairs)

    def test_v8_stolen_credentials_leave_debt(self):
        # V8.6: uma credencial roubada deixa dívida até ser mudada.
        resolved = {r for a in self.scenario.actions if a.kind == "contain" for r in a.resolves}
        for profile in self.scenario.profiles:
            for step in profile.steps:
                if step.damage > 0 and re.search(r"palavras?-passe|credencia", step.text.lower()):
                    with self.subTest(step=step.id):
                        self.assertTrue(step.debt.strip())
                        self.assertIn(step.id, resolved)

    # limites de V8.4 pedidos explicitamente

    def test_v8_briefing_word_cap(self):
        word_count = F.content().word_count
        self.assertLessEqual(word_count(self.scenario.briefing), 45)

    def test_v8_every_intel_word_cap(self):
        word_count = F.content().word_count
        for action in self.scenario.actions:
            for index, variant in enumerate(action.variants):
                with self.subTest(action=action.id, variant=index):
                    self.assertTrue(variant.intel.strip())
                    self.assertLessEqual(word_count(variant.intel), 45)

    def test_v8_label_length(self):
        for action in self.scenario.actions:
            with self.subTest(action=action.id):
                self.assertLessEqual(len(action.label), 30)

    def test_v8_evidence_size(self):
        for action in self.scenario.actions:
            for index, variant in enumerate(action.variants):
                with self.subTest(action=action.id, variant=index):
                    lines = variant.evidence.split("\n")
                    self.assertLessEqual(len(lines), 6)
                    self.assertTrue(all(1 <= len(line) <= 56 for line in lines))

    def test_v8_action_list_fits_the_keys_for_every_draft(self):
        for draft in self.drafts:
            with self.subTest(draft=draft):
                self.assertLessEqual(len(self.raid.raid_actions(self.scenario, draft)), 12)

    # texto

    def test_v8_no_forbidden_words(self):
        forbidden = set(F.raid_content().FORBIDDEN_WORDS)
        for field, text in scenario_texts(self.scenario):
            with self.subTest(field=field, text=text):
                found = set(re.findall(r"[^\W\d_]+", text.lower())) & forbidden
                self.assertEqual(found, set())

    def test_v8_only_allowed_characters(self):
        glyphs = F.raid_content().ALLOWED_GLYPHS
        for field, text in scenario_texts(self.scenario):
            with self.subTest(field=field, text=text):
                bad = [c for c in text if not (c == "\n" or 32 <= ord(c) < 127 or c.isalpha()
                                               or c in glyphs)]
                self.assertEqual(bad, [])
                self.assertFalse(set(text) & set(FORBIDDEN_CHARS))

    def test_v8_no_percent_sign(self):
        # V8.10: os ecrãs do raid não mostram `%`, e mostram estes textos.
        for text in open_texts(self.scenario) + [self.scenario.briefing]:
            with self.subTest(text=text):
                self.assertNotIn("%", text)

    def test_v8_answer_is_never_told_in_the_open(self):
        shown = [t.lower() for t in open_texts(self.scenario)]
        for profile in self.scenario.profiles:
            for step in profile.steps:
                for secret in (step.text, step.weakness):
                    with self.subTest(step=step.id, secret=secret):
                        self.assertFalse(any(secret.lower() in t for t in shown))

    def test_v8_only_private_ipv4_addresses_in_evidence(self):
        for action in self.scenario.actions:
            for variant in action.variants:
                for address in IPV4.findall(variant.evidence):
                    with self.subTest(action=action.id, address=address):
                        try:
                            ip = ipaddress.IPv4Address(address)
                        except ValueError:
                            continue          # não é um endereço (por exemplo uma versão)
                        self.assertFalse(ip.is_global, f"{address} não é privado")

    def test_v8_world_one_topics_smoke(self):
        # Teste de fumo de V8.6 (pelo menos 5 temas do Mundo 1 nas evidências e nas notas
        # de intel): só procura palavras-chave, não verifica o uso dos temas.
        corpus = " ".join(v.evidence + " " + v.intel for a in self.scenario.actions
                          for v in a.variants).lower()
        used = [topic for topic, patterns in WORLD_ONE_TOPICS.items()
                if any(re.search(p, corpus) for p in patterns)]
        self.assertGreaterEqual(len(used), 5, used)

    def test_v8_no_profile_id_before_the_end(self):
        # V8.6 e V8.10: nada do que se vê antes do fim distingue as variantes de uma família.
        for profile_id in self.profile_ids:
            pattern = re.compile(rf"(?<![a-z0-9_]){re.escape(profile_id)}(?![a-z0-9_])")
            for text in pre_end_texts(self.scenario):
                with self.subTest(profile=profile_id, text=text):
                    self.assertIsNone(pattern.search(text.lower()))

    # equilíbrio (V8.3 e V8.6)

    def test_v8_every_profile_can_be_contained(self):
        for profile in self.profile_ids:
            with self.subTest(profile=profile):
                found = [(d, plan) for d in self.drafts
                         if (plan := self.single[profile, d]) is not None]
                self.assertTrue(found)
                draft, plan = found[0]
                state = self.raid.play(self.scenario, profile, draft, plan)
                self.assertEqual(self.raid.outcome(state), "contido")

    def test_v8_returned_plans_replay_to_contido(self):
        for (profile, draft), plan in self.single.items():
            if plan is None:
                continue
            with self.subTest(profile=profile, draft=draft):
                state = self.raid.play(self.scenario, profile, draft, plan)
                self.assertEqual(self.raid.outcome(state), "contido")

    def test_v8_passing_every_turn_is_compromised(self):
        for profile in self.profile_ids:
            for draft in self.drafts:
                with self.subTest(profile=profile, draft=draft):
                    state = self.raid.play(self.scenario, profile, draft, ())
                    self.assertEqual(self.raid.outcome(state), "comprometido")

    def test_v8_no_draft_and_plan_contains_every_profile(self):
        for draft in self.drafts:
            with self.subTest(draft=draft):
                self.assertIsNone(self.together[draft])

    def test_v8_not_enough_points_to_do_everything(self):
        sc = self.scenario
        for draft in self.drafts:
            with self.subTest(draft=draft):
                total = sum(a.cost for a in self.raid.raid_actions(sc, draft))
                self.assertLess(sc.turns * sc.action_points, total)

    def test_v8_better_and_worse_drafts_for_each_profile(self):
        for profile in self.profile_ids:
            with self.subTest(profile=profile):
                count = sum(self.single[profile, d] is not None for d in self.drafts)
                self.assertGreaterEqual(count, 2)
                self.assertLess(count, len(self.drafts))

    def test_v8_pressing_keys_in_order_does_not_contain(self):
        sc = self.scenario
        for draft in self.drafts:
            for contain_only in (False, True):
                plan = self.raid.naive_plan(sc, draft, contain_only=contain_only)
                for profile in self.profile_ids:
                    with self.subTest(draft=draft, contain_only=contain_only, profile=profile):
                        state = self.raid.play(sc, profile, draft, plan)
                        self.assertNotEqual(self.raid.outcome(state), "contido")

    def test_v8_no_fixed_plan_contains_a_family(self):
        # EQ7: só as evidências dizem qual das variantes de uma família está a atacar.
        self.assertEqual(len(self.pairs), 2 * len(self.drafts))
        for (pair, draft), plan in self.pairs.items():
            with self.subTest(profiles=pair, draft=draft):
                self.assertIsNone(plan)

    def test_v8_no_contain_only_insurance(self):
        # EQ8: nenhuma sequência só de contenções evita "comprometido" contra todos os perfis.
        for draft, plan in self.safe.items():
            with self.subTest(draft=draft):
                self.assertIsNone(plan)

    def test_v8_reading_beats_random_keys(self):
        # Critério do design: quem percebe as evidências joga melhor do que quem carrega
        # em teclas ao acaso. O acaso fica no teste (semente fixa), nunca no jogo.
        rng = random.Random(RANDOM_SEED)
        for profile in self.profile_ids:
            with self.subTest(profile=profile):
                contained = 0
                for game in range(RANDOM_GAMES):
                    draft = self.drafts[game % len(self.drafts)]
                    if random_game(self.raid, self.scenario, profile, draft, rng) == "contido":
                        contained += 1
                self.assertLess(contained, RANDOM_GAMES // 10)
                informed = [d for d in self.drafts if self.single[profile, d] is not None]
                self.assertTrue(informed)
                state = self.raid.play(self.scenario, profile, informed[0],
                                       self.single[profile, informed[0]])
                self.assertEqual(self.raid.outcome(state), "contido")

    def test_v8_balance_problems_is_empty(self):
        self.assertEqual(self.problems, ())


class TestLevelsStillLoad(unittest.TestCase):
    def test_v8_real_content_still_has_15_levels(self):
        levels = F.content().load_levels(REAL_CONTENT)
        self.assertEqual(len(levels), 15)


if __name__ == "__main__":
    unittest.main()
