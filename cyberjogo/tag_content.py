"""Lê e valida as etiquetas dos exercícios, em `conteudo/etiquetas/*.toml` (docs/ficha.md).

Cada exercício tem um id estável, o que pede (recordar, compreender, aplicar ou analisar), os temas
e as ferramentas que usa. O id é o nome com que o resultado fica guardado: se um exercício mudar
de lugar, a etiqueta muda com ele; se for trocado por outro, o novo leva um id novo.
"""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from .content import ContentError, _require, _tables, _text
from .model import Level

TAGS_DIR = "etiquetas"
SKILLS = ("recordar", "compreender", "aplicar", "analisar")
MODES = ("ler", "escrever", "usar")      # do mais leve para o mais forte
LEVEL_KEYS = {"id", "exercises"}
TAG_KEYS = {"id", "type", "skill", "topics", "tools"}
_ID = re.compile(r"[a-z0-9-]{1,40}")
_TOOL = re.compile(r"[a-zA-Z0-9.+-]{1,20}")


@dataclass(frozen=True)
class Tag:
    id: str
    type: str
    skill: str
    topics: tuple[str, ...]
    tools: tuple[tuple[str, str], ...] = ()   # (ferramenta, modo)


def _only(data: dict, allowed: set, where: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ContentError(f"{where}: campos desconhecidos: {', '.join(unknown)}")


def _strings(data: dict, key: str, where: str) -> tuple[str, ...]:
    values = _require(data, key, list, where)
    if not all(isinstance(value, str) and value.strip() for value in values) or len(set(values)) != len(values):
        raise ContentError(f"{where}: '{key}' tem de ser uma lista de textos diferentes")
    return tuple(values)


def _tag(data: dict, where: str) -> Tag:
    _only(data, TAG_KEYS, where)
    tag_id = _text(data, "id", where)
    if not _ID.fullmatch(tag_id):
        raise ContentError(f"{where}: 'id' só pode ter letras minúsculas, números e hífenes")
    skill = _text(data, "skill", where)
    if skill not in SKILLS:
        raise ContentError(f"{where}: 'skill' tem de ser um de {', '.join(SKILLS)}")
    topics = _strings(data, "topics", where)     # vazia só quando a pergunta é sobre o próprio jogo
    tools = []
    for value in _strings(data, "tools", where) if "tools" in data else ():
        name, _, mode = value.partition(":")
        if not _TOOL.fullmatch(name) or mode not in MODES:
            raise ContentError(f"{where}: ferramenta inválida: {value!r} (nome:modo, com modo {', '.join(MODES)})")
        tools.append((name, mode))
    return Tag(tag_id, _text(data, "type", where), skill, topics, tuple(tools))


def load_tags(content_dir: Path, levels: list[Level]) -> dict[str, tuple[Tag, ...]]:
    """Etiquetas por id de nível, pela ordem dos exercícios; {} se não houver pasta."""
    known = {level.id: level for level in levels}
    found: dict[str, tuple[Tag, ...]] = {}
    ids: set[str] = set()
    for path in sorted((Path(content_dir) / TAGS_DIR).glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise ContentError(f"{path.name}: não foi possível ler ({exc})") from None
        _only(data, {"levels"}, path.name)
        for number, raw in enumerate(_tables(data, "levels", path.name), start=1):
            where = f"{path.name}, nível {number}"
            _only(raw, LEVEL_KEYS, where)
            level_id = _text(raw, "id", where)
            if level_id not in known or level_id in found:
                raise ContentError(f"{where}: nível desconhecido ou repetido: {level_id!r}")
            tags = tuple(_tag(item, f"{path.name}, {level_id}, exercício {n}")
                         for n, item in enumerate(_tables(raw, "exercises", where), start=1))
            # O tipo repete-se aqui de propósito: apanha um exercício trocado de lugar sem a etiqueta.
            if [tag.type for tag in tags] != [exercise.type for exercise in known[level_id].exercises]:
                raise ContentError(f"{path.name}, {level_id}: as etiquetas não batem certo com os exercícios")
            for tag in tags:
                if tag.id in ids:
                    raise ContentError(f"{path.name}, {level_id}: id repetido: {tag.id!r}")
                ids.add(tag.id)
            found[level_id] = tags
    return found
