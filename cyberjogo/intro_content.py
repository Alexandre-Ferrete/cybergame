"""Lê e valida as intros dos níveis, em `conteudo/intros/*.toml` (docs/intros.md).

Uma intro são poucas cenas com uma ideia cada: título, uma ou duas frases e um visual.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .content import ContentError, _check_lines, _check_words, _optional_str, _require, _tables, _text
from .model import Level

INTROS_DIR = "intros"
SCENES = (2, 4)
# Visual -> número de elementos que aceita.
KINDS = {
    "terminal": (1, 3),           # comandos e o que respondem
    "file": (2, 9),               # linhas de um ficheiro, com notas ao lado
    "flow": (2, 5),               # passos por ordem
    "parts": (2, 6),              # um texto partido em pedaços, cada um com o seu significado
    "compare": (2, 4),            # casos lado a lado
}
TONES = ("", "good", "bad")
DEFAULT_PROMPT = "$"
WORDS = {"title": 8, "text": 30, "note": 14}
LABEL_MAX_CHARS = 60
OUTPUT_MAX_LINES = 7
INTRO_KEYS = {"level", "scenes"}
SCENE_KEYS = {"kind", "title", "text", "prompt", "items"}
ITEM_KEYS = {"label", "note", "output", "tone"}


@dataclass(frozen=True)
class Item:
    label: str
    note: str = ""
    output: str = ""
    tone: str = ""


@dataclass(frozen=True)
class Scene:
    kind: str
    title: str
    text: str
    items: tuple[Item, ...]
    prompt: str = DEFAULT_PROMPT


def _only(data: dict, allowed: set, where: str) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ContentError(f"{where}: campos desconhecidos: {', '.join(unknown)}")


def _count(values, limits: tuple[int, int], key: str, where: str) -> None:
    low, high = limits
    if not low <= len(values) <= high:
        raise ContentError(f"{where}: '{key}' tem {len(values)} e tem de ter entre {low} e {high}")


def _item(data: dict, kind: str, where: str) -> Item:
    _only(data, ITEM_KEYS, where)
    # Numa cena file uma linha vazia é válida: faz parte do ficheiro.
    label = _require(data, "label", str, where) if kind == "file" else _text(data, "label", where)
    if len(label) > LABEL_MAX_CHARS or "\n" in label:
        raise ContentError(f"{where}: 'label' tem de ser uma linha até {LABEL_MAX_CHARS} caracteres")
    note, output, tone = (_optional_str(data, key, where) for key in ("note", "output", "tone"))
    _check_words(note, "note", where, 0, WORDS["note"])
    if output and kind != "terminal":
        raise ContentError(f"{where}: 'output' só existe numa cena terminal")
    if kind in ("flow", "parts", "compare") and not note.strip():
        raise ContentError(f"{where}: falta 'note', que explica o elemento")
    if tone not in TONES:
        raise ContentError(f"{where}: 'tone' desconhecido: {tone!r}")
    output = output.strip("\n")
    _check_lines(output, "output", where, OUTPUT_MAX_LINES)
    return Item(label, note, output, tone)


def _scene(data: dict, where: str) -> Scene:
    _only(data, SCENE_KEYS, where)
    kind = _text(data, "kind", where)
    if kind not in KINDS:
        raise ContentError(f"{where}: 'kind' tem de ser um de {', '.join(KINDS)}")
    title, text = _text(data, "title", where).strip(), _text(data, "text", where).strip()
    for key, value in (("title", title), ("text", text)):
        _check_words(value, key, where, 1, WORDS[key])
    if "prompt" in data and kind != "terminal":
        raise ContentError(f"{where}: 'prompt' só existe numa cena terminal")
    raw = _tables(data, "items", where)
    _count(raw, KINDS[kind], "items", where)
    items = tuple(_item(item, kind, f"{where}, elemento {n}") for n, item in enumerate(raw, start=1))
    return Scene(kind, title, text, items, _text(data, "prompt", where) if "prompt" in data else DEFAULT_PROMPT)


def load_intros(content_dir: Path, levels: list[Level]) -> dict[str, tuple[Scene, ...]]:
    """Cenas por id de nível; {} se não houver pasta. Um nível sem intro é válido."""
    known = {level.id for level in levels}
    intros: dict[str, tuple[Scene, ...]] = {}
    for path in sorted((Path(content_dir) / INTROS_DIR).glob("*.toml")):
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
            raise ContentError(f"{path.name}: não foi possível ler ({exc})") from None
        _only(data, {"intros"}, path.name)
        for number, raw in enumerate(_tables(data, "intros", path.name), start=1):
            where = f"{path.name}, intro {number}"
            _only(raw, INTRO_KEYS, where)
            level = _text(raw, "level", where)
            if level not in known or level in intros:
                raise ContentError(f"{where}: nível desconhecido ou repetido: {level!r}")
            scenes = _tables(raw, "scenes", where)
            _count(scenes, SCENES, "scenes", where)
            intros[level] = tuple(_scene(scene, f"{where} ({level}), cena {n}")
                                  for n, scene in enumerate(scenes, start=1))
    return intros
