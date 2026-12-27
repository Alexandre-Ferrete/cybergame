"""O mapa do roadmap: que tópicos o jogo ensina e em que ponto estás (docs/roadmap.md).

Cada área pode ter um `roadmap.toml` com os tópicos do roadmap.sh por secção. Um tópico aponta para
temas das etiquetas, da própria área ou de outra (`base:tema`). Sem temas, ainda não é ensinado.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .content import ContentError, _tables, _text

ROADMAP_FILE = "roadmap.toml"
PRACTICAL = ("lab", "code")          # tipos em que se faz, e o jogo verifica o que ficou feito
KEYS = {"nome", "topicos"}


@dataclass(frozen=True)
class Topic:
    name: str
    themes: tuple[tuple[str, str], ...]     # (área, tema)


@dataclass(frozen=True)
class Section:
    name: str
    topics: tuple[Topic, ...]


def themes_of(tags: dict) -> set[str]:
    return {topic for level_tags in tags.values() for tag in level_tags for topic in tag.topics}


def load_roadmap(folder: Path, area_id: str, known: dict[str, set[str]]) -> tuple[Section, ...]:
    """Lê o mapa de uma área; () se não houver. `known` são os temas que existem em cada área."""
    path = folder / ROADMAP_FILE
    if not path.exists():
        return ()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ContentError(f"{path}: não foi possível ler ({exc})") from None
    sections, seen = [], set()
    for raw in _tables(data, "seccoes", str(path)):
        if set(raw) != KEYS or not isinstance(raw["topicos"], dict):
            raise ContentError(f"{path}: cada secção tem 'nome' e a tabela 'topicos'")
        name, topics = _text(raw, "nome", str(path)), []
        for topic, wanted in raw["topicos"].items():
            if topic in seen:
                raise ContentError(f"{path}: tópico repetido: {topic!r}")
            seen.add(topic)
            if not isinstance(wanted, list) or not all(isinstance(theme, str) for theme in wanted):
                raise ContentError(f"{path}: {topic!r} tem de ser uma lista de temas")
            topics.append(Topic(topic, tuple(_theme(theme, area_id, known, f"{path}: {topic!r}") for theme in wanted)))
        sections.append(Section(name, tuple(topics)))
    return tuple(sections)


def _theme(text: str, area_id: str, known: dict[str, set[str]], where: str) -> tuple[str, str]:
    prefix, _, rest = text.partition(":")
    area, theme = (prefix, rest) if rest and prefix in known else (area_id, text)
    if theme not in known.get(area, ()):
        raise ContentError(f"{where} aponta para um tema que não existe: {text!r}")
    return area, theme


def _practical(tag) -> bool:
    return tag.type in PRACTICAL or (tag.type == "shell" and any(mode != "ler" for _name, mode in tag.tools))


def build(sections: tuple[Section, ...], sources: dict[str, tuple[dict, dict]]) -> dict | None:
    """Estado de cada tópico. `sources` dá, por área, as etiquetas e os resultados do jogador.

    `falado`: acertaste em todos os temas do tópico, mas numa só pergunta. `aprendido`: em dois exercícios
    ou mais. `praticado`: pelo menos um deles foi um exercício prático. As missões não contam, porque aceitam o que lá for escrito.
    """
    if not sections:
        return None
    right: set[tuple[str, str]] = set()
    done: set[tuple[str, str]] = set()
    answers: dict[tuple[str, str], set] = {}
    for area, (tags, results) in sources.items():
        for tag in (tag for level_tags in tags.values() for tag in level_tags):
            if tag.type != "mission" and results.get(tag.id, {}).get("first_ok"):
                themes = {(area, topic) for topic in tag.topics}
                right |= themes
                for theme in themes:
                    answers.setdefault(theme, set()).add((area, tag.id))
                if _practical(tag):
                    done |= themes
    view, count = [], {"total": 0, "taught": 0, "mentioned": 0, "learned": 0, "practised": 0}
    for section in sections:
        topics = []
        for topic in section.topics:
            known = bool(topic.themes) and all(theme in right for theme in topic.themes)
            practised = known and any(theme in done for theme in topic.themes)
            learned = practised or known and len(set().union(*(answers[theme] for theme in topic.themes))) > 1
            state = ("praticado" if practised else "aprendido" if learned else "falado" if known
                     else "por ver" if topic.themes else "em falta")
            topics.append({"name": topic.name, "state": state})
            count["total"] += 1
            count["taught"] += bool(topic.themes)
            count["mentioned"] += known and not learned
            count["learned"] += learned
            count["practised"] += practised
        view.append({"name": section.name, "topics": topics})
    return {**count, "sections": view}
