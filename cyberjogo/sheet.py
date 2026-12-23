"""A ficha da área: o que o programa central mostra no personagem e no livro (docs/ficha.md).

Função pura sobre o estado e os resultados. Regras: nada de número único por área, nada baixa com o
tempo, uma missão conta como declarada pelo jogador e, com poucas respostas, não há barra.
"""

from dataclasses import asdict
from datetime import datetime, timedelta

from . import progress, rewards
from .model import Level, zone_number
from .tag_content import MODES, SKILLS

VERSION = 1
MIN_ANSWERS = 5                     # abaixo disto não há dados que cheguem para uma barra
SOLID_AFTER = timedelta(days=7)     # um tema fica consolidado se voltares a acertar passado este tempo


def _path(levels: list[Level], state: dict) -> dict:
    return {"done": sum(progress.is_passed(state, level.id) for level in levels), "total": len(levels)}


def _graded(tags: dict) -> list:
    """Só os exercícios que o jogo corrige: uma missão aceita o que o jogador declarar."""
    return [tag for level_tags in tags.values() for tag in level_tags if tag.type != "mission"]


def _solid(entries: list[dict]) -> bool:
    dates = [(datetime.fromisoformat(entry["first_ok"]), datetime.fromisoformat(entry["last_ok"]))
             for entry in entries if entry["first_ok"]]
    return bool(dates) and max(last for _, last in dates) - min(first for first, _ in dates) >= SOLID_AFTER


def _knowledge(tags: dict, results: dict) -> dict:
    topics: dict[str, list[dict]] = {}
    for tag in _graded(tags):
        for topic in tag.topics:
            topics.setdefault(topic, [])
            if tag.id in results:
                topics[topic].append(results[tag.id])
    solid = {topic for topic, entries in topics.items() if _solid(entries)}
    right = {topic for topic, entries in topics.items() if any(entry["first"] for entry in entries)}
    return {"right": len(right | solid), "solid": len(solid), "total": len(topics)}


def _reasoning(tags: dict, results: dict) -> list[dict]:
    rows = []
    for skill in SKILLS:
        answers = [results[tag.id]["first"] for tag in _graded(tags) if tag.skill == skill and tag.id in results]
        if answers:
            rows.append({"skill": skill, "right": sum(answers), "answered": len(answers)})
    return rows


def _tools(tags: dict, results: dict) -> dict:
    best: dict[str, tuple[int, bool]] = {}      # ferramenta -> (modo, foi o jogo que verificou)
    names = set()
    for level_tags in tags.values():
        for tag in level_tags:
            for name, mode in tag.tools:
                names.add(name)
                if tag.id in results and results[tag.id]["first_ok"]:
                    best[name] = max(best.get(name, (-1, False)), (MODES.index(mode), tag.type != "mission"))
    return {"total": len(names), "list": [
        {"name": name, "mode": MODES[mode], "declared": not checked}
        for name, (mode, checked) in sorted(best.items(), key=lambda pair: (-pair[1][0], pair[0]))]}


def _opened(state: dict, level: Level) -> bool:
    return level.id in state["levels"] or level.id in state["world_bosses"] \
        or progress.get_session(state, level) is not None


def _book(levels: list[Level], state: dict, intros: dict) -> list[dict]:
    """Uma página por nível já aberto. Os outros vão só com o número, sem antecipar matéria."""
    pages = []
    for level in levels:
        entries = [{"title": card.title, "text": card.text.strip()} for card in level.cards]
        if level.reference.strip():
            entries.append({"title": "Resumo", "text": level.reference.strip()})
        scenes = [asdict(scene) for scene in intros.get(level.id, ())]
        if not entries and not scenes:
            continue
        page = {"number": level.number, "world": level.world, "zone": zone_number(level.number),
                "open": _opened(state, level)}
        if page["open"]:
            page |= {"title": level.title, "entries": entries, "scenes": scenes,
                     "links": [{"label": link.label, "url": link.url} for link in level.links]}
        pages.append(page)
    return pages


def _next(levels: list[Level], state: dict) -> dict | None:
    resumed = next((level for level in levels if progress.get_session(state, level)), None)
    level = resumed or next((level for level in levels if not progress.is_passed(state, level.id)), None)
    return level and {"number": level.number, "title": level.title, "resume": resumed is not None}


def build(levels: list[Level], state: dict, results: dict, tags: dict, intros: dict) -> dict:
    xp = state["xp"]
    following = rewards.next_rank(xp)
    answered = sum(tag.id in results for tag in _graded(tags))
    return {
        "version": VERSION,
        "rank": rewards.rank(xp), "xp": xp,
        "xp_floor": max(threshold for threshold, _ in rewards.RANKS if threshold <= xp),
        "xp_next": following[1] if following else None,
        "rank_next": following[0] if following else None,
        "next": _next(levels, state),
        "path": _path(levels, state),
        "enough": answered >= MIN_ANSWERS,
        "knowledge": _knowledge(tags, results),
        "tools": _tools(tags, results),
        "reasoning": _reasoning(tags, results),
        "book": _book(levels, state, intros),
    }
