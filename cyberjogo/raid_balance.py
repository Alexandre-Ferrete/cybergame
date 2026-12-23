"""Regras de equilíbrio do raid que olham para as evidências (EQ9 a EQ13).

As regras EQ1 a EQ8 (`raid.balance_problems`) só perguntam se existe um plano. Estas
perguntam o que um jogador consegue saber:

- EQ9: nenhuma sequência fixa, com investigações incluídas, evita "comprometido" contra
  todos os perfis, nem contra dois perfis que o jogador vê com o mesmo nome;
- EQ10: não há correção que resulte sem uma investigação que mostre a causa;
- EQ11: quem lê as evidências consegue conter os perfis de cada nome, sem saber qual
  lhe calhou, com pelo menos 2 drafts e não com todos;
- EQ12: cada controlo muda o melhor desfecho de algum perfil;
- EQ13: nenhuma evidência tem uma hora posterior ao início do raid.

Todas as procuras são exaustivas. Só o `--validar` e os testes chamam este módulo.
"""

import re

from . import raid

START_HOUR = 17      # os cenários começam às 17:00
CLOCK = re.compile(r"\b([01]\d|2[0-3]):([0-5]\d)\b")
RANK = {"comprometido": 0, "contido_com_perdas": 1, "contido": 2}


def families(scenario: raid.Scenario) -> tuple[tuple[str, ...], ...]:
    """Perfis agrupados pelo que o jogador vê no draft: o nome e as táticas."""
    groups = {}
    for profile in scenario.profiles:
        groups.setdefault((profile.name, profile.tactics), []).append(profile.id)
    return tuple(tuple(ids) for ids in groups.values())


# --------------------------------------------------------------------------
# Jogar sem saber o perfil
# --------------------------------------------------------------------------

def _seen(state: raid.RaidState) -> tuple:
    """O que o jogador tem à frente: evidências, alertas, estados visíveis e fim."""
    finding = state.findings[-1:] and raid.finding_text(state.scenario, state.findings[-1])
    alerts = tuple(entry.text for entry in state.log if entry.source == "attacker")
    return finding, alerts, state.visible, state.finished


def _split(states) -> list[tuple[raid.RaidState, ...]]:
    """Separa os estados que o jogador já consegue distinguir."""
    groups = {}
    for state in states:
        groups.setdefault(_seen(state), []).append(state)
    return [tuple(group) for group in groups.values()]


def _key(states) -> tuple:
    return tuple((s.profile, s.turn, s.ap, s.position, s.delayed, frozenset(s.done),
                  s.resolved, s.finished) for s in states)


def _hopeless(state: raid.RaidState) -> bool:
    return (raid.damage(state) > state.scenario.contained_max_damage
            or (state.finished and raid.outcome(state) != "contido"))


def adaptive_wins(scenario: raid.Scenario, draft, profile_ids) -> bool:
    """Há uma estratégia que lê as evidências e contém todos estes perfis?

    A mesma decisão vale para todos os perfis que o jogador ainda não distingue; a
    decisão só pode mudar quando uma evidência, um alerta ou um estado os separa.
    """
    memo = {}

    def solve(states) -> bool:
        if any(_hopeless(state) for state in states):
            return False
        if states[0].finished:
            return True
        key = _key(states)
        if key not in memo:
            memo[key] = False
            memo[key] = any(all(solve(group) for group in _split(after))
                            for after in _choices(states))
        return memo[key]

    return all(solve(group) for group in _split(
        [raid.new_raid(scenario, profile_id, draft) for profile_id in profile_ids]))


def _choices(states):
    first = states[0]
    for action in raid.raid_actions(first.scenario, first.draft):
        if action.id not in first.done and raid.action_status(first, action.id) == "available":
            yield [raid.act(state, action.id) for state in states]
    yield [raid.end_turn(state) for state in states]


# --------------------------------------------------------------------------
# Regras
# --------------------------------------------------------------------------

def _needed(scenario: raid.Scenario, action_id: str) -> list[str]:
    """Ações que têm de vir antes desta, pela ordem em que se fazem."""
    action = next(a for a in scenario.actions if a.id == action_id)
    found = []
    for token in action.requires:
        negated, prefix, ident = raid.split_token(token)
        if prefix == "done" and not negated:
            found += [a for a in (*_needed(scenario, ident), ident) if a not in found]
    return found


def _evidence(scenario: raid.Scenario, draft, profile_id: str, actions, wait: int) -> tuple:
    """Textos lidos por quem espera `wait` turnos e depois faz estas ações."""
    state = raid.new_raid(scenario, profile_id, draft)
    for _turn in range(wait):
        if not state.finished:
            state = raid.end_turn(state)
    for action_id in actions:
        while not state.finished and raid.action_status(state, action_id) == "no_ap":
            state = raid.end_turn(state)
        if state.finished:
            return ()
        state = raid.act(state, action_id)
    return tuple(raid.finding_text(scenario, finding) for finding in state.findings)


def unexplained_fixes(scenario: raid.Scenario) -> tuple[tuple[str, str], ...]:
    """Pares (perfil, correção) em que o que se lê antes não separa o perfil dos outros."""
    found = []
    for draft in raid.drafts(scenario):
        available = {action.id for action in raid.raid_actions(scenario, draft)}
        for profile in scenario.profiles:
            fixes = {raid.split_token(t)[2] for step in profile.steps
                     for t in (*step.blocked_by, *step.delayed_by) if t.startswith("done:")}
            for fix in sorted(fixes & available):
                before = _needed(scenario, fix)
                for wait in range(scenario.turns):
                    mine = _evidence(scenario, draft, profile.id, before, wait)
                    others = [_evidence(scenario, draft, other.id, before, wait)
                              for other in scenario.profiles if other.id != profile.id]
                    if (mine or not before) and mine in others and (profile.id, fix) not in found:
                        found.append((profile.id, fix))
    return tuple(found)


def best_outcome(scenario: raid.Scenario, draft, profile_id: str) -> str:
    if raid.find_plan(scenario, draft, (profile_id,)) is not None:
        return "contido"
    if raid.find_plan(scenario, draft, (profile_id,), target=raid.NOT_COMPROMISED) is not None:
        return "contido_com_perdas"
    return "comprometido"


def useless_controls(scenario: raid.Scenario) -> tuple[str, ...]:
    """Controlos que nunca melhoram o melhor desfecho de um perfil, com nenhum par."""
    ids = [control.id for control in scenario.controls]
    best = {(frozenset(d), p.id): RANK[best_outcome(scenario, d, p.id)]
            for d in raid.drafts(scenario) for p in scenario.profiles}

    def helps(control: str) -> bool:
        return any(best[frozenset((control, partner)), p.id] > best[frozenset((other, partner)), p.id]
                   for partner in ids for other in ids
                   if len({control, partner, other}) == 3 for p in scenario.profiles)
    return tuple(control for control in ids if not helps(control))


def late_clocks(scenario: raid.Scenario) -> tuple[tuple[str, str], ...]:
    """Pares (ação, hora) de evidências com horas posteriores ao início do raid."""
    return tuple((action.id, match.group()) for action in scenario.actions
                 for variant in action.variants
                 for match in CLOCK.finditer(variant.evidence)
                 if int(match.group(1)) >= START_HOUR)


def evidence_problems(scenario: raid.Scenario) -> tuple[str, ...]:
    all_drafts = raid.drafts(scenario)
    everyone = tuple(profile.id for profile in scenario.profiles)
    problems = []
    groups = [everyone] + [f for f in families(scenario) if 1 < len(f) < len(everyone)]
    for group in groups:
        fixed = [d for d in all_drafts
                 if raid.find_plan(scenario, d, group, target=raid.NOT_COMPROMISED) is not None]
        if fixed:
            problems.append(f"EQ9: há uma sequência fixa que evita o desfecho comprometido contra "
                            f"{', '.join(group)} com os drafts {_names(fixed)}.")
    for profile_id, fix in unexplained_fixes(scenario):
        problems.append(f"EQ10: a correção {fix} resulta contra {profile_id}, mas o que se lê "
                        "antes dela não distingue este perfil dos outros.")
    for family in families(scenario):
        wins = [d for d in all_drafts if adaptive_wins(scenario, d, family)]
        if not 2 <= len(wins) < len(all_drafts):
            problems.append(f"EQ11: quem lê as evidências contém {', '.join(family)} com "
                            f"{len(wins)} de {len(all_drafts)} drafts; devia ser com pelo menos 2 "
                            "e não com todos.")
    for control in useless_controls(scenario):
        problems.append(f"EQ12: o controlo {control} nunca muda o melhor desfecho.")
    for action_id, clock in late_clocks(scenario):
        problems.append(f"EQ13: a evidência de {action_id} mostra {clock}, depois do início do raid.")
    return tuple(problems)


def _names(items) -> str:
    return ", ".join("+".join(draft) for draft in items)
