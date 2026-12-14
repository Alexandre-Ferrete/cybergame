"""Carrega e valida os ficheiros de conteúdo (um TOML por nível)."""

import keyword
import re
import tomllib
from pathlib import Path

from .model import (
    EXERCISE_TYPES,
    LEVEL_KINDS,
    Boss,
    Card,
    Check,
    Exercise,
    Level,
    Link,
    is_boss_number,
)

LEVEL_ID = re.compile(r"[a-z0-9][a-z0-9-]*")   # o id é usado em nomes de pastas
FLAG = re.compile(r"FLAG\{[A-Za-z0-9_-]+\}")
MAX_TIMEOUT = 60


class ContentError(Exception):
    """Erro num ficheiro de conteúdo. A mensagem indica o ficheiro e o campo."""


def _require(data: dict, key: str, kind: type, where: str):
    if key not in data:
        raise ContentError(f"{where}: falta o campo '{key}'")
    value = data[key]
    # bool é subclasse de int: um 'true' não pode passar por número.
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise ContentError(f"{where}: o campo '{key}' tem de ser do tipo {kind.__name__}")
    return value


def _text(data: dict, key: str, where: str) -> str:
    """Texto obrigatório e não vazio (ignorando espaços)."""
    value = _require(data, key, str, where)
    if not value.strip():
        raise ContentError(f"{where}: o campo '{key}' não pode estar vazio")
    return value


def _positive_int(data: dict, key: str, where: str) -> int:
    value = _require(data, key, int, where)
    if value < 1:
        raise ContentError(f"{where}: o campo '{key}' tem de ser maior ou igual a 1")
    return value


def _text_list(data: dict, key: str, where: str, minimum: int) -> tuple[str, ...]:
    value = _require(data, key, list, where)
    if len(value) < minimum or not all(isinstance(v, str) and v.strip() for v in value):
        raise ContentError(
            f"{where}: '{key}' tem de ser uma lista com pelo menos {minimum} textos não vazios"
        )
    return tuple(value)


def _optional_text_list(data: dict, key: str, where: str) -> tuple[str, ...]:
    return _text_list(data, key, where, 0) if key in data else ()


def _tables(data: dict, key: str, where: str) -> list[dict]:
    """Lista opcional de tabelas (cartões, exercícios, ligações)."""
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ContentError(f"{where}: '{key}' tem de ser uma lista de tabelas")
    return value


def _parse_checks(data: dict, where: str) -> tuple[Check, ...]:
    raw_checks = _require(data, "checks", list, where)
    if not raw_checks or not all(isinstance(raw, dict) for raw in raw_checks):
        raise ContentError(f"{where}: 'checks' tem de ser uma lista com pelo menos 1 tabela")
    checks = []
    for number, raw in enumerate(raw_checks, start=1):
        spot = f"{where}, check {number} de 'checks'"
        args = _require(raw, "args", list, spot)
        if "expected" not in raw:
            raise ContentError(f"{spot}: falta o campo 'expected'")
        name = raw.get("name", f"Teste {number}")
        if not isinstance(name, str):
            raise ContentError(f"{spot}: o campo 'name' tem de ser texto")
        checks.append(Check(name, tuple(args), raw["expected"]))
    return tuple(checks)


def _parse_timeout(data: dict, where: str) -> float:
    value = data.get("timeout", 5.0)
    is_number = isinstance(value, (int, float)) and not isinstance(value, bool)
    if not is_number or not 0 < value <= MAX_TIMEOUT:
        raise ContentError(
            f"{where}: 'timeout' tem de ser um número maior que 0 e no máximo {MAX_TIMEOUT}"
        )
    return float(value)


def _parse_code(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    function = _require(data, "function", str, where)
    if not function.isidentifier() or keyword.iskeyword(function):
        raise ContentError(f"{where}: 'function' tem de ser um nome de função Python válido")
    starter = _require(data, "starter", str, where)
    try:
        compile(starter, "<starter>", "exec")
    except (SyntaxError, ValueError) as exc:
        raise ContentError(f"{where}: o código de 'starter' não compila ({exc})") from exc
    if f"def {function}(" not in starter:
        raise ContentError(f"{where}: 'starter' tem de conter 'def {function}('")
    return Exercise(
        "code",
        prompt,
        explanation,
        function=function,
        starter=starter,
        checks=_parse_checks(data, where),
        hints=_optional_text_list(data, "hints", where),
        timeout=_parse_timeout(data, where),
    )


def _parse_patterns(data: dict, where: str) -> tuple[str, ...]:
    patterns = _optional_text_list(data, "patterns", where)
    for pattern in patterns:
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ContentError(
                f"{where}: 'patterns' tem uma expressão regular inválida, {pattern!r} ({exc})"
            ) from exc
    return patterns


def _parse_mission(data: dict, where: str, prompt: str, explanation: str) -> Exercise:
    target = _text(data, "target", where)
    patterns = _parse_patterns(data, where)
    confirm = data.get("confirm", False)
    if not isinstance(confirm, bool):
        raise ContentError(f"{where}: o campo 'confirm' tem de ser true ou false")
    # Exatamente uma das formas: texto colado (patterns) ou confirmação (confirm).
    if bool(patterns) == confirm:
        raise ContentError(
            f"{where}: a missão tem de ter 'patterns' (pelo menos 1) ou 'confirm' = true, e não os dois"
        )
    return Exercise(
        "mission",
        prompt,
        explanation,
        hints=_optional_text_list(data, "hints", where),
        target=target,
        patterns=patterns,
        confirm=confirm,
    )


def parse_exercise(data: dict, where: str) -> Exercise:
    kind = _require(data, "type", str, where)
    if kind not in EXERCISE_TYPES:
        raise ContentError(f"{where}: 'type' de exercício desconhecido: '{kind}'")
    prompt = _require(data, "prompt", str, where)
    explanation = data.get("explanation", "")
    if not isinstance(explanation, str):
        raise ContentError(f"{where}: o campo 'explanation' tem de ser texto")

    if kind == "choice":
        options = _text_list(data, "options", where, 2)
        answer = _require(data, "answer", int, where)
        if not 0 <= answer < len(options):
            raise ContentError(f"{where}: 'answer' tem de ser um índice entre 0 e {len(options) - 1}")
        return Exercise(kind, prompt, explanation, options=options, answer=answer)
    if kind == "truefalse":
        return Exercise(kind, prompt, explanation, answer=_require(data, "answer", bool, where))
    if kind == "short":
        return Exercise(kind, prompt, explanation, answers=_text_list(data, "answers", where, 1))
    if kind == "code":
        return _parse_code(data, where, prompt, explanation)
    if kind == "mission":
        return _parse_mission(data, where, prompt, explanation)
    items = _text_list(data, "items", where, 2)
    if len(set(items)) != len(items):
        raise ContentError(f"{where}: os itens de 'items' não podem repetir-se")
    return Exercise(kind, prompt, explanation, items=items)


def _parse_boss(data: dict, kind: str, where: str) -> Boss | None:
    if kind == "lesson":
        if "boss" in data:
            raise ContentError(f"{where}: uma lição não pode ter a tabela 'boss'")
        return None
    raw = _require(data, "boss", dict, where)
    spot = f"{where}, tabela 'boss'"
    if kind == "zone_boss":
        tool = _text(raw, "tool", spot)
        flag = _require(raw, "flag", str, spot)
        if not FLAG.fullmatch(flag):
            raise ContentError(f"{spot}: 'flag' tem de ter a forma FLAG{{letras, algarismos, _ ou -}}")
        return Boss(tool=tool, flag=flag)
    return Boss(
        statement=_text(raw, "statement", spot),
        criteria=_text_list(raw, "criteria", spot, 1),
        lab_node=_text(raw, "lab_node", spot),
        title=_text(raw, "title", spot),
    )


def _parse_exercises(data: dict, kind: str, where: str) -> tuple[Exercise, ...]:
    exercises = tuple(
        parse_exercise(raw, f"{where}, exercício {i}")
        for i, raw in enumerate(_tables(data, "exercises", where), start=1)
    )
    if kind == "world_boss":
        if exercises:
            raise ContentError(f"{where}: um boss de mundo não pode ter exercícios (campo 'exercises')")
        return exercises
    if not exercises:
        raise ContentError(f"{where}: o nível não tem exercícios (campo 'exercises')")
    functions = [ex.function for ex in exercises if ex.type == "code"]
    for function in functions:
        if functions.count(function) > 1:
            raise ContentError(
                f"{where}: há mais de um exercício code com a 'function' {function!r}"
            )
    return exercises


def parse_level(data: dict, where: str) -> Level:
    level_id = _require(data, "id", str, where)
    if not LEVEL_ID.fullmatch(level_id):
        raise ContentError(
            f"{where}: 'id' só pode ter letras minúsculas, algarismos e hífenes, sem começar por hífen"
        )
    world = _positive_int(data, "world", where)
    number = _positive_int(data, "number", where)
    title = _require(data, "title", str, where)
    kind = _require(data, "kind", str, where)
    if kind not in LEVEL_KINDS:
        raise ContentError(f"{where}: 'kind' desconhecido '{kind}'")
    if is_boss_number(number) != (kind != "lesson"):
        raise ContentError(
            f"{where}: 'kind' não condiz com o número {number}: os múltiplos de 5 são "
            "zone_boss ou world_boss e os restantes são lesson"
        )
    roadmap = _require(data, "roadmap", str, where)
    reference = _text(data, "reference", where) if kind == "lesson" else ""

    cards = []
    for i, raw in enumerate(_tables(data, "cards", where), start=1):
        spot = f"{where}, cartão {i}"
        cards.append(Card(_require(raw, "title", str, spot), _require(raw, "text", str, spot)))

    links = []
    for i, raw in enumerate(_tables(data, "links", where), start=1):
        spot = f"{where}, ligação {i}"
        links.append(Link(_require(raw, "label", str, spot), _require(raw, "url", str, spot)))

    return Level(
        id=level_id,
        world=world,
        number=number,
        title=title,
        kind=kind,
        roadmap=roadmap,
        cards=tuple(cards),
        exercises=_parse_exercises(data, kind, where),
        links=tuple(links),
        reference=reference,
        boss=_parse_boss(data, kind, where),
    )


def _check_unique(loaded: list[tuple[Path, Level]]) -> None:
    ids, numbers = {}, {}
    for path, level in loaded:
        if level.id in ids:
            raise ContentError(f"{path}: 'id' de nível repetido: '{level.id}' (também em {ids[level.id]})")
        if level.number in numbers:
            raise ContentError(
                f"{path}: 'number' de nível repetido: {level.number} (também em {numbers[level.number]})"
            )
        ids[level.id] = path
        numbers[level.number] = path


def _check_world_bosses(loaded: list[tuple[Path, Level]]) -> None:
    """Em cada mundo há no máximo um boss de mundo, e é o nível com o maior número."""
    last_number = {}
    for _path, level in loaded:
        last_number[level.world] = max(level.number, last_number.get(level.world, 0))
    seen = {}
    for path, level in loaded:
        if level.kind != "world_boss":
            continue
        if level.world in seen:
            raise ContentError(
                f"{path}: o mundo {level.world} tem mais de um boss de mundo (o outro está em {seen[level.world]})"
            )
        if level.number != last_number[level.world]:
            raise ContentError(
                f"{path}: o boss de mundo tem de ser o último nível do mundo {level.world}"
            )
        seen[level.world] = path


def load_levels(root: Path) -> list[Level]:
    """Lê todos os níveis de uma pasta, ordenados pelo número do nível."""
    files = sorted(root.glob("**/*.toml"))
    if not files:
        raise ContentError(f"{root}: não há ficheiros de conteúdo (.toml)")

    loaded = []
    for path in files:
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
            raise ContentError(f"{path}: TOML inválido ({exc})") from exc
        except OSError as exc:
            # Uma pasta chamada "x.toml", falta de permissão de leitura, etc.
            reason = exc.strerror or type(exc).__name__
            raise ContentError(
                f"{path}: não foi possível ler o ficheiro ({reason})"
            ) from exc
        loaded.append((path, parse_level(data, str(path))))

    loaded.sort(key=lambda pair: pair[1].number)
    _check_unique(loaded)
    _check_world_bosses(loaded)
    return [level for _path, level in loaded]
