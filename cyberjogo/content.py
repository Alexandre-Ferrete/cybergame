"""Carrega e valida os ficheiros de conteúdo (um TOML por nível)."""

import tomllib
from pathlib import Path

from .model import EXERCISE_TYPES, LEVEL_KINDS, Card, Exercise, Level, Link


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


def _text_list(data: dict, key: str, where: str, minimum: int) -> tuple[str, ...]:
    value = _require(data, key, list, where)
    if len(value) < minimum or not all(isinstance(v, str) and v.strip() for v in value):
        raise ContentError(
            f"{where}: '{key}' tem de ser uma lista com pelo menos {minimum} textos não vazios"
        )
    return tuple(value)


def parse_exercise(data: dict, where: str) -> Exercise:
    kind = _require(data, "type", str, where)
    if kind not in EXERCISE_TYPES:
        raise ContentError(f"{where}: tipo de exercício desconhecido '{kind}'")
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
    items = _text_list(data, "items", where, 2)
    if len(set(items)) != len(items):
        raise ContentError(f"{where}: os itens de 'items' não podem repetir-se")
    return Exercise(kind, prompt, explanation, items=items)


def parse_level(data: dict, where: str) -> Level:
    level_id = _require(data, "id", str, where)
    kind = _require(data, "kind", str, where)
    if kind not in LEVEL_KINDS:
        raise ContentError(f"{where}: 'kind' desconhecido '{kind}'")

    cards = []
    for i, raw in enumerate(data.get("cards", []), start=1):
        spot = f"{where}, cartão {i}"
        cards.append(Card(_require(raw, "title", str, spot), _require(raw, "text", str, spot)))

    exercises = [
        parse_exercise(raw, f"{where}, exercício {i}")
        for i, raw in enumerate(data.get("exercises", []), start=1)
    ]
    if not exercises:
        raise ContentError(f"{where}: o nível não tem exercícios")

    links = []
    for i, raw in enumerate(data.get("links", []), start=1):
        spot = f"{where}, ligação {i}"
        links.append(Link(_require(raw, "label", str, spot), _require(raw, "url", str, spot)))

    return Level(
        id=level_id,
        world=_require(data, "world", int, where),
        number=_require(data, "number", int, where),
        title=_require(data, "title", str, where),
        kind=kind,
        roadmap=_require(data, "roadmap", str, where),
        cards=tuple(cards),
        exercises=tuple(exercises),
        links=tuple(links),
    )


def load_levels(root: Path) -> list[Level]:
    """Lê todos os níveis de uma pasta, ordenados pelo número do nível."""
    files = sorted(root.glob("**/*.toml"))
    if not files:
        raise ContentError(f"{root}: não há ficheiros de conteúdo (.toml)")

    levels = []
    for path in files:
        try:
            with path.open("rb") as handle:
                data = tomllib.load(handle)
        except tomllib.TOMLDecodeError as exc:
            raise ContentError(f"{path}: TOML inválido ({exc})") from exc
        levels.append(parse_level(data, str(path)))

    levels.sort(key=lambda level: level.number)
    seen_ids, seen_numbers = set(), set()
    for level in levels:
        if level.id in seen_ids:
            raise ContentError(f"id de nível repetido: '{level.id}'")
        if level.number in seen_numbers:
            raise ContentError(f"número de nível repetido: {level.number}")
        seen_ids.add(level.id)
        seen_numbers.add(level.number)
    return levels
