"""O aspeto do personagem: o que o jogador pode escolher e onde fica guardado (docs/personagens.md).

É só visual, e qualquer combinação serve. Fica no estado dos capítulos comuns, porque o personagem é o
mesmo em todas as áreas. A primeira opção de cada parte é a de origem. O desenho está em templates/menu.html.
"""

from .errors import GameError

LOOK = "personagem"                # no estado do jogo
PARTS = {
    "sexo": ("neutro", "feminino", "masculino"),
    "tamanho": ("medio", "pequeno", "grande"),
    "pele": ("media", "clara", "morena", "castanha", "escura"),
    "cara": ("sorridente", "seria", "surpreendida", "riso", "piscar"),
    "olhos": ("pretos", "castanhos", "verdes", "azuis"),
    "barba": ("sem", "cheia", "bigode", "pera"),
    "cabelo": ("normal", "liso", "encaracolado", "encaracolado_comprido", "rabo", "carrapito", "trancas", "crista", "rapado", "calvo", "careca"),
    "cor": ("castanho", "preto", "loiro", "rosa", "ruivo", "grisalho", "azul", "verde", "roxo"),
    "cabeca": ("auscultadores", "bone", "gorro", "lenco", "nada"),
    "oculos": ("sem", "quadrados", "redondos", "escuros"),
    "roupa": ("casaco", "capuz", "camisa", "tshirt", "vestido"),
    "cor_roupa": ("cinzento", "azul", "verde", "vermelho", "roxo", "amarelo", "rosa", "branco"),
    "calcas": ("azul", "preto", "bege", "verde", "bordeaux"),
}
# Até à versão anterior, os óculos e a barba eram opções da cara.
OLD_FACES = {"oculos": {"oculos": "quadrados"}, "barba": {"barba": "cheia"}}


def read(state: dict) -> dict:
    """O aspeto guardado. O que faltar ou não existir passa a ser o de origem."""
    kept = state.get(LOOK)
    kept = kept if isinstance(kept, dict) else {}
    face = kept.get("cara")
    kept = {**(OLD_FACES.get(face, {}) if isinstance(face, str) else {}), **kept}
    return {part: kept[part] if kept.get(part) in options else options[0] for part, options in PARTS.items()}


class Look:
    def __init__(self, games: dict) -> None:
        """Guarda no jogo comum; sem ele, no primeiro que houver."""
        self.game = next((game for game in games.values() if game.area.common), next(iter(games.values()), None))

    def view(self) -> dict:
        return read(self.game.state if self.game else {})

    def change(self, chosen: dict[str, str]) -> dict:
        """Muda uma ou mais partes de uma vez; se uma não existir, não muda nenhuma."""
        if self.game is None or not chosen or any(value not in PARTS.get(part, ()) for part, value in chosen.items()):
            raise GameError("Essa opção não existe.", 404)
        with self.game.lock:
            before = self.game.state.get(LOOK)
            self.game.state[LOOK] = {**self.view(), **chosen}
            self.game.save()
            if self.game.save_error:
                self.game.state[LOOK] = before
                raise GameError("Não foi possível guardar o aspeto do personagem.", 500)
            return self.view()
