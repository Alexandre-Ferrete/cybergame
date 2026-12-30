"""O percurso de uma área: os capítulos dela e os comuns, que se fazem uma só vez (docs/areas.md).

Um capítulo é um mundo. Os comuns vivem numa pasta marcada `comum`, com um só jogo e um só progresso:
todas as áreas que os pedem veem o mesmo. Aqui não há progresso guardado; só se junta o que cada jogo
tem. Nos pedidos, um nível comum leva o nome da pasta à frente: `base:m02-n011`.

Este módulo nunca prende um jogo enquanto pede coisas a outro.
"""

import dataclasses

from .. import progress, rewards, sheet, weekly
from ..areas import Area
from ..model import zone_number
from .errors import GameError
from .spaced_desk import SpacedDesk

SKIPPED = "skipped_worlds"         # no estado do jogo a que o capítulo pertence: saltar vale em todas as áreas
INTRO_CHECKED = "intro_checked"    # no primeiro arranque decidiu-se se a introdução faz falta; daí em diante, manda o jogador
BRIDGES_CHECKED = "bridges_checked"   # o mesmo, para cada capítulo de passagem


@dataclasses.dataclass(frozen=True)
class Chapter:
    key: str                       # `base:2`
    name: str
    game: object                   # o WebGame a que pertence
    world: int
    shared: bool

    @property
    def levels(self) -> list:
        return [level for level in self.game.levels if level.world == self.world]

    @property
    def done(self) -> int:
        return sum(progress.is_passed(self.game.state, level.id) for level in self.levels)

    @property
    def skipped(self) -> bool:
        kept = self.game.state.get(SKIPPED)
        return isinstance(kept, list) and self.world in kept

    @property
    def pending(self) -> bool:
        return not self.skipped and self.done < len(self.levels)

    def public_id(self, level_id: str) -> str:
        return f"{self.game.area.id}:{level_id}" if self.shared else level_id

    def view(self) -> dict:
        done, total = self.done, len(self.levels)
        return {"key": self.key, "name": self.name, "shared": self.shared, "done": done, "total": total,
                "state": "done" if done == total else "skipped" if self.skipped else "open"}


def chapters_of(area: Area, games: dict) -> list[Chapter]:
    """Os capítulos pela ordem de `capitulos`; os mundos próprios que lá não estiverem vêm no fim."""
    keys = [key if ":" in key else f"{area.id}:{key}" for key in area.chapters]
    if area.id in games:
        worlds = sorted({level.world for level in games[area.id].levels})
        keys += [key for key in (f"{area.id}:{world}" for world in worlds) if key not in keys]
    found = []
    for key in keys:
        owner, world = key.split(":")
        if owner in games:
            game = games[owner]
            chapter = Chapter(key, game.area.worlds.get(int(world), ""), game, int(world), owner != area.id)
            if chapter.levels:
                found.append(chapter)
    return found


class Career:
    """Responde aos mesmos pedidos que um WebGame, e entrega cada um ao jogo certo."""

    def __init__(self, area: Area, games: dict) -> None:
        self.area = area
        self.own = games[area.id]
        self.chapters = chapters_of(area, games)
        self.shared = list({id(c.game): c.game for c in self.chapters if c.shared}.values())
        self.own.tally = self.tally
        self.own.more_to_play = lambda: any(chapter.pending for chapter in self.chapters if chapter.shared)
        self.own.stands_in = self._stands_in
        self.spaced = SpacedDesk(self)
        self._skip_intro(games)
        self._skip_bridges(games)
        for game in self.shared:
            game.listeners.append(self._credit)
        if self.own.sync_week():
            self.own.save()

    def __getattr__(self, name: str):
        # Raid, semana, revisão de turno: só existem no jogo da própria área.
        return getattr(self.own, name)

    def _skip_intro(self, games: dict) -> None:
        """Quem já tinha níveis feitos noutros capítulos não começa do zero: a introdução aparece saltada."""
        for chapter in self.chapters:
            if not chapter.shared or chapter.world != chapter.game.area.intro:
                continue
            state = chapter.game.state
            if state.get(INTRO_CHECKED):
                continue
            state[INTRO_CHECKED] = True
            if any(progress.is_passed(game.state, level_id) or progress.is_left(game.state, level_id)
                   for game in games.values() for level_id in game.state["levels"]):
                self._mark(chapter, True)
            else:
                chapter.game.save()

    def _skip_bridges(self, games: dict) -> None:
        """Um capítulo de passagem prepara outro. Quem já fez níveis desse outro encontra-o saltado, uma só vez."""
        for chapter in self.chapters:
            game = chapter.game
            targets = game.area.bridges.get(str(chapter.world))
            kept = game.state.get(BRIDGES_CHECKED)
            checked = kept if isinstance(kept, list) else []
            if not targets or chapter.world in checked:
                continue
            game.state[BRIDGES_CHECKED] = [*checked, chapter.world]
            ahead = [Chapter(key, "", games[owner], int(world), True) for key in targets
                     for owner, world in (key.split(":"),) if owner in games]
            if not chapter.done and any(found.done or found.skipped for found in ahead):
                self._mark(chapter, True)
            else:
                game.save()

    def _stands_in(self, level_id: str) -> bool:
        owner, _, twin = self.area.replaced.get(level_id, "").partition(":")
        return any(game.area.id == owner and progress.is_passed(game.state, twin) for game in self.shared)

    # --- contas ------------------------------------------------------------------------

    def tally(self) -> tuple[int, int, int]:
        """XP, níveis feitos e níveis do percurso, com os capítulos comuns. Um capítulo saltado não conta por fazer."""
        xp = self.own.state["xp"]
        for game in self.shared:
            mine = {level.id for chapter in self.chapters if chapter.game is game for level in chapter.levels}
            xp += sum(entry["xp_delta"] for entry in game.state["ledger"] if entry["ref"] in mine)
        done = sum(chapter.done for chapter in self.chapters)
        return xp, done, sum(chapter.done if chapter.skipped else len(chapter.levels) for chapter in self.chapters)

    def header(self) -> dict:
        header = self.own.header()
        header["save_error"] = next((game.save_error for game in (self.own, *self.shared) if game.save_error), None)
        header["warning"] = " ".join(game.warning for game in (self.own, *self.shared) if game.warning) or None
        return header

    def _credit(self, game, level, ref: str | None = None) -> None:
        """Um nível comum conta para a semana de todas as áreas que o têm. Uma revisão também, com o seu `ref`."""
        if any(chapter.game is game and chapter.world == level.world for chapter in self.chapters):
            self.count_week(ref or f"{game.area.id}:{level.id}")

    def count_week(self, ref: str) -> bool:
        with self.own.lock:
            counted = weekly.add_level(self.own.state["weekly"], ref, self.own.clock().date())
            self.own.sync_week()
            self.own.save()
            return counted

    # --- quem responde -------------------------------------------------------------------

    def _split(self, public_id: str) -> tuple[object, str]:
        owner, colon, level_id = public_id.partition(":")
        if not colon:
            return self.own, public_id
        for chapter in self.chapters:
            if chapter.shared and chapter.game.area.id == owner and any(x.id == level_id for x in chapter.levels):
                return chapter.game, level_id
        raise GameError("Esse nível não existe.", 404)

    def _playing(self, attempt_id: str):
        for game in self.shared:
            attempt = game.attempt
            if attempt is not None and attempt.id == attempt_id:
                return game
        return self.own

    def _show(self, game, view: dict) -> dict:
        """Uma vista de um jogo, com os nomes e as contas deste percurso."""
        if "header" not in view:
            return view
        view = {**view, "header": self.header(), "texts": game.area.texts, "area": self.area.name}
        if "level" not in view:
            return view
        level_id, shared = view["level"]["id"], game is not self.own
        chapter = next(c for c in self.chapters if c.game is game and any(x.id == level_id for x in c.levels))
        view["level"] = {**view["level"], "id": chapter.public_id(level_id), "chapter": chapter.name}
        if "result" in view:
            result = view["result"] = dict(view["result"])
            result["next"] = self._after(chapter, level_id) if result["passed"] else None
            if shared:
                xp = self.tally()[0]
                before, after = rewards.rank(xp - result["xp"]), rewards.rank(xp)
                result["rank_up"] = self.area.say(after) if after != before else None
        return view

    def _after(self, chapter: Chapter, level_id: str) -> dict | None:
        """O nível a seguir: o próximo deste capítulo ou, no fim ou se já estiver feito, o primeiro por fazer."""
        at = next(i for i, level in enumerate(chapter.levels) if level.id == level_id)
        level = next(iter(chapter.levels[at + 1:]), None)
        if level is None or progress.is_passed(chapter.game.state, level.id) or not chapter.game.is_unlocked(level):
            chapter, level = self._next()
        return level and {"id": chapter.public_id(level.id), "number": level.number, "title": level.title,
                          "teaser": level.teaser}

    def _next(self) -> tuple:
        for chapter in self.chapters:
            level = chapter.pending and progress.next_level(chapter.levels, chapter.game.state)
            if level:
                return chapter, level
        for chapter in self.chapters:        # só faltam os que ficaram para trás
            if chapter.pending:
                return chapter, next(x for x in chapter.levels if not progress.is_passed(chapter.game.state, x.id))
        return None, None

    # --- pedidos ------------------------------------------------------------------------

    def hub(self) -> dict:
        view = self.own.hub()
        for game in self.shared:
            with game.lock:
                if game.sync_week():
                    game.save()
        chapters, levels, sessions = [], [], []
        for chapter in self.chapters:
            shown = chapter.view()
            chapters.append(shown)
            first = zone_number(chapter.levels[0].number)
            for level in chapter.levels:
                public = chapter.public_id(level.id)
                levels.append({**chapter.game.level_card(level), "id": public, "chapter": chapter.key,
                               "zone": zone_number(level.number) - first + 1})
                if progress.get_session(chapter.game.state, level) and not chapter.skipped:
                    sessions.append(public)
        chapter, level = self._next()
        narrative, done = self.own.narrative, sum(c.done for c in self.chapters)
        key = "hub_inicio" if done == 0 else "hub_meio" if level else "hub_fim"
        return {**view, "header": self.header(), "chapters": chapters, "levels": levels, "sessions": sessions,
                "speaker": narrative.say(narrative.fallback, narrative.general[key]),
                "next": level and chapter.public_id(level.id), "spaced": self.spaced.card()}

    def skip_chapter(self, key: str, skipped: bool) -> dict:
        """Salta um capítulo, ou volta a ele. Não apaga nada, e um capítulo saltado não conta como aprendido."""
        chapter = next((found for found in self.chapters if found.key == key), None)
        if chapter is None:
            raise GameError("Esse capítulo não existe.", 404)
        self._mark(chapter, skipped)
        return self.hub()

    @staticmethod
    def _mark(chapter: Chapter, skipped: bool) -> None:
        with chapter.game.lock:
            kept = chapter.game.state.get(SKIPPED)
            worlds = {world for world in kept if isinstance(world, int)} if isinstance(kept, list) else set()
            chapter.game.state[SKIPPED] = sorted(worlds | {chapter.world} if skipped else worlds - {chapter.world})
            chapter.game.save()

    def open_level(self, level_id: str) -> dict:
        game, own_id = self._split(level_id)
        return self._show(game, game.open_level(own_id))

    def survey(self, ref: str, question: str, value: int) -> dict:
        game, own_ref = self._split(ref)
        return game.survey(own_ref, question, value)

    def leave(self, attempt_id: str) -> dict:
        self._playing(attempt_id).leave(attempt_id)
        return self.hub()

    def move_on(self, attempt_id: str) -> dict:
        self._playing(attempt_id).move_on(attempt_id)
        return self.hub()

    def raid_leave(self) -> dict:
        self.own.raid_leave()
        return self.hub()

    def review_leave(self, round_id: str) -> dict:
        self.own.review.leave(round_id)
        return self.hub()

    def spaced_leave(self, attempt_id: str) -> dict:
        self.spaced.leave(attempt_id)
        return self.hub()

    def inventory(self) -> dict:
        views = [game.inventory() for game in (self.own, *self.shared)]
        joined = {key: [item for view in views for item in view[key]]
                  for key in ("cards", "tools", "flags", "lab_nodes", "titles")}
        return {"view": "inventory", "header": self.header(), **joined}

    # --- ficha ----------------------------------------------------------------------------

    def sheet(self) -> dict:
        """A ficha do percurso inteiro: cada jogo entra com os seus níveis, sem nomes repetidos."""
        levels, intros, tags, results = [], {}, {}, {}
        state = {"xp": self.tally()[0], "levels": {}, "world_bosses": {}, "session": None}
        for place, chapter in enumerate(self.chapters, start=1):
            game = chapter.game
            with game.lock:
                for level in chapter.levels:
                    name = f"{game.area.id}:{level.id}"
                    tags[name] = game.results.tags.get(level.id, ())
                    if not chapter.skipped or progress.is_passed(game.state, level.id):
                        levels.append(dataclasses.replace(level, id=name, world=place))
                    intros[name] = game.intros.get(level.id, ())
                    for part in ("levels", "world_bosses"):
                        if level.id in game.state[part]:
                            state[part][name] = game.state[part][level.id]
                    session = progress.get_session(game.state, level)
                    if session and not state["session"] and not chapter.skipped:
                        state["session"] = {**session, "level_id": name}
                results |= {name: dict(entry) for name, entry in game.results.entries.items()}
        view = sheet.build(levels, state, results, tags, intros)
        view["rank"] = self.area.say(view["rank"])
        view["chapters"] = [chapter.view() for chapter in self.chapters]
        for page in view["book"]:
            page["chapter"] = self.chapters[page["world"] - 1].name
        return view


def _for_attempt(name: str):
    def call(self, attempt_id: str, *args, **kwargs):
        if name.startswith("lab_") and self.spaced.has_machine(attempt_id):
            return getattr(self.spaced, name)(attempt_id, *args, **kwargs)
        game = self._playing(attempt_id)
        return self._show(game, getattr(game, name)(attempt_id, *args, **kwargs))
    return call


for _name in ("advance", "guess", "answer", "mission", "hint", "skip", "reload_code", "save_code", "check_code",
              "lab_open", "lab_prepare", "lab_read", "lab_write", "lab_resize", "lab_page", "lab_check"):
    setattr(Career, _name, _for_attempt(_name))
for _name in ("save_delivery", "deliver"):
    def _call(self, level_id: str, *args, _method=_name, **kwargs):
        game, own_id = self._split(level_id)
        return self._show(game, getattr(game, _method)(own_id, *args, **kwargs))
    setattr(Career, _name, _call)
