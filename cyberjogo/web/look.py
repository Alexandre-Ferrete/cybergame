"""O aspeto do personagem: o que o jogador pode escolher e onde fica guardado (docs/ficha.md).

É só visual. Fica no estado dos capítulos comuns, porque o personagem é o mesmo em todas as áreas.
A primeira opção de cada parte é a de origem. O desenho está em templates/menu.html.
"""

from .errors import GameError

LOOK = "personagem"                # no estado do jogo
PARTS = {
    "cabelo": ("normal", "liso", "encaracolado", "calvo", "careca"),
    "cor": ("castanho", "preto", "loiro", "rosa"),
    "cara": ("sorridente", "seria", "surpreendida", "oculos", "barba"),
    "tamanho": ("medio", "pequeno", "grande"),
}


def read(state: dict) -> dict:
    """O aspeto guardado. O que faltar ou não existir passa a ser o de origem."""
    kept = state.get(LOOK)
    kept = kept if isinstance(kept, dict) else {}
    return {part: kept[part] if kept.get(part) in options else options[0] for part, options in PARTS.items()}


class Look:
    def __init__(self, games: dict) -> None:
        """Guarda no jogo comum; sem ele, no primeiro que houver."""
        self.game = next((game for game in games.values() if game.area.common), next(iter(games.values()), None))

    def view(self) -> dict:
        return read(self.game.state if self.game else {})

    def change(self, part: str, value: str) -> dict:
        if self.game is None or value not in PARTS.get(part, ()):
            raise GameError("Essa opção não existe.", 404)
        with self.game.lock:
            before = self.view()
            self.game.state[LOOK] = {**before, part: value}
            self.game.save()
            if self.game.save_error:
                self.game.state[LOOK] = before
                raise GameError("Não foi possível guardar o aspeto do personagem.", 500)
            return self.view()
