"""Lê e valida os cenários de raid (especificação da fase 2, V8.1 e V8.4).

Um ficheiro TOML por cenário, em `conteudo/raids/`. Só faz a validação de
estrutura; as regras de equilíbrio (`raid.balance_problems`) ficam para o
`--validar` e para os testes, para o arranque do jogo continuar rápido.
"""

import re
import tomllib
from pathlib import Path

from . import raid
from .content import ContentError, word_count

RAIDS_DIR = "raids"

ALLOWED_GLYPHS = "┌─┐│└┘╭╮╰╯█▓▒░▀▄▌▐▶▼●◉○◆◇▲×·★☆"
FORBIDDEN_WORDS = ("certo", "certa", "errado", "errada", "correto", "correta", "incorreto",
                   "incorreta", "pontuação")

BRIEFING_MAX_WORDS = 45
INTEL_MAX_WORDS = 45
LABEL_MAX_CHARS = 30
DEVICE_NAME_MAX_CHARS = 10
EVIDENCE_MAX_LINES = 6
EVIDENCE_MAX_COLUMNS = 56

# Outros limites do formato (V8.4).
TITLE_MAX_CHARS = 40
CONTROL_NAME_MAX_CHARS = 24
CONTROL_TEXT_MAX_WORDS = 12
RESULT_MAX_WORDS = 20
LOSS_MAX_WORDS = 12
PROFILE_NAME_MAX_CHARS = 30
TACTIC_MAX_WORDS = 12
STEP_TEXT_MAX_WORDS = 20
WEAKNESS_MAX_WORDS = 25
DEBT_MAX_WORDS = 12
ALERT_MAX_WORDS = 20

TURNS = (3, 8)
ACTION_POINTS = (2, 4)
CONTAINED_MAX_DAMAGE = (0, 5)
COST = (1, 3)
DAMAGE = (0, 3)
DEVICES = (4, 6)
CONTROLS = (5, 6)
ACTIONS = (4, 20)
PROFILES = (2, 4)
TACTICS = (2, 3)
VARIANTS = (1, 6)

TOP_KEYS = {"id", "title", "briefing", "turns", "action_points", "contained_max_damage",
            "devices", "controls", "actions", "profiles"}
DEVICE_KEYS = {"id", "name"}
CONTROL_KEYS = {"id", "name", "text"}
ACTION_KEYS = {"id", "kind", "label", "device", "cost", "requires"}
INVESTIGATE_KEYS = {"intel", "variants"}
CONTAIN_KEYS = {"result", "isolates", "resolves", "damage", "loss"}
VARIANT_KEYS = {"when", "evidence", "intel", "marks"}
PROFILE_KEYS = {"id", "name", "tactics", "steps"}
STEP_KEYS = {"id", "text", "weakness", "device", "damage", "loss", "debt", "compromises",
             "blocked_by", "delayed_by", "alert", "blocked_alert", "alert_if"}

ID = re.compile(raid.ID_PATTERN)
TOKEN = re.compile(r"(!?)(control|done|step|profile):(.*)")

# Prefixos permitidos em cada lista de tokens e se aceitam negação (regra 4).
REQUIRES_PREFIXES = ("control", "done")
WHEN_PREFIXES = ("control", "done", "step", "profile")
ATTACKER_PREFIXES = ("control", "done")


# --------------------------------------------------------------------------
# Campos simples
# --------------------------------------------------------------------------

def _check_keys(data: dict, allowed, where: str) -> None:
    for key in data:
        if key not in allowed:
            raise ContentError(f"{where}: campo desconhecido '{key}'")


def _require(data: dict, key: str, kind: type, where: str):
    if key not in data:
        raise ContentError(f"{where}: falta o campo '{key}'")
    value = data[key]
    # bool é subclasse de int: um 'true' não pode passar por número.
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ContentError(f"{where}: o campo '{key}' tem de ser do tipo {kind.__name__}")
    return value


def _check_chars(text: str, key: str, where: str, multiline: bool = False) -> None:
    """Caracteres e palavras proibidas de V8.1 (regra 9)."""
    for char in text:
        if char == "\n" and multiline:
            continue
        if char == "\n":
            raise ContentError(f"{where}: o campo '{key}' tem de ter uma só linha")
        if not (" " <= char <= "~" or char.isalpha() or char in ALLOWED_GLYPHS):
            raise ContentError(f"{where}: o campo '{key}' tem um carácter não permitido: {char!r}")
    for word in re.findall(r"[^\W\d_]+", text.lower()):
        if word in FORBIDDEN_WORDS:
            raise ContentError(f"{where}: o campo '{key}' usa a palavra proibida '{word}'")


def _text(data: dict, key: str, where: str, max_words: int = 0, max_chars: int = 0) -> str:
    """Texto obrigatório, não vazio, de uma só linha, com os limites dados."""
    value = _require(data, key, str, where)
    if not value.strip():
        raise ContentError(f"{where}: o campo '{key}' não pode estar vazio")
    _check_text(value, key, where, max_words, max_chars)
    return value


def _check_text(value: str, key: str, where: str, max_words: int = 0, max_chars: int = 0) -> None:
    _check_chars(value, key, where)
    if max_words and word_count(value) > max_words:
        raise ContentError(
            f"{where}: o campo '{key}' tem {word_count(value)} palavras e o máximo é {max_words}")
    if max_chars and len(value) > max_chars:
        raise ContentError(
            f"{where}: o campo '{key}' tem {len(value)} caracteres e o máximo é {max_chars}")


def _optional_text(data: dict, key: str, where: str, max_words: int) -> str:
    if key not in data:
        return ""
    value = _require(data, key, str, where)
    if value:
        _check_text(value, key, where, max_words)
    return value


def _int(data: dict, key: str, where: str, limits, default=None) -> int:
    if key not in data and default is not None:
        return default
    value = _require(data, key, int, where)
    low, high = limits
    if not low <= value <= high:
        raise ContentError(f"{where}: o campo '{key}' tem de estar entre {low} e {high}")
    return value


def _id(data: dict, where: str) -> str:
    value = _require(data, "id", str, where)
    if not ID.fullmatch(value):
        raise ContentError(
            f"{where}: o campo 'id' tem de ter a forma {raid.ID_PATTERN}: '{value}'")
    return value


def _str_list(data: dict, key: str, where: str) -> tuple[str, ...]:
    """Lista opcional de textos."""
    if key not in data:
        return ()
    value = _require(data, key, list, where)
    if not all(isinstance(item, str) for item in value):
        raise ContentError(f"{where}: o campo '{key}' tem de ser uma lista de textos")
    return tuple(value)


def _tables(data: dict, key: str, where: str, limits, extra: str = "") -> list[dict]:
    value = _require(data, key, list, where)
    if not all(isinstance(item, dict) for item in value):
        raise ContentError(f"{where}: o campo '{key}' tem de ser uma lista de tabelas")
    low, high = limits
    if not low <= len(value) <= high:
        raise ContentError(
            f"{where}: '{key}' tem {len(value)} tabelas e tem de ter entre {low} e {high}{extra}")
    return value


def _unique(items, table: str, where: str) -> None:
    seen = set()
    for item in items:
        if item.id in seen:
            raise ContentError(f"{where}: 'id' repetido em '{table}': '{item.id}'")
        seen.add(item.id)


def _loss(data: dict, damage: int, where: str) -> str:
    if damage > 0:
        return _text(data, "loss", where, max_words=LOSS_MAX_WORDS)
    if "loss" in data:
        raise ContentError(f"{where}: o campo 'loss' só é permitido quando 'damage' é maior que 0")
    return ""


# --------------------------------------------------------------------------
# Tabelas
# --------------------------------------------------------------------------

def _parse_device(data: dict, where: str) -> raid.Device:
    _check_keys(data, DEVICE_KEYS, where)
    return raid.Device(id=_id(data, where),
                       name=_text(data, "name", where, max_chars=DEVICE_NAME_MAX_CHARS))


def _parse_control(data: dict, where: str) -> raid.Control:
    _check_keys(data, CONTROL_KEYS, where)
    return raid.Control(
        id=_id(data, where),
        name=_text(data, "name", where, max_chars=CONTROL_NAME_MAX_CHARS),
        text=_text(data, "text", where, max_words=CONTROL_TEXT_MAX_WORDS),
    )


def _parse_evidence(data: dict, where: str) -> str:
    value = _require(data, "evidence", str, where)
    if not value.strip():
        raise ContentError(f"{where}: o campo 'evidence' não pode estar vazio")
    value = value.rstrip("\n")   # o fecho de um texto """ em várias linhas
    if "\t" in value:
        raise ContentError(f"{where}: o campo 'evidence' não pode ter tabulações")
    _check_chars(value, "evidence", where, multiline=True)
    lines = value.split("\n")
    if len(lines) > EVIDENCE_MAX_LINES:
        raise ContentError(
            f"{where}: 'evidence' tem {len(lines)} linhas e o máximo é {EVIDENCE_MAX_LINES}")
    for line in lines:
        if not 1 <= len(line) <= EVIDENCE_MAX_COLUMNS:
            raise ContentError(
                f"{where}: cada linha de 'evidence' tem de ter entre 1 e "
                f"{EVIDENCE_MAX_COLUMNS} caracteres")
    return value


def _parse_marks(data: dict, where: str) -> tuple[tuple[str, str], ...]:
    if "marks" not in data:
        return ()
    value = _require(data, "marks", dict, where)
    for device_id, mark in value.items():
        if mark not in raid.MARK_STATES:
            raise ContentError(
                f"{where}: em 'marks', '{device_id}' tem de ser um de {', '.join(raid.MARK_STATES)}")
    return tuple(value.items())


def _parse_variant(data: dict, where: str, last: bool, default_intel: str) -> raid.Variant:
    _check_keys(data, VARIANT_KEYS, where)
    if last:
        if "when" in data:
            raise ContentError(f"{where}: o campo 'when' não é permitido na última variante")
        when = ()
    else:
        when = _str_list(data, "when", where) if "when" in data else None
        if not when:
            raise ContentError(f"{where}: o campo 'when' é obrigatório e não pode estar vazio "
                               "em todas as variantes menos na última")
    evidence = _parse_evidence(data, where)
    if "intel" in data:
        intel = _text(data, "intel", where, max_words=INTEL_MAX_WORDS)
    elif default_intel:
        intel = default_intel
    else:
        raise ContentError(f"{where}: falta o campo 'intel' (na variante ou na ação)")
    return raid.Variant(when=when, evidence=evidence, intel=intel, marks=_parse_marks(data, where))


def _parse_action(data: dict, where: str) -> raid.Action:
    kind = _require(data, "kind", str, where)
    if kind not in raid.ACTION_KINDS:
        raise ContentError(f"{where}: o campo 'kind' tem de ser um de {', '.join(raid.ACTION_KINDS)}")
    if kind == "investigate":
        _check_keys(data, ACTION_KEYS | INVESTIGATE_KEYS | CONTAIN_KEYS, where)
        for key in CONTAIN_KEYS:
            if key in data:
                raise ContentError(f"{where}: o campo '{key}' não é permitido numa ação investigate")
    else:
        _check_keys(data, ACTION_KEYS | INVESTIGATE_KEYS | CONTAIN_KEYS, where)
        for key in INVESTIGATE_KEYS:
            if key in data:
                raise ContentError(f"{where}: o campo '{key}' não é permitido numa ação contain")
    common = dict(
        id=_id(data, where),
        kind=kind,
        label=_text(data, "label", where, max_chars=LABEL_MAX_CHARS),
        device=_require(data, "device", str, where),
        cost=_int(data, "cost", where, COST),
        requires=_str_list(data, "requires", where),
    )
    if kind == "investigate":
        default_intel = ""
        if "intel" in data:
            default_intel = _text(data, "intel", where, max_words=INTEL_MAX_WORDS)
        raw = _tables(data, "variants", where, VARIANTS)
        variants = tuple(
            _parse_variant(item, f"{where}, variants[{i}]", i == len(raw) - 1, default_intel)
            for i, item in enumerate(raw))
        return raid.Action(**common, variants=variants)
    damage = _int(data, "damage", where, DAMAGE, default=0)
    return raid.Action(
        **common,
        result=_text(data, "result", where, max_words=RESULT_MAX_WORDS),
        isolates=_str_list(data, "isolates", where),
        resolves=_str_list(data, "resolves", where),
        damage=damage,
        loss=_loss(data, damage, where),
    )


def _parse_step(data: dict, where: str) -> raid.Step:
    _check_keys(data, STEP_KEYS, where)
    damage = _int(data, "damage", where, DAMAGE, default=0)
    return raid.Step(
        id=_id(data, where),
        text=_text(data, "text", where, max_words=STEP_TEXT_MAX_WORDS),
        weakness=_text(data, "weakness", where, max_words=WEAKNESS_MAX_WORDS),
        device=_require(data, "device", str, where) if "device" in data else "",
        damage=damage,
        loss=_loss(data, damage, where),
        debt=_optional_text(data, "debt", where, DEBT_MAX_WORDS),
        compromises=_str_list(data, "compromises", where),
        blocked_by=_str_list(data, "blocked_by", where),
        delayed_by=_str_list(data, "delayed_by", where),
        alert=_optional_text(data, "alert", where, ALERT_MAX_WORDS),
        blocked_alert=_optional_text(data, "blocked_alert", where, ALERT_MAX_WORDS),
        alert_if=_str_list(data, "alert_if", where),
    )


def _parse_profile(data: dict, where: str, turns: int) -> raid.Profile:
    _check_keys(data, PROFILE_KEYS, where)
    profile_id = _id(data, where)
    name = _text(data, "name", where, max_chars=PROFILE_NAME_MAX_CHARS)
    tactics = _require(data, "tactics", list, where)
    if not TACTICS[0] <= len(tactics) <= TACTICS[1]:
        raise ContentError(f"{where}: 'tactics' tem de ter entre {TACTICS[0]} e {TACTICS[1]} textos")
    for i in range(len(tactics)):
        _text({"tactics": tactics[i]}, "tactics", f"{where}, tactics[{i}]",
              max_words=TACTIC_MAX_WORDS)
    raw = _tables(data, "steps", where, (2, turns), extra=" (no máximo 'turns')")
    steps = tuple(_parse_step(item, f"{where}, steps[{i}]") for i, item in enumerate(raw))
    return raid.Profile(id=profile_id, name=name, tactics=tuple(tactics), steps=steps)


# --------------------------------------------------------------------------
# Regras do cenário inteiro (2 a 8)
# --------------------------------------------------------------------------

def _check_token(token: str, key: str, where: str, prefixes, negation: bool, known: dict) -> None:
    match = TOKEN.fullmatch(token)
    if match is None:
        raise ContentError(f"{where}: em '{key}', token mal formado: '{token}'")
    negated, prefix, ident = match.groups()
    if prefix not in prefixes or (negated and not negation):
        raise ContentError(f"{where}: em '{key}', o token '{token}' não é permitido")
    if ident not in known[prefix]:
        raise ContentError(f"{where}: em '{key}', o token '{token}' refere um id que não existe")


def _all_steps(scenario: raid.Scenario):
    """(perfil, índice, passo) de todos os passos do cenário."""
    for p, profile in enumerate(scenario.profiles):
        for s, step in enumerate(profile.steps):
            yield p, s, step


def _check_references(scenario: raid.Scenario, where: str) -> None:
    devices = {device.id for device in scenario.devices}
    debts = {step.id for _p, _s, step in _all_steps(scenario) if step.debt}
    steps = {step.id for _p, _s, step in _all_steps(scenario)}

    def need_device(value: str, key: str, spot: str) -> None:
        if value not in devices:
            raise ContentError(f"{spot}: em '{key}', o equipamento '{value}' não existe")

    for a, action in enumerate(scenario.actions):
        spot = f"{where}, actions[{a}]"
        need_device(action.device, "device", spot)
        for device_id in action.isolates:
            need_device(device_id, "isolates", spot)
        for step_id in action.resolves:
            if step_id not in steps:
                raise ContentError(f"{spot}: em 'resolves', o passo '{step_id}' não existe")
            if step_id not in debts:
                raise ContentError(f"{spot}: em 'resolves', o passo '{step_id}' não tem 'debt'")
        for v, variant in enumerate(action.variants):
            for device_id, _mark in variant.marks:
                need_device(device_id, "marks", f"{spot}, variants[{v}]")
    for p, s, step in _all_steps(scenario):
        spot = f"{where}, profiles[{p}], steps[{s}]"
        if step.device:
            need_device(step.device, "device", spot)
        for device_id in step.compromises:
            need_device(device_id, "compromises", spot)


def _check_tokens(scenario: raid.Scenario, where: str) -> None:
    known = {
        "control": {control.id for control in scenario.controls},
        "done": {action.id for action in scenario.actions},
        "step": {step.id for _p, _s, step in _all_steps(scenario)},
        "profile": {profile.id for profile in scenario.profiles},
    }
    earlier = set()
    for a, action in enumerate(scenario.actions):
        spot = f"{where}, actions[{a}]"
        for token in action.requires:
            _check_token(token, "requires", spot, REQUIRES_PREFIXES, True, known)
            ident = token.lstrip("!").split(":", 1)[1]
            if token.lstrip("!").startswith("done:") and ident not in earlier:
                raise ContentError(
                    f"{spot}: em 'requires', '{token}' tem de referir uma ação definida antes")
        for v, variant in enumerate(action.variants):
            for token in variant.when:
                _check_token(token, "when", f"{spot}, variants[{v}]", WHEN_PREFIXES, True, known)
        earlier.add(action.id)
    for p, s, step in _all_steps(scenario):
        spot = f"{where}, profiles[{p}], steps[{s}]"
        for key in ("blocked_by", "delayed_by", "alert_if"):
            for token in getattr(step, key):
                _check_token(token, key, spot, ATTACKER_PREFIXES, False, known)


def _control_tokens(scenario: raid.Scenario) -> set[str]:
    lists = []
    for action in scenario.actions:
        lists.append(action.requires)
        lists += [variant.when for variant in action.variants]
    for _p, _s, step in _all_steps(scenario):
        lists += [step.blocked_by, step.delayed_by, step.alert_if]
    found = set()
    for tokens in lists:
        for token in tokens:
            body = token.lstrip("!")
            if body.startswith("control:"):
                found.add(body.split(":", 1)[1])
    return found


def _check_scenario_rules(scenario: raid.Scenario, where: str) -> None:
    # Regra 6: cada controlo é usado por algum token.
    used = _control_tokens(scenario)
    for control in scenario.controls:
        if control.id not in used:
            raise ContentError(
                f"{where}: em 'controls', o controlo '{control.id}' não aparece em nenhum token control:")
    # Regra 7: isolar um equipamento trava os passos que o comprometem.
    for p, s, step in _all_steps(scenario):
        for device_id in step.compromises:
            for action in scenario.actions:
                if device_id in action.isolates and f"done:{action.id}" not in step.blocked_by:
                    raise ContentError(
                        f"{where}, profiles[{p}], steps[{s}]: o passo compromete '{device_id}' "
                        f"(compromises), que a ação '{action.id}' isola (isolates); "
                        f"'blocked_by' tem de ter 'done:{action.id}'")
    # Regra 8: cada draft tem ações que cabem nas teclas, e dos dois tipos.
    for draft in raid.drafts(scenario):
        actions = raid.raid_actions(scenario, draft)
        name = "+".join(draft)
        if len(actions) > len(raid.ACTION_KEYS):
            raise ContentError(
                f"{where}: em 'actions', o draft {name} tem {len(actions)} ações e o máximo é "
                f"{len(raid.ACTION_KEYS)} (ver 'requires')")
        kinds = {action.kind for action in actions}
        for kind in raid.ACTION_KINDS:
            if kind not in kinds:
                raise ContentError(
                    f"{where}: em 'actions', o draft {name} não tem nenhuma ação {kind} "
                    "(ver 'requires')")


# --------------------------------------------------------------------------
# API pública
# --------------------------------------------------------------------------

def parse_scenario(data: dict, where: str) -> raid.Scenario:
    _check_keys(data, TOP_KEYS, where)
    scenario_id = _id(data, where)
    title = _text(data, "title", where, max_chars=TITLE_MAX_CHARS)
    briefing = _text(data, "briefing", where, max_words=BRIEFING_MAX_WORDS)
    turns = _int(data, "turns", where, TURNS)
    action_points = _int(data, "action_points", where, ACTION_POINTS)
    contained_max_damage = _int(data, "contained_max_damage", where, CONTAINED_MAX_DAMAGE)

    devices = tuple(_parse_device(item, f"{where}, devices[{i}]")
                    for i, item in enumerate(_tables(data, "devices", where, DEVICES)))
    controls = tuple(_parse_control(item, f"{where}, controls[{i}]")
                     for i, item in enumerate(_tables(data, "controls", where, CONTROLS)))
    actions = tuple(_parse_action(item, f"{where}, actions[{i}]")
                    for i, item in enumerate(_tables(data, "actions", where, ACTIONS)))
    profiles = tuple(_parse_profile(item, f"{where}, profiles[{i}]", turns)
                     for i, item in enumerate(_tables(data, "profiles", where, PROFILES)))

    _unique(devices, "devices", where)
    _unique(controls, "controls", where)
    _unique(actions, "actions", where)
    _unique(profiles, "profiles", where)
    _unique([step for profile in profiles for step in profile.steps], "steps", where)

    scenario = raid.Scenario(
        id=scenario_id, title=title, briefing=briefing, turns=turns,
        action_points=action_points, contained_max_damage=contained_max_damage,
        devices=devices, controls=controls, actions=actions, profiles=profiles,
    )
    _check_references(scenario, where)
    _check_tokens(scenario, where)
    _check_scenario_rules(scenario, where)
    return scenario


def load_raids(root: Path) -> list[raid.Scenario]:
    """Lê os cenários de root / "raids" / "*.toml", por ordem do nome do ficheiro."""
    folder = Path(root) / RAIDS_DIR
    if not folder.is_dir():
        return []
    scenarios, seen = [], {}
    for path in sorted(folder.glob("*.toml"), key=lambda p: p.name):
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            raise ContentError(f"{path}: TOML inválido ({exc})") from exc
        except OSError as exc:
            # Uma pasta chamada "x.toml", falta de permissão de leitura, etc.
            reason = exc.strerror or type(exc).__name__
            raise ContentError(f"{path}: não foi possível ler o ficheiro ({reason})") from exc
        scenario = parse_scenario(data, str(path))
        if scenario.id in seen:
            raise ContentError(
                f"{path}: 'id' de cenário repetido: '{scenario.id}' (também em {seen[scenario.id]})")
        seen[scenario.id] = path
        scenarios.append(scenario)
    return scenarios
