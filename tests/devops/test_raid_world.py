"""Testes do cenário entregue, `conteudo/devops/raids/sexta.toml` (especificação da fase 2, V8.6).

Lê o conteúdo real com `raid_content.load_raids`. O equilíbrio é calculado uma só
vez em `setUpClass` com o motor (`find_plan` é a parte lenta). Os módulos do jogo
são importados dentro das funções, para que a falta de um módulo faça falhar cada
teste em vez de partir a recolha.
"""

import dataclasses
import ipaddress
import itertools
import random
import re
import unittest

from tests import raid_fixtures as F

REAL_CONTENT = F.REAL_CONTENT.parent / "devops"

FORBIDDEN_CHARS = "—–✔✘←→↑↓…“”‘’"
IPV4 = re.compile(r"(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])")

# Temas do Mundo 1 (V8.6) e palavras que os denunciam nos textos. Só serve um teste
# de fumo: a contagem por palavras-chave não prova que os temas são bem usados.
WORLD_ONE_TOPICS = {
    "disco e df": (r"\bdf\b", r"\bdu\b"),
    "processos": (r"\bps -c\b",),
    "logs": (r"app\.log",),
    "git": (r"\bgit (log|show)\b",),
    "configuração": (r"\.yaml\b", r"retry_wait"),
    "HTTP": (r"\bget /",),
    "contar com sort e uniq": (r"uniq -c",),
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

    def test_v8_only_the_friday_scenario(self):
        self.assertEqual([s.id for s in self.scenarios], ["sexta"])
        self.assertEqual(self.scenario.title, "Sexta-feira, 17h")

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

    def test_v8_each_cause_has_three_exclusive_fixes(self):
        # Com cada draft o jogador vê exatamente uma correção por causa. A que se faz à
        # mão, sem ferramenta própria, resulta mas custa dano e explica o que se perdeu.
        actions = {a.id: a for a in self.scenario.actions}
        for profile in self.scenario.profiles:
            fixes = done_ids(profile.steps[-1].blocked_by)
            self.assertEqual(len(fixes), 3)
            for draft in self.drafts:
                with self.subTest(profile=profile.id, draft=draft):
                    shown = {a.id for a in self.raid.raid_actions(self.scenario, draft)}
                    self.assertEqual(len(fixes & shown), 1)
            by_hand = [actions[f] for f in fixes if actions[f].damage]
            with self.subTest(profile=profile.id):
                self.assertEqual(len(by_hand), 1)
                self.assertTrue(by_hand[0].loss)
                self.assertFalse([t for t in by_hand[0].requires if t.startswith("control:")])

    def test_v8_the_first_step_of_every_cause_leaves_a_debt_that_can_be_paid(self):
        resolved = {r for a in self.scenario.actions if a.kind == "contain" for r in a.resolves}
        for profile in self.scenario.profiles:
            with self.subTest(profile=profile.id):
                self.assertTrue(profile.steps[0].debt)
                self.assertIn(profile.steps[0].id, resolved)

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
        # V8.10: o jogo não mostra percentagens suas. Nas evidências e nas notas o `%` é do
        # terminal (df, formatos do git log), por isso só se verificam os outros textos.
        for text in pre_end_texts(self.scenario):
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


class TestReadingTheEvidence(unittest.TestCase):
    """Regras EQ9 a EQ13 (`raid_balance`) sobre o cenário entregue."""

    @classmethod
    def setUpClass(cls):
        from cyberjogo import raid_balance
        cls.balance = raid_balance
        cls.scenario = F.raid_content().load_raids(REAL_CONTENT)[0]
        cls.drafts = F.raid().drafts(cls.scenario)

    def setUp(self):
        self.raid = F.raid()

    def test_no_problems(self):
        self.assertEqual(self.balance.evidence_problems(self.scenario), ())

    def test_no_fixed_sequence_saves_any_two_causes(self):
        ids = [p.id for p in self.scenario.profiles]
        for pair in itertools.combinations(ids, 2):
            for draft in self.drafts:
                with self.subTest(pair=pair, draft=draft):
                    self.assertIsNone(self.raid.find_plan(self.scenario, draft, pair,
                                                          target=self.raid.NOT_COMPROMISED))

    def test_a_reader_contains_each_family_with_some_drafts_only(self):
        for family in self.balance.families(self.scenario):
            wins = [d for d in self.drafts if self.balance.adaptive_wins(self.scenario, d, family)]
            with self.subTest(family=family):
                self.assertEqual(len(wins), 4)

    def test_no_draft_covers_the_four_causes(self):
        everyone = [p.id for p in self.scenario.profiles]
        for draft in self.drafts:
            with self.subTest(draft=draft):
                self.assertFalse(self.balance.adaptive_wins(self.scenario, draft, everyone))

    def test_a_contained_raid_takes_at_least_four_turns(self):
        # O raid anterior podia acabar no turno 2, com 3 ações.
        for profile in self.scenario.profiles:
            for draft in self.drafts:
                plan = self.raid.find_plan(self.scenario, draft, (profile.id,))
                if plan is None:
                    continue
                short = dataclasses.replace(self.scenario, turns=3)
                with self.subTest(profile=profile.id, draft=draft):
                    self.assertIsNone(self.raid.find_plan(short, draft, (profile.id,)))

    def test_each_fix_has_its_cause_on_screen_before(self):
        # O texto que separa a causa das outras tem de nomear o que está mal.
        clues = {"causa_app": "CACHE.append", "causa_bd": "2207 | relatorio |       14",
                 "causa_disco": "38G", "causa_quiosques": "+retry_wait: 0"}
        deep = {"causa_app": ("ver_servidor", "ver_versoes"), "causa_bd": ("ver_bd", "ver_bloqueios"),
                "causa_disco": ("ver_servidor", "ver_logs"), "causa_quiosques": ("ver_proxy", "ver_config")}
        for profile, clue in clues.items():
            for other in clues:
                state = self.raid.new_raid(self.scenario, other, self.drafts[0])
                look, dig = deep[profile]
                state = self.raid.end_turn(self.raid.act(state, look))
                state = self.raid.act(state, dig)
                evidence = self.raid.finding_text(self.scenario, state.findings[-1])[1]
                with self.subTest(clue=profile, world=other):
                    self.assertEqual(clue in evidence, other == profile)


class TestBalanceRulesCatchBadScenarios(unittest.TestCase):
    """Cada regra nova tem de falhar num cenário estragado de propósito."""

    def setUp(self):
        from cyberjogo import raid_balance
        self.balance = raid_balance
        self.raid = F.raid()
        self.scenario = F.raid_content().load_raids(REAL_CONTENT)[0]

    def codes(self, scenario) -> set:
        return {problem.split(":")[0] for problem in self.balance.evidence_problems(scenario)}

    def test_eq9_when_there_are_points_for_two_causes(self):
        self.assertIn("EQ9", self.codes(dataclasses.replace(self.scenario, action_points=4)))

    def test_eq10_when_the_evidence_is_the_same_for_every_cause(self):
        def blind(action):
            return dataclasses.replace(action, variants=action.variants[-1:]) if action.variants else action
        scenario = dataclasses.replace(self.scenario, actions=tuple(map(blind, self.scenario.actions)))
        codes = self.codes(scenario)
        self.assertIn("EQ10", codes)
        self.assertIn("EQ11", codes)

    def test_eq10_when_a_fix_needs_no_investigation(self):
        scenario = F.replace_action(self.scenario, "fuga_rollback", requires=("control:rollback",))
        self.assertIn("EQ10", self.codes(scenario))

    def test_eq12_when_a_control_does_the_same_as_working_by_hand(self):
        scenario = F.replace_action(self.scenario, "bloq_fila", damage=1, loss="Perda.")
        self.assertIn("EQ12", self.codes(scenario))

    def test_eq13_when_an_evidence_is_from_the_future(self):
        action = next(a for a in self.scenario.actions if a.id == "ver_logs")
        late = tuple(dataclasses.replace(v, evidence=v.evidence.replace("16:58", "17:58"))
                     for v in action.variants)
        self.assertIn("EQ13", self.codes(F.replace_action(self.scenario, "ver_logs", variants=late)))


class TestLevelsStillLoad(unittest.TestCase):
    def test_v8_real_content_still_has_15_levels(self):
        levels = F.content().load_levels(REAL_CONTENT)
        self.assertEqual(len(levels), 15)


if __name__ == "__main__":
    unittest.main()
