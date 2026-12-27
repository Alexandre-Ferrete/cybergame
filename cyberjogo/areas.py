"""As áreas do jogo: cada pasta de `conteudo/` com um `area.toml` (docs/areas.md).

O motor é um só e os textos dele estão escritos para a Cibersegurança. Uma área diz em `[textos]`
só os que mudam: `area.say(texto)` devolve a versão dela, ou o próprio texto se não houver outra.
"""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

AREA_FILE = "area.toml"
STORY_FILE = "narrativa.toml"
KEYS = {"nome", "ordem", "estado", "em_breve", "autor_revisao", "raid_por_evidencias", "so_browser", "mundos", "textos",
        "comum", "capitulos"}


class AreaError(Exception):
    """Um area.toml inválido."""


@dataclass(frozen=True)
class Area:
    id: str
    name: str
    folder: Path
    order: int = 0
    soon: bool = False                    # ainda sem conteúdo: só guarda o lugar na ficha
    state: str = ""                       # nome da pasta do progresso, na pasta do utilizador
    reviewer: str = ""                    # quem escreve os relatórios da revisão de turno
    evidence_rules: bool = False          # `--validar` aplica também as regras EQ9 a EQ13 do raid
    browser_only: bool = False            # tem laboratórios: a versão de terminal não a abre
    worlds: dict = field(default_factory=dict)
    texts: dict = field(default_factory=dict)
    common: bool = False                  # guarda capítulos para as outras áreas; não aparece na ficha
    chapters: tuple[str, ...] = ()        # ordem do percurso: `1` é um mundo desta área, `base:1` é comum

    def say(self, text: str) -> str:
        return self.texts.get(text, text)

    @property
    def story(self) -> Path:
        return self.folder / STORY_FILE

    @property
    def state_path(self) -> Path:
        return Path.home() / self.state / "progresso.json"


def load_area(folder: Path) -> Area:
    path = folder / AREA_FILE
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        unknown = sorted(set(data) - KEYS)
        if unknown:
            raise AreaError(f"{path}: campos desconhecidos: {', '.join(unknown)}")
        soon = data.get("em_breve", False)
        area = Area(folder.name, data["nome"], folder, data["ordem"], soon, "" if soon else data["estado"],
                    data.get("autor_revisao", ""), data.get("raid_por_evidencias", False), data.get("so_browser", False),
                    {int(number): name for number, name in data.get("mundos", {}).items()}, data.get("textos", {}),
                    data.get("comum", False), tuple(data.get("capitulos", ())))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError, KeyError, ValueError) as exc:
        raise AreaError(f"{path}: não foi possível ler ({type(exc).__name__}: {exc})") from None
    return area


def _check_chapters(found: list[Area]) -> None:
    by_id = {area.id: area for area in found}
    for area in found:
        if len(set(area.chapters)) != len(area.chapters):
            raise AreaError(f"{area.folder / AREA_FILE}: capítulo repetido")
        for key in area.chapters:
            owner, colon, world = str(key).rpartition(":")
            source = by_id.get(owner) if colon else area
            if source is None or (colon and not source.common) or not world.isdecimal() \
                    or int(world) not in source.worlds:
                raise AreaError(f"{area.folder / AREA_FILE}: o capítulo {key!r} não existe")


def load_areas(root: Path) -> list[Area]:
    """Todas as áreas, pela ordem em que aparecem na ficha."""
    found = sorted((load_area(path.parent) for path in root.glob(f"*/{AREA_FILE}")),
                   key=lambda area: (area.order, area.id))
    if not found:
        raise AreaError(f"{root}: não há áreas (pastas com {AREA_FILE})")
    states = [area.state for area in found if not area.soon]
    if len(set(states)) != len(states):
        raise AreaError(f"{root}: duas áreas com a mesma pasta de progresso")
    _check_chapters(found)
    return found


# A versão de terminal joga uma área por execução: escolhe-a uma vez, ao arrancar.
_terminal: Area | None = None


def use(area: Area | None) -> None:
    global _terminal
    _terminal = area


def say(text: str) -> str:
    return _terminal.say(text) if _terminal else text


def world_name(number: int, default: str = "") -> str:
    return _terminal.worlds.get(number, default) if _terminal else default
