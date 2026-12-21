"""Motor do raid jogável (especificação da fase 2, V8.2 e V8.3).

Uma simulação por turnos: o jogador age sobre a rede de um cliente e um atacante
com um plano escondido e determinístico tenta um passo no fim de cada turno.
Este módulo não importa nada do jogo, não faz I/O, não usa sorte nem o relógio.
Todas as funções são puras: devolvem estados novos e nunca alteram os que recebem.
"""

import dataclasses
import itertools
from dataclasses import dataclass

ID_PATTERN = r"[a-z][a-z0-9_]{0,19}"       # ids de cenário, equipamento, controlo, ação, perfil e passo
ACTION_KINDS = ("investigate", "contain")
DEVICE_STATES = ("clean", "compromised", "isolated")                        # estado verdadeiro
VISIBLE_STATES = ("unknown", "clean", "suspect", "compromised", "isolated")  # o que o jogador vê
MARK_STATES = ("clean", "suspect", "compromised")                           # o que uma evidência pode marcar
OUTCOMES = ("contido", "contido_com_perdas", "comprometido")
MOVES = ("advanced", "delayed", "blocked")
NOT_COMPROMISED = "nao_comprometido"       # alvo extra de find_plan: qualquer desfecho menos "comprometido"
DRAFT_SIZE = 2
ACTION_KEYS = "123456789abc"               # uma tecla por posição da lista de ações do raid

TOKEN_PREFIXES = ("control", "done", "step", "profile")


# --------------------------------------------------------------------------
# Dados (V8.2)
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Device:
    id: str
    name: str


@dataclass(frozen=True)
class Control:
    id: str
    name: str
    text: str


@dataclass(frozen=True)
class Variant:
    when: tuple[str, ...]
    evidence: str
    intel: str
    marks: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Action:
    id: str
    kind: str
    label: str
    device: str
    cost: int
    requires: tuple[str, ...] = ()
    variants: tuple[Variant, ...] = ()   # só investigate
    result: str = ""                     # só contain: o que o jogador vê acontecer
    isolates: tuple[str, ...] = ()       # só contain: ids de equipamentos
    resolves: tuple[str, ...] = ()       # só contain: ids de passos cuja dívida salda
    damage: int = 0                      # só contain: custo colateral
    loss: str = ""                       # só contain: o que se perdeu com a contenção


@dataclass(frozen=True)
class Step:
    id: str
    text: str
    weakness: str
    device: str = ""                     # equipamento onde o passo acontece ("" se nenhum)
    damage: int = 0
    loss: str = ""
    debt: str = ""
    compromises: tuple[str, ...] = ()
    blocked_by: tuple[str, ...] = ()
    delayed_by: tuple[str, ...] = ()
    alert: str = ""
    blocked_alert: str = ""
    alert_if: tuple[str, ...] = ()


@dataclass(frozen=True)
class Profile:
    id: str
    name: str
    tactics: tuple[str, ...]
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    briefing: str
    turns: int
    action_points: int
    contained_max_damage: int
    devices: tuple[Device, ...]
    controls: tuple[Control, ...]
    actions: tuple[Action, ...]
    profiles: tuple[Profile, ...]


@dataclass(frozen=True)
class Finding:
    turn: int
    action: str
    variant: int          # índice em action.variants


@dataclass(frozen=True)
class LogEntry:
    turn: int
    source: str           # "player" ou "attacker"
    text: str


@dataclass(frozen=True)
class TurnRecord:
    turn: int
    actions: tuple[str, ...]
    move: str
    step: str
    alert: str


@dataclass(frozen=True)
class RaidState:
    scenario: Scenario
    profile: str                          # id do perfil
    draft: tuple[str, ...]                # ids dos controlos, pela ordem de scenario.controls
    turn: int                             # a contar de 1
    ap: int                               # pontos de ação que restam neste turno
    position: int                         # quantos passos do plano já tiveram êxito
    delayed: tuple[str, ...]              # ids dos passos que já foram atrasados uma vez
    done: tuple[str, ...]                 # ids das ações já feitas, pela ordem da primeira vez
    resolved: tuple[str, ...]             # ids dos passos cuja dívida foi saldada
    turn_actions: tuple[str, ...]         # ações feitas neste turno, com repetições
    visible: tuple[tuple[str, str], ...]  # (id do equipamento, estado visível)
    findings: tuple[Finding, ...]
    log: tuple[LogEntry, ...]
    history: tuple[TurnRecord, ...]       # um registo por turno terminado
    finished: bool                        # o raid acabou (no último turno ou mais cedo)


@dataclass(frozen=True)
class TimelineRow:
    turn: int
    move: str
    step_text: str
    seen: tuple[str, ...]


@dataclass(frozen=True)
class Summary:
    outcome: str
    damage: int
    losses: tuple[str, ...]
    debt: tuple[str, ...]
    best_play: tuple[str, str, str]       # (tipo, id, motivo)
    weakness: tuple[str, str]             # (tipo, id)
    timeline: tuple[TimelineRow, ...]


# --------------------------------------------------------------------------
# Tokens
# --------------------------------------------------------------------------

def split_token(token: str) -> tuple[bool, str, str]:
    """Parte um token em (negado, prefixo, id). ValueError se o prefixo for desconhecido."""
    negated = token.startswith("!")
    body = token[1:] if negated else token
    prefix, sep, ident = body.partition(":")
    if not sep or prefix not in TOKEN_PREFIXES:
        raise ValueError(f"token desconhecido: '{token}'")
    return negated, prefix, ident


def _token_value(token, draft, done, profile_id, steps, position) -> bool:
    """Valor de um token num estado descrito pelas suas partes."""
    negated, prefix, ident = split_token(token)
    if prefix == "control":
        value = ident in draft
    elif prefix == "done":
        value = ident in done
    elif prefix == "step":
        value = any(step.id == ident for step in steps[:position])
    else:
        value = ident == profile_id
    return value != negated


def _profile(scenario: Scenario, profile_id: str) -> Profile:
    for profile in scenario.profiles:
        if profile.id == profile_id:
            return profile
    raise ValueError(f"perfil desconhecido: '{profile_id}'")


def _action(scenario: Scenario, action_id: str) -> Action:
    for action in scenario.actions:
        if action.id == action_id:
            return action
    raise ValueError(f"ação desconhecida: '{action_id}'")


def _steps(state: RaidState) -> tuple[Step, ...]:
    return _profile(state.scenario, state.profile).steps


def holds(state: RaidState, token: str) -> bool:
    return _token_value(token, state.draft, state.done, state.profile, _steps(state),
                        state.position)


def _all_hold(state: RaidState, tokens) -> bool:
    return all(holds(state, token) for token in tokens)


def _any_holds(state: RaidState, tokens) -> bool:
    return any(holds(state, token) for token in tokens)


# --------------------------------------------------------------------------
# Perfis, drafts, início e ações
# --------------------------------------------------------------------------

def profile_for_round(scenario: Scenario, round_index: int) -> Profile:
    return scenario.profiles[round_index % len(scenario.profiles)]


def drafts(scenario: Scenario) -> tuple[tuple[str, ...], ...]:
    ids = [control.id for control in scenario.controls]
    return tuple(itertools.combinations(ids, DRAFT_SIZE))


def _sorted_draft(scenario: Scenario, draft) -> tuple[str, ...]:
    chosen = tuple(draft)
    ids = [control.id for control in scenario.controls]
    if len(chosen) != DRAFT_SIZE or len(set(chosen)) != DRAFT_SIZE:
        raise ValueError(f"o draft tem de ter {DRAFT_SIZE} controlos diferentes")
    for control_id in chosen:
        if control_id not in ids:
            raise ValueError(f"controlo desconhecido: '{control_id}'")
    return tuple(control_id for control_id in ids if control_id in chosen)


def new_raid(scenario: Scenario, profile_id: str, draft) -> RaidState:
    _profile(scenario, profile_id)
    return RaidState(
        scenario=scenario,
        profile=profile_id,
        draft=_sorted_draft(scenario, draft),
        turn=1,
        ap=scenario.action_points,
        position=0,
        delayed=(),
        done=(),
        resolved=(),
        turn_actions=(),
        visible=tuple((device.id, "unknown") for device in scenario.devices),
        findings=(),
        log=(),
        history=(),
        finished=False,
    )


def _control_tokens_hold(action: Action, draft) -> bool:
    for token in action.requires:
        negated, prefix, ident = split_token(token)
        if prefix == "control" and (ident in draft) == negated:
            return False
    return True


def raid_actions(scenario: Scenario, draft) -> tuple[Action, ...]:
    chosen = tuple(draft)
    return tuple(action for action in scenario.actions if _control_tokens_hold(action, chosen))


def _status(action: Action, done, ap: int) -> str:
    """Estado de uma ação que já se sabe estar na lista do raid."""
    if action.kind == "contain" and action.id in done:
        return "used"
    for token in action.requires:
        negated, prefix, ident = split_token(token)
        if prefix == "done" and (ident in done) == negated:
            return "locked"
    if action.cost > ap:
        return "no_ap"
    return "available"


def action_status(state: RaidState, action_id: str) -> str:
    for action in raid_actions(state.scenario, state.draft):
        if action.id == action_id:
            return _status(action, state.done, state.ap)
    raise ValueError(f"a ação '{action_id}' não existe neste raid")


# --------------------------------------------------------------------------
# Turno do jogador
# --------------------------------------------------------------------------

def _set_visible(visible, device_id: str, value: str, keep=("isolated",)):
    return tuple((key, value if key == device_id and old not in keep else old)
                 for key, old in visible)


def _chosen_variant(state: RaidState, action: Action) -> int:
    for index, variant in enumerate(action.variants):
        if _all_hold(state, variant.when):
            return index
    raise ValueError(f"a ação '{action.id}' não tem nenhuma variante que se aplique")


def _investigate(before: RaidState, state: RaidState, action: Action) -> RaidState:
    index = _chosen_variant(before, action)
    visible = state.visible
    for device_id, mark in action.variants[index].marks:
        visible = _set_visible(visible, device_id, mark)
    return dataclasses.replace(
        state,
        findings=state.findings + (Finding(state.turn, action.id, index),),
        visible=visible,
        log=state.log + (LogEntry(state.turn, "player", action.label),),
    )


def _contain(state: RaidState, action: Action) -> RaidState:
    visible = state.visible
    for device_id in action.isolates:
        visible = _set_visible(visible, device_id, "isolated", keep=())
    succeeded = {step.id for step in _steps(state)[:state.position]}
    resolved = state.resolved
    for step_id in action.resolves:
        if step_id in succeeded and step_id not in resolved:
            resolved += (step_id,)
    return dataclasses.replace(
        state,
        visible=visible,
        resolved=resolved,
        log=state.log + (LogEntry(state.turn, "player", f"{action.label}: {action.result}"),),
    )


def act(state: RaidState, action_id: str) -> RaidState:
    if state.finished:
        raise ValueError("o raid já terminou")
    status = action_status(state, action_id)
    if status != "available":
        raise ValueError(f"a ação '{action_id}' não está disponível ({status})")
    action = _action(state.scenario, action_id)
    after = dataclasses.replace(state, ap=state.ap - action.cost,
                                turn_actions=state.turn_actions + (action_id,))
    if action.kind == "investigate":
        after = _investigate(state, after, action)
    else:
        after = _contain(after, action)
    if action_id not in after.done:
        after = dataclasses.replace(after, done=after.done + (action_id,))
    return after


# --------------------------------------------------------------------------
# Turno do atacante
# --------------------------------------------------------------------------

def _attacker_move(step: Step, delayed, applies) -> str:
    """Jogada do atacante sobre o passo atual; `applies(tokens)` avalia uma lista."""
    if applies(step.blocked_by):
        return "blocked"
    if step.id not in delayed and applies(step.delayed_by):
        return "delayed"
    return "advanced"


def end_turn(state: RaidState) -> RaidState:
    if state.finished:
        raise ValueError("o raid já terminou")
    steps = _steps(state)
    step = steps[state.position]   # o raid acaba quando o plano se completa
    move = _attacker_move(step, state.delayed, lambda tokens: _any_holds(state, tokens))
    after = state
    if move == "delayed":
        after = dataclasses.replace(after, delayed=after.delayed + (step.id,))
    elif move == "advanced":
        after = dataclasses.replace(after, position=after.position + 1)
    candidate = {"advanced": step.alert, "delayed": step.blocked_alert}.get(move, "")
    shown = ""
    if candidate and (not step.alert_if or _any_holds(after, step.alert_if)):
        shown = candidate
        after = dataclasses.replace(
            after, log=after.log + (LogEntry(state.turn, "attacker", shown),))
        if move == "advanced" and step.device:
            after = dataclasses.replace(after, visible=_set_visible(
                after.visible, step.device, "suspect",
                keep=("suspect", "compromised", "isolated")))
    record = TurnRecord(state.turn, state.turn_actions, move, step.id, shown)
    after = dataclasses.replace(after, history=after.history + (record,))
    if _raid_ends(state.turn, state.scenario.turns, after.position, len(steps), move,
                  bool(debt(after))):
        return dataclasses.replace(after, finished=True, ap=0)
    return dataclasses.replace(after, turn=state.turn + 1, ap=state.scenario.action_points,
                               turn_actions=())


def _raid_ends(turn: int, turns: int, position: int, step_count: int, move: str,
               has_debt: bool) -> bool:
    """Ponto 5 de end_turn: último turno, objetivo atingido, ou travado sem dívida."""
    return (turn == turns or position == step_count
            or (move == "blocked" and not has_debt))


# --------------------------------------------------------------------------
# Leituras do estado
# --------------------------------------------------------------------------

def visible_states(state: RaidState) -> dict[str, str]:
    return dict(state.visible)


def _done_actions(state: RaidState) -> list[Action]:
    return [_action(state.scenario, action_id) for action_id in state.done]


def _done_contains(state: RaidState) -> list[Action]:
    return [action for action in _done_actions(state) if action.kind == "contain"]


def _succeeded(state: RaidState) -> tuple[Step, ...]:
    return _steps(state)[:state.position]


def device_states(state: RaidState) -> dict[str, str]:
    isolated = {device for action in _done_actions(state) for device in action.isolates}
    compromised = {device for step in _succeeded(state) for device in step.compromises}
    result = {}
    for device in state.scenario.devices:
        if device.id in isolated:
            result[device.id] = "isolated"
        elif device.id in compromised:
            result[device.id] = "compromised"
        else:
            result[device.id] = "clean"
    return result


def finding_text(scenario: Scenario, finding: Finding) -> tuple[str, str, str]:
    action = _action(scenario, finding.action)
    variant = action.variants[finding.variant]
    return action.label, variant.evidence, variant.intel


def damage(state: RaidState) -> int:
    return (sum(step.damage for step in _succeeded(state))
            + sum(action.damage for action in _done_contains(state)))


def losses(state: RaidState) -> tuple[str, ...]:
    texts = [step.loss for step in _succeeded(state)]
    texts += [action.loss for action in _done_contains(state)]
    return tuple(text for text in texts if text)


def debt(state: RaidState) -> tuple[str, ...]:
    return tuple(step.debt for step in _succeeded(state)
                 if step.debt and step.id not in state.resolved)


def _require_finished(state: RaidState) -> None:
    if not state.finished:
        raise ValueError("o raid ainda não terminou")


def _outcome_of(position: int, steps, total_damage: int, has_debt: bool,
                max_damage: int) -> str:
    if position == len(steps):
        return "comprometido"
    if total_damage <= max_damage and not has_debt:
        return "contido"
    return "contido_com_perdas"


def outcome(state: RaidState) -> str:
    _require_finished(state)
    return _outcome_of(state.position, _steps(state), damage(state), bool(debt(state)),
                       state.scenario.contained_max_damage)


# --------------------------------------------------------------------------
# Resumo
# --------------------------------------------------------------------------

def _timeline(state: RaidState) -> tuple[TimelineRow, ...]:
    steps = {step.id: step for step in _steps(state)}
    labels = {action.id: action.label for action in state.scenario.actions}
    rows = []
    for record in state.history:
        step_text = steps[record.step].text
        seen = tuple(labels[action_id] for action_id in record.actions)
        if record.alert:
            seen += (record.alert,)
        rows.append(TimelineRow(record.turn, record.move, step_text, seen))
    return tuple(rows)


def _first_turns(state: RaidState) -> dict[str, int]:
    """Turno em que cada ação foi feita pela primeira vez."""
    first = {}
    for record in state.history:
        for action_id in record.actions:
            first.setdefault(action_id, record.turn)
    return first


def _token_at(state: RaidState, tokens, turn: int, first_turns) -> tuple[str, str] | None:
    """Primeiro token da lista verdadeiro na altura do turno, como (tipo, id)."""
    for token in tokens:
        _negated, prefix, ident = split_token(token)
        if prefix == "control" and ident in state.draft:
            return "control", ident
        if prefix == "done" and first_turns.get(ident, turn + 1) <= turn:
            return "action", ident
    return None


def _best_play(state: RaidState) -> tuple[str, str, str]:
    steps = {step.id: step for step in _steps(state)}
    first_turns = _first_turns(state)
    for move, field in (("blocked", "blocked_by"), ("delayed", "delayed_by")):
        record = next((r for r in state.history if r.move == move), None)
        if record is not None:
            found = _token_at(state, getattr(steps[record.step], field), record.turn,
                              first_turns)
            if found is not None:
                return found[0], found[1], move
    if state.resolved:
        for action in _done_actions(state):
            if any(step_id in state.resolved for step_id in action.resolves):
                return "action", action.id, "resolved"
    return "none", "", "none"


def _weakness(state: RaidState) -> tuple[str, str]:
    worst = None
    for step in _succeeded(state):
        if worst is None or step.damage >= worst.damage:
            worst = step
    if worst is not None:
        return "step", worst.id
    worst_action = None
    for action in _done_contains(state):
        if action.damage > 0 and (worst_action is None or action.damage > worst_action.damage):
            worst_action = action
    if worst_action is not None:
        return "action", worst_action.id
    return "none", ""


def summary(state: RaidState) -> Summary:
    _require_finished(state)
    return Summary(
        outcome=outcome(state),
        damage=damage(state),
        losses=losses(state),
        debt=debt(state),
        best_play=_best_play(state),
        weakness=_weakness(state),
        timeline=_timeline(state),
    )


# --------------------------------------------------------------------------
# Planos
# --------------------------------------------------------------------------

def play(scenario: Scenario, profile_id: str, draft, plan) -> RaidState:
    turns = list(plan)
    if len(turns) > scenario.turns:
        raise ValueError(f"o plano tem {len(turns)} turnos e o cenário só tem {scenario.turns}")
    state = new_raid(scenario, profile_id, draft)
    turns += [()] * (scenario.turns - len(turns))
    for actions in turns:
        if state.finished:
            break      # os turnos depois do fim são ignorados, sem validar
        for action_id in actions:
            state = act(state, action_id)
        state = end_turn(state)
    return state


def naive_plan(scenario: Scenario, draft, contain_only: bool = False):
    """Plano de quem carrega nas teclas por ordem; só depende de done e dos pontos de ação."""
    choices = [action for action in raid_actions(scenario, draft)
               if not contain_only or action.kind == "contain"]
    done = ()
    plan = []
    for _turn in range(scenario.turns):
        ap = scenario.action_points
        chosen = []
        while True:
            action = next((a for a in choices if a.id not in done
                           and _status(a, done, ap) == "available"), None)
            if action is None:
                break
            ap -= action.cost
            done += (action.id,)
            chosen.append(action.id)
        plan.append(tuple(chosen))
    return tuple(plan)


def _done_token_ids(scenario: Scenario) -> set[str]:
    """Ids de ações que aparecem num token `done:` em qualquer lista do cenário."""
    lists = []
    for action in scenario.actions:
        lists.append(action.requires)
        lists += [variant.when for variant in action.variants]
    for profile in scenario.profiles:
        for step in profile.steps:
            lists += [step.blocked_by, step.delayed_by, step.alert_if]
    found = set()
    for tokens in lists:
        for token in tokens:
            _negated, prefix, ident = split_token(token)
            if prefix == "done":
                found.add(ident)
    return found


def _any_masks(tokens, draft, profile: Profile, position: int, bits) -> tuple[bool, int, int]:
    """Compila uma lista "aplica-se se algum token for verdadeiro" para o passo na posição dada.

    Devolve (constante, done_sim, done_não): a lista aplica-se se a parte constante
    for verdadeira, se alguma ação de done_sim estiver feita ou se alguma de done_não
    não estiver. Os tokens control:, step: e profile: são constantes, porque o draft
    não muda e a posição é a do passo que está a ser avaliado.
    """
    constant, positive, negative = False, 0, 0
    for token in tokens:
        negated, prefix, ident = split_token(token)
        if prefix == "done":
            bit = bits.get(ident, 0)
            if negated:
                negative |= bit
                constant = constant or not bit     # uma ação que não existe nunca é feita
            else:
                positive |= bit
        else:
            constant = constant or _token_value(token, draft, (), profile.id, profile.steps,
                                                position)
    return constant, positive, negative


def _applies(masks, done: int) -> bool:
    constant, positive, negative = masks
    return constant or bool(done & positive) or bool(negative & ~done)


def _matches(result: str, target: str) -> bool:
    if target == NOT_COMPROMISED:
        return result != "comprometido"
    return result == target


class _Search:
    """Procura exaustiva e memorizada de um plano que dê `target` a vários perfis.

    Um nó é (turno, PA que restam, ações feitas como máscara de bits, perfis). Um perfil
    cujo raid ainda decorre é (posição, se o passo atual já foi atrasado, passos com
    dívida por saldar como máscara de bits); um perfil cujo raid já acabou é só o texto
    do desfecho, que nada do que se faça depois muda. Repetir ações e fazer ações
    `investigate` que nenhum token `done:` refere não muda o desfecho, por isso ficam
    de fora. Os ramos que já não podem chegar ao desfecho pedido são cortados: um perfil
    terminado com outro desfecho; um perfil que chega de certeza ao objetivo; e, só para
    "contido", o dano que só sobe e uma dívida sem contenção que a salde por fazer.
    """

    def __init__(self, scenario: Scenario, draft, profile_ids, target: str, kinds):
        self.scenario = scenario
        self.target = target
        draft = _sorted_draft(scenario, draft)
        self.profiles = [_profile(scenario, profile_id) for profile_id in profile_ids]
        relevant = _done_token_ids(scenario)
        bits = {action.id: 1 << index for index, action in enumerate(scenario.actions)}
        self.candidates = [action for action in raid_actions(scenario, draft)
                           if action.kind in kinds
                           and (action.kind == "contain" or action.id in relevant)]
        self.bit = [bits[action.id] for action in self.candidates]
        self.all_bits = sum(self.bit)
        self.damage_of = [action.damage for action in self.candidates]
        self.requires = [self._requires(action, bits) for action in self.candidates]
        self.blocked, self.delayed, self.resolves, self.resolvers = [], [], [], []
        self.step_damage, self.debt_bit = [], []
        for profile in self.profiles:
            steps = profile.steps
            self.blocked.append([_any_masks(s.blocked_by, draft, profile, i, bits)
                                 for i, s in enumerate(steps)])
            self.delayed.append([_any_masks(s.delayed_by, draft, profile, i, bits)
                                 for i, s in enumerate(steps)])
            self.step_damage.append([sum(s.damage for s in steps[:i])
                                     for i in range(len(steps) + 1)])
            self.debt_bit.append([1 << i if s.debt else 0 for i, s in enumerate(steps)])
            index = {s.id: i for i, s in enumerate(steps)}
            self.resolves.append([sum(1 << index[s] for s in action.resolves if s in index)
                                  for action in self.candidates])
            self.resolvers.append([
                sum(bit for bit, action in zip(self.bit, self.candidates) if s.id in action.resolves)
                for s in steps])
        self.failed = set()

    @staticmethod
    def _requires(action: Action, bits) -> tuple[int, int, bool]:
        """(ações que têm de estar feitas, ações que não podem estar feitas, impossível)."""
        need, forbid, impossible = 0, 0, False
        for token in action.requires:
            negated, prefix, ident = split_token(token)
            if prefix != "done":
                continue
            if ident not in bits:
                impossible = impossible or not negated
            elif negated:
                forbid |= bits[ident]
            else:
                need |= bits[ident]
        return need, forbid, impossible

    def _could_apply(self, masks, reachable: int) -> bool:
        """A lista pode vir a aplicar-se com as ações em `reachable` (feitas ou por fazer)?"""
        constant, positive, negative = masks
        return constant or bool(positive & reachable) or bool(negative)

    def _unstoppable(self, p: int, turn: int, done: int, position: int, delayed: bool) -> bool:
        """O perfil chega de certeza ao fim do plano, faça o jogador o que fizer?

        Nenhum passo que falta pode ser travado (por isso o raid só acaba mais cedo se
        o atacante chegar ao objetivo), e os turnos que faltam chegam para todos esses
        passos, mesmo que cada um seja atrasado uma vez.
        """
        reachable = done | self.all_bits
        steps = len(self.profiles[p].steps)
        delays = 0
        for i in range(position, steps):
            if self._could_apply(self.blocked[p][i], reachable):
                return False
            if not (i == position and delayed) and self._could_apply(self.delayed[p][i],
                                                                     reachable):
                delays += 1
        return self.scenario.turns - turn + 1 >= steps - position + delays

    def _contain_damage(self, done: int) -> int:
        return sum(dmg for bit, dmg in zip(self.bit, self.damage_of) if done & bit)

    def _hopeless(self, turn: int, done: int, profiles) -> bool:
        """Verdadeiro quando o desfecho pedido já não é alcançável a partir daqui."""
        if self.target == "comprometido":
            return False
        damage = self._contain_damage(done)
        for p, state in enumerate(profiles):
            if isinstance(state, str):
                continue    # já terminado: verificado em solve
            position, delayed, pending = state
            if self._unstoppable(p, turn, done, position, delayed):
                return True
            if self.target != "contido":
                continue
            if damage + self.step_damage[p][position] > self.scenario.contained_max_damage:
                return True
            for i, resolvers in enumerate(self.resolvers[p]):
                if pending >> i & 1 and not resolvers & ~done:
                    return True
        return False

    def _attacker(self, turn: int, done: int, profiles):
        """Jogada do atacante em cada perfil que ainda joga; os que acabam ficam com o desfecho."""
        result = []
        for p, state in enumerate(profiles):
            if isinstance(state, str):
                result.append(state)
                continue
            position, delayed, pending = state
            steps = self.profiles[p].steps
            if _applies(self.blocked[p][position], done):
                move = "blocked"
            elif not delayed and _applies(self.delayed[p][position], done):
                move, delayed = "delayed", True
            else:
                move = "advanced"
                pending |= self.debt_bit[p][position]
                position, delayed = position + 1, False
            if _raid_ends(turn, self.scenario.turns, position, len(steps), move, bool(pending)):
                total = self._contain_damage(done) + self.step_damage[p][position]
                result.append(_outcome_of(position, steps, total, bool(pending),
                                          self.scenario.contained_max_damage))
            else:
                result.append((position, delayed, pending))
        return tuple(result)

    def solve(self, turn: int, ap: int, done: int, profiles):
        """Escolhas (id da ação, ou None para terminar o turno) até ao fim, ou None."""
        finished = [state for state in profiles if isinstance(state, str)]
        if any(not _matches(state, self.target) for state in finished):
            return None
        if len(finished) == len(profiles):
            return []
        key = (turn, ap, done, profiles)
        if key in self.failed or self._hopeless(turn, done, profiles):
            return None
        for c, action in enumerate(self.candidates):
            bit = self.bit[c]
            need, forbid, impossible = self.requires[c]
            if (done & bit or action.cost > ap or impossible or need & ~done or forbid & done):
                continue
            after = tuple(state if isinstance(state, str)
                          else (state[0], state[1], state[2] & ~self.resolves[p][c])
                          for p, state in enumerate(profiles))
            rest = self.solve(turn, ap - action.cost, done | bit, after)
            if rest is not None:
                return [action.id] + rest
        rest = self.solve(turn + 1, self.scenario.action_points, done,
                          self._attacker(turn, done, profiles))
        if rest is not None:
            return [None] + rest
        self.failed.add(key)
        return None

    def plan(self):
        start = tuple((0, False, 0) for _profile in self.profiles)
        choices = self.solve(1, self.scenario.action_points, 0, start)
        if choices is None:
            return None
        plan, current = [], []
        for choice in choices:
            if choice is None:
                plan.append(tuple(current))
                current = []
            else:
                current.append(choice)
        plan += [()] * (self.scenario.turns - len(plan))
        return tuple(plan)


def find_plan(scenario: Scenario, draft, profile_ids, target: str = "contido",
              kinds=ACTION_KINDS):
    profile_ids = tuple(profile_ids)
    kinds = tuple(kinds)
    if not profile_ids:
        raise ValueError("é preciso pelo menos um perfil")
    if target not in OUTCOMES and target != NOT_COMPROMISED:
        raise ValueError(f"desfecho desconhecido: '{target}'")
    if not kinds or any(kind not in ACTION_KINDS for kind in kinds):
        raise ValueError(f"tipos de ação inválidos: {kinds}")
    return _Search(scenario, draft, profile_ids, target, kinds).plan()


# --------------------------------------------------------------------------
# Equilíbrio
# --------------------------------------------------------------------------

def _draft_names(items) -> str:
    return ", ".join("+".join(draft) for draft in items)


def balance_problems(scenario: Scenario) -> tuple[str, ...]:
    all_drafts = drafts(scenario)
    profile_ids = tuple(profile.id for profile in scenario.profiles)
    # Cada procura corre uma só vez e serve EQ1, EQ3 e EQ5. Se um perfil não pode
    # ser contido com um draft, nenhum plano contém todos com esse draft, e essa
    # procura conjunta fica por fazer.
    contained = {p: [d for d in all_drafts if find_plan(scenario, d, (p,)) is not None]
                 for p in profile_ids}
    everyone = {d: all(d in contained[p] for p in profile_ids)
                and find_plan(scenario, d, profile_ids) is not None
                for d in all_drafts}

    problems = []
    for p in profile_ids:
        if not contained[p]:
            problems.append(f"EQ1: o perfil {p} não pode ser contido com nenhum draft.")
    for p in profile_ids:
        bad = [d for d in all_drafts if outcome(play(scenario, p, d, ())) != "comprometido"]
        if bad:
            problems.append(f"EQ2: passar todos os turnos não deixa o perfil {p} "
                            f"comprometer a rede com os drafts {_draft_names(bad)}.")
    winners = [d for d in all_drafts if everyone[d]]
    if winners:
        problems.append("EQ3: há um plano que contém todos os perfis com os drafts "
                        f"{_draft_names(winners)}.")
    budget = scenario.turns * scenario.action_points
    roomy = [d for d in all_drafts if budget >= sum(a.cost for a in raid_actions(scenario, d))]
    if roomy:
        problems.append("EQ4: os pontos de ação chegam para fazer todas as ações com os drafts "
                        f"{_draft_names(roomy)}.")
    for p in profile_ids:
        count = len(contained[p])
        if not 2 <= count < len(all_drafts):
            problems.append(f"EQ5: o perfil {p} é contido com {count} de {len(all_drafts)} "
                            "drafts; devia ser com pelo menos 2 e não com todos.")
    for p in profile_ids:
        lucky = [d for d in all_drafts
                 if any(outcome(play(scenario, p, d, naive_plan(scenario, d, only))) == "contido"
                        for only in (False, True))]
        if lucky:
            problems.append(f"EQ6: carregar nas teclas por ordem contém o perfil {p} "
                            f"com os drafts {_draft_names(lucky)}.")
    for p, q in itertools.combinations(scenario.profiles, 2):
        if p.name != q.name or p.tactics != q.tactics:
            continue
        # Se um dos dois não pode ser contido com o draft, o par também não pode.
        both = [d for d in all_drafts if d in contained[p.id] and d in contained[q.id]
                and find_plan(scenario, d, (p.id, q.id)) is not None]
        if both:
            problems.append(f"EQ7: os perfis {p.id} e {q.id} parecem iguais no draft e há um "
                            f"plano que contém os dois com os drafts {_draft_names(both)}.")
    blind = [d for d in all_drafts
             if find_plan(scenario, d, profile_ids, target=NOT_COMPROMISED,
                          kinds=("contain",)) is not None]
    if blind:
        problems.append("EQ8: há uma sequência só de contenções, sem investigar nada, que evita "
                        "o desfecho comprometido contra todos os perfis com os drafts "
                        f"{_draft_names(blind)}.")
    return tuple(problems)
